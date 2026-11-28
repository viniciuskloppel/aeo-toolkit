#!/usr/bin/env python3
"""Build an AEO prompt matrix: seed templates x personas x budgets x countries x use cases x competitors.

Seeds CSV columns: seed_id, template, intent, branded, register, notes
Placeholders: {brand} {category} {competitor} {persona} {budget} {country} {use_case} {integration}
Values come from the brand config JSON (see assets/brand-config.example.json).

Each seed expands only over the placeholders it uses, then is sampled down to --max-per-seed
(deterministic with --seed). prompt_id is a stable hash of prompt text + country code.

Examples:
  python3 build_prompt_matrix.py --seeds seeds.csv --config brand.json --out prompts.csv
  python3 build_prompt_matrix.py --dry-run            # bundled sample seeds + config, prints CSV
Stdlib only.
"""
import argparse, csv, hashlib, itertools, json, os, random, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
FIELDS = ["prompt_id", "seed_id", "prompt", "intent", "branded", "register", "persona", "budget",
          "country", "country_name", "language", "use_case", "competitor", "integration", "category"]
PH = re.compile(r"\{(\w+)\}")
KNOWN = {"brand", "category", "competitor", "persona", "budget", "country", "use_case", "integration"}


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "y", "branded")


def pid(text, country):
    return hashlib.sha1(f"{text.strip().lower()}|{country}".encode()).hexdigest()[:10]


def load_config(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def dims(cfg):
    countries = cfg.get("countries") or [{"code": "", "name": "", "language": "en"}]
    countries = [c if isinstance(c, dict) else {"code": c, "name": c, "language": "en"} for c in countries]
    return {
        "brand": [cfg["brand"]["name"]],
        "category": cfg.get("category") or ["software"],
        "competitor": [c["name"] for c in cfg.get("competitors", [])] or [""],
        "persona": cfg.get("personas") or [""],
        "budget": cfg.get("budgets") or [""],
        "country": countries,
        "use_case": cfg.get("use_cases") or [""],
        "integration": cfg.get("integrations") or [""],
    }


def expand(seed, d, max_per_seed, rng, all_countries):
    tpl = seed["template"]
    used = [p for p in dict.fromkeys(PH.findall(tpl))]
    unknown = [p for p in used if p not in KNOWN]
    if unknown:
        raise SystemExit(f"seed {seed.get('seed_id')}: unknown placeholder(s) {unknown}. Allowed: {sorted(KNOWN)}")
    keys = [p for p in used]
    # country is always a dimension (for localized search) unless --no-country-expand
    if "country" not in keys and all_countries:
        keys.append("country")
    combos = list(itertools.product(*[d[k] for k in keys])) if keys else [()]
    if max_per_seed and len(combos) > max_per_seed:
        combos = rng.sample(combos, max_per_seed)
    rows = []
    for combo in combos:
        vals = dict(zip(keys, combo))
        c = vals.get("country") or {"code": "", "name": "", "language": "en"}
        fill = {k: (v["name"] if k == "country" else v) for k, v in vals.items()}
        text = tpl.format(**{k: fill.get(k, "") for k in used})
        text = re.sub(r"\s+", " ", text).strip()
        rows.append({
            "prompt_id": pid(text, c.get("code", "")), "seed_id": seed.get("seed_id", ""), "prompt": text,
            "intent": seed.get("intent", ""), "branded": "true" if truthy(seed.get("branded", "")) else "false",
            "register": seed.get("register", ""), "persona": vals.get("persona", ""), "budget": vals.get("budget", ""),
            "country": c.get("code", ""), "country_name": c.get("name", ""), "language": c.get("language", "en"),
            "use_case": vals.get("use_case", ""), "competitor": vals.get("competitor", ""),
            "integration": vals.get("integration", ""), "category": vals.get("category", ""),
        })
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seeds", help="seed templates CSV")
    ap.add_argument("--config", help="brand config JSON")
    ap.add_argument("--out", help="output CSV (default: stdout)")
    ap.add_argument("--max-per-seed", type=int, default=20, help="sample at most N prompts per seed (0 = all). Default 20")
    ap.add_argument("--seed", type=int, default=42, help="random seed for sampling (default 42)")
    ap.add_argument("--no-country-expand", action="store_true",
                    help="don't expand seeds without {country} across all countries")
    ap.add_argument("--dry-run", action="store_true", help="use bundled sample seeds/config from assets/")
    a = ap.parse_args(argv)
    if a.dry_run:
        a.seeds = a.seeds or os.path.join(ASSETS, "prompt-seeds-template.csv")
        a.config = a.config or os.path.join(ASSETS, "brand-config.example.json")
    if not a.seeds or not a.config:
        ap.error("--seeds and --config are required (or use --dry-run)")
    for p in (a.seeds, a.config):
        if not os.path.exists(p):
            sys.exit(f"error: file not found: {p}")
    cfg = load_config(a.config)
    d = dims(cfg)
    rng = random.Random(a.seed)
    rows, seen = [], set()
    with open(a.seeds, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = {"seed_id", "template", "intent", "branded"} - set(reader.fieldnames or [])
        if missing:
            sys.exit(f"error: seeds CSV missing columns: {sorted(missing)}")
        for seed in reader:
            if not (seed.get("template") or "").strip():
                continue
            for r in expand(seed, d, a.max_per_seed, rng, not a.no_country_expand):
                key = (r["prompt_id"])
                if key in seen:
                    continue
                seen.add(key)
                rows.append(r)
    out = open(a.out, "w", newline="", encoding="utf-8") if a.out else sys.stdout
    w = csv.DictWriter(out, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)
    if a.out:
        out.close()
    nb = sum(r["branded"] == "true" for r in rows)
    print(f"[build_prompt_matrix] {len(rows)} prompts ({len(rows)-nb} unbranded, {nb} branded)"
          + (f" -> {a.out}" if a.out else ""), file=sys.stderr)


if __name__ == "__main__":
    main()
