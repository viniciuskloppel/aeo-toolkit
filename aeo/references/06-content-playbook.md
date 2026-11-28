# Phase 6: Content fixes on owned pages

Contents
1. Pages built around buyer questions
2. Honest competitor comparisons and alternatives pages
3. Original benchmarks and research
4. Updating outdated prices, features, integrations
5. Fixing pages AI cites without recommending you
6. Docs and changelogs
7. Writing rules for retrievable content
8. Shipping checklist

## 1. Pages built around buyer questions

Map every no-winner and losing prompt cluster (phase 3) to one page. One page can serve a cluster of near-identical questions.

Page pattern:
1. **H1 = the question in buyer words** (or a close title: "Best time tracker for small agencies (2026)").
2. **First 2-3 sentences answer it directly**, including a recommendation by situation: "For agencies under 20 people that bill hourly, Acme is the simplest option because X. If you need Y, choose Beta."
3. A short comparison table of the realistic options (including competitors) with concrete attributes: price, limits, key integrations, best-for.
4. Sections for sub-questions (H2s phrased as questions buyers ask next: "How much does it cost?", "Does it work with Xero?").
5. Evidence: numbers, screenshots, customer quotes with names, methodology.
6. FAQ block with the long-tail variants (use the plain-language and jargon versions).
7. "Last updated" date and author with relevant expertise.

Use the exact constraints buyers mention (team size, budget, country, integration). Generic "ultimate guide" pages lose to specific answers.

## 2. Honest competitor comparisons

Assistants cite comparison pages heavily, and buyers ask "X vs Y" constantly. Make them trustworthy:
- `/compare/acme-vs-beta` and `/alternatives/beta` pages for each top competitor from the SOV table.
- State where the competitor is better. "Choose Beta if you need on-prem hosting" makes the rest credible, and assistants tend to repeat balanced statements.
- Same attributes for both sides, in a table, with prices and dates. Link to the competitor's pricing page as the source.
- No disparaging or unverifiable claims (legal risk too). Update within days when a competitor changes pricing.
- "Alternatives to Beta" pages should list several real alternatives, not just you.

## 3. Original benchmarks and research

Unique data is the strongest reason for others (and AI) to cite you.
- Benchmarks: performance, cost, accuracy tests with published methodology, scripts and raw data (GitHub repo), versions and dates. Invite reproduction.
- Surveys/reports: sample size, dates, questions, demographics. Publish key numbers as quotable sentences and an HTML table, not only in a PDF or image.
- Aggregated anonymized product data ("median invoice payment time across 40k invoices").
- Give it a stable URL, a clear title with the finding, a summary at the top, and pitch it to the listicle authors and journalists from phase 4.
- Never fabricate or cherry-pick; disclose who funded it.

## 4. Updating outdated prices, features and integrations

1. Inventory: crawl the site (Screaming Frog custom search) for every price string, plan name, limit, integration name, and year mention ("2023", "2024").
2. Compare with the fact sheet in the brand config. Fix all copies: pricing page, plan pages, FAQs, blog posts, docs, help center, localized pages, PDFs, images, structured data, app-store listings.
3. Old announcement posts: add a dated note at the top ("Pricing changed in March 2026, see current pricing") rather than silently editing history.
4. Integrations: one page per major integration with what it does, setup steps, plan availability; remove discontinued integrations.
5. Re-run branded accuracy prompts after the next crawl window (days to weeks for search-grounded answers; model-internal knowledge updates only with new model versions).

## 5. Fixing pages AI cites without recommending you

From `cited_domains.py` `*_own_cited_not_recommended.csv`: these pages supply facts but don't convert into a recommendation. Common causes and fixes:
- The page is a neutral explainer ("What is reverse ETL?") that never says who it's for or why choose you -> add a "When Acme is the right choice" section with concrete situations, and a comparison table.
- The positioning is vague ("all-in-one platform") -> state category, audience, and differentiator plainly in the first paragraph.
- Proof is missing -> add specific numbers, customer examples, third-party ratings with links.
- The page answers a different intent than the prompt -> create the dedicated page (section 1) and link it.
- Competitors are mentioned more prominently than you on your own page (e.g., integration guides) -> rebalance.

## 6. Docs and changelogs

- Public changelog with dated entries and plain-language titles ("Added Xero integration", "Free plan now includes 3 users"). Assistants use it to answer "does X support Y yet?".
- Docs: current version first, clear "deprecated" banners, version selectors that don't hide current content behind JS, last-updated dates.
- Help center articles for every capability question from phase 1 ("Does Acme support SSO?" -> an article titled exactly that, with plan availability).
- Status of features in beta/roadmap stated explicitly, so AI doesn't present them as available (or missing).

## 7. Writing rules for retrievable content

Assistants retrieve passages, not whole pages. Make each passage stand alone:
- One idea per paragraph; repeat the subject ("Acme's Pro plan costs $49/month") instead of pronouns ("It costs...").
- Put entity + attribute + value in the same sentence.
- Use the words buyers use (phase 1), and include the jargon term once with a plain explanation.
- Tables for comparisons, lists for steps, headings as questions.
- Avoid unverifiable superlatives ("the best"); use qualified claims with evidence ("rated 4.8/5 on G2 from 1,200 reviews, Nov 2026").
- No hidden text, no keyword stuffing, no content shown only to bots.

## 8. Shipping checklist (per page)

- [ ] Maps to named prompt IDs/clusters from the matrix.
- [ ] Direct answer in first 2-3 sentences; situation-specific recommendation.
- [ ] Facts match the fact sheet; dated; sources linked.
- [ ] Renders without JS; indexable; self-canonical; in sitemap; internal links from relevant pages.
- [ ] Reviewed by product/legal for comparison claims.
- [ ] Submitted via IndexNow/Search Console after publishing.
- [ ] Added to the rerun watch list with the prompts it targets.
