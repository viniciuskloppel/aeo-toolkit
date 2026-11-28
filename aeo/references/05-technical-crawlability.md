# Phase 5: Technical crawlability for AI bots

Contents
1. The three kinds of AI bots (and what blocking each costs)
2. AI crawler and user-agent list (with official docs)
3. robots.txt: audit and example policies
4. CDN/WAF: Cloudflare and others
5. Content must work without JavaScript
6. Server logs: AI bot activity
7. Indexing, canonicals, dead URLs
8. Pricing and feature limits crawler-readable
9. llms.txt and Markdown docs
10. Running the scripts

Facts in this file were checked against the linked official pages in November 2026. Bot lists change; re-check the docs links before advising a client.

## 1. Three kinds of AI bots

| Kind | Purpose | Blocking it means |
|---|---|---|
| **Search/index** crawler | Builds the index an assistant searches at answer time (OAI-SearchBot, Claude-SearchBot, PerplexityBot, Googlebot, Bingbot, Applebot) | You disappear from (or are only linked in) that assistant's search answers. Usually the worst thing to block for AEO. |
| **User-triggered fetcher** | Fetches a page live because a user asked (ChatGPT-User, Claude-User, Perplexity-User, Meta-ExternalFetcher) | The assistant can't read your page when a user pastes or requests it. Several of these say robots.txt may not apply to user-initiated fetches. |
| **Training** crawler / control token | Collects content for model training (GPTBot, ClaudeBot, Google-Extended, Applebot-Extended, CCBot, Meta-ExternalAgent) | Future models may know less about you. It does not remove you from live search answers. A business decision, not a technical fix. |

Default AEO recommendation: **allow all search and user-triggered bots**. Training bots are the owner's call (content licensing vs being known by future models); document the decision.

## 2. AI crawler and user-agent list

Machine-readable copy used by the scripts: `assets/ai-bots.json`.

| Operator | robots.txt token | Kind | Notes | Official doc |
|---|---|---|---|---|
| OpenAI | `OAI-SearchBot` | search | ChatGPT search results. IPs: openai.com/searchbot.json | https://platform.openai.com/docs/bots |
| OpenAI | `ChatGPT-User` | user | User actions in ChatGPT/GPTs; robots.txt may not apply; not used for search inclusion. IPs: openai.com/chatgpt-user.json | same |
| OpenAI | `GPTBot` | training | IPs: openai.com/gptbot.json | same |
| OpenAI | `OAI-AdsBot` | ads | Visits landing pages submitted as ChatGPT ads | same |
| Anthropic | `Claude-SearchBot` | search | Search result quality | https://support.claude.com/en/articles/8896518 |
| Anthropic | `Claude-User` | user | User-initiated fetches in Claude | same |
| Anthropic | `ClaudeBot` | training | Supports `Crawl-delay`; IP blocking discouraged by Anthropic | same |
| Perplexity | `PerplexityBot` | search | IPs: perplexity.ai/perplexitybot.json; WAF guide on the doc page | https://docs.perplexity.ai/guides/bots |
| Perplexity | `Perplexity-User` | user | Generally ignores robots.txt (user-requested). IPs: perplexity.ai/perplexity-user.json | same |
| Google | `Googlebot` | search | Google Search incl. AI Overviews/AI Mode. Never block for AEO | https://developers.google.com/search/docs/crawling-indexing/google-common-crawlers |
| Google | `Google-Extended` | training/control token | No own UA string; controls use of content for Gemini models. Doesn't affect Search | same |
| Google | `Google-CloudVertexBot` | site-owner requested | Crawls for Vertex AI Agents the site owner set up | same |
| Microsoft | `bingbot` | search | Bing index grounds Copilot and other partners | https://www.bing.com/webmasters/help/which-crawlers-does-bing-use-8c184ec0 |
| Apple | `Applebot` | search | Siri, Spotlight, Safari suggestions | https://support.apple.com/en-us/119829 |
| Apple | `Applebot-Extended` | training/control token | Controls use for Apple foundation model training | same |
| Meta | `meta-webindexer` | search | Meta AI search citations | https://developers.facebook.com/docs/sharing/webmasters/web-crawlers/ |
| Meta | `meta-externalagent` | training/indexing | | same |
| Meta | `meta-externalfetcher` | user | May bypass robots.txt | same |
| Mistral | `MistralAI-User`, `MistralAI-Index`, `MistralAI-Training` | user / index / training | Le Chat | https://docs.mistral.ai/robots |
| DuckDuckGo | `DuckAssistBot` | search/answers | DuckAssist answers | https://duckduckgo.com/duckduckgo-help-pages/results/duckassistbot |
| Amazon | `Amazonbot` | search/assistant | Alexa and other Amazon services | https://developer.amazon.com/amazonbot |
| Common Crawl | `CCBot` | dataset (used for training by many) | | https://commoncrawl.org/ccbot |
| (policy token) | `__usage_ai-training` | training preference for all cooperating operators | IETF draft; Anthropic began honoring it Oct 30 2026; Microsoft from Feb 1 2027; Google "early 2027". `User-Agent: *` does **not** match it | https://datatracker.ietf.org/doc/html/draft-kelley-aipref-training-preference-signal-01 |

Others often seen in logs without an official doc we could verify: `Bytespider` (ByteDance), `cohere-ai`, `YouBot`, `Timpibot`, `Diffbot`. Treat unverified UAs as possibly spoofed.

Spoofing: anyone can send any user agent. Verify important bots by published IP ranges (OpenAI, Perplexity JSON files above) or reverse DNS (Google: `*.googlebot.com`/`*.google.com`; Bing: `*.search.msn.com`; Apple: `*.applebot.apple.com`).

## 3. robots.txt

Audit steps:
1. Fetch `https://<host>/robots.txt` for **every** subdomain that serves content (www, docs, blog, help, app marketing pages). Each host has its own file.
2. Check the HTTP status: 200 OK; 4xx = treated as allow-all by most crawlers; 5xx = many crawlers stop crawling entirely. A WAF challenge page served at /robots.txt is a common silent failure.
3. Look for `User-agent: *` + `Disallow: /` (blocks everyone not named), legacy blanket AI blocks copied from 2023 templates, and blocks on `/pricing`, `/docs`, `/compare`, `/blog`.
4. Remember precedence: a crawler uses the **most specific group** that names it; it ignores `*` if its own group exists. So a `User-agent: GPTBot` group with `Allow: /` doesn't help OAI-SearchBot.
5. Run `scripts/check_crawlability.py --site https://example.com` to get an allow/deny table for every bot in `assets/ai-bots.json`.

Example: visibility-first (allow search and user bots, opt out of training):

```
# Search and user-triggered AI agents: allowed (no group needed, but explicit is clearer)
User-agent: OAI-SearchBot
User-agent: ChatGPT-User
User-agent: Claude-SearchBot
User-agent: Claude-User
User-agent: PerplexityBot
User-agent: Perplexity-User
Allow: /

# Training opt-out (business decision)
User-agent: GPTBot
User-agent: ClaudeBot
User-agent: Google-Extended
User-agent: Applebot-Extended
User-agent: CCBot
User-agent: meta-externalagent
Disallow: /

# Shared training preference signal for cooperating operators
User-Agent: __usage_ai-training
Disallow: /

User-agent: *
Disallow: /app/
Disallow: /admin/

Sitemap: https://example.com/sitemap.xml
```

Example: allow everything (maximize presence in current and future models):

```
User-agent: *
Disallow: /app/
Sitemap: https://example.com/sitemap.xml
```

More variants: `assets/robots-txt-examples.txt`. Changes take up to ~24h to be picked up (OpenAI and Perplexity both document ~24h).

## 4. CDN/WAF: Cloudflare and others

robots.txt can say "allow" while the CDN returns 403 or a JS challenge. Check both.

**Cloudflare** (docs: https://developers.cloudflare.com/ai-crawl-control/ and https://developers.cloudflare.com/bots/additional-configurations/block-ai-bots/):
- **Security > Settings > AI Crawler and Agent access policies**: separate actions for *Search*, *Agent* and *Training* behaviors (Allow / Block / Block on pages with ads; Training also has Disallow). For AEO, Search and Agent should normally be Allow.
- **Bot Preference Sync**: writes managed directives (and Content Signals) into your robots.txt from those policies, prepended to your own file. Check the served robots.txt after changes; it may differ from the one in your repo.
- **AI Crawl Control**: per-crawler Allow/Block, request counts, robots.txt violations; blocks are implemented as a WAF custom rule. Pay per crawl (where enabled) can return 402 to crawlers.
- **Bot Fight Mode / Super Bot Fight Mode**: can challenge verified AI bots, and Bot Fight Mode can't be bypassed with WAF skip rules (per Perplexity's WAF guide). If AI bots get challenged, use Super Bot Fight Mode settings or turn off Bot Fight Mode.
- **Content Signals** in robots.txt: `search`, `ai-input`, `ai-train` yes/no preferences (Cloudflare convention; honoring is voluntary).
- Security Events / Analytics: filter by user agent or verified bot category to see blocks and challenges.

**Other CDNs/WAFs** (Akamai, Fastly, AWS WAF, Vercel, Netlify, Sucuri, Wordfence): look for bot management rules, "block AI bots" toggles, rate limits and geo-blocks. Allow verified bots by UA **and** IP range (Perplexity's doc has AWS WAF and Cloudflare recipes).

Test from outside: `curl -s -o /dev/null -w "%{http_code}\n" -A "<bot UA>" https://example.com/pricing`. A 200 from your laptop doesn't prove the bot gets 200 (IP reputation differs); logs (section 6) are the real proof.

## 5. Content must work without JavaScript

Many AI crawlers and fetchers don't execute JavaScript, or do it with tight time budgets. If key text appears only after client-side rendering, they see an empty shell.

Checks:
- `curl -s https://example.com/pricing | grep -i "pro plan"`: is the text in the raw HTML?
- `scripts/check_crawlability.py --urls key-urls.txt --expect 'Pro' --expect '$49'` reports visible word count, whether expected strings are present, SPA-shell signals (`<div id="root"></div>`, tiny body text), meta robots `noindex`, canonical, title and H1, and `X-Robots-Tag`.
- Chrome DevTools > Command menu > "Disable JavaScript", reload, read the page.

Fixes: server-side rendering or static generation (Next.js/Nuxt/Astro/Remix SSR/SSG), prerendering for crawlers as a stopgap (same content for bots and users; different content is cloaking). Keep tab/accordion content in the HTML (hidden via CSS is fine), render both monthly and annual prices in the HTML, don't lazy-load main text on scroll, don't put essential facts only in images, canvas, iframes, or PDFs. Cookie/consent walls and geo-redirects must not replace content for bots.

## 6. Server logs: AI bot activity

Logs prove whether bots reach you and what they get.

Quick greps (nginx/Apache combined format):
```bash
# hits per AI bot
grep -Eio "GPTBot|OAI-SearchBot|ChatGPT-User|ClaudeBot|Claude-User|Claude-SearchBot|PerplexityBot|Perplexity-User|Google-Extended|Googlebot|bingbot|Applebot|meta-externalagent|meta-externalfetcher|meta-webindexer|MistralAI-[A-Za-z]+|DuckAssistBot|Amazonbot|CCBot|Bytespider" access.log | sort | uniq -c | sort -rn
# errors served to AI bots
grep -Ei "GPTBot|OAI-SearchBot|ChatGPT-User|Claude|Perplexity" access.log | awk '$9 >= 400 {print $9, $7}' | sort | uniq -c | sort -rn | head -50
# which pages ChatGPT users fetch live (demand signal!)
grep "ChatGPT-User" access.log | awk '{print $7}' | sort | uniq -c | sort -rn | head
```

Or: `python3 scripts/parse_ai_bot_logs.py --log access.log* --out bot-hits.csv` (handles .gz, groups by bot/kind/status/path/day, flags 4xx/5xx, optional IP-range verification with `--verify-ips`).

What to look for: bots never seen (blocked upstream or never discovered), high 403/429/503 shares (WAF or rate limits), bots only hitting robots.txt (they're disallowed), redirect loops, user-fetcher hits on pages you didn't expect (what people ask assistants about), and crawl gaps on new/updated pages. Where to get logs: origin server, load balancer, CDN log export (Cloudflare Logpush, Fastly logging, CloudFront logs), Vercel/Netlify log drains.

## 7. Indexing, canonicals, dead URLs

- **Google Search Console**: Page indexing report (why pages aren't indexed), URL Inspection (live test shows rendered HTML), Sitemaps. AI Overviews rely on Google's index.
- **Bing Webmaster Tools**: same checks for Bing, which grounds Copilot and is used by other AI products. Submit sitemaps; use IndexNow (https://www.indexnow.org) to push updated URLs.
- Canonicals: every key page self-canonical or pointing to the right version; no canonicals to 404s, redirects, or the homepage; one canonical per page; consistent across http/https/www/trailing slash.
- Dead URLs: crawl with Screaming Frog or similar; fix internal links to 404s; 301 old pricing/feature URLs to current ones (old URLs cited by AI keep getting fetched; check `parse_ai_bot_logs.py` 404 list).
- Redirect chains: max one hop. `noindex` and `X-Robots-Tag` only where intended.
- Sitemaps with accurate `lastmod` (update only on real changes); hreflang for localized pages.

## 8. Pricing and feature limits crawler-readable

AI gives wrong prices mostly because the real ones are hard to read. On pricing/plan pages:
- Every plan's name, price, currency, billing period and key limits as **plain HTML text**, ideally also an HTML `<table>` comparing plans.
- Both monthly and annual prices present in HTML (not swapped by JS toggle only).
- Limits in numbers ("up to 5 users", "10,000 API calls/month"), not "generous limits".
- A visible "Prices updated: <date>" line; local currency pages for key markets.
- Optional structured data (schema.org `Product`/`Offer` or `SoftwareApplication` with `offers`) that matches the visible text exactly.
- A plain FAQ with "Is there a free plan?", "What happens when I exceed X?".
- Feature availability per plan as text, not checkmark icons only (icons need accessible text).

## 9. llms.txt and Markdown docs

`llms.txt` (proposal: https://llmstxt.org) is a Markdown file at `/llms.txt` listing your most important pages with one-line descriptions, optionally with `/llms-full.txt` containing full text. Major answer engines haven't confirmed using it for ranking or retrieval, so treat it as low-cost and mainly useful for coding agents and docs tools. Also serve Markdown versions of docs pages (e.g. `page.md`), which many docs platforms and coding agents use. Template: `assets/llms-txt-template.md`.

## 10. Running the scripts

```bash
python3 scripts/check_crawlability.py --site https://example.com \
   --urls key-urls.txt --expect 'Pro plan' --out crawl-report.json
python3 scripts/check_crawlability.py --dry-run          # sample robots.txt + HTML in assets/sample/
python3 scripts/parse_ai_bot_logs.py --log /var/log/nginx/access.log* --out bot-hits.csv
python3 scripts/parse_ai_bot_logs.py --dry-run
```
