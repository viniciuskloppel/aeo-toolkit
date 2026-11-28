#!/usr/bin/env python3
"""Parse web server access logs (nginx/Apache combined or common format, .gz ok) for AI bot activity.

Matches User-Agent against assets/ai-bots.json, then reports per bot: hits, kind, status mix, share of 4xx/5xx,
top paths, top error paths, first/last seen, daily counts. Optional IP verification against published IP ranges
(JSON files or URLs containing CIDR prefixes, e.g. https://openai.com/gptbot.json) flags likely spoofed UAs.

Examples:
  python3 parse_ai_bot_logs.py --log /var/log/nginx/access.log* --out bot-hits.csv
  python3 parse_ai_bot_logs.py --log access.log --verify-ips GPTBot=https://openai.com/gptbot.json
  python3 parse_ai_bot_logs.py --dry-run
For CDN logs in JSON (e.g. Cloudflare Logpush), use --json-fields ua=ClientRequestUserAgent,path=ClientRequestURI,
status=EdgeResponseStatus,ip=ClientIP,ts=EdgeStartTimestamp
Stdlib only.
"""
import argparse, collections, csv, gzip, ipaddress, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
LINE = re.compile(r'^(?P<ip>\S+) \S+ \S+ \[(?P<ts>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+)[^"]*" (?P<status>\d{3}) \S+(?: "(?P<ref>[^"]*)" "(?P<ua>[^"]*)")?')
CIDR = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}\b|\b[0-9a-fA-F:]{2,39}/\d{1,3}\b")


def opener(path):
    return gzip.open(path, "rt", errors="replace") if path.endswith(".gz") else open(path, errors="replace")


def load_ranges(spec):
    src = spec
    if src.startswith("http"):
        with urllib.request.urlopen(urllib.request.Request(src, headers={"User-Agent": "aeo-skill"}), timeout=30) as r:
            txt = r.read().decode()
    else:
        txt = open(src, encoding="utf-8").read()
    nets = []
    for c in set(CIDR.findall(txt)):
        try:
            nets.append(ipaddress.ip_network(c, strict=False))
        except ValueError:
            pass
    return nets


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--log", nargs="+", help="log file(s); .gz supported")
    ap.add_argument("--bots", default=os.path.join(ASSETS, "ai-bots.json"))
    ap.add_argument("--out", help="CSV summary per bot")
    ap.add_argument("--paths-out", help="CSV of bot x path x status counts")
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--verify-ips", action="append", default=[], metavar="TOKEN=FILE_OR_URL",
                    help="verify a bot's IPs against published ranges (repeatable)")
    ap.add_argument("--json-fields", help="parse JSON-lines logs; map ua=,path=,status=,ip=,ts= field names")
    ap.add_argument("--dry-run", action="store_true", help="use assets/sample/access.log + sample IP ranges")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.log = a.log or [os.path.join(ASSETS, "sample", "access.log")]
        a.verify_ips = a.verify_ips or [f"GPTBot={os.path.join(ASSETS, 'sample', 'ip_ranges_sample.json')}"]
    if not a.log:
        ap.error("--log is required (or --dry-run)")
    bots = [b for b in json.load(open(a.bots, encoding="utf-8"))["bots"] if b.get("ua")]
    # longer UA substrings first so "Claude-SearchBot" doesn't count as "ClaudeBot"-like partials
    bots.sort(key=lambda b: -len(b["ua"]))
    ranges = {}
    for spec in a.verify_ips:
        tok, _, src = spec.partition("=")
        try:
            ranges[tok.lower()] = load_ranges(src)
        except Exception as e:
            print(f"warning: could not load ranges for {tok}: {e}", file=sys.stderr)
    jf = dict(x.split("=", 1) for x in a.json_fields.split(",")) if a.json_fields else None

    S = collections.defaultdict(lambda: {"hits": 0, "status": collections.Counter(), "paths": collections.Counter(),
                                         "err_paths": collections.Counter(), "days": collections.Counter(),
                                         "first": None, "last": None, "unverified": 0, "verified": 0})
    pathrows = collections.Counter()
    total = parsed = 0
    for fn in a.log:
        if not os.path.exists(fn):
            print(f"warning: missing {fn}", file=sys.stderr); continue
        with opener(fn) as f:
            for line in f:
                total += 1
                if jf:
                    try:
                        o = json.loads(line)
                    except ValueError:
                        continue
                    ua, path, status, ip, ts = (str(o.get(jf.get(k, ""), "")) for k in ("ua", "path", "status", "ip", "ts"))
                else:
                    m = LINE.match(line)
                    if not m:
                        continue
                    ua, path, status, ip, ts = m.group("ua") or "", m.group("path"), m.group("status"), m.group("ip"), m.group("ts")
                parsed += 1
                ul = ua.lower()
                bot = next((b for b in bots if b["ua"].lower() in ul), None)
                if not bot:
                    continue
                s = S[bot["token"]]
                s["kind"] = bot["kind"]; s["operator"] = bot["operator"]
                s["hits"] += 1; s["status"][status] += 1; s["paths"][path.split("?")[0]] += 1
                if status[:1] in ("4", "5"):
                    s["err_paths"][f"{status} {path.split('?')[0]}"] += 1
                day = ts.split(":")[0] if ":" in ts else ts[:10]
                s["days"][day] += 1
                s["first"] = s["first"] or ts; s["last"] = ts
                pathrows[(bot["token"], path.split("?")[0], status)] += 1
                nets = ranges.get(bot["token"].lower())
                if nets is not None:
                    try:
                        ipo = ipaddress.ip_address(ip)
                        if any(ipo in n for n in nets):
                            s["verified"] += 1
                        else:
                            s["unverified"] += 1
                    except ValueError:
                        s["unverified"] += 1
    if not parsed:
        sys.exit("error: no lines parsed - is this combined/common log format? (use --json-fields for JSON logs)")
    rows = []
    for tok, s in sorted(S.items(), key=lambda x: -x[1]["hits"]):
        err = sum(v for k, v in s["status"].items() if k[:1] in ("4", "5"))
        rows.append({"bot": tok, "operator": s["operator"], "kind": s["kind"], "hits": s["hits"],
                     "error_rate_pct": round(100.0 * err / s["hits"], 1),
                     "status_mix": " ".join(f"{k}:{v}" for k, v in s["status"].most_common()),
                     "top_paths": " | ".join(f"{p} ({n})" for p, n in s["paths"].most_common(a.top)),
                     "top_error_paths": " | ".join(f"{p} ({n})" for p, n in s["err_paths"].most_common(a.top)),
                     "ip_verified": s["verified"], "ip_unverified": s["unverified"],
                     "first_seen": s["first"], "last_seen": s["last"], "active_days": len(s["days"])})
    print(f"[parse_ai_bot_logs] {parsed}/{total} lines parsed; {sum(r['hits'] for r in rows)} AI/search bot hits\n")
    print(f"  {'bot':<20}{'kind':<10}{'hits':>6}{'err%':>7}  status mix")
    for r in rows:
        print(f"  {r['bot']:<20}{r['kind']:<10}{r['hits']:>6}{r['error_rate_pct']:>7}  {r['status_mix']}")
        if r["top_error_paths"]:
            print(f"  {'':<20}errors: {r['top_error_paths']}")
        if r["ip_unverified"]:
            print(f"  {'':<20}!! {r['ip_unverified']} hits from IPs outside published ranges (spoofed UA?)")
    seen = {r["bot"] for r in rows}
    missing = [b["token"] for b in bots if b["kind"] in ("search", "user") and b["token"] not in seen]
    if missing:
        print(f"\n  not seen at all (search/user bots): {', '.join(missing)}")
        print("  -> blocked upstream (CDN/WAF), disallowed, or not yet discovering the site")
    if a.out:
        with open(a.out, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else ["bot"]); w.writeheader(); w.writerows(rows)
        print(f"\nsummary -> {a.out}")
    if a.paths_out:
        with open(a.paths_out, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["bot", "path", "status", "hits"])
            for (b, p, st), n in pathrows.most_common():
                w.writerow([b, p, st, n])


if __name__ == "__main__":
    main()
