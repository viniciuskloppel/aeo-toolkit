# Phase 7: Third-party sites, entity consistency and outreach

Contents
1. Canonical company description
2. Where to make it consistent
3. Convincing third-party sites to correct info
4. Outreach workflow and tracking
5. Listicle inclusion pitches
6. Reviews and communities: what's allowed

Email templates: `assets/outreach-templates.md`. All outreach is drafted for the owner's approval before sending.

## 1. Canonical company description

Write one source-of-truth block and reuse it verbatim (adapting only length):

```
Short (1 sentence): Acme is invoicing software for freelancers and small agencies in Europe and Latin America.
Medium (50 words): + main use cases, key differentiator, pricing model ("free plan, paid from $12/month"), HQ, founded year.
Long (150 words): + integrations, notable customers, compliance, what it is NOT (disambiguation).
Facts: legal name, brand name(s), former names, founded, HQ city/country, founders/CEO, category, pricing summary, official URLs.
```

Consistency matters because assistants reconcile facts across sources; contradictions (three founding years, two categories) lower confidence and cause wrong or hedged answers.

## 2. Where to make it consistent

Owned: homepage meta description, About page, footer, Organization schema (`name`, `legalName`, `url`, `logo`, `foundingDate`, `sameAs` list), press kit, docs intro, app stores, GitHub org profile, social bios (LinkedIn, X, YouTube, Instagram), job posts boilerplate.

Third-party (claim/verify ownership where possible): G2, Capterra/GetApp/Software Advice (Gartner Digital Markets vendor portal), TrustRadius, Trustpilot, Product Hunt, Crunchbase, PitchBook (request update), LinkedIn company page, Wikidata (any user can edit with sources; follow notability and COI rules), Wikipedia (COI: propose on Talk page with sources), AlternativeTo, SaaS directories, marketplace listings (Shopify, Atlassian, HubSpot, Salesforce, Zapier), partner pages, investor portfolio pages, conference speaker bios, Google Business Profile, Bing Places, Apple Business Connect, Clearbit-style data providers.

Track in a sheet: platform, URL, owner login exists (y/n), last checked, fields wrong, fixed date.

## 3. Convincing third-party sites to correct info

What works:
- **Be specific**: quote the wrong sentence, give the correct fact, link to a primary source (your pricing page, changelog, press release, registry).
- **Make it easy**: give replacement text they can paste. Offer a screenshot.
- **Give them a reason**: their readers get accurate info; their article stays current (many "best X" articles are monetized and benefit from freshness); offer updated screenshots, a demo account, or a quote.
- **Right person**: author byline first, then editor, then the site's corrections/contact address. Review platforms: vendor portal or support ticket, not the reviewer.
- **One follow-up** after about a week. Don't spam; don't threaten unless there's an actual legal issue (escalate to legal, not marketing).
- For defamatory or seriously false claims, platforms have formal correction/legal processes; route through counsel.

What to correct first: pages that appear in citations (phase 4) for prompts with business value, then high-authority pages (Wikipedia, G2, major media), then the long tail.

## 4. Outreach workflow and tracking

| Column | Example |
|---|---|
| target_url | https://blog.example.com/best-invoicing-tools |
| cited_in_prompts | best-1, alt-3 (ChatGPT, Perplexity) |
| issue | Not listed / wrong price $29 (is $12) / outdated feature |
| contact | Jane Doe, jane@ (byline), editor@ |
| ask | Add Acme / correct price / update screenshot |
| template | correction / inclusion / data-pitch |
| sent / follow_up / outcome | 2026-01-10 / 2026-01-17 / updated 2026-01-20 |
| verified_in_rerun | yes, cited in 3/12 answers in Feb run |

Measure outreach by downstream effect: did the page change, and did AI answers change in the next rerun?

## 5. Listicle inclusion pitches

Include: who you are (one line), why their readers care (fit to their article's audience), one concrete differentiator with evidence, pricing, and an offer (trial account, data, quote). Keep it under 150 words. Never ask to remove competitors. If the site sells placements, any paid inclusion must be disclosed by them; evaluate it like advertising.

## 6. Reviews and communities: what's allowed

Allowed and effective: inviting real customers to review via the platform's own flow, replying publicly to reviews (especially negative ones, with fixes), disclosed employee participation in communities, AMAs where subreddit rules permit, supporting creators with access and accurate info.

Not allowed (and risky): fake or incentivized-without-disclosure reviews (the US FTC rule on fake reviews, 16 CFR Part 465, effective October 2024, and platform policies prohibit them), sockpuppet accounts, vote manipulation, paying for undisclosed promotional posts, mass-posting links. These violate platform rules, can get listings removed, and leave a public trail that assistants may later repeat.
