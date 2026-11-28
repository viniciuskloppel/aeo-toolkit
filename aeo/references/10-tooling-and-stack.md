# Phase 10: Tooling, stack and team

Contents
1. Minimum viable stack (free / DIY)
2. Full stack by function
3. AI visibility tracking vendors
4. Storage and data model
5. People and roles
6. Budget sketch

Vendor names are examples, not endorsements; check current features and pricing before buying.

## 1. Minimum viable stack (free / DIY)

| Need | DIY option |
|---|---|
| LLM answers at scale | This skill's `run_prompts.py` + API keys (OpenAI, Anthropic, Google Gemini, Perplexity), pay-as-you-go |
| Consumer-app checks | Manual protocol (phase 2) with a VPN; 20-50 prompts per cycle |
| Scoring and SOV | `score_answers.py`, `cited_domains.py`, `diff_runs.py` |
| Crawl/robots/no-JS | `check_crawlability.py`, curl, Chrome DevTools, Screaming Frog free tier (500 URLs) |
| Bot logs | `parse_ai_bot_logs.py`, grep, Cloudflare dashboard (AI Crawl Control) |
| Search indexing | Google Search Console, Bing Webmaster Tools (both free), IndexNow |
| Analytics | GA4 (free) or PostHog (free tier) with the AI channel (phase 8) |
| Storage | JSONL files in git/object storage + DuckDB or SQLite for queries |
| Scheduling | cron, GitHub Actions scheduled workflow, or your agent platform's routines |

## 2. Full stack by function

| Function | Options |
|---|---|
| Model APIs | OpenAI Responses API (web_search), Anthropic Messages API (web_search tool), Google Gemini API (Grounding with Google Search) or Vertex AI, Perplexity Agent API; optional aggregators (OpenRouter, Perplexity Orchestrator) for extra models |
| Consumer-app + location testing | Tracking vendors (section 3); or Playwright with per-country residential proxies (Bright Data, Oxylabs, Smartproxy/Decodo, IPRoyal) within each product's terms |
| SERP + AI Overview data | DataForSEO (SERP API incl. AI Overview items; AI Optimization/LLM endpoints), SerpAPI (Google AI Overview results), Bright Data SERP API |
| Crawling / technical | Screaming Frog SEO Spider (custom extraction, JS rendering compare), Sitebulb, Lumar, JetOctopus/Botify for log analysis at scale |
| Backlinks / mentions | Ahrefs (also Brand Radar for AI mentions), Semrush (also AI visibility toolkit), Moz, Majestic; Google Alerts/Talkwalker for new mentions |
| Analytics | GA4 + BigQuery export, PostHog, Amplitude, Mixpanel, Plausible |
| Search engines | Google Search Console, Bing Webmaster Tools, IndexNow |
| CDN/bot management | Cloudflare AI Crawl Control, Akamai/Fastly bot management |
| Storage/warehouse | DuckDB, SQLite, Postgres, BigQuery, Snowflake; object storage for raw JSONL |
| Dashboards | Looker Studio, Metabase, Grafana, Hex, a spreadsheet |
| Review/listing management | G2/Capterra vendor portals, Trustpilot Business |

## 3. AI visibility tracking vendors

Category of SaaS that runs prompts in consumer apps and APIs by country and reports mentions/citations/SOV. Examples seen in the market: Profound, Peec AI, Otterly.AI, Scrunch AI, AthenaHQ, Semrush AI Toolkit, Ahrefs Brand Radar. Questions to ask any vendor:
- Real consumer UI or API? Logged in or out? Which countries/IPs? How often?
- Can you export raw answers and every cited URL (not just scores)?
- How do they detect recommendation vs mention? Can you audit samples?
- Prompt limits and pricing per prompt x engine x country x frequency.
- Do they track Google AI Overviews/AI Mode and Copilot?
Use a vendor for consumer-app coverage and keep this skill's pipeline for custom analysis and auditability.

## 4. Storage and data model

Thousands of prompts x engines x countries x repeats x months grows fast (100k+ rows/year). Keep:
- `prompts` (prompt_id, text, tags, created, retired) - never edit text in place; retire and add new.
- `runs` (run_id, date, engines, model IDs, countries, repeats, notes).
- `answers` (one row per answer; schema in phase 2).
- `scores` (answer x entity metrics; phase 3).
- `citations` (answer x URL x domain x type).
- `changes` (what you shipped, when, targeted prompt IDs).
JSONL per run in versioned storage + a DuckDB view over all files is enough for most teams.

## 5. People and roles

- **AEO owner** (SEO/content lead): runs cycles, owns backlog and reporting.
- **Analyst**: scoring validation, dashboards, prioritization data.
- **Writers + subject experts**: question pages, comparisons, research.
- **Web/dev**: SSR, robots/WAF, structured data, logs.
- **PR/partnerships**: listicle and third-party outreach.
- **DevRel** (devtools): agent tests, docs, examples.
- **Approver**: product/legal for claims and comparisons.
An agent with this skill can do most of the running and drafting; humans approve external actions and own judgment calls.

## 6. Budget sketch

Work it out per program instead of trusting averages: `answers per month = prompts x engines x countries x repeats x runs per month`, times (token cost + search tool fee) per answer from each provider's pricing page. Example sizing: 300 prompts x 4 engines x 2 countries x 3 repeats = 7,200 answers per full run. Add vendor subscriptions, proxies, crawler licenses and people time.
