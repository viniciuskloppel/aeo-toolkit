# Phase 1: Find what buyers actually ask AI

Contents
1. Why AI questions differ from Google keywords
2. Mining sources (sales calls, tickets, Reddit, more)
3. Jargon vs buyer language
4. Segmenting: persona, budget, country, use case
5. Intent coverage: best X, X vs Y, alternatives, pricing
6. Branded vs unbranded: two separate sets
7. Building the matrix with the script
8. Quality checklist

## 1. Why AI questions differ from Google keywords

People type 2-4 word keywords into Google but write full sentences, with constraints, into assistants: "I run a 12-person agency in Lisbon, we bill hourly, what's the cheapest time tracker that integrates with Xero and doesn't need per-seat pricing?". Keyword tools under-represent these long, constraint-heavy questions. Start from real conversations, then use keyword/SERP data only to size demand and find wording variants.

Signals that matter in an AI prompt and should become matrix dimensions: role/persona, company size, budget or price ceiling, location/currency, must-have integrations, a named incumbent ("we're leaving Y"), and urgency ("this week").

## 2. Mining sources

Collect 100-300 raw questions before writing a single template. Keep the buyer's exact words.

| Source | How to mine | What you get |
|---|---|---|
| Sales call recordings/transcripts (Gong, Chorus, Fathom, Zoom) | Search transcripts for "we looked at", "compared", "alternative", "how much", "does it", "can it", "why not"; export first 10 minutes of discovery calls | Evaluation criteria, competitor shortlists, objections |
| Support tickets / chat (Zendesk, Intercom, Help Scout) | Filter pre-sales and first-30-days tickets; cluster by topic | Feature-capability questions, setup blockers, confusion points |
| CRM closed-lost / won notes | Export reason fields and free-text notes | "Chose X because..." phrasing, deal-breaker criteria |
| Reddit | Search `site:reddit.com "<category>" (recommend OR alternative OR vs)`; browse relevant subreddits sorted by Top/year; read comment questions, not only titles | Plain-language buyer questions, budget constraints, distrust signals |
| Other communities | Hacker News (hn.algolia.com), Stack Overflow, Discord/Slack communities, Quora, LinkedIn comments, niche forums | Technical and regional variants |
| Review sites | G2/Capterra/TrustRadius "pros/cons" and "switched from" fields | Comparison criteria in buyer words |
| On-site search + chatbot logs | Export internal site search and chatbot transcripts | What visitors couldn't find |
| Google "People also ask", autocomplete, SERP APIs | DataForSEO/SerpAPI PAA endpoints, AlsoAsked | Wording variants, demand sizing |
| AI itself | Ask each assistant "What questions do <persona> ask when choosing <category>?" and use follow-up suggestion chips | Coverage check only; never the primary source |
| Search Console | Filter queries with 8+ words or starting with how/what/which/best | Long conversational queries already reaching you |

Process:
1. Dump raw questions into a sheet with columns: `raw_question, source, source_url_or_id, persona_guess, intent_guess`.
2. Remove personally identifying info from tickets/calls before storing.
3. Cluster near-duplicates; keep the most natural phrasing and 1-2 variants per cluster.
4. Tag each cluster with intent (section 5) and whether it is branded.
5. Turn clusters into templates with placeholders (section 7).

## 3. Jargon vs buyer language

Insiders say "CDP", "ELT", "SOC 2 Type II", "PLG". Buyers often say "tool to combine customer data from all our apps", "move data into a spreadsheet automatically", "secure enough for enterprise clients". Answers differ a lot by register, and you can win one while losing the other.

For every core seed write both versions and tag `register=jargon|plain`:

```
jargon: Best reverse ETL tool for HubSpot and Snowflake?
plain:  How do I get customer data from our database back into HubSpot automatically?
```

Report scores per register. A brand that only wins jargon prompts is visible to experts but invisible to new buyers.

## 4. Segmenting: persona, budget, country, use case

Define each dimension as a short list in the brand config (`personas`, `budgets`, `countries`, `use_cases`). Keep it small: 3-5 personas x 3 budgets x 2-4 countries x 4-8 use cases already explodes. The script samples to keep runs affordable.

- **Persona**: role + company size, written how it would appear in a prompt ("I'm a solo founder", "we're a 200-person fintech").
- **Budget**: free / under $X per month / enterprise. Use local currency for local countries ("under R$200 por mês").
- **Country**: affects which brands appear, local competitors, compliance (GDPR, LGPD), currency. Also write prompts in the local language for non-English markets; translation by a native speaker, not literal.
- **Use case**: the job to be done ("invoicing for freelancers", "payroll for contractors abroad").

## 5. Intent coverage

Cover each of these intent types for every core category. The tag goes in the `intent` column.

| intent | Template examples | Why |
|---|---|---|
| `best` | "Best {category} for {use_case}", "What {category} should a {persona} use?", "Top 5 {category} in {country}" | Core discovery; list position matters |
| `best_constrained` | "Best {category} under {budget}", "... that integrates with {integration}" | Where niche challengers win |
| `vs` | "{brand} vs {competitor}", "{competitor_a} or {competitor_b} for {use_case}?" | Comparisons; count both branded and pure-competitor versions |
| `alternatives` | "Alternatives to {competitor}", "Cheaper alternative to {competitor}", "{competitor} is too expensive, what else?" | Capture switchers |
| `pricing` | "How much does {category} cost for {persona}?", "Is there a free {category}?" | Price anchors; AI often quotes stale prices |
| `how_to` | "How do I {task}?" (where the product is a natural answer) | Problem-aware buyers |
| `trust` | "Is {brand} legit / safe / GDPR compliant?", "{brand} reviews" | Branded only; reputation checks |
| `capability` | "Does {brand} support {feature}?", "Can {brand} do {task}?" | Branded only; catches made-up or missing features |

`vs` prompts with your brand in them are branded. Pure competitor-vs-competitor prompts are unbranded and very useful: they show whether AI suggests you as a third option.

## 6. Branded vs unbranded

- **Unbranded (discovery)**: no brand name in the prompt. Only these count toward mention rate, recommendation rate and share of voice. Including branded prompts inflates scores (the brand is mentioned because you asked about it).
- **Branded (accuracy)**: name the brand. Score these separately for: wrong prices or plan names, invented features, missing key features, outdated integrations, wrong founding/HQ/ownership facts, confusion with a similarly named company, negative claims without a source.

Prepare a **ground-truth fact sheet** (price per plan, limits, integrations, launch dates, HQ, the not-features you are often credited with) in the brand config `facts` block. `score_answers.py` flags prices that aren't in the allowed list and phrases from `false_claims`.

Branded accuracy prompt set (minimum):
```
How much does {brand} cost?            What plans does {brand} have?
Does {brand} have a free plan?          What is {brand}? Who is it for?
Does {brand} integrate with {integration}?   Is {brand} good for {use_case}?
{brand} pros and cons                    Who owns {brand}? Where is it based?
What are the limits of {brand}'s free tier?  Is {brand} the same as {similar_name}?
```

## 7. Building the matrix with the script

Seed file format (`assets/prompt-seeds-template.csv`):

```
seed_id,template,intent,branded,register,notes
best-1,"What's the best {category} for {use_case}?",best,false,plain,from Reddit r/smallbusiness
alt-1,"Cheaper alternatives to {competitor} for a {persona}",alternatives,false,plain,sales calls
price-b1,"How much does {brand} cost per month in {country}?",pricing,true,plain,accuracy
```

Placeholders filled from the brand config: `{brand} {category} {competitor} {persona} {budget} {country} {use_case} {integration}`. `{country}` uses the country's display name; the ISO code goes into the `country` column for runners that localize search.

```bash
python3 scripts/build_prompt_matrix.py --seeds seeds.csv --config brand.json \
  --out prompts.csv --max-per-seed 20 --seed 42
python3 scripts/build_prompt_matrix.py --dry-run   # uses assets/sample/
```

Output columns: `prompt_id, seed_id, prompt, intent, branded, register, persona, budget, country, use_case, competitor, language`. `prompt_id` is a stable hash of the prompt text + country, so reruns line up.

Sizing guidance: 150-500 unbranded prompts gives stable category-level share-of-voice rates when each is run 3 times on 4 engines (1,800-6,000 answers). Start with ~100 for a first diagnostic.

## 8. Quality checklist

- [ ] At least 50% of seeds came from real buyer sources (calls, tickets, Reddit), with `notes` saying where.
- [ ] Every core seed has jargon and plain versions.
- [ ] All 5 discovery intents (best, best_constrained, vs, alternatives, pricing) present.
- [ ] Branded prompts are tagged `branded=true` and excluded from SOV.
- [ ] Non-English markets have native-language prompts.
- [ ] Prompts read like a person typed them (typos and context are fine), not like SEO keywords.
- [ ] Competitor list includes the incumbents buyers mention, not just the ones marketing tracks.
