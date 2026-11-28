# Changelog

All notable changes to this skill. Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versioning: SemVer (also in `aeo/SKILL.md` `metadata.version`).

## [1.0.0] - 2026-11-28

### Added
- `SKILL.md` router following the Agent Skills spec, with progressive disclosure across 11 phase playbooks.
- References: question discovery, multi-model testing, measurement and share of voice, citation analysis, technical crawlability (AI crawler list with official doc links, robots.txt, Cloudflare AI Crawl Control, logs, llms.txt), content, third-party and entity consistency, analytics and prioritization, devtools and coding agents, tooling, operating cadence.
- Scripts (stdlib Python, `--help` and `--dry-run` on all): `build_prompt_matrix.py`, `run_prompts.py` (OpenAI Responses + web_search, Anthropic Messages + web_search, Gemini generateContent + google_search, Perplexity Agent API), `score_answers.py`, `cited_domains.py`, `check_crawlability.py`, `parse_ai_bot_logs.py`, `diff_runs.py`.
- Assets: brand config, seed CSV, scorecard and report templates, outreach email templates, robots.txt examples, llms.txt template, `ai-bots.json`, fictional sample data, eval scenarios.
- Unit and smoke tests in `tests/`.
