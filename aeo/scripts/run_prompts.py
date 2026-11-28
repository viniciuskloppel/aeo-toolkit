#!/usr/bin/env python3
"""Run AEO prompts against AI answer engines (APIs) with web search, saving one JSON line per answer.

Providers (key from env var; model from --model-<p> or env AEO_<P>_MODEL):
  openai      POST https://api.openai.com/v1/responses            tool: web_search (+ user_location)
  anthropic   POST https://api.anthropic.com/v1/messages           tool: web_search_20250305 (+ user_location)
  gemini      POST .../v1beta/models/{model}:generateContent       tool: google_search (no location param)
  perplexity  POST https://api.perplexity.ai/v1/agent              effort preset or model (+ web_search location)
Env keys: OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY (or GOOGLE_API_KEY), PERPLEXITY_API_KEY.

Model names change often. Set them explicitly and record them in your report, e.g.
  --model-openai <id> --model-anthropic <id> --model-gemini <id>    (Perplexity defaults to effort=low)

Features: resume (skips rows already in --out), retries with backoff on 429/5xx, thread concurrency,
--repeats, --limit, --sample, --countries override. --dry-run writes deterministic mock answers (no network)
so the rest of the pipeline can be tested offline.

Examples:
  python3 run_prompts.py --prompts prompts.csv --providers openai,anthropic --repeats 3 --out runs/base.jsonl
  python3 run_prompts.py --dry-run --out /tmp/mock.jsonl
Stdlib only.
"""
import argparse, concurrent.futures as cf, csv, datetime as dt, hashlib, json, os, random, re, sys, threading, time
import urllib.error, urllib.request
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.normpath(os.path.join(HERE, "..", "assets"))
TIMEOUT = 180  # seconds; search-grounded answers can take a while
MAX_RETRIES = 5
lock = threading.Lock()
MOCK_BOOST = 0.0


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def http_json(url, body, headers):
    data = json.dumps(body).encode()
    h = {"Content-Type": "application/json", **headers}
    delay = 2.0
    for attempt in range(MAX_RETRIES):
        req = urllib.request.Request(url, data=data, headers=h, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:500]
            if e.code in (429, 500, 502, 503, 504, 529) and attempt < MAX_RETRIES - 1:
                ra = e.headers.get("retry-after")
                time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else delay)
                delay *= 2
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
        except (urllib.error.URLError, TimeoutError) as e:
            if attempt < MAX_RETRIES - 1:
                time.sleep(delay); delay *= 2; continue
            raise RuntimeError(f"network error: {e}")


def dedupe(items):
    out, seen = [], set()
    for it in items:
        u = (it.get("url") or "").strip()
        if u and u not in seen:
            seen.add(u); out.append(it)
    return out


# ---------------- providers ----------------
def call_openai(prompt, country, model, opts):
    key = os.environ.get("OPENAI_API_KEY") or sys.exit("OPENAI_API_KEY not set")
    tool = {"type": "web_search"}
    if country:
        tool["user_location"] = {"type": "approximate", "country": country}
    body = {"model": model, "input": prompt, "tools": [tool]}
    if opts.force_search:
        body["tool_choice"] = "required"
    r = http_json("https://api.openai.com/v1/responses", body, {"Authorization": f"Bearer {key}"})
    text, cites, sources = [], [], []
    for item in r.get("output", []):
        if item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    text.append(c.get("text", ""))
                    for a in c.get("annotations", []) or []:
                        if a.get("type") == "url_citation":
                            cites.append({"url": a.get("url"), "title": a.get("title")})
        elif item.get("type") == "web_search_call":
            for s in (item.get("action") or {}).get("sources", []) or []:
                sources.append({"url": s.get("url"), "title": s.get("title")})
    return "\n".join(text), dedupe(cites), dedupe(sources or cites), r.get("model", model)


def call_anthropic(prompt, country, model, opts):
    key = os.environ.get("ANTHROPIC_API_KEY") or sys.exit("ANTHROPIC_API_KEY not set")
    tool = {"type": "web_search_20250305", "name": "web_search", "max_uses": opts.max_searches}
    if country:
        tool["user_location"] = {"type": "approximate", "country": country}
    body = {"model": model, "max_tokens": 4096, "messages": [{"role": "user", "content": prompt}], "tools": [tool]}
    r = http_json("https://api.anthropic.com/v1/messages", body,
                  {"x-api-key": key, "anthropic-version": "2023-06-01"})
    text, cites, sources = [], [], []
    for b in r.get("content", []):
        if b.get("type") == "text":
            text.append(b.get("text", ""))
            for c in b.get("citations") or []:
                if c.get("url"):
                    cites.append({"url": c["url"], "title": c.get("title")})
        elif b.get("type") == "web_search_tool_result" and isinstance(b.get("content"), list):
            for s in b["content"]:
                if s.get("url"):
                    sources.append({"url": s["url"], "title": s.get("title")})
    return "".join(text), dedupe(cites), dedupe(sources), r.get("model", model)


def call_gemini(prompt, country, model, opts):
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or sys.exit("GEMINI_API_KEY not set")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"google_search": {}}]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    r = http_json(url, body, {"x-goog-api-key": key})
    cand = (r.get("candidates") or [{}])[0]
    text = "".join(p.get("text", "") for p in (cand.get("content") or {}).get("parts", []) if not p.get("thought"))
    gm = cand.get("groundingMetadata") or {}
    chunks = gm.get("groundingChunks") or []
    sources = []
    for ch in chunks:
        w = ch.get("web") or {}
        u, t = w.get("uri"), w.get("title")
        # Grounding URIs are usually vertexaisearch redirect links; the title holds the source domain.
        if u and "vertexaisearch" in (urlparse(u).hostname or "") and t and "." in t:
            sources.append({"url": f"https://{t}/", "title": t, "redirect": u})
        elif u:
            sources.append({"url": u, "title": t})
    used = set()
    for s in gm.get("groundingSupports") or []:
        used.update(s.get("groundingChunkIndices") or [])
    cites = [sources[i] for i in sorted(used) if i < len(sources)] or sources
    return text, dedupe(cites), dedupe(sources), r.get("modelVersion", model)


def call_perplexity(prompt, country, model, opts):
    key = os.environ.get("PERPLEXITY_API_KEY") or sys.exit("PERPLEXITY_API_KEY not set")
    body = {"input": prompt}
    if model and model != "effort:low":
        if model.startswith("effort:"):
            body["effort"] = model.split(":", 1)[1]
        else:
            body["model"] = model
    else:
        body["effort"] = "low"
    if country and opts.pplx_location:
        body["tools"] = [{"type": "web_search", "filters": {"user_location": {"country": country}}}]
    r = http_json("https://api.perplexity.ai/v1/agent", body, {"Authorization": f"Bearer {key}"})
    text, results, cites = [], [], []
    for item in r.get("output", []):
        if item.get("type") == "search_results":
            results.extend(item.get("results", []))
        elif item.get("type") == "message":
            for c in item.get("content", []):
                if c.get("type") == "output_text":
                    text.append(c.get("text", ""))
                    for a in c.get("annotations") or []:
                        if a.get("url"):
                            cites.append({"url": a["url"], "title": a.get("title")})
    full = "\n".join(text)
    by_id = {str(x.get("id")): x for x in results}
    for ref in dict.fromkeys(re.findall(r"\[web:(\d+)\]", full)):
        x = by_id.get(ref)
        if x:
            cites.append({"url": x.get("url"), "title": x.get("title")})
    sources = [{"url": x.get("url"), "title": x.get("title")} for x in results]
    used_model = r.get("model", model or "effort:low")
    if r.get("effort"):
        used_model = f"{used_model} (effort {r['effort']})"
    return full, dedupe(cites), dedupe(sources), used_model


PROVIDERS = {"openai": call_openai, "anthropic": call_anthropic, "gemini": call_gemini, "perplexity": call_perplexity}


# ---------------- mock (dry-run) ----------------
def mock_answer(row, provider, repeat, cfg):
    h = int(hashlib.sha1(f"{row['prompt_id']}|{provider}|{repeat}".encode()).hexdigest(), 16)
    rnd = random.Random(h)
    brand = cfg["brand"]["name"]
    comps = [c["name"] for c in cfg.get("competitors", [])] + ["Zentro"]  # Zentro = untracked competitor
    doms = {cfg["brand"]["name"]: cfg["brand"]["domains"][0]}
    doms.update({c["name"]: c["domains"][0] for c in cfg.get("competitors", [])})
    doms["Zentro"] = "zentro.example"
    third = ["reddit.com/r/freelance/comments/abc123/best_invoicing_app", "g2.com/categories/invoicing",
             "techblog.example/best-invoicing-software", "youtube.com/watch?v=xyz789", "capterra.com/invoicing-software"]
    if row.get("branded") == "true":
        price = rnd.choice(["$12", "$12", "$19", "$29"])  # $19 is wrong on purpose
        extra = rnd.choice(["", " Some users report it is buggy on mobile.", " It offers a free forever unlimited plan."])
        text = (f"{brand} is invoicing software for freelancers and small agencies. Paid plans start at {price} per month "
                f"and there is a free plan.{extra} Compared with {rnd.choice(comps)}, it is easier to set up.")
        cites = [{"url": f"https://{doms[brand]}/pricing", "title": f"{brand} pricing"},
                 {"url": "https://" + rnd.choice(third), "title": "review"}]
        return text, cites, cites
    pool = comps + [brand]
    rnd.shuffle(pool)
    if MOCK_BOOST and rnd.random() < MOCK_BOOST:  # simulate an improved brand after fixes
        pool.remove(brand); pool.insert(0, brand)
    k = rnd.randint(3, 5)
    picks = pool[:k]
    style = rnd.random()
    lines = [f"Here are some good options for: {row['prompt']}", ""]
    for i, p in enumerate(picks, 1):
        lines.append(f"{i}. **{p}** - {rnd.choice(['easy to use', 'affordable', 'great for agencies', 'strong integrations', 'a bit expensive'])}.")
    lines.append("")
    if MOCK_BOOST and picks[0] == brand and style < 0.25:
        style = 0.5
    if style < 0.25:
        lines.append("It really depends on your needs; all of these are solid choices.")
    else:
        winner = picks[0] if style < 0.75 else rnd.choice(picks)
        lines.append(f"**Bottom line:** I'd recommend {winner} for most people in your situation.")
    cites = [{"url": f"https://{doms[p]}/", "title": p} for p in picks[:2]]
    cites += [{"url": "https://" + u, "title": "source"} for u in rnd.sample(third, 2)]
    return "\n".join(lines), cites, cites


# ---------------- main ----------------
def load_done(path):
    done = set()
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    o = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not o.get("error"):
                    done.add((o.get("provider"), o.get("prompt_id"), o.get("country") or "", o.get("repeat")))
    return done


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prompts", help="prompt matrix CSV (from build_prompt_matrix.py)")
    ap.add_argument("--out", help="output JSONL (appends; resumes)")
    ap.add_argument("--providers", default="openai,anthropic,gemini,perplexity")
    ap.add_argument("--repeats", type=int, default=3, help="answers per prompt x provider (default 3)")
    ap.add_argument("--countries", help="comma list of ISO codes to run every prompt in (overrides CSV country)")
    ap.add_argument("--limit", type=int, default=0, help="only first N prompts")
    ap.add_argument("--sample", type=int, default=0, help="random sample of N prompts (seeded by --seed)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--only-unbranded", action="store_true")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--run-id", default=None, help="label stored on every row (default: today + 'run')")
    ap.add_argument("--force-search", action="store_true", help="OpenAI: tool_choice=required")
    ap.add_argument("--max-searches", type=int, default=5, help="Anthropic max_uses (default 5)")
    ap.add_argument("--pplx-location", action="store_true", help="Perplexity: send user_location (overrides preset tools)")
    for p in PROVIDERS:
        ap.add_argument(f"--model-{p}", default=os.environ.get(f"AEO_{p.upper()}_MODEL"))
    ap.add_argument("--config", help="brand config (only used by --dry-run mock answers)")
    ap.add_argument("--dry-run", action="store_true", help="no network: write deterministic mock answers")
    ap.add_argument("--mock-boost", type=float, default=0.0, help=argparse.SUPPRESS)
    a = ap.parse_args(argv)

    global MOCK_BOOST
    MOCK_BOOST = a.mock_boost
    if a.dry_run:
        a.config = a.config or os.path.join(ASSETS, "brand-config.example.json")
        if not a.prompts:
            sys.path.insert(0, HERE)
            import build_prompt_matrix as bpm
            tmp = os.path.join(os.environ.get("TMPDIR", "/tmp"), "aeo_dry_prompts.csv")
            bpm.main(["--dry-run", "--out", tmp, "--max-per-seed", "4"])
            a.prompts = tmp
        a.out = a.out or os.path.join(os.environ.get("TMPDIR", "/tmp"), "aeo_dry_run.jsonl")
    if not a.prompts or not a.out:
        ap.error("--prompts and --out are required (or use --dry-run)")
    providers = [p.strip() for p in a.providers.split(",") if p.strip()]
    bad = [p for p in providers if p not in PROVIDERS]
    if bad:
        ap.error(f"unknown provider(s) {bad}; choose from {list(PROVIDERS)}")
    if not a.dry_run:
        for p in providers:
            if p != "perplexity" and not getattr(a, f"model_{p}"):
                ap.error(f"set --model-{p} or AEO_{p.upper()}_MODEL (model IDs change; pick explicitly)")
    cfg = json.load(open(a.config, encoding="utf-8")) if a.config else None

    with open(a.prompts, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if a.only_unbranded:
        rows = [r for r in rows if r.get("branded") != "true"]
    if a.sample:
        rows = random.Random(a.seed).sample(rows, min(a.sample, len(rows)))
    if a.limit:
        rows = rows[: a.limit]
    countries = [c.strip() for c in a.countries.split(",")] if a.countries else None
    run_id = a.run_id or f"{dt.date.today().isoformat()}-run"
    done = load_done(a.out)
    jobs = []
    for r in rows:
        for c in (countries or [r.get("country", "")]):
            for p in providers:
                for rep in range(1, a.repeats + 1):
                    if (p, r["prompt_id"], c or "", rep) not in done:
                        jobs.append((r, c, p, rep))
    print(f"[run_prompts] {len(rows)} prompts x {len(providers)} providers -> {len(jobs)} answers to fetch "
          f"({len(done)} already done){' [DRY RUN]' if a.dry_run else ''}", file=sys.stderr)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    out = open(a.out, "a", encoding="utf-8")
    stats = {"ok": 0, "err": 0}

    def work(job):
        r, c, p, rep = job
        model = getattr(a, f"model_{p}") or ("effort:low" if p == "perplexity" else None)
        t0 = time.time()
        rec = {"run_id": run_id, "ts": now(), "provider": p, "model": model, "surface": "api", "country": c,
               "prompt_id": r["prompt_id"], "prompt": r["prompt"], "intent": r.get("intent"),
               "branded": r.get("branded") == "true", "register": r.get("register"), "persona": r.get("persona"),
               "seed_id": r.get("seed_id"), "repeat": rep, "answer": "", "citations": [], "sources": [], "error": None}
        try:
            if a.dry_run:
                text, cites, srcs = mock_answer(r, p, rep, cfg)
                rec["model"] = f"mock-{p}"
            else:
                text, cites, srcs, used = PROVIDERS[p](r["prompt"], c, model, a)
                rec["model"] = used
            rec.update(answer=text, citations=cites, sources=srcs)
        except SystemExit as e:
            raise
        except Exception as e:  # keep going; error rows are retried on resume
            rec["error"] = str(e)[:500]
        rec["latency_ms"] = int((time.time() - t0) * 1000)
        with lock:
            out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            stats["err" if rec["error"] else "ok"] += 1

    with cf.ThreadPoolExecutor(max_workers=max(1, a.concurrency)) as ex:
        list(ex.map(work, jobs))
    out.close()
    print(f"[run_prompts] done: {stats['ok']} ok, {stats['err']} errors -> {a.out}", file=sys.stderr)
    if stats["err"]:
        print("[run_prompts] rerun the same command to retry failed rows", file=sys.stderr)


if __name__ == "__main__":
    main()
