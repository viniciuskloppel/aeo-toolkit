# AEO Toolkit: Answer Engine Optimization for AI agents

A complete AEO playbook and toolkit, packaged as an [Agent Skill](https://agentskills.io) that turns any compatible coding or research agent into an AEO operator: it finds the questions buyers actually ask AI assistants, tests them across ChatGPT, Claude, Gemini, Perplexity and Google AI Overviews, measures mentions, citations, recommendations and share of voice, finds the sources AI trusts, fixes crawlability and content, tracks AI referrals, and (for devtools) checks that coding agents can actually use your product.

It follows the open Agent Skills format with **progressive disclosure**: the agent loads only the short `SKILL.md` router at first, then reads one phase playbook at a time from `references/` and runs deterministic Python scripts from `scripts/` instead of improvising.

> Inspired by [@spreadjam's AEO checklist](https://x.com/spreadjam/status/2126441489412808894). Every item on that checklist is covered with a how-to playbook, a script, or a template: see [CHECKLIST-COVERAGE.md](CHECKLIST-COVERAGE.md).

## What's inside

```
aeo/
├── SKILL.md                      # router: workflow, which file to read when, rules, output contract
├── references/                   # one playbook per phase, loaded on demand
│   ├── 01-question-discovery.md
│   ├── 02-multi-model-testing.md
│   ├── 03-measurement-and-share-of-voice.md
│   ├── 04-citation-and-source-analysis.md
│   ├── 05-technical-crawlability.md     # AI crawler list w/ official docs, robots.txt, Cloudflare, logs, llms.txt
│   ├── 06-content-playbook.md
│   ├── 07-third-party-and-entity-consistency.md
│   ├── 08-analytics-and-prioritization.md   # GA4/PostHog AI referrer regex, priority scoring
│   ├── 09-devtools-coding-agents.md
│   ├── 10-tooling-and-stack.md
│   └── 11-operating-cadence.md
├── scripts/                      # Python 3.9+, stdlib only, all with --help and --dry-run
│   ├── build_prompt_matrix.py    # seeds x personas x budgets x countries x use cases -> CSV
│   ├── run_prompts.py            # OpenAI / Anthropic / Gemini / Perplexity APIs with web search -> JSONL
│   ├── score_answers.py          # mention/citation/recommendation/position/SOV, new competitors, no-winner prompts, accuracy flags
│   ├── cited_domains.py          # rank and classify cited domains; own pages cited without a recommendation
│   ├── check_crawlability.py     # robots.txt for every AI bot (RFC 9309) + no-JS render check
│   ├── parse_ai_bot_logs.py      # AI bot hits, errors, IP verification from access logs
│   └── diff_runs.py              # before/after comparison with a significance hint
└── assets/                       # templates, ai-bots.json, sample data, evals
```

## Install

The skill is the `aeo/` folder. Copy (or symlink) it to wherever your agent looks for skills.

**Claude Code**
```bash
git clone https://github.com/viniciuskloppel/aeo-toolkit.git
mkdir -p ~/.claude/skills && cp -r aeo-toolkit/aeo ~/.claude/skills/aeo        # personal, all projects
# or per project: mkdir -p .claude/skills && cp -r aeo-toolkit/aeo .claude/skills/aeo
```

**Cursor** (docs: https://cursor.com/docs/skills)
```bash
mkdir -p .cursor/skills && cp -r aeo-toolkit/aeo .cursor/skills/aeo            # project (.agents/skills/ also works)
# or user-level: ~/.cursor/skills/aeo  (Cursor also reads ~/.claude/skills)
```

**OpenAI Codex** (docs: https://learn.chatgpt.com/docs/build-skills)
```bash
mkdir -p ~/.agents/skills && cp -r aeo-toolkit/aeo ~/.agents/skills/aeo        # personal
# or per repo: .agents/skills/aeo   (~/.codex/skills is the older, deprecated location)
```

**Other Agent Skills clients** (Gemini CLI, GitHub Copilot, VS Code, OpenCode, Goose and others listed on agentskills.io): copy `aeo/` into the client's skills directory; many read `~/.agents/skills/`. Check your client's docs.

**Any other agent**: point it at `aeo/SKILL.md` and let it read the referenced files as needed.

Check the folder is valid:
```bash
uv tool install "git+https://github.com/agentskills/agentskills#subdirectory=skills-ref"   # or pip install
skills-ref validate ./aeo
```

## Quick start

Ask your agent things like:
- "Run an AEO baseline for our product against competitors X, Y, Z in the US and Brazil."
- "Is our website blocking AI crawlers? Check robots.txt, Cloudflare and our logs."
- "ChatGPT says our Pro plan costs $19. Find where that comes from and fix it."
- "Do Claude Code and Cursor install our SDK correctly from the docs?"

Or run the pipeline yourself:
```bash
cd aeo
python3 scripts/build_prompt_matrix.py --dry-run --out /tmp/prompts.csv    # try everything offline first
python3 scripts/score_answers.py --dry-run --out-dir /tmp/aeo-scores
python3 scripts/check_crawlability.py --dry-run
python3 scripts/diff_runs.py --dry-run

# real run
cp assets/brand-config.example.json brand.json && cp assets/prompt-seeds-template.csv seeds.csv   # edit both
export OPENAI_API_KEY=... ANTHROPIC_API_KEY=... GEMINI_API_KEY=... PERPLEXITY_API_KEY=...
python3 scripts/build_prompt_matrix.py --seeds seeds.csv --config brand.json --out prompts.csv
python3 scripts/run_prompts.py --prompts prompts.csv --repeats 3 \
   --model-openai <model-id> --model-anthropic <model-id> --model-gemini <model-id> --out runs/baseline.jsonl
python3 scripts/score_answers.py --run runs/baseline.jsonl --config brand.json --out-dir scores/baseline
python3 scripts/cited_domains.py --run runs/baseline.jsonl --config brand.json --scores scores/baseline/answers.jsonl --out scores/baseline/domains.csv
python3 scripts/check_crawlability.py --site https://yoursite.com --url https://yoursite.com/pricing --expect '$12' --as-bot GPTBot
```

Model IDs change often, so the runner makes you pick them explicitly. API calls cost money; start with `--limit 20 --providers openai`.

## Requirements

- Python 3.9+ (standard library only). No pip installs needed.
- Network access and API keys only for live runs (`run_prompts.py`) and live site checks.
- Optional: DuckDB/SQLite for querying large JSONL histories; GA4/PostHog/Search Console access for phase 8.

## Tests

```bash
python3 -m unittest discover -s tests -v
```
Covers provider response parsing (fixtures shaped like each provider's documented responses), scoring edge cases, RFC 9309 robots matching, and a `--dry-run` + `--help` smoke test of every script.

## Limitations

- Scoring is heuristic. Hand-check a sample before reporting (the skill tells the agent how).
- APIs aren't the consumer apps. The skill explains how to add a consumer-app sample or a tracking vendor.
- Crawler names, API shapes and model names change. Facts were checked against official docs in November 2026; `references/05` and `assets/ai-bots.json` link the sources so you can re-check.

## Credits

- Checklist inspiration: [@spreadjam on X](https://x.com/spreadjam/status/2126441489412808894).
- Format: [Agent Skills specification](https://agentskills.io/specification).

## License

MIT © Vinicius Kloppel. See [LICENSE](LICENSE).
