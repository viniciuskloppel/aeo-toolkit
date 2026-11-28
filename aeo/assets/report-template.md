# AEO report: {Brand} - {period}

Prepared {date} | Engines: {engines + model IDs} | Countries: {list} | Prompts: {n unbranded} unbranded + {n branded} branded | Repeats: {n} | Answers scored: {n}

## 1. Executive summary
- Biggest gap: ...
- Biggest win: ...
- Accuracy: {n} wrong claims found, {n} fixed since last report
- Top 3 actions: 1) ... 2) ... 3) ...

## 2. Scorecard (unbranded prompts)
| Entity | Mention rate | Citation rate | Recommendation rate | Avg position | % #1 | Mention SOV | Rec. SOV |
|---|---|---|---|---|---|---|---|
| {Brand} | x/y (z%) | | | | | | |
| {Competitor} | | | | | | | |

By engine: (table or chart)  |  By country: (table)  |  By intent / register / persona: (table)

## 3. Competitors and opportunities
- New competitors discovered: {name} ({n} answers, engines)
- No-winner questions ({n}): {prompt} ...
- Losing questions ({n}): {prompt} -> {competitor} recommended {x/y}

## 4. Accuracy issues (branded prompts)
| Claim | Correct fact | Engines | Source URL | Action | Status |
|---|---|---|---|---|---|

## 5. Sources AI cites
| Domain | Type | Answers citing | Engines | We're included? | Action |
|---|---|---|---|---|---|
Why top sources win: ...

## 6. Technical findings
- robots.txt: ...  | CDN/WAF: ...  | No-JS rendering: ...  | Bot logs: ...  | Indexing: ...

## 7. AI referrals and business impact
| Assistant | Sessions | Signups | Demos | Conv. rate | vs last period |
|---|---|---|---|---|---|
Self-reported "AI assistant" attribution: ...

## 8. Prioritized backlog
| # | Issue | Evidence (prompt IDs / data) | Fix | Owner | Effort | Priority score | Status |
|---|---|---|---|---|---|---|---|

## 9. Change since last run
(paste `diff_runs.py` output)

## 10. Method and limitations
API vs app coverage, sample sizes, scorer validation agreement ({x}% mention / {y}% recommendation on {n} hand-labeled answers), model changes during the period, known gaps.
