---
name: aeo
description: >-
  Runs a full Answer Engine Optimization (AEO / GEO / LLM SEO) program: discovers
  the questions buyers really ask AI assistants, tests them at scale across ChatGPT,
  Claude, Gemini, Perplexity and Google AI Overviews, scores mentions, citations,
  recommendations and share of voice, analyzes which sources AI cites, fixes
  crawlability (robots.txt, Cloudflare, no-JS rendering, AI bot logs), content and
  third-party listings, tracks AI referrals, and checks coding agents for devtools.
  Use when auditing or improving how a brand, product or docs show up in AI answers,
  measuring AI visibility or share of voice, fixing wrong things AI says about a
  company, or when the user mentions AEO, GEO, LLM visibility, AI citations, AI
  search, llms.txt, GPTBot or AI crawlers.
license: MIT
compatibility: >-
  Scripts need Python 3.9+ (stdlib only). Live runs need network access and the
  provider API keys you choose (OPENAI_API_KEY, ANTHROPIC_API_KEY, GEMINI_API_KEY,
  PERPLEXITY_API_KEY). Every script also runs offline with --dry-run.
metadata:
  author: Vinicius Kloppel
  version: "1.0.0"
  inspired-by: "@spreadjam AEO checklist, https://x.com/spreadjam/status/2126441489412808894"
---

# AEO: Answer Engine Optimization

Goal: the product gets **recommended, accurately and often**, when real buyers ask AI assistants real questions, and stays there as models and competitors change.

AEO is a measurement loop, not a one-off audit:

```
discover questions -> run across models/countries -> score -> diagnose sources & tech
   ^                                                                     |
   |---- rerun & compare <- ship fixes <- prioritize by customer impact <-
```

## Start with the request

For a broad invocation, new visibility measurement, or repeat audit, follow the [audit wizard](references/audit-wizard.md). It previews the buyer questions, supported collection methods, settings, and run size. Use its harness, API, or import workflow and save the accepted plan. If the user already chose a task, reuse those choices.

Quick routing for narrow requests:

- "Is our site blocking AI crawlers?" -> phase 5 only.
- "What does ChatGPT say about us / our pricing?" -> phase 1 (branded prompts) + 2 + 3 accuracy check.
- "Why does AI recommend competitor X?" -> phases 2-4.
- "AI says something wrong about us" -> phase 4 (trace source) + 7 (get it corrected) + 6.
- "Do Cursor / Claude Code use our SDK correctly?" -> phase 9.
- "Is AEO working / how much traffic?" -> phases 8 + 11.

For a sample request, read `assets/sample/run_baseline.jsonl` directly. Pick a matching record, quote its answer, and list the citations from that same record. Label it as mock data. For aggregate sample scores, run `score_answers.py --dry-run` and inspect its outputs.

For a single-page crawl check, start with the URL and phase 5. For a live smoke test, use the requested provider, market, prompt count, and repeats. Use the full intake and end-to-end checklist for a full baseline. Ask only for inputs needed by the selected phase that you cannot infer from the project.

Before the first Python script, check `python3 --version` in the execution environment. If Python 3.9+ is missing, explain which step needs it and how to make it available there. Playbooks and sample records can be read directly.

## Full baseline intake

Collect:

1. Brand name, aliases, domains, one-line positioning, current pricing and plans.
2. Competitor list (it will grow during the work), category name(s) buyers use.
3. Target personas, countries/languages, budgets, main use cases.
4. Inputs available: sales call notes, support tickets, CRM loss reasons, analytics access, server logs, API keys.
5. Is it a developer tool / SDK / API? If yes, include phase 9.
6. Scope: full program, or one phase (e.g. "just check our robots.txt").

Save the brand configuration in the project workspace using `assets/brand-config.example.json` as the template. Resolve scripts and bundled assets relative to the installed skill directory. Write run data and scores to the project workspace.

## Phases and which file to read

Read a reference file **only when you start that phase**. Each one is self-contained.

| # | Phase | Read | Scripts |
|---|-------|------|---------|
| 1 | Find what buyers actually ask AI | [references/01-question-discovery.md](references/01-question-discovery.md) | `build_prompt_matrix.py` |
| 2 | Run prompts across models, apps, countries | [references/02-multi-model-testing.md](references/02-multi-model-testing.md) | `run_prompts.py` |
| 3 | Score mentions, citations, recommendations, SOV | [references/03-measurement-and-share-of-voice.md](references/03-measurement-and-share-of-voice.md) | `score_answers.py` |
| 4 | Analyze cited sources and why they win | [references/04-citation-and-source-analysis.md](references/04-citation-and-source-analysis.md) | `cited_domains.py` |
| 5 | Technical crawlability for AI bots | [references/05-technical-crawlability.md](references/05-technical-crawlability.md) | `check_crawlability.py`, `parse_ai_bot_logs.py` |
| 6 | Content fixes on owned pages | [references/06-content-playbook.md](references/06-content-playbook.md) | - |
| 7 | Third-party sites, reviews, entity consistency, outreach | [references/07-third-party-and-entity-consistency.md](references/07-third-party-and-entity-consistency.md) | - |
| 8 | AI referrals, analytics, prioritization | [references/08-analytics-and-prioritization.md](references/08-analytics-and-prioritization.md) | - |
| 9 | Devtools: coding agents recommend and use you | [references/09-devtools-coding-agents.md](references/09-devtools-coding-agents.md) | - |
| 10 | Tools, APIs, budget, team | [references/10-tooling-and-stack.md](references/10-tooling-and-stack.md) | - |
| 11 | Rerun, compare, repeat on a cadence | [references/11-operating-cadence.md](references/11-operating-cadence.md) | `diff_runs.py` |

## The end-to-end workflow

Copy this checklist into your working notes and tick it off:

```
AEO progress
- [ ] 0. Brand config written (assets/brand-config.example.json)
- [ ] 1. Seed questions mined from calls/tickets/Reddit; matrix built (branded vs unbranded split)
- [ ] 2. Baseline run: accepted questions, environments, markets and repeats collected; coverage recorded
- [ ] 3. Scored: mention / citation / recommendation / position / SOV; new competitors; no-winner prompts
- [ ] 4. Cited domains ranked; why-they-win notes; wrong-claim -> source trace list
- [ ] 5. robots.txt + WAF/CDN + no-JS + logs + indexing checked
- [ ] 6-7. Fix backlog written (content, third-party, entity consistency)
- [ ] 8. AI referral tracking live; backlog prioritized by customer impact
- [ ] 9. (devtools only) coding-agent tests run, docs fixes in backlog
- [ ] 10. Tooling and owners confirmed for recurring runs
- [ ] 11. Fixes shipped; same prompts rerun; diff reported; cadence scheduled
```

Example API pipeline (all scripts print `--help`; add `--dry-run` to use bundled sample data):

```bash
S=scripts   # paths relative to this skill's folder
python3 $S/build_prompt_matrix.py --seeds my-seeds.csv --config brand.json --out prompts.csv
python3 $S/run_prompts.py --prompts prompts.csv --providers openai,anthropic,gemini,perplexity \
        --model-openai <id> --model-anthropic <id> --model-gemini <id> --repeats 3 --out runs/baseline.jsonl
python3 $S/score_answers.py --run runs/baseline.jsonl --config brand.json --out-dir scores/baseline
python3 $S/cited_domains.py --run runs/baseline.jsonl --config brand.json --out scores/baseline/domains.csv
python3 $S/check_crawlability.py --site https://example.com --urls key-urls.txt --expect 'Pro plan' --expect '$49'
python3 $S/parse_ai_bot_logs.py --log /var/log/nginx/access.log* --out bot-hits.csv
python3 $S/diff_runs.py --before scores/baseline/answers.jsonl --after scores/rerun/answers.jsonl --out diff.md
```

Validate as you go (feedback loop): after each script, open its summary output and sanity-check 5-10 raw answers by hand. Heuristic scoring misses sarcasm, negations and "X is fine but Y is better"; fix the config (aliases, recommendation phrases) and rescore until hand checks agree.

## Key rules

1. **Unbranded prompts drive the discovery score.** Branded prompts ("What does Acme cost?") are only for accuracy checks. Never mix them into share of voice.
2. **Mention, citation and recommendation are three different metrics.** Being cited while a competitor is recommended is a loss, not a win.
3. **Record where, not just whether.** Keep position in the list, which model, country, persona and date.
4. **Answers are non-deterministic.** Run each prompt 3+ times per engine and report rates, not single answers. Treat changes under ~10 percentage points on small samples as noise until reruns confirm.
5. **APIs are not the apps.** API answers differ from ChatGPT/Gemini/Perplexity consumer apps (memory, location, model routing, search backend). Label the measured surface and use a consumer-app sample when that experience is in scope.
6. **Don't invent stats or claims.** Every number in a report comes from the run data or a cited source. Fixes must be true: never plant fake reviews, astroturf Reddit, or hide text for bots (cloaking).
7. **Fix the source, not the symptom.** Wrong AI claims usually trace to a specific page (yours or a third party's). Find it, fix it, then rerun.
8. **Prioritize by customer impact.** Gaps on high-intent, high-volume buyer questions beat vanity prompts.
9. **Keep the raw data.** Save every answer and URL as JSONL; comparisons across months are the whole point.
10. **External actions need the owner's OK.** Emails to authors, review-site edits, robots.txt or Cloudflare changes and public posts are drafted for approval, not sent.

## Output contract

For a narrow request, report the finding and supporting evidence from the selected phase. For a full audit, deliver in this order (template: `assets/report-template.md`; scorecard: `assets/scorecard-template.csv`):

1. **Executive summary**: 3-5 bullets, biggest gap, biggest win, top 3 actions.
2. **Scorecard**: mention rate, citation rate, recommendation rate, avg position, share of voice vs every competitor, by engine and country (unbranded prompts only).
3. **New competitors** found and **no-winner questions** (open opportunities).
4. **Accuracy issues** from branded prompts: wrong prices, invented features, entity confusion, each with the source URL it traces to.
5. **Top cited domains** and why they win; outreach targets.
6. **Technical findings**: blocked bots, JS-only content, log evidence, indexing problems.
7. **Prioritized fix backlog**: issue, evidence, fix, owner, effort, expected impact.
8. **Rerun comparison** (after fixes): before/after deltas from `diff_runs.py`.
9. **Method note**: engines, model IDs, dates, countries, repeats, prompt count, known limitations.

## Files in this skill

- `references/` playbooks per phase (read on demand, listed above).
- `scripts/` deterministic tools, Python 3 stdlib only, all support `--help` and `--dry-run`.
- `assets/` templates (brand config, seed questions, scorecard, report, outreach emails, robots.txt and llms.txt examples), `ai-bots.json` crawler list, `sample/` data for dry runs, `evals/` test scenarios.
