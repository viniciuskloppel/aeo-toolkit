# Phase 8: AI referrals, analytics and prioritization

Contents
1. What can and can't be measured
2. AI referrer list and regex
3. GA4 setup
4. PostHog setup
5. Server-side and CRM attribution
6. Prioritizing gaps that cost customers
7. Write, review, ship

## 1. What can and can't be measured

- **Measurable**: clicks from assistant answers that carry a referrer or UTM (ChatGPT, Perplexity, Gemini, Claude, Copilot web apps mostly send a referrer), and what those visitors do (signup, demo, purchase).
- **Partly measurable**: Google AI Overviews / AI Mode clicks arrive as Google organic and are counted inside Search Console web search totals; you can't isolate them reliably.
- **Not directly measurable**: answers read without a click, mobile apps that strip referrers (arrive as Direct), people who later search your brand on Google. Treat referral counts as a **floor**.
- Compensate with: self-reported attribution ("How did you hear about us?" with an "AI assistant (ChatGPT, Perplexity...)" option and a free-text field), branded search trend in Search Console, and sales-call mentions ("I asked ChatGPT").

ChatGPT has added `utm_source=chatgpt.com` to many links it shows (OpenAI's publisher FAQ said so as of an October 2026 archive; independent tests in November 2026 saw it on most but not all links). Segment on referrer host **or** that UTM, and expect leakage to Direct.

## 2. AI referrer list and regex

Hosts commonly seen as referrers (verify in your own data; add regional assistants you find):

```
chatgpt.com, chat.openai.com, perplexity.ai, www.perplexity.ai, gemini.google.com, bard.google.com,
claude.ai, copilot.microsoft.com, copilot.cloud.microsoft, m365.cloud.microsoft, edgeservices.bing.com,
meta.ai, www.meta.ai, grok.com, chat.mistral.ai, chat.deepseek.com, you.com, poe.com, phind.com,
duckduckgo.com (DuckAssist is not separable), android-app://com.openai.chatgpt
```

Regex (RE2/JS compatible; GA4 "matches regex" needs the whole value to match, hence the `.*`):

```
.*(chatgpt\.com|chat\.openai\.com|perplexity\.ai|gemini\.google\.com|bard\.google\.com|claude\.ai|copilot\.microsoft\.com|copilot\.cloud\.microsoft|m365\.cloud\.microsoft|edgeservices\.bing\.com|meta\.ai|grok\.com|chat\.mistral\.ai|chat\.deepseek\.com|you\.com|poe\.com|phind\.com|com\.openai\.chatgpt).*
```

Keep the list in one place (this file or `assets/brand-config.example.json` `ai_referrers`) and update it each cycle.

## 3. GA4 setup

1. **Custom channel group**: Admin > Data display > Channel groups > Create new channel group (copy of Default). Add channel "AI Assistants" with condition *Session source* matches regex (the regex above) **OR** *Session source* exactly matches `chatgpt.com` (UTM case). **Move it above "Referral"** (channels evaluate top-down). Applies to historical data in reports.
2. **Exploration**: Free form, dimensions Session source / Landing page + query string, metrics Sessions, Engaged sessions, Key events, filtered by the AI channel. Landing pages tell you which pages assistants send people to.
3. **Key events**: mark signup, demo request, trial start, purchase as key events so you can compute AI-channel conversion rate vs organic.
4. **Looker Studio / BigQuery export** for monthly trend by assistant: in BigQuery, `collected_traffic_source.manual_source` and `traffic_source.source`, or regex on `page_referrer` in `event_params`.

Example BigQuery (GA4 export):
```sql
SELECT
  REGEXP_EXTRACT((SELECT value.string_value FROM UNNEST(event_params) WHERE key='page_referrer'),
                 r'https?://([^/]+)') AS ref_host,
  COUNT(DISTINCT CONCAT(user_pseudo_id, CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key='ga_session_id') AS STRING))) AS sessions
FROM `project.analytics_XXXX.events_*`
WHERE _TABLE_SUFFIX BETWEEN '20260101' AND '20260131'
  AND event_name = 'session_start'
  AND REGEXP_CONTAINS((SELECT value.string_value FROM UNNEST(event_params) WHERE key='page_referrer'),
                      r'chatgpt\.com|perplexity\.ai|gemini\.google\.com|claude\.ai|copilot\.microsoft\.com|meta\.ai|grok\.com')
GROUP BY ref_host ORDER BY sessions DESC;
```

## 4. PostHog setup

PostHog captures `$referrer` and `$referring_domain` on pageviews and keeps `$initial_referring_domain` on the person.

- **Cohort/insight filter**: `$initial_referring_domain` matches regex `(chatgpt\.com|perplexity\.ai|gemini\.google\.com|claude\.ai|copilot\.microsoft\.com|meta\.ai|grok\.com)`.
- **Funnel**: pageview (AI referrer) -> signup -> activation, broken down by `$referring_domain`.
- **SQL (HogQL)**:
```sql
SELECT properties.$referring_domain AS ref, count() AS pageviews, count(DISTINCT person_id) AS people
FROM events
WHERE event = '$pageview'
  AND match(properties.$referring_domain, 'chatgpt\\.com|perplexity\\.ai|gemini\\.google\\.com|claude\\.ai|copilot|meta\\.ai|grok\\.com')
  AND timestamp > now() - INTERVAL 30 DAY
GROUP BY ref ORDER BY pageviews DESC
```
- Also capture `utm_source` (PostHog does by default) for the `chatgpt.com` UTM case.

## 5. Server-side and CRM attribution

- Log the `Referer` header and landing URL at signup; store `first_touch_source` on the user/account record; push to CRM (HubSpot/Salesforce field "Original source detail").
- Add the "How did you hear about us?" field to demo and signup forms with an AI-assistant option; review free text monthly.
- Ask sales to tag calls where the prospect mentions an AI assistant; pull quotes for the report.
- Compute per period: AI sessions, AI signups, AI demos, AI-sourced pipeline/revenue, conversion rate vs organic.

## 6. Prioritizing gaps that cost customers

Score every backlog item (prompt cluster gap, wrong claim, technical issue, outreach target):

```
priority = (intent_value x demand x gap x engine_weight x confidence) / effort

intent_value : pricing/alternatives/vs/best_constrained = 3, best = 2, how_to = 1, branded accuracy error on price/core feature = 3
demand       : 1-3 from evidence (sales-call frequency, ticket volume, search volume, user-fetcher log hits, AI referral landing pages)
gap          : 1 = we're mentioned but not recommended; 2 = competitor recommended, we're mentioned; 3 = competitor recommended, we're absent; 3 = wrong fact about us
engine_weight: share of your AI referrals (or your buyers' usage) coming from the engines where the gap exists, 0-1
confidence   : 0.5 (single run / small n) to 1 (consistent across repeats and engines)
effort       : 1 (copy edit) to 5 (new research report, product change)
```

Sort descending; sanity-check the top 10 with sales/support ("would fixing this have changed deals we lost?"). Wrong prices and invented missing features on branded prompts usually jump to the top: they actively lose deals.

## 7. Write, review, ship

For each top item: write the fix (page, correction email, robots/WAF change, docs update) -> review (product for accuracy, legal for comparisons, owner approval for anything external) -> ship -> log the ship date next to the prompt IDs it targets -> rerun those prompts after the expected crawl window (phase 11). Keep a changelog of AEO changes so you can line up score movements with shipped work.
