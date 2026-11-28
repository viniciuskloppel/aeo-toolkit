#!/usr/bin/env python3
"""Extract, normalize and rank the domains/URLs AI answers cite; classify source types; find own pages that are
cited in answers that do NOT recommend the brand.

Ranking: answers citing the domain, distinct prompts, distinct engines, share of all citations.
Types: own, competitor, ugc, video, review, reference, docs_code, listicle (URL looks like best-/top-/alternatives/vs), other (edit TYPE_HINTS or fix by hand).

Outputs:
  --out domains.csv                       ranked domains with type and top URLs
  <out>_urls.csv                          every normalized URL with counts
  <out>_own_cited_not_recommended.csv     (needs --scores) own URLs cited where brand wasn't recommended

Examples:
  python3 cited_domains.py --run runs/base.jsonl --config brand.json --scores scores/base/answers.jsonl --out domains.csv
  python3 cited_domains.py --dry-run
Stdlib only.
"""
import argparse, collections, csv, json, os, subprocess, sys
from urllib.parse import urlparse, urlencode, parse_qsl, urlunparse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
TRACKING = ("utm_", "ref", "srsltid", "gclid", "fbclid", "mc_", "_hs")
TYPE_HINTS = {
    "ugc": ["reddit.com", "quora.com", "news.ycombinator.com", "stackexchange.com", "medium.com", "dev.to", "x.com", "twitter.com", "linkedin.com/posts", "facebook.com"],
    "video": ["youtube.com", "youtu.be", "vimeo.com", "tiktok.com"],
    "review": ["g2.com", "capterra.com", "getapp.com", "softwareadvice.com", "trustradius.com", "trustpilot.com", "producthunt.com", "alternativeto.net", "saasworthy.com", "apps.apple.com", "play.google.com"],
    "reference": ["wikipedia.org", "wikidata.org", "crunchbase.com", "linkedin.com", "bloomberg.com", "britannica.com"],
    "docs_code": ["github.com", "gitlab.com", "stackoverflow.com", "npmjs.com", "pypi.org", "readthedocs.io", "developer.mozilla.org"],
}


def norm_url(u):
    try:
        p = urlparse(u.strip())
    except ValueError:
        return None, None
    if not p.scheme:
        p = urlparse("https://" + u.strip())
    h = (p.hostname or "").lower()
    if not h:
        return None, None
    if h.startswith("www."):
        h = h[4:]
    q = [(k, v) for k, v in parse_qsl(p.query) if not k.lower().startswith(TRACKING)]
    path = p.path.rstrip("/") or "/"
    return urlunparse(("https", h, path, "", urlencode(q), "")), h


def matches(h, doms):
    return any(h == d or h.endswith("." + d) for d in doms)


def classify(h, url, own, comp):
    if matches(h, own):
        return "own"
    if matches(h, comp):
        return "competitor"
    for t, hints in TYPE_HINTS.items():
        for x in hints:
            if "/" in x:
                if x in url:
                    return t
            elif matches(h, [x]):
                return t
    path = urlparse(url).path.lower()
    if any(k in path for k in ("best-", "/best", "top-", "alternatives", "-vs-", "/vs/", "review")):
        return "listicle"
    return "other"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", nargs="+", help="run JSONL file(s)")
    ap.add_argument("--config", help="brand config JSON")
    ap.add_argument("--scores", help="answers.jsonl from score_answers.py (enables cited-not-recommended report)")
    ap.add_argument("--out", default="domains.csv")
    ap.add_argument("--field", choices=["citations", "sources", "both"], default="citations",
                    help="which URL list to count (default citations)")
    ap.add_argument("--unbranded-only", action="store_true")
    ap.add_argument("--top-urls", type=int, default=3)
    ap.add_argument("--dry-run", action="store_true", help="use assets/sample data")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.config = a.config or os.path.join(ASSETS, "brand-config.example.json")
        sample = os.path.join(ASSETS, "sample", "run_baseline.jsonl")
        if not os.path.exists(sample):
            subprocess.run([sys.executable, os.path.join(HERE, "run_prompts.py"), "--dry-run", "--out", sample], check=True)
        a.run = a.run or [sample]
        sd = os.path.join(os.environ.get("TMPDIR", "/tmp"), "aeo_dry_scores")
        if not a.scores:
            subprocess.run([sys.executable, os.path.join(HERE, "score_answers.py"), "--run", *a.run, "--config", a.config, "--out-dir", sd], check=True)
            a.scores = os.path.join(sd, "answers.jsonl")
        if a.out == "domains.csv":
            a.out = os.path.join(sd, "domains.csv")
    if not a.run or not a.config:
        ap.error("--run and --config are required (or use --dry-run)")
    cfg = json.load(open(a.config, encoding="utf-8"))
    own = [d.lower() for d in cfg["brand"].get("domains", [])]
    comp = [d.lower() for c in cfg.get("competitors", []) for d in c.get("domains", [])]
    brand = cfg["brand"]["name"]

    rec_by_key = {}
    if a.scores and os.path.exists(a.scores):
        for line in open(a.scores, encoding="utf-8"):
            s = json.loads(line)
            k = (s["provider"], s["prompt_id"], s.get("country") or "", s.get("repeat"))
            rec_by_key[k] = s["entities"].get(brand, {}).get("recommendation", False)

    dom = collections.defaultdict(lambda: {"answers": 0, "prompts": set(), "engines": set(), "cites": 0, "urls": collections.Counter()})
    urls = collections.defaultdict(lambda: {"answers": 0, "prompts": set(), "engines": set()})
    own_nr = collections.defaultdict(lambda: {"answers": 0, "prompts": set(), "engines": set(), "example_prompt": ""})
    total = 0; n_ans = 0
    for path in a.run:
        for line in open(path, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("error") or (a.unbranded_only and r.get("branded")):
                continue
            n_ans += 1
            lst = (r.get("citations") or []) if a.field in ("citations", "both") else []
            if a.field in ("sources", "both"):
                lst = lst + (r.get("sources") or [])
            seen_d, seen_u = set(), set()
            key = (r["provider"], r["prompt_id"], r.get("country") or "", r.get("repeat"))
            for c in lst:
                u, h = norm_url(c.get("url") or "")
                if not u or u in seen_u:
                    continue
                seen_u.add(u); total += 1
                d = dom[h]; d["cites"] += 1; d["urls"][u] += 1
                if h not in seen_d:
                    seen_d.add(h); d["answers"] += 1
                d["prompts"].add(r["prompt_id"]); d["engines"].add(r["provider"])
                uu = urls[u]; uu["answers"] += 1; uu["prompts"].add(r["prompt_id"]); uu["engines"].add(r["provider"])
                if matches(h, own) and key in rec_by_key and not rec_by_key[key] and not r.get("branded"):
                    o = own_nr[u]; o["answers"] += 1; o["prompts"].add(r["prompt_id"]); o["engines"].add(r["provider"])
                    o["example_prompt"] = o["example_prompt"] or r["prompt"]
    if not dom:
        sys.exit("no citations found (try --field sources)")
    rows = []
    for h, d in dom.items():
        top = [u for u, _ in d["urls"].most_common(a.top_urls)]
        rows.append({"domain": h, "type": classify(h, top[0] if top else "", own, comp), "answers": d["answers"],
                     "prompts": len(d["prompts"]), "engines": len(d["engines"]), "engine_list": ",".join(sorted(d["engines"])),
                     "citation_share": round(100.0 * d["cites"] / total, 2), "answer_share": round(100.0 * d["answers"] / n_ans, 2),
                     "top_urls": " | ".join(top)})
    rows.sort(key=lambda x: (-x["engines"], -x["prompts"], -x["answers"]))
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    base = os.path.splitext(a.out)[0]
    with open(base + "_urls.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["url", "answers", "prompts", "engines"])
        for u, d in sorted(urls.items(), key=lambda x: -x[1]["answers"]):
            w.writerow([u, d["answers"], len(d["prompts"]), ",".join(sorted(d["engines"]))])
    if rec_by_key:
        with open(base + "_own_cited_not_recommended.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f); w.writerow(["url", "answers", "prompts", "engines", "example_prompt"])
            for u, d in sorted(own_nr.items(), key=lambda x: -x[1]["answers"]):
                w.writerow([u, d["answers"], len(d["prompts"]), ",".join(sorted(d["engines"])), d["example_prompt"]])
    types = collections.Counter()
    for r_ in rows:
        types[r_["type"]] += r_["citation_share"]
    top10 = sum(r_["citation_share"] for r_ in sorted(rows, key=lambda x: -x["citation_share"])[:10])
    print(f"[cited_domains] {len(rows)} domains, {total} citations from {n_ans} answers -> {a.out}", file=sys.stderr)
    print(f"[cited_domains] top-10 domains hold {top10:.1f}% of citations; by type: "
          + ", ".join(f"{k} {v:.1f}%" for k, v in types.most_common()), file=sys.stderr)
    for r_ in rows[:10]:
        print(f"  {r_['domain']:<40} {r_['type']:<11} answers={r_['answers']:<4} prompts={r_['prompts']:<4} engines={r_['engines']}", file=sys.stderr)


if __name__ == "__main__":
    main()
