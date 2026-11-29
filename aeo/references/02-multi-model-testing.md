# Phase 2: Run prompts across models, apps and countries

For collection choices, isolated harness sessions, imports, and repeat audits, follow the [audit wizard](audit-wizard.md). The API commands below apply when the user chooses that surface.

Contents
1. What to test and why each surface differs
2. API runs with `run_prompts.py` (per-provider details)
3. Consumer-app testing (the real experience)
4. Country and language testing
5. Google AI Overviews / AI Mode
6. Repeats, sampling and cost control
7. Storage format
8. Rerun schedule

## 1. Surfaces and why they differ

| Surface | How to reach it | Key differences vs API |
|---|---|---|
| ChatGPT (app/web) | Manual, browser automation, or a tracking vendor | Memory/personalization, model router, location from IP, shopping/product cards, its own search index plus partners |
| OpenAI API | Responses API + `web_search` tool | No memory; you pick the model; search only when the tool is enabled and the model chooses to use it |
| Claude (app) | Manual / automation | Web search on/off per user, project context |
| Anthropic API | Messages API + `web_search` server tool | Same model family; you control `max_uses`, domains, location |
| Gemini (app) | Manual / automation | Google account signals, location |
| Gemini API | `generateContent` + `google_search` tool | Grounding with Google Search; citation URLs are redirect links (see below) |
| Perplexity (app) | Manual / automation | Pro search modes, follow-ups, shopping |
| Perplexity API | Agent API (`/v1/agent`) with an `effort` preset or a model + `web_search` tool | Presets change over time; pin a configuration for comparable runs |
| Google AI Overviews / AI Mode | SERP APIs or manual | Triggered per query and location; not available as an LLM API |
| Copilot, Meta AI, Grok, DeepSeek, regional assistants | Manual / automation | Add if your buyers use them (check referral data, phase 8) |

Rule: **APIs measure the model's tendencies at scale; consumer apps measure what buyers see.** Use the surfaces selected in the audit plan. Use APIs for hundreds of prompts x repeats; use a consumer-app sample (20-50 high-intent prompts) every cycle to check the API numbers are pointing the same way. If they diverge strongly, weight the app sample in the report and say so.

## 2. API runs with `run_prompts.py`

```bash
export OPENAI_API_KEY=... ANTHROPIC_API_KEY=... GEMINI_API_KEY=... PERPLEXITY_API_KEY=...
python3 scripts/run_prompts.py --prompts prompts.csv \
  --providers openai,anthropic,gemini,perplexity --repeats 3 --concurrency 4 \
  --model-openai "$OPENAI_MODEL" --model-anthropic "$ANTHROPIC_MODEL" --model-gemini "$GEMINI_MODEL" \
  --out runs/baseline.jsonl          # country per row comes from the CSV; --countries US,BR overrides
# offline smoke test (mock answers, no network):
python3 scripts/run_prompts.py --dry-run --out /tmp/mock.jsonl
```

The script resumes (skips rows already in `--out`), retries 429/5xx with exponential backoff, and writes one JSON object per answer. Model IDs come from `--model-<provider>` or env vars `AEO_OPENAI_MODEL`, `AEO_ANTHROPIC_MODEL`, `AEO_GEMINI_MODEL`, `AEO_PERPLEXITY_MODEL`. **Always set them explicitly** to what you want to measure (often the default model in each consumer app) and record them in the report. Model names change often: list them via each provider's models endpoint or docs before a run.

Per-provider request shape used by the script (check docs if a provider changes its API):

- **OpenAI** `POST https://api.openai.com/v1/responses` with `tools: [{"type": "web_search", "user_location": {"type": "approximate", "country": "BR"}}]`. Citations come back as `url_citation` annotations on `output_text`. `tool_choice: "required"` forces a search; default `auto` lets the model decide (closer to the app). Docs: https://platform.openai.com/docs/guides/tools-web-search
- **Anthropic** `POST https://api.anthropic.com/v1/messages`, header `anthropic-version: 2023-06-01`, tool `{"type": "web_search_20250305", "name": "web_search", "max_uses": 5, "user_location": {"type": "approximate", "country": "BR"}}`. Text blocks carry `citations` of type `web_search_result_location` with `url`; `web_search_tool_result` blocks list everything retrieved. Newer tool versions add dynamic filtering. Docs: https://docs.claude.com/en/docs/agents-and-tools/tool-use/web-search-tool
- **Gemini** `POST https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent` with `tools: [{"google_search": {}}]`. Sources are in `candidates[0].groundingMetadata.groundingChunks[].web` (`uri`, `title`). The `uri` is usually a `vertexaisearch.cloud.google.com/grounding-api-redirect/...` link and `title` holds the source domain, so the script records the title as the domain. There is no country parameter for search grounding; write the country into the prompt. On Gemini 3+ models search grounding is billed per search query executed. Docs: https://ai.google.dev/gemini-api/docs/google-search
- **Perplexity** `POST https://api.perplexity.ai/v1/agent` with `effort: "low"` (a preset bundling model + search) or an explicit `model`; location via `tools: [{"type": "web_search", "filters": {"user_location": {"country": "BR"}}}]`. The response has a `search_results` output item and inline `[web:n]` references in the text. Presets are updated by Perplexity; record the `effort` version string returned in the response. Docs: https://docs.perplexity.ai/docs/agent-api/quickstart

Use the same system prompt for all providers: none, or a neutral one. Don't tell the model about your brand or ask it to "be thorough about vendors"; that biases results.

## 3. Consumer-app testing

Options, from cheapest to most scalable:

1. **Manual protocol** (when the app is in scope): fresh logged-out or new-account session, incognito, memory/personalization off, location set via VPN to the target country, one prompt per new chat. Paste answer text and all source links into the sheet with the same `prompt_id`. Screenshot high-stakes answers.
2. **Browser automation** you run yourself (Playwright/Puppeteer) with separate browser profiles per country and residential or datacenter proxies. Respect each product's terms of service; many prohibit automated access, so check before building this, and prefer vendor data if in doubt.
3. **AI visibility tracking vendors** that already collect consumer-app answers by country (see `10-tooling-and-stack.md`). Ask each vendor whether they scrape the real UI or call APIs, how often, from which locations, logged-in or not.

Record for each app answer: app, plan (free/paid), logged in or not, model shown in UI, search on/off, country/VPN exit, date-time, full text, every cited URL, and any product cards or shopping carousels (these often show brands that aren't in the text).

## 4. Country and language testing

- Run each target country with its ISO code (API location params) **and** local-language prompts where relevant. Location alone doesn't change the answer much if the prompt is in English.
- Watch for: local competitors appearing, currency and price localization errors, compliance claims (LGPD, GDPR), availability ("not available in Brazil").
- For consumer apps, the IP country matters more than settings. Use a VPN or proxy exit in the country; verify with an IP-check page before the session.
- Report SOV per country; global averages hide country losses.

## 5. Google AI Overviews / AI Mode

There is no LLM API that reproduces AI Overviews. Use:
- SERP APIs that return the AI Overview block with its source links (DataForSEO SERP API and SerpAPI both document AI Overview parsing; check current endpoints and pricing).
- Manual checks in a clean browser per country (`&gl=br&hl=pt-BR` parameters help but IP still matters).
- Search Console: AI Overview/AI Mode clicks are counted inside normal Web search performance; they are not broken out separately, so treat Search Console as a lagging signal.

AI Overviews trigger per query, so record "AIO shown: yes/no" as well as the content.

## 6. Repeats, sampling and cost control

- 3 repeats per prompt x engine is the minimum to compute a rate; 5 for high-stakes prompts.
- Cost estimate before running: `prompts x engines x countries x repeats x (input+output tokens x price + search fee)`. Search tools are often billed per call on top of tokens; read each provider's pricing page.
- Start with one cheap engine on 20 prompts to debug the pipeline, then scale.
- Use `--limit`, `--providers`, `--sample` and `--only-unbranded` to keep exploratory runs small.
- Keep temperature at provider default (closer to the apps); don't set 0, it hides real variance.

## 7. Storage format

`run_prompts.py` writes JSONL, one answer per line:

```json
{"run_id": "2026-01-15-baseline", "ts": "2026-01-15T14:02:11Z", "provider": "openai",
 "model": "<model id>", "surface": "api", "country": "BR", "prompt_id": "a1b2c3d4e5",
 "prompt": "...", "intent": "best", "branded": false, "persona": "...", "repeat": 1,
 "answer": "full text", "citations": [{"url": "...", "title": "..."}],
 "sources": [{"url": "...", "title": "..."}], "error": null, "latency_ms": 5120}
```

`citations` = URLs the answer explicitly cites; `sources` = everything retrieved. Consumer-app rows use the same schema with `surface: "app"`. Thousands of rows fit in plain files; past ~100k rows load them into DuckDB/SQLite/BigQuery (`duckdb -c "select * from read_json_auto('runs/*.jsonl')"`).

## 8. Rerun schedule

- Full matrix monthly; high-intent subset (top 50 prompts) weekly.
- Extra run within a week of: a major model release or default-model switch in an app, a competitor launch or pricing change, your own pricing/positioning change, a big content or PR push.
- Never change prompts between baseline and rerun. Add new prompts as a separate set so trend lines stay comparable.
