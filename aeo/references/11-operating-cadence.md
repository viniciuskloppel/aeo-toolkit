# Phase 11: Rerun, compare, repeat

Contents
1. Cadence
2. Rerun protocol
3. Comparing runs with `diff_runs.py`
4. Triggers for an off-cycle run
5. Reporting rhythm
6. Running AEO as a recurring agent routine

## 1. Cadence

| Frequency | What |
|---|---|
| Weekly | Top 30-50 high-intent unbranded prompts + all branded accuracy prompts on the 2 engines your buyers use most; AI referral numbers; bot-log error check |
| Monthly | Full matrix on all engines and countries, 3 repeats; consumer-app sample; cited-domain ranking; backlog reprioritization; report |
| Quarterly | Refresh question discovery (new sales/support/Reddit questions -> new prompt set version), competitor list review, full technical audit, devtools agent suite |
| Per release | Devtools agent suite (phase 9); branded accuracy prompts after pricing/packaging changes |

## 2. Rerun protocol

1. Same prompt set version, same engines, same model IDs where still available (log replacements), same countries and repeats.
2. Run within the same weekday/time window if possible (some engines vary with load).
3. Score with the same config version; if you added competitors or aliases, rescore the baseline too, so the comparison is fair.
4. Note shipped changes since the last run (`changes` log) and which prompt IDs they target.
5. Compare (section 3), then check targeted prompts specifically: did they move?

## 3. Comparing runs

```bash
python3 scripts/diff_runs.py --before scores/2026-01/answers.jsonl --after scores/2026-02/answers.jsonl \
   --brand Acme --before-run runs/2026-01.jsonl --after-run runs/2026-02.jsonl --out scores/diff-2026-01-to-02.md
python3 scripts/diff_runs.py --dry-run
```

Reports: per-engine and overall change in mention/citation/recommendation rate and SOV for every entity (with counts and an approximate z-test that assumes independent answers), prompts gained/lost (mention or recommendation), new and lost cited domains, accuracy flags resolved and new. Treat small changes on small samples as noise; look for consistent movement across engines and repeats, and on the prompts your fixes targeted vs untargeted ones (a rough control group).

## 4. Off-cycle triggers

- A major model release or an app switching its default model.
- Competitor launch, rebrand, pricing change, acquisition, big funding/PR.
- Your own pricing/packaging/positioning change, rebrand, domain migration, docs migration.
- Sudden change in AI referrals or bot crawl volume.
- A customer or salesperson reports a wrong AI answer.

## 5. Reporting rhythm

Monthly report from `assets/report-template.md`: scorecard trend, wins/losses, accuracy issues status, shipped fixes and their measured effect, next month's top 5 actions. Keep the method note so numbers stay comparable over time.

## 6. Running AEO as a recurring agent routine

If your agent platform supports scheduled routines: a weekly routine that runs the high-intent subset (`run_prompts.py --sample` or a fixed subset CSV) + scoring + diff against last week, and messages a short digest only when something moved beyond the noise threshold or a new accuracy flag appears. Keep API spend bounded with `--limit` and explicit model choices.
