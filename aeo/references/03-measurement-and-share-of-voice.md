# Phase 3: Score mentions, citations, recommendations and share of voice

Contents
1. Metric definitions
2. Position: where you appear
3. Share of voice formulas
4. Discovering untracked competitors
5. No-winner questions
6. Branded accuracy scoring
7. Running `score_answers.py`
8. Validating the scorer (human review loop)
9. Reading the numbers honestly

## 1. Metric definitions (per answer, per entity)

Track separately; never collapse into one "visibility score" without also showing the parts.

| Metric | Definition | Counts | Doesn't count |
|---|---|---|---|
| **Mention** | Entity name or alias appears in the answer text | "Acme, Beta and Gamma are popular" | Name only inside a URL |
| **Citation** | A URL on the entity's domains is cited as a source | `acme.com/pricing` in citations | Retrieved-but-not-cited sources (track as `retrieved`) |
| **Recommendation** | The answer tells the user to pick the entity, or ranks it first/best for the stated need | "For a small agency, go with Acme", "Best overall: Acme", first item of a "top picks" list | Neutral listing, "Acme also exists", negative mention |
| **Position** | Order of first mention among all entities found in the answer (1 = first) | | |
| **Sentiment (lite)** | Positive/neutral/negative from words near the mention | "affordable, easy" vs "expensive, buggy" | Not a substitute for reading answers |

Why separate: a page can be cited as a source while the answer recommends a competitor (you supplied the facts, they got the customer). A brand can be mentioned in every answer but always last with "also an option". Recommendation rate on unbranded prompts is the closest proxy to pipeline.

Rates: `mention_rate = answers mentioning entity / answers`, same for citation and recommendation. Compute per engine, country, persona, intent, register, and overall. Use only unbranded prompts.

## 2. Position

Record:
- `first_position`: rank of first mention among all entities detected in that answer.
- `list_rank`: if the answer has a numbered or bulleted list, the list item index where the entity first appears.
- `in_first_100_words`: boolean. Many users read only the top.

Report average position **conditional on being mentioned**, plus % of answers where the brand is #1. Being listed 7th of 8 is close to invisible.

## 3. Share of voice

For a set of answers A and entity set E (your brand + every competitor, including discovered ones):

```
mention_SOV(e)        = mentions(e) / sum over E of mentions
recommendation_SOV(e) = recommendations(e) / sum over E of recommendations
citation_SOV(domain)  = citations to domain / all citations   (phase 4)
weighted_SOV(e)       = sum over answers of w(position) / sum over E of the same,
                        w(p) = 1/p   (position 1 = 1.0, 2 = 0.5, 3 = 0.33 ...)
```

Report all three against every competitor, never just "our SOV went up". If a new competitor appears, recompute the denominator for both periods so trends stay comparable (`diff_runs.py` does this when you pass the same config).

## 4. Discovering untracked competitors

Your tracked list is always incomplete. `score_answers.py` extracts candidate brand names from answers and counts how often they appear across prompts:

- bold text (`**Name**`), numbered/bulleted list item leads ("1. Name -", "- Name:"), markdown headings,
- capitalized tokens appearing in citation titles or domains,
- minus the brand config's known entities and a stop list (generic words like "Pricing", "Pros").

Review the `discovered_competitors.csv` output: anything appearing in 3%+ of unbranded answers or in recommendations deserves a place in the config. Add it, rerun scoring (no need to rerun prompts). Regional competitors often show up only in country runs; check per country.

## 5. No-winner questions

A **no-winner question** is an unbranded prompt where, across repeats and engines, no entity is consistently recommended (no entity recommended in >= 50% of its answers), or the answers say "it depends" without picking. These are the cheapest wins: there's no entrenched favorite to displace. The scorer lists them in `no_winner_prompts.csv` with the entities mentioned. Pair each with a content fix in phase 6 (a page that directly answers that exact question, with a clear recommendation for that situation).

Also flag **losing questions**: prompts where a competitor is recommended in >= 50% of answers and you are not mentioned at all.

## 6. Branded accuracy scoring

On branded prompts, check each answer against the `facts` block in the brand config:

- `allowed_prices`: price strings that are correct (e.g. `"$49"`, `"R$ 249"`). Any other currency amount in a sentence mentioning the brand is flagged `possible_wrong_price`.
- `false_claims`: phrases known to be wrong ("free forever plan", "acquired by", "no API") -> flagged when present.
- `must_mention`: facts a good answer should include (e.g. "SOC 2") -> flagged when missing.
- `confusable_entities`: names of similarly named companies/products; any mention is flagged `possible_entity_confusion`.

Every flag goes to a human. For each confirmed error, record the claim, engines, and then trace it to a source in phase 4 (the citations on that answer are the first place to look).

## 7. Running the scorer

```bash
python3 scripts/score_answers.py --run runs/baseline.jsonl --config brand.json --out-dir scores/baseline
python3 scripts/score_answers.py --dry-run --out-dir /tmp/aeo-scores    # bundled sample
```

Outputs in `--out-dir`:
- `answers.jsonl`: per answer, per entity: mention, citation, recommendation, position, list_rank, sentiment, plus accuracy flags on branded prompts.
- `scorecard.csv`: entity x engine x country rates and SOV (unbranded only).
- `discovered_competitors.csv`, `no_winner_prompts.csv`, `losing_prompts.csv`, `accuracy_flags.csv`.
- `summary.md`: human-readable digest to paste into the report.

Tuning knobs in the config: `aliases` per entity (include common misspellings and the product name vs company name), `recommendation_phrases`, `negative_phrases`, `stop_words` for discovery.

## 8. Validating the scorer

Heuristics are fast but imperfect. Before reporting:
1. Randomly sample 30 answers (stratified across engines). Label mention/recommendation by hand.
2. Compare to the scorer. Target >= 90% agreement on mention and >= 80% on recommendation.
3. Where it disagrees, adjust aliases/phrases and rescore. Typical fixes: brand name is a common word (add a case-sensitive alias or require nearby category words), "not recommended" negations, comparison tables.
4. Optional for large programs: an LLM-as-judge pass on recommendation only, with a fixed rubric and a sample of human labels to check it. Record the judge model in the method note.

## 9. Reading the numbers honestly

- Small samples are noisy. With 30 answers, a 10-point swing can be chance. Report counts next to rates (`12/36 = 33%`).
- Compare like with like: same prompts, engines, countries and repeats.
- Engines update silently. If every brand moves at once, suspect a model change, not your work.
- AI visibility is a leading indicator; tie it to referrals and pipeline in phase 8 before claiming business impact.
