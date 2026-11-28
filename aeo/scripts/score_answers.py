#!/usr/bin/env python3
"""Score AEO answers: mention, citation, recommendation, position, list rank, sentiment-lite, share of voice,
untracked competitor discovery, no-winner / losing prompts, and branded accuracy flags.

Input: JSONL from run_prompts.py (or consumer-app rows in the same schema) + brand config JSON.
Share of voice and rates use UNBRANDED prompts only; branded prompts feed accuracy flags.

Outputs (in --out-dir):
  answers.jsonl              one row per answer with per-entity metrics and accuracy flags
  scorecard.csv              entity x engine x country rates + SOV (unbranded)
  discovered_competitors.csv capitalized names in lists/bold/headings that aren't tracked yet
  no_winner_prompts.csv      no entity recommended in >= 50% of the prompt's answers
  losing_prompts.csv         a competitor recommended in >= 50% and the brand never mentioned
  accuracy_flags.csv         branded-prompt issues (possible wrong price, false claim, missing fact, confusion)
  summary.md                 digest for the report

Heuristic scorer: validate on a hand-labeled sample (see references/03). Stdlib only.

Examples:
  python3 score_answers.py --run runs/base.jsonl --config brand.json --out-dir scores/base
  python3 score_answers.py --dry-run --out-dir /tmp/aeo-scores
"""
import argparse, collections, csv, json, os, re, subprocess, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
URL_RE = re.compile(r"https?://\S+|\[web:\d+\]")
LIST_RE = re.compile(r"^\s*(?:\d+[.)]|[-*\u2022])\s+(.*)$")
PRICE_RE = re.compile(r"(?:R\$|US\$|\$|\u20ac|\u00a3)\s?\d[\d.,]*|\d[\d.,]*\s?(?:USD|EUR|BRL|GBP|reais|dollars)\b", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")
CLAUSE_SPLIT = re.compile(r";|,\s*(?:but|while|whereas)\s+|\s+but\s+", re.I)
NEG_NEAR = re.compile(r"\b(not|don't|do not|wouldn't|would not|never|avoid)\b[^.]{0,25}\brecommend", re.I)
CANDIDATE_PATTERNS = [
    re.compile(r"\*\*([^*\n]{2,40})\*\*"),
    re.compile(r"^\s*(?:\d+[.)]|[-*\u2022])\s+\**([A-Z][\w.&+'-]*(?:\s+[A-Z0-9][\w.&+'-]*){0,3})\**\s*(?:[-:\u2013\u2014(]|$)", re.M),
    re.compile(r"^#{1,4}\s+(?:\d+[.)]\s*)?([A-Z][\w.&+'-]*(?:\s+[A-Z0-9][\w.&+'-]*){0,3})\s*$", re.M),
]


def host(u):
    try:
        h = (urlparse(u if "://" in u else "https://" + u).hostname or "").lower()
    except ValueError:
        return ""
    return h[4:] if h.startswith("www.") else h


def on_domain(u, domains):
    h = host(u)
    return any(h == d or h.endswith("." + d) for d in domains)


def alias_re(aliases):
    parts = sorted({a for a in aliases if a}, key=len, reverse=True)
    return re.compile(r"(?<![\w.-])(?:" + "|".join(re.escape(p) for p in parts) + r")(?![\w-])", re.I)


def load_entities(cfg):
    ents = []
    b = cfg["brand"]
    ents.append({"name": b["name"], "is_brand": True, "re": alias_re(b.get("aliases", []) + [b["name"]]),
                 "domains": [d.lower() for d in b.get("domains", [])]})
    for c in cfg.get("competitors", []):
        ents.append({"name": c["name"], "is_brand": False, "re": alias_re(c.get("aliases", []) + [c["name"]]),
                     "domains": [d.lower() for d in c.get("domains", [])]})
    return ents


def mask_urls(text):
    return URL_RE.sub(lambda m: " " * len(m.group(0)), text or "")


def sentences(text):
    out, pos = [], 0
    for s in SENT_SPLIT.split(text):
        i = text.find(s, pos)
        out.append((i, s)); pos = i + len(s)
    return [(i, s) for i, s in out if s.strip()]


def score_answer(rec, ents, sc):
    text = mask_urls(rec.get("answer", ""))
    low = text.lower()
    rec_phr = [p.lower() for p in sc.get("recommendation_phrases", [])]
    neg_phr = [p.lower() for p in sc.get("negative_phrases", [])]
    pos_w = [p.lower() for p in sc.get("positive_words", [])]
    sents = sentences(text)
    list_items = []
    for line in text.split("\n"):
        m = LIST_RE.match(line)
        if m:
            list_items.append(m.group(1))
    first_100 = len(" ".join(text.split()[:100]))
    found = {}
    for e in ents:
        m = e["re"].search(text)
        cites = [c.get("url", "") for c in rec.get("citations") or []]
        srcs = [c.get("url", "") for c in rec.get("sources") or []]
        found[e["name"]] = {
            "mention": bool(m), "offset": m.start() if m else None,
            "citation": any(on_domain(u, e["domains"]) for u in cites),
            "retrieved": any(on_domain(u, e["domains"]) for u in srcs + cites),
            "recommendation": False, "position": None, "list_rank": None,
            "in_first_100_words": bool(m and m.start() <= first_100), "sentiment": None,
        }
        if m:
            for i, item in enumerate(list_items, 1):
                if e["re"].search(item):
                    found[e["name"]]["list_rank"] = i; break
    mentioned = sorted([n for n in found if found[n]["mention"]], key=lambda n: found[n]["offset"])
    for i, n in enumerate(mentioned, 1):
        found[n]["position"] = i
    # recommendation: sentence with a recommendation phrase; attribute to entity nearest after the phrase
    clauses = [c for _, s in sents for c in CLAUSE_SPLIT.split(s) if c.strip()]
    for s in clauses:
        sl = s.lower()
        hits = [sl.find(p) for p in rec_phr if p in sl]
        if not hits or NEG_NEAR.search(s):
            continue
        ppos = min(hits)
        in_s = [(e["re"].search(s).start(), e["name"]) for e in ents if e["re"].search(s)]
        if not in_s:
            continue
        after = [x for x in in_s if x[0] >= ppos]
        target = min(after)[1] if after else max(in_s)[1]
        if len(in_s) == 1:
            target = in_s[0][1]
        found[target]["recommendation"] = True
    # list labels like "Best overall: X" / "Top pick: X"
    for item in list_items:
        il = item.lower()
        if any(k in il for k in ("best overall", "top pick", "our pick", "winner")):
            for e in ents:
                if e["re"].search(item):
                    found[e["name"]]["recommendation"] = True
    # sentiment-lite
    for e in ents:
        if not found[e["name"]]["mention"]:
            continue
        p = n = 0
        for _, s in sents:
            if e["re"].search(s):
                sl = s.lower()
                p += sum(w in sl for w in pos_w)
                n += sum(w in sl for w in neg_phr)
        found[e["name"]]["sentiment"] = "positive" if p > n else "negative" if n > p else "neutral"
    for v in found.values():
        v.pop("offset", None)
    return found, sents


def accuracy_flags(rec, ents, sents, facts):
    flags = []
    brand = ents[0]
    allowed = {re.sub(r"\s", "", x).lower() for x in facts.get("allowed_prices", [])}
    others = ents[1:]
    for _, s in sents:
        if brand["re"].search(s) or not any(o["re"].search(s) for o in others):
            for m in PRICE_RE.finditer(s):
                val = re.sub(r"\s", "", m.group(0)).lower().rstrip(".,")
                if allowed and val not in allowed and not re.sub(r"[.,]00$", "", val) in allowed:
                    flags.append({"type": "possible_wrong_price", "detail": m.group(0), "sentence": s.strip()[:300]})
    low = (rec.get("answer") or "").lower()
    for c in facts.get("false_claims", []):
        if c.lower() in low:
            flags.append({"type": "false_claim", "detail": c, "sentence": ""})
    for c in facts.get("must_mention", []):
        if c.lower() not in low:
            flags.append({"type": "missing_fact", "detail": c, "sentence": ""})
    for c in facts.get("confusable_entities", []):
        if c.lower() in low:
            flags.append({"type": "possible_entity_confusion", "detail": c, "sentence": ""})
    return flags


def discover(rec, known_lower, stop_lower):
    text = mask_urls(rec.get("answer", ""))
    names = set()
    for pat in CANDIDATE_PATTERNS:
        for m in pat.finditer(text):
            n = m.group(1).strip().strip("*:.-").strip()
            if not n or not n[0].isupper() or len(n) < 2 or len(n.split()) > 4:
                continue
            nl = n.lower()
            if nl in stop_lower or any(w in stop_lower for w in [nl.split()[0]]):
                continue
            if any(k in nl or nl in k for k in known_lower):
                continue
            names.add(n)
    return names


def pct(a, b):
    return round(100.0 * a / b, 1) if b else 0.0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", nargs="+", help="one or more run JSONL files")
    ap.add_argument("--config", help="brand config JSON")
    ap.add_argument("--out-dir", default="aeo-scores")
    ap.add_argument("--min-discovery-share", type=float, default=0.03,
                    help="report untracked names seen in >= this share of unbranded answers (default 0.03)")
    ap.add_argument("--dry-run", action="store_true", help="generate mock run with run_prompts.py --dry-run and score it")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.config = a.config or os.path.join(ASSETS, "brand-config.example.json")
        if not a.run:
            sample = os.path.join(ASSETS, "sample", "run_baseline.jsonl")
            if not os.path.exists(sample):
                subprocess.run([sys.executable, os.path.join(HERE, "run_prompts.py"), "--dry-run", "--out", sample], check=True)
            a.run = [sample]
    if not a.run or not a.config:
        ap.error("--run and --config are required (or use --dry-run)")
    cfg = json.load(open(a.config, encoding="utf-8"))
    ents = load_entities(cfg)
    sc = cfg.get("scoring", {})
    facts = cfg.get("facts", {})
    known_lower = set()
    for c in [cfg["brand"]] + cfg.get("competitors", []):
        known_lower |= {x.lower() for x in c.get("aliases", []) + [c["name"]]}
    stop_lower = {s.lower() for s in sc.get("stop_words", [])}
    os.makedirs(a.out_dir, exist_ok=True)

    rows = []
    for path in a.run:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                r = json.loads(line)
                if r.get("error") or not r.get("answer"):
                    continue
                rows.append(r)
    if not rows:
        sys.exit("error: no valid answers in run file(s)")

    scored, flags_all = [], []
    disc = collections.Counter(); disc_eng = collections.defaultdict(set); disc_ex = {}
    for r in rows:
        ent, sents = score_answer(r, ents, sc)
        branded = bool(r.get("branded"))
        fl = accuracy_flags(r, ents, sents, facts) if branded else []
        for f_ in fl:
            flags_all.append({"prompt_id": r["prompt_id"], "provider": r["provider"], "country": r.get("country"),
                              "prompt": r["prompt"], **f_})
        if not branded:
            for n in discover(r, known_lower, stop_lower):
                disc[n] += 1; disc_eng[n].add(r["provider"]); disc_ex.setdefault(n, r["prompt"])
        scored.append({k: r.get(k) for k in ("run_id", "ts", "provider", "model", "surface", "country", "prompt_id",
                                              "prompt", "intent", "branded", "register", "persona", "repeat")}
                      | {"entities": ent, "accuracy_flags": fl})
    with open(os.path.join(a.out_dir, "answers.jsonl"), "w", encoding="utf-8") as f:
        for s in scored:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")

    unb = [s for s in scored if not s["branded"]]
    groups = collections.defaultdict(list)
    for s in unb:
        for key in [("all", "all"), (s["provider"], "all"), ("all", s.get("country") or ""), (s["provider"], s.get("country") or "")]:
            groups[key].append(s)
    names = [e["name"] for e in ents]
    card = []
    for (eng, ctry), ss in sorted(groups.items()):
        n = len(ss)
        tot_m = sum(x["entities"][e]["mention"] for x in ss for e in names)
        tot_r = sum(x["entities"][e]["recommendation"] for x in ss for e in names)
        w = {e: sum(1.0 / x["entities"][e]["position"] for x in ss if x["entities"][e]["position"]) for e in names}
        tot_w = sum(w.values())
        for e in names:
            m = sum(x["entities"][e]["mention"] for x in ss)
            c = sum(x["entities"][e]["citation"] for x in ss)
            rc = sum(x["entities"][e]["recommendation"] for x in ss)
            poss = [x["entities"][e]["position"] for x in ss if x["entities"][e]["position"]]
            card.append({"engine": eng, "country": ctry, "entity": e, "answers": n,
                         "mentions": m, "mention_rate": pct(m, n), "citations": c, "citation_rate": pct(c, n),
                         "recommendations": rc, "recommendation_rate": pct(rc, n),
                         "avg_position": round(sum(poss) / len(poss), 2) if poss else "",
                         "pct_first": pct(sum(p == 1 for p in poss), n),
                         "mention_sov": pct(m, tot_m), "recommendation_sov": pct(rc, tot_r),
                         "weighted_sov": pct(w[e], tot_w)})
    with open(os.path.join(a.out_dir, "scorecard.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=list(card[0].keys()) if card else ["engine"]); wr.writeheader(); wr.writerows(card)

    n_unb = len(unb) or 1
    disc_rows = [{"name": k, "answers": v, "share": round(v / n_unb, 3), "engines": ",".join(sorted(disc_eng[k])),
                  "example_prompt": disc_ex[k]} for k, v in disc.most_common() if v / n_unb >= a.min_discovery_share]
    with open(os.path.join(a.out_dir, "discovered_competitors.csv"), "w", newline="", encoding="utf-8") as f:
        wr = csv.DictWriter(f, fieldnames=["name", "answers", "share", "engines", "example_prompt"]); wr.writeheader(); wr.writerows(disc_rows)

    byp = collections.defaultdict(list)
    for s in unb:
        byp[s["prompt_id"]].append(s)
    brand = names[0]
    nowin, losing = [], []
    for p, ss in byp.items():
        n = len(ss)
        rr = {e: sum(x["entities"][e]["recommendation"] for x in ss) / n for e in names}
        mr = {e: sum(x["entities"][e]["mention"] for x in ss) / n for e in names}
        top = max(rr, key=rr.get)
        mentioned = ",".join(e for e in names if mr[e] > 0)
        if rr[top] < 0.5:
            nowin.append({"prompt_id": p, "prompt": ss[0]["prompt"], "answers": n, "top_entity": top,
                          "top_rec_rate": round(rr[top], 2), "brand_mention_rate": round(mr[brand], 2), "entities_mentioned": mentioned})
        comp_top = max((e for e in names if e != brand), key=lambda e: rr[e], default=None)
        if comp_top and rr[comp_top] >= 0.5 and mr[brand] == 0:
            losing.append({"prompt_id": p, "prompt": ss[0]["prompt"], "answers": n, "winner": comp_top,
                           "winner_rec_rate": round(rr[comp_top], 2)})
    for fn, data, cols in [("no_winner_prompts.csv", nowin, ["prompt_id", "prompt", "answers", "top_entity", "top_rec_rate", "brand_mention_rate", "entities_mentioned"]),
                           ("losing_prompts.csv", losing, ["prompt_id", "prompt", "answers", "winner", "winner_rec_rate"]),
                           ("accuracy_flags.csv", flags_all, ["prompt_id", "provider", "country", "prompt", "type", "detail", "sentence"])]:
        with open(os.path.join(a.out_dir, fn), "w", newline="", encoding="utf-8") as f:
            wr = csv.DictWriter(f, fieldnames=cols); wr.writeheader(); wr.writerows(data)

    overall = [c for c in card if c["engine"] == "all" and c["country"] == "all"]
    overall.sort(key=lambda c: -c["recommendation_sov"])
    L = [f"# AEO scoring summary", "",
         f"Answers: {len(scored)} ({len(unb)} unbranded, {len(scored)-len(unb)} branded) from {len({s['prompt_id'] for s in scored})} prompts; "
         f"engines: {', '.join(sorted({s['provider'] for s in scored}))}; countries: {', '.join(sorted({s.get('country') or '-' for s in scored}))}", "",
         "## Overall (unbranded)", "",
         "| Entity | Mentions | Mention rate | Citation rate | Rec. rate | Avg pos | Mention SOV | Rec. SOV | Weighted SOV |",
         "|---|---|---|---|---|---|---|---|---|"]
    for c in overall:
        L.append(f"| {c['entity']} | {c['mentions']}/{c['answers']} | {c['mention_rate']}% | {c['citation_rate']}% | {c['recommendation_rate']}% | "
                 f"{c['avg_position']} | {c['mention_sov']}% | {c['recommendation_sov']}% | {c['weighted_sov']}% |")
    L += ["", f"## Untracked names seen (>= {a.min_discovery_share:.0%} of unbranded answers)", ""]
    L += [f"- {d['name']}: {d['answers']} answers ({d['share']:.0%}), engines {d['engines']}" for d in disc_rows[:15]] or ["- none"]
    L += ["", f"## No-winner prompts: {len(nowin)}   |   Losing prompts: {len(losing)}", ""]
    L += [f"- [{x['prompt_id']}] {x['prompt']} (top: {x['top_entity']} {x['top_rec_rate']:.0%})" for x in nowin[:10]]
    ft = collections.Counter(f_["type"] for f_ in flags_all)
    L += ["", "## Branded accuracy flags", ""] + ([f"- {k}: {v}" for k, v in ft.most_common()] or ["- none"])
    L += ["", "Heuristic scores: hand-check a sample before reporting (references/03-measurement-and-share-of-voice.md section 8)."]
    open(os.path.join(a.out_dir, "summary.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
    print(f"[score_answers] scored {len(scored)} answers -> {a.out_dir}/ (summary.md, scorecard.csv, ...)", file=sys.stderr)


if __name__ == "__main__":
    main()
