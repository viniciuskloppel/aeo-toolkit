# Phase 4: Analyze cited sources and why they win

Contents
1. Save and normalize every cited URL
2. Find the domains dominating citations (rank and classify)
3. Why AI trusts their page over yours (diagnostic rubric)
4. Getting into the "best X tools" articles AI quotes
5. Reddit threads and YouTube videos in answers
6. Review sites, directories, GitHub: outdated info
7. Tracing incorrect claims to the source
8. Entity confusion
9. Running `cited_domains.py`

## 1. Save every cited URL

`run_prompts.py` stores `citations` (explicitly cited) and `sources` (retrieved). For consumer apps, copy every link shown, including "Sources" panels and product cards. Normalize before counting: lowercase host, strip `www.`, drop tracking params (`utm_*`, `ref`, `srsltid`), resolve redirect wrappers when possible. For Gemini API, the citation `title` is the domain (the URI is a Google redirect).

## 2. Find the domains dominating citations

Rank by: number of answers citing the domain, number of distinct prompts, number of engines. A domain cited by 3 engines across 40 prompts matters more than one cited 60 times by one engine on one prompt.

Classify each top domain (the script does a first pass, you correct it):

| Type | Examples | Typical action |
|---|---|---|
| own | your domains | Make sure the cited pages recommend you clearly (phase 6) |
| competitor | competitor sites, their blogs/comparison pages | Learn from structure; publish honest counter-comparisons |
| listicle/editorial | "best X tools 2026" articles, niche blogs, media | Outreach for inclusion/correction (section 4) |
| review platform | G2, Capterra, TrustRadius, Trustpilot, Product Hunt, app stores | Update profile, collect genuine reviews (section 6) |
| UGC/community | reddit.com, quora.com, news.ycombinator.com, forums | Honest participation, support answers (section 5) |
| video | youtube.com | Find the videos, consider creators/own videos |
| reference | wikipedia.org, wikidata.org, crunchbase.com, linkedin.com | Entity consistency (phase 7) |
| docs/code | github.com, stackoverflow.com, npm, PyPI, docs sites | Devtools fixes (phase 9) |
| other | gov, academic, news | Case by case |

Look at concentration: if the top 10 domains get more than half the citations in your category, a handful of placements move the needle.

## 3. Why AI trusts their page over yours

For each top non-owned page that wins prompts you lose, open it next to your closest page and score:

| Factor | Question | What winning pages usually do |
|---|---|---|
| Direct answer | Does the page answer the exact question in the first 1-2 sentences? | "The best X for small teams is A, because..." |
| Specificity | Concrete numbers, prices, limits, named integrations? | Tables with prices per plan, limits, dates |
| Freshness | Visible "updated" date, current year, current prices? | Updated within months; changelog of edits |
| Structure | Headings matching sub-questions, lists, comparison tables, FAQ | Easy chunking for retrieval |
| Third-party perspective | Independent reviewer vs vendor's own claims | Assistants favor sources that compare many options |
| Original data | Benchmarks, surveys, test results others cite | Unique numbers that can only come from that page |
| Coverage | Mentions all the options buyers consider | Listicles mention 10+ tools; you mention only yourself |
| Authority signals | Author bio, methodology, inbound links, brand searches | Named experts, methodology section |
| Crawlability | Server-rendered text, not blocked, fast | (Check yours in phase 5) |

Write a one-line "why they win" per page and a matching fix. Don't copy; produce something more useful and more honest.

## 4. Getting into the "best X tools" articles AI quotes

1. From `cited_domains.csv` filter type `listicle/editorial`; list URLs cited on unbranded `best`/`alternatives` prompts.
2. For each: are you included? position? facts correct? last updated date? author name? is it affiliate-driven (affiliate links/disclosure)?
3. Find the author: byline, author page, LinkedIn, X, the site's contact or "suggest a tool" form. Editors for big media; the author for blogs.
4. Pitch with something useful to them: a correction of outdated facts (theirs about you or the category), a free account for testing, original data, a quote, an exclusive comparison detail. Template in `assets/outreach-templates.md`.
5. Track in a sheet: URL, author, contact, date sent, follow-up date (one follow-up after ~7 days), outcome, date the page changed, did AI answers change after the next rerun.
6. Paid placements and affiliate deals exist; if used, they must be disclosed by the publisher. Never pay for fake reviews.

## 5. Reddit threads and YouTube videos in answers

- List cited `reddit.com/r/.../comments/...` and `youtube.com/watch` URLs and the prompts they appear in.
- Reddit: read the thread. If a question is unanswered or has wrong info, reply transparently from an account that discloses the affiliation ("I work at Acme, so biased, but..."), answer the question first, and follow subreddit rules. No sockpuppets, no vote manipulation; it violates Reddit rules and usually backfires publicly. Better long term: make customers' honest experiences findable (ask happy customers to share where they already hang out), run an AMA where allowed, fix the product issue the thread complains about.
- YouTube: note channel, views, date. Offer the creator an updated demo or correction; create your own videos titled after the buyer question, with chapters and an accurate description and transcript (assistants read titles, descriptions and transcripts).

## 6. Review sites, directories, GitHub

Check and update (log what was wrong):
- G2, Capterra/GetApp/Software Advice, TrustRadius, Trustpilot, Product Hunt, app stores (Apple, Google Play, Chrome Web Store, Shopify, Atlassian, Slack, Salesforce AppExchange), AlternativeTo, SaaSworthy, Crunchbase, LinkedIn company page, Wikipedia/Wikidata (follow their conflict-of-interest rules: propose edits on talk pages, don't edit your own article directly).
- Fields that go stale: pricing and plan names, free tier existence, feature lists, integrations, category, company size, HQ, logo/screenshots, founded date, "alternatives" lists.
- GitHub: README description, topics, website link, latest release, archived/deprecated repos that still rank (add a clear "deprecated, use X" notice), outdated examples.
- Review volume and recency matter on review platforms; ask customers for honest reviews through the platform's own invite flows.

## 7. Tracing incorrect claims to the source

For each confirmed wrong claim from branded scoring (phase 3):
1. Look at the answer's `citations` and `sources`; open each and search for the claim (or the wrong number).
2. If not there, search the exact wrong phrase/number: `"Acme" "$29/month"`, including `site:` searches on review sites, your own old pages, archived pages, PDFs, changelogs, press releases, partner sites.
3. Check your own site first: old pricing pages, blog posts announcing old plans, cached help docs, `/v1/` docs, localized pages not updated.
4. Classify: own page (fix now), third party (request correction, phase 7), no source found (likely model prior from old training data: publish clear, dated, crawlable correct info and reinforce it on several high-trust third-party pages; it can take model updates to change).
5. Record: claim, engines, source URL, owner, action, status, rerun result.

## 8. Entity confusion

Signs: AI merges you with a company with a similar name, a former product name, a different product in another country, or a namesake open-source project. Fixes:
- One consistent description everywhere (phase 7), stating clearly what you are and are not.
- Organization schema with `sameAs` links to your official profiles; a clear About page with legal name, founding year, HQ, founders.
- Disambiguation sentences where confusion happens ("Acme (the invoicing software, not Acme Corp the hardware maker)").
- Add the confusable names to `confusable_entities` so scoring flags them on every run.

## 9. Running `cited_domains.py`

```bash
python3 scripts/cited_domains.py --run runs/baseline.jsonl --config brand.json \
   --scores scores/baseline/answers.jsonl --out scores/baseline/domains.csv --top-urls 3
python3 scripts/cited_domains.py --dry-run
```

Outputs: domains ranked with answer/prompt/engine counts, type, share of citations, top URLs; plus `*_own_cited_not_recommended.csv` (your pages cited in answers that didn't recommend you: priority content fixes) and `*_urls.csv` (every unique URL with counts).
