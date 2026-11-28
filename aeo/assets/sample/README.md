# Sample data (fictional)

Everything here is made up for offline `--dry-run` tests. "Ledgerly", "Invoicr", "BillFlow", "PayNimbus" and "Zentro" are fictional brands; `.example` domains are reserved and never resolve.

| File | Used by | What it shows |
|---|---|---|
| `run_baseline.jsonl` | score_answers, cited_domains, diff_runs | 456 mock answers (38 prompts x 4 engines x 3 repeats) |
| `run_after.jsonl` | diff_runs | Same prompts after simulated fixes (brand recommended more often) |
| `robots.txt` | check_crawlability | Blocks OAI-SearchBot site-wide and PerplexityBot on /pricing (common audit findings) |
| `page_ssr.html` | check_crawlability | Server-rendered pricing page: passes the no-JS check |
| `page_spa.html` | check_crawlability | Client-rendered shell: fails the no-JS check |
| `access.log` | parse_ai_bot_logs | Combined-format log with AI bots, 403s from a WAF, a dead URL and spoofed GPTBot IPs |
| `ip_ranges_sample.json` | parse_ai_bot_logs | Published-ranges format used for IP verification |

Regenerate the mock runs: `python3 scripts/run_prompts.py --dry-run --out assets/sample/run_baseline.jsonl --run-id 2026-11-baseline` (add `--mock-boost 0.35 --run-id 2026-12-rerun` for the "after" file; delete the file first, the runner appends and resumes).
