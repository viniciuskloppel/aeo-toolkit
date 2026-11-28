#!/usr/bin/env python3
"""Compare two scored AEO runs (answers.jsonl from score_answers.py): rate and share-of-voice changes per entity
and engine, prompts gained/lost for the brand, accuracy flags resolved/new, and (with --before-run/--after-run)
cited domains gained/lost. A two-proportion z-test marks changes as 'likely real' (|z| >= 1.96) or 'noise?'.

Only prompts present in BOTH runs are compared (so adding prompts doesn't distort trends); unbranded only for
rates/SOV. Rescore both runs with the same config before diffing if you changed aliases or competitors.

Examples:
  python3 diff_runs.py --before scores/jan/answers.jsonl --after scores/feb/answers.jsonl --out diff.md
  python3 diff_runs.py --before ... --after ... --before-run runs/jan.jsonl --after-run runs/feb.jsonl
  python3 diff_runs.py --dry-run
Stdlib only.
"""
import argparse, collections, json, math, os, subprocess, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))


def load(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def ztest(x1, n1, x2, n2):
    if not n1 or not n2:
        return 0.0
    p = (x1 + x2) / (n1 + n2)
    se = math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2))
    return 0.0 if se == 0 else (x2 / n2 - x1 / n1) / se


def rates(rows, ents):
    n = len(rows)
    out = {}
    tm = sum(r["entities"][e]["mention"] for r in rows for e in ents) or 1
    tr = sum(r["entities"][e]["recommendation"] for r in rows for e in ents) or 1
    for e in ents:
        m = sum(r["entities"][e]["mention"] for r in rows)
        c = sum(r["entities"][e]["citation"] for r in rows)
        rc = sum(r["entities"][e]["recommendation"] for r in rows)
        out[e] = {"n": n, "mention": m, "citation": c, "rec": rc, "msov": 100 * m / tm, "rsov": 100 * rc / tr}
    return out


def domains(path):
    d = collections.Counter()
    if not path:
        return d
    for l in open(path, encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        for h in {(urlparse(c.get("url") or "").hostname or "").removeprefix("www.") for c in r.get("citations") or []}:
            if h:
                d[h] += 1
    return d


def fmt(x, n):
    return f"{x}/{n} ({100*x/n:.0f}%)" if n else "-"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--before"); ap.add_argument("--after")
    ap.add_argument("--before-run"); ap.add_argument("--after-run")
    ap.add_argument("--brand", help="brand entity name (default: first entity in the files)")
    ap.add_argument("--out", help="write markdown report here (also printed)")
    ap.add_argument("--dry-run", action="store_true", help="score and diff assets/sample run_baseline vs run_after")
    a = ap.parse_args(argv)
    if a.dry_run:
        tmp = os.environ.get("TMPDIR", "/tmp")
        cfg = os.path.join(ASSETS, "brand-config.example.json")
        for name in ("baseline", "after"):
            subprocess.run([sys.executable, os.path.join(HERE, "score_answers.py"), "--run",
                            os.path.join(ASSETS, "sample", f"run_{name}.jsonl"), "--config", cfg,
                            "--out-dir", os.path.join(tmp, f"aeo_dry_{name}")], check=True)
        a.before = os.path.join(tmp, "aeo_dry_baseline", "answers.jsonl")
        a.after = os.path.join(tmp, "aeo_dry_after", "answers.jsonl")
        a.before_run = a.before_run or os.path.join(ASSETS, "sample", "run_baseline.jsonl")
        a.after_run = a.after_run or os.path.join(ASSETS, "sample", "run_after.jsonl")
    if not a.before or not a.after:
        ap.error("--before and --after are required (or --dry-run)")
    B, A = load(a.before), load(a.after)
    common = {r["prompt_id"] for r in B} & {r["prompt_id"] for r in A}
    ents = list(B[0]["entities"].keys())
    for e in A[0]["entities"]:
        if e not in ents:
            ents.append(e)
    for r in B + A:
        for e in ents:
            r["entities"].setdefault(e, {"mention": False, "citation": False, "recommendation": False})
    brand = a.brand or ents[0]
    Bu = [r for r in B if not r.get("branded") and r["prompt_id"] in common]
    Au = [r for r in A if not r.get("branded") and r["prompt_id"] in common]
    L = [f"# AEO run comparison", "",
         f"Before: {B[0].get('run_id')} ({len(Bu)} unbranded answers) | After: {A[0].get('run_id')} ({len(Au)} unbranded answers) | "
         f"Common prompts: {len(common)}", ""]
    engines = ["all"] + sorted({r["provider"] for r in Bu + Au})
    for eng in engines:
        b = [r for r in Bu if eng == "all" or r["provider"] == eng]
        aa = [r for r in Au if eng == "all" or r["provider"] == eng]
        if not b or not aa:
            continue
        rb, ra = rates(b, ents), rates(aa, ents)
        L += [f"## Engine: {eng}", "", "| Entity | Mention before -> after | Rec. before -> after | Citation before -> after | Mention SOV | Rec. SOV | Signal (rec.) |",
              "|---|---|---|---|---|---|---|"]
        for e in sorted(ents, key=lambda e: -(ra[e]["rec"])):
            z = ztest(rb[e]["rec"], rb[e]["n"], ra[e]["rec"], ra[e]["n"])
            sig = "likely real" if abs(z) >= 1.96 else "noise?"
            L.append(f"| {'**'+e+'**' if e == brand else e} | {fmt(rb[e]['mention'], rb[e]['n'])} -> {fmt(ra[e]['mention'], ra[e]['n'])} | "
                     f"{fmt(rb[e]['rec'], rb[e]['n'])} -> {fmt(ra[e]['rec'], ra[e]['n'])} | {fmt(rb[e]['citation'], rb[e]['n'])} -> {fmt(ra[e]['citation'], ra[e]['n'])} | "
                     f"{rb[e]['msov']:.1f}% -> {ra[e]['msov']:.1f}% | {rb[e]['rsov']:.1f}% -> {ra[e]['rsov']:.1f}% | {sig} (z={z:+.1f}) |")
        L.append("")

    def per_prompt(rows):
        d = collections.defaultdict(lambda: [0, 0, 0])
        for r in rows:
            x = d[r["prompt_id"]]; x[0] += 1; x[1] += r["entities"][brand]["mention"]; x[2] += r["entities"][brand]["recommendation"]
        return d
    pb, pa = per_prompt(Bu), per_prompt(Au)
    text = {r["prompt_id"]: r["prompt"] for r in Bu + Au}
    gm = [p for p in pa if pb.get(p, [0, 0, 0])[1] == 0 and pa[p][1] > 0]
    lm = [p for p in pb if pb[p][1] > 0 and pa.get(p, [0, 0, 0])[1] == 0]
    gr = [p for p in pa if pa[p][0] and pb.get(p) and pa[p][2] / pa[p][0] - pb[p][2] / pb[p][0] >= 0.25]
    lr = [p for p in pa if pa[p][0] and pb.get(p) and pb[p][2] / pb[p][0] - pa[p][2] / pa[p][0] >= 0.25]
    L += [f"## {brand}: prompts gained / lost", "",
          f"- Newly mentioned: {len(gm)} | No longer mentioned: {len(lm)}",
          f"- Recommendation rate up >= 25 pts: {len(gr)} | down >= 25 pts: {len(lr)}", ""]
    for title, lst in (("Recommendation up", gr), ("Recommendation down", lr), ("Lost mention", lm)):
        if lst:
            L.append(f"**{title}:**")
            L += [f"- [{p}] {text[p]}" for p in lst[:10]]
            L.append("")
    fb = collections.Counter(f["type"] for r in B if r.get("branded") for f in r.get("accuracy_flags", []))
    fa = collections.Counter(f["type"] for r in A if r.get("branded") for f in r.get("accuracy_flags", []))
    nb = sum(1 for r in B if r.get("branded")); na = sum(1 for r in A if r.get("branded"))
    L += ["## Branded accuracy flags (per branded answer)", "", "| Flag | Before | After |", "|---|---|---|"]
    for k in sorted(set(fb) | set(fa)):
        L.append(f"| {k} | {fb[k]}/{nb} | {fa[k]}/{na} |")
    L.append("")
    if a.before_run and a.after_run:
        db, da = domains(a.before_run), domains(a.after_run)
        new = [d for d in da if d not in db]; lost = [d for d in db if d not in da]
        moved = sorted(set(db) & set(da), key=lambda d: -(da[d] - db[d]))
        L += ["## Cited domains", "", f"- New: {', '.join(new[:15]) or 'none'}", f"- Lost: {', '.join(lost[:15]) or 'none'}",
              "- Biggest movers: " + ", ".join(f"{d} {db[d]}->{da[d]}" for d in moved[:5] + moved[-3:] if db[d] != da[d]), ""]
    L.append("Small samples are noisy; confirm 'noise?' changes with another rerun before acting on them.")
    md = "\n".join(L) + "\n"
    print(md)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(md)


if __name__ == "__main__":
    main()
