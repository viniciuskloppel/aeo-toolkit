#!/usr/bin/env python3
"""Check a site's AI crawlability: robots.txt rules for every AI bot in assets/ai-bots.json (RFC 9309 matching:
most specific user-agent group, longest path match, Allow wins ties, * and $ wildcards; policy tokens such as
__usage_ai-training are not matched by "User-agent: *"), plus a no-JavaScript render check of key URLs.

Per URL it reports: HTTP status (as a browser UA and optionally as a bot UA, to spot WAF/CDN differences),
X-Robots-Tag, meta robots, canonical, title, H1, visible word count in raw HTML (what non-JS crawlers see),
SPA-shell signals, JSON-LD types, and whether each --expect string (e.g. a price) is in the raw HTML.

Examples:
  python3 check_crawlability.py --site https://example.com --urls key-urls.txt --expect "Pro plan" --expect "$49"
  python3 check_crawlability.py --site https://example.com --as-bot GPTBot --as-bot PerplexityBot --url https://example.com/pricing
  python3 check_crawlability.py --robots-file robots.txt --html-file page.html --expect "$12"   # offline
  python3 check_crawlability.py --dry-run
Note: a 200 from your machine doesn't prove bots get 200 (bot IP reputation differs); confirm with server logs.
Stdlib only.
"""
import argparse, json, os, re, sys, urllib.error, urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse, urljoin

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
BOT_UA_FMT = "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; {}/1.0)"
TIMEOUT = 30
MIN_WORDS = 150  # below this, a key page probably relies on client-side rendering (tune per page type)


# ---------- robots.txt (RFC 9309) ----------
def parse_robots(text):
    groups, cur, last_was_ua = [], None, False
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        k, v = [x.strip() for x in line.split(":", 1)]
        k = k.lower()
        if k == "user-agent":
            if not last_was_ua or cur is None:
                cur = {"agents": [], "rules": []}; groups.append(cur)
            cur["agents"].append(v.lower()); last_was_ua = True
        elif k in ("allow", "disallow"):
            if cur is not None:
                cur["rules"].append((k, v))
            last_was_ua = False
        else:
            last_was_ua = False
    return groups


def rule_re(path):
    end = path.endswith("$")
    p = re.escape(path[:-1] if end else path).replace(r"\*", ".*")
    return re.compile("^" + p + ("$" if end else ""))


def allowed(groups, token, path):
    t = token.lower()
    named = [g for g in groups if t in g["agents"]]
    if not named and not t.startswith("__"):
        named = [g for g in groups if "*" in g["agents"]]
    if not named:
        return True, "no matching group (allowed by default)"
    rules = [r for g in named for r in g["rules"]]
    best = None
    for kind, pat in rules:
        if pat == "":
            continue  # "Disallow:" with empty value = allow all
        if rule_re(pat).match(path):
            ln = len(pat)
            if best is None or ln > best[0] or (ln == best[0] and kind == "allow"):
                best = (ln, kind, pat)
    if best is None:
        return True, ("group: " + ",".join(sorted({a for g in named for a in g["agents"]})))
    return best[1] == "allow", f"{best[1]}: {best[2]}"


# ---------- HTML analysis ----------
class Extract(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip = 0; self.text = []; self.title = ""; self.h1 = []; self.in_title = self.in_h1 = False
        self.meta_robots = []; self.canonical = None; self.jsonld = []; self.in_jsonld = False; self.buf = ""
        self.scripts = 0; self.root_ids = []

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag in ("script", "style", "template", "svg"):
            self.skip += 1
            if tag == "script":
                self.scripts += 1
                if a.get("type", "").lower() == "application/ld+json":
                    self.in_jsonld = True; self.buf = ""
        if tag == "title":
            self.in_title = True
        if tag == "h1":
            self.in_h1 = True; self.h1.append("")
        if tag == "meta" and a.get("name", "").lower() in ("robots", "googlebot", "gptbot", "oai-searchbot"):
            self.meta_robots.append(f"{a.get('name')}={a.get('content')}")
        if tag == "link" and "canonical" in a.get("rel", "").lower():
            self.canonical = a.get("href")
        if tag == "div" and a.get("id") in ("root", "app", "__next", "__nuxt", "svelte"):
            self.root_ids.append(a.get("id"))

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "svg") and self.skip:
            self.skip -= 1
            if tag == "script" and self.in_jsonld:
                self.in_jsonld = False
                try:
                    d = json.loads(self.buf)
                    for item in (d if isinstance(d, list) else d.get("@graph", [d])):
                        t = item.get("@type") if isinstance(item, dict) else None
                        if t:
                            self.jsonld.extend(t if isinstance(t, list) else [t])
                except (ValueError, AttributeError):
                    self.jsonld.append("INVALID_JSON")
        if tag == "title":
            self.in_title = False
        if tag == "h1":
            self.in_h1 = False

    def handle_data(self, data):
        if self.in_jsonld:
            self.buf += data; return
        if self.in_title:
            self.title += data
        if self.skip:
            return
        if self.in_h1 and self.h1:
            self.h1[-1] += data
        self.text.append(data)


def analyze_html(html, expects):
    p = Extract(); p.feed(html)
    text = re.sub(r"\s+", " ", " ".join(p.text)).strip()
    words = len(text.split())
    shell = words < MIN_WORDS and (bool(p.root_ids) or p.scripts >= 3)
    norm = text.lower()
    return {
        "title": p.title.strip()[:150], "h1": [h.strip() for h in p.h1 if h.strip()][:3],
        "visible_words_no_js": words, "spa_shell_suspected": shell, "root_containers": p.root_ids,
        "meta_robots": p.meta_robots, "noindex": any("noindex" in m.lower() for m in p.meta_robots),
        "canonical": p.canonical, "jsonld_types": sorted(set(map(str, p.jsonld))),
        "expect": {e: (e.lower() in norm) for e in expects},
    }


def fetch(url, ua):
    req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,*/*;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read(3_000_000).decode(r.headers.get_content_charset() or "utf-8", errors="replace")
            return r.status, dict(r.headers), body, r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers or {}), e.read(200_000).decode(errors="replace"), url
    except Exception as e:  # network errors are reported, not fatal
        return None, {}, "", f"ERROR {e}"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", help="base URL, e.g. https://example.com (fetches /robots.txt)")
    ap.add_argument("--robots-file", help="local robots.txt instead of fetching")
    ap.add_argument("--url", action="append", default=[], help="URL to render-check (repeatable)")
    ap.add_argument("--urls", help="file with one URL per line")
    ap.add_argument("--html-file", action="append", default=[], help="local HTML file to analyze (offline)")
    ap.add_argument("--expect", action="append", default=[], help="string that must be in raw HTML (repeatable)")
    ap.add_argument("--as-bot", action="append", default=[], help="also fetch URLs with this bot token's UA, e.g. GPTBot")
    ap.add_argument("--bots", default=os.path.join(ASSETS, "ai-bots.json"))
    ap.add_argument("--out", help="write full JSON report here")
    ap.add_argument("--dry-run", action="store_true", help="offline: sample robots.txt + HTML from assets/sample/")
    a = ap.parse_args(argv)
    S = os.path.join(ASSETS, "sample")
    if a.dry_run:
        a.robots_file = a.robots_file or os.path.join(S, "robots.txt")
        a.html_file = a.html_file or [os.path.join(S, "page_ssr.html"), os.path.join(S, "page_spa.html")]
        a.expect = a.expect or ["$12", "Pro plan", "free plan"]
        a.site = a.site or "https://ledgerly.example"
    if not (a.site or a.robots_file or a.url or a.urls or a.html_file):
        ap.error("give --site, --robots-file, --url/--urls or --html-file (or --dry-run)")
    bots = json.load(open(a.bots, encoding="utf-8"))["bots"]
    report = {"robots": None, "pages": []}
    urls = list(a.url)
    if a.urls:
        urls += [l.strip() for l in open(a.urls, encoding="utf-8") if l.strip() and not l.startswith("#")]
    paths = sorted({urlparse(u).path or "/" for u in urls} | {"/"} | ({"/pricing"} if a.dry_run else set()))

    rtxt, rstatus = None, None
    if a.robots_file:
        rtxt, rstatus = open(a.robots_file, encoding="utf-8").read(), "local file"
    elif a.site:
        st, hd, body, _ = fetch(urljoin(a.site, "/robots.txt"), BROWSER_UA)
        rstatus = st
        rtxt = body if st == 200 else ""
        if st == 200 and "<html" in body[:500].lower():
            print("WARNING: /robots.txt returned HTML (challenge page or SPA fallback?) - crawlers may misread it")
    if rtxt is not None:
        groups = parse_robots(rtxt)
        res = []
        for b in bots:
            row = {"token": b["token"], "operator": b["operator"], "kind": b["kind"], "paths": {}}
            for pth in paths:
                ok, why = allowed(groups, b["token"], pth)
                row["paths"][pth] = {"allowed": ok, "rule": why}
            res.append(row)
        report["robots"] = {"status": rstatus, "results": res}
        print(f"\n== robots.txt ({rstatus}) ==")
        if rstatus not in (200, "local file"):
            print("  note: 4xx is treated as allow-all by most crawlers; 5xx makes many stop crawling.")
        print(f"  {'token':<22}{'kind':<14}" + "".join(f"{p[:18]:<20}" for p in paths))
        for r in res:
            cells = "".join(f"{('allow' if v['allowed'] else 'BLOCK'):<20}" for v in r["paths"].values())
            print(f"  {r['token']:<22}{r['kind']:<14}{cells}")
        blocked = [r["token"] for r in res if r["kind"] in ("search", "user") and not all(v["allowed"] for v in r["paths"].values())]
        if blocked:
            print(f"  !! search/user AI bots blocked on some paths: {', '.join(blocked)} (hurts AI answer visibility)")

    targets = [("file", f) for f in a.html_file] + [("url", u) for u in urls]
    if targets:
        print("\n== no-JS render check ==")
    for kind, t in targets:
        page = {"target": t}
        if kind == "file":
            html = open(t, encoding="utf-8").read(); page["status"] = "local file"; hdr = {}
        else:
            st, hdr, html, final = fetch(t, BROWSER_UA)
            page.update(status=st, final_url=final, x_robots_tag=hdr.get("X-Robots-Tag") or hdr.get("x-robots-tag"))
            page["as_bot"] = {}
            for tok in a.as_bot:
                bst, _, _, _ = fetch(t, BOT_UA_FMT.format(tok))
                page["as_bot"][tok] = bst
        page.update(analyze_html(html or "", a.expect))
        report["pages"].append(page)
        miss = [k for k, v in page["expect"].items() if not v]
        flags = []
        if page.get("spa_shell_suspected"): flags.append("SPA shell suspected")
        if page["visible_words_no_js"] < MIN_WORDS: flags.append(f"only {page['visible_words_no_js']} words without JS")
        if page.get("noindex"): flags.append("noindex")
        if page.get("x_robots_tag") and "noindex" in str(page["x_robots_tag"]).lower(): flags.append("X-Robots-Tag noindex")
        if miss: flags.append("missing in raw HTML: " + ", ".join(miss))
        for tok, bst in (page.get("as_bot") or {}).items():
            if bst != page.get("status"): flags.append(f"{tok} UA got {bst} vs browser {page.get('status')} (WAF/CDN?)")
        print(f"  {t}\n    status={page.get('status')} words={page['visible_words_no_js']} title={page['title'][:60]!r} "
              f"canonical={page.get('canonical')} jsonld={page['jsonld_types']}")
        print("    " + ("OK" if not flags else "ISSUES: " + "; ".join(flags)))
    if a.out:
        json.dump(report, open(a.out, "w", encoding="utf-8"), indent=2)
        print(f"\nreport -> {a.out}")


if __name__ == "__main__":
    main()
