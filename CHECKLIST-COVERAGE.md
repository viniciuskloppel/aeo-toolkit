# Checklist coverage

Where each item of [@spreadjam's AEO checklist](https://x.com/spreadjam/status/2126441489412808894) lives in the skill. Paths are relative to `aeo/`.

| Checklist item | Playbook | Tool / template |
|---|---|---|
| **Questions** | | |
| Find what buyers actually ask ChatGPT, not what they Google | references/01 §1 | |
| Pull questions from sales calls, support tickets and Reddit | references/01 §2 | assets/prompt-seeds-template.csv |
| Test industry jargon vs normal buyer language | references/01 §3 | `register` column |
| Split prompts by persona, budget, country and use case | references/01 §4 | scripts/build_prompt_matrix.py |
| Test "best X", "X vs Y", alternatives and pricing questions | references/01 §5 | `intent` column |
| Keep branded prompts out of your discovery score | references/01 §6, references/03 §1 | score_answers.py (unbranded-only SOV) |
| Check branded prompts for wrong prices and made-up features | references/01 §6, references/03 §6 | score_answers.py accuracy flags |
| **Testing** | | |
| Run hundreds of questions across ChatGPT, Claude, Gemini, Perplexity and Google AI | references/02 §1-2, §5 | scripts/run_prompts.py |
| Compare API answers with the actual consumer apps | references/02 §1, §3 | `surface` field |
| Test different countries | references/02 §4 | `--countries`, user_location |
| Rerun everything regularly | references/02 §8, references/11 | scripts/diff_runs.py |
| **Measurement** | | |
| Track mentions, citations and actual recommendations separately | references/03 §1 | score_answers.py |
| Record where you appear, not just if | references/03 §2 | position, list_rank, first 100 words |
| Calculate share of voice against every competitor | references/03 §3 | scorecard.csv |
| Discover competitors you weren't tracking | references/03 §4 | discovered_competitors.csv |
| Find questions where nobody gets recommended | references/03 §5 | no_winner_prompts.csv |
| **Sources** | | |
| Save every URL AI cites | references/04 §1 | run JSONL `citations`/`sources`, cited_domains.py `_urls.csv` |
| Find domains dominating citations | references/04 §2 | scripts/cited_domains.py |
| Figure out why AI trusts their pages over yours | references/04 §3 | |
| Get into the "best X tools" articles AI quotes; email the authors | references/04 §4, references/07 §5 | assets/outreach-templates.md |
| Find Reddit threads and YouTube videos appearing in answers | references/04 §5 | cited_domains.py types ugc/video |
| Check G2, Capterra and GitHub for outdated info | references/04 §6 | |
| Make company description consistent everywhere | references/07 §1-2 | |
| Catch cases where AI confuses you with another company | references/04 §8 | `confusable_entities` flag |
| **Technical** | | |
| Check robots.txt and Cloudflare for blocked crawlers | references/05 §2-4 | scripts/check_crawlability.py, assets/ai-bots.json, assets/robots-txt-examples.txt |
| Content works without JavaScript | references/05 §5 | check_crawlability.py no-JS check |
| Inspect server logs for AI bot activity | references/05 §6 | scripts/parse_ai_bot_logs.py |
| Fix indexing, broken canonicals, dead URLs | references/05 §7 | |
| Make pricing and feature limits crawler-readable | references/05 §8 | `--expect` strings |
| **Content** | | |
| Build pages around buyer questions | references/06 §1 | |
| Honest competitor comparisons | references/06 §2 | |
| Original benchmarks and research | references/06 §3 | |
| Update outdated prices, features, integrations | references/06 §4 | |
| Fix pages AI cites without recommending you | references/06 §5 | cited_domains.py `_own_cited_not_recommended.csv` |
| Trace incorrect AI claims to sources | references/04 §7 | |
| Convince third-party sites to correct info | references/07 §3-4 | assets/outreach-templates.md |
| Keep docs and changelogs current | references/06 §6 | |
| **Business** | | |
| Track AI referrals, signups and demos | references/08 §1-5 | GA4/PostHog regex and queries |
| Prioritize gaps costing customers | references/08 §6 | priority formula |
| Write, review, ship fixes | references/08 §7 | |
| Rerun original questions; repeat when competitors or models change | references/11 | scripts/diff_runs.py |
| **Devtools** | | |
| Check whether coding agents recommend you | references/09 §2 | |
| Test SDK install from docs only | references/09 §3 | |
| Find outdated code examples agents copy | references/09 §5 | |
| Fix deprecated API calls and package versions | references/09 §6 | |
| Make auth/setup agent-readable | references/09 §7-8 | assets/llms-txt-template.md |
| Test installs instead of trusting generated code; check agents don't get stuck on your APIs | references/09 §3-4 | |
| Test real tasks in Claude Code, Cursor, others; find where agents fail | references/09 §4, §9 | failure log |
| Fix docs and retest; repeat each major release | references/09 §9-10 | |
| **Tooling** | | |
| OpenAI/Anthropic/Google API access; consumer-app + location testing | references/10 §1-3, references/02 | run_prompts.py |
| SERP data (DataForSEO, SerpAPI); crawling (Screaming Frog); backlinks (Ahrefs, Semrush) | references/10 §2 | |
| Analytics (GA4, PostHog); Google Search Console + Bing Webmaster Tools | references/08, references/10 | |
| Storage for thousands of prompts/answers; people to run it | references/10 §4-5 | JSONL schema |
