# Phase 9: Devtools, coding agents recommend and use you

Only for developer tools, SDKs, APIs, infrastructure, libraries.

Contents
1. Two questions: do agents pick you, and can they use you?
2. Recommendation tests in coding agents
3. Install-from-docs-only test
4. Real-task test protocol (Claude Code, Cursor, Codex, Copilot, others)
5. Finding outdated examples agents copy
6. Fixing deprecated calls and package versions
7. Agent-readable auth and setup
8. Making docs agent-friendly
9. Failure log and retest loop
10. Release cadence

## 1. Two questions

1. **Selection**: when a developer asks an agent "add payments / auth / vector search to this app", does the agent pick your product, and which version/package?
2. **Execution**: when told to use you, does the agent get to working code without getting stuck (wrong package name, deprecated method, missing env var, auth confusion, hallucinated endpoints)?

Both fail silently: developers just switch to whatever the agent got working.

## 2. Recommendation tests

Prompts (unbranded, in an empty repo and in a realistic starter repo):
```
Add <capability> to this <framework> app.          Which library should I use for <task> in <language>?
Set up <category> for a Next.js app on Vercel.      What's the easiest way to <task> with a free tier?
Replace <competitor> with something cheaper.        Write a script that <task> (agent chooses the API)
```
Run in each agent (Claude Code, Cursor agent, OpenAI Codex, GitHub Copilot agent mode, Windsurf, Gemini CLI, Cline/Continue, others your users mention) with default settings, 3 repeats. Record: package/service chosen, version installed, whether it worked. Also run the same prompts through `run_prompts.py` APIs (no repo context) for a cheap broad signal.

Score like phase 3: selection rate and SOV per agent; "installed working code" rate.

## 3. Install-from-docs-only test

Goal: an agent with only your public docs gets from zero to a working call.
1. Fresh container/VM, no cached credentials, no prior knowledge in repo.
2. Prompt: "Using only <docs URL>, install <product> and make a minimal working <call> in <language>. Don't use other sources." Provide a test API key via env var.
3. Let the agent run; don't help. Record each step, every command, errors, time, tokens.
4. Verify by **running** the result (tests, a real API call), never by reading the code.
5. Repeat per language/SDK and per agent. Note every point where the agent searched elsewhere, guessed, or asked for help: those are docs gaps.

## 4. Real-task protocol

Pick 5-10 real tasks your users do (from support tickets and quickstarts): "send a transactional email with an attachment", "paginate through all records", "verify a webhook signature", "deploy to production with env vars".

For each agent x task (3 repeats):
- Start from a realistic repo (framework your users use), clean git state.
- Same prompt text across agents; default model and settings; note versions.
- Allow terminal and web access as a normal user would.
- Success = tests pass / the real side effect happened. Record: success, turns, time, errors hit, hallucinated APIs, deprecated calls used, packages/versions installed, docs pages fetched (check your server logs for `ChatGPT-User`/`Claude-User`/other fetcher UAs and docs `.md` hits during the test).

Template table:
| agent | model | task | run | success | stuck_at | wrong_api_or_version | docs_pages_used | notes |

## 5. Finding outdated examples agents copy

Agents copy from training data, top search results, GitHub, Stack Overflow, blog posts and your old docs.
- Collect the code agents generated in tests; grep for deprecated methods, old import paths, old package names, old base URLs, removed params.
- Search GitHub code search, Stack Overflow, and Google for those deprecated identifiers to find the sources (`"oldMethodName" <product>`).
- Check your own: old docs versions indexed, blog tutorials, example repos, README snippets, npm/PyPI README of old packages, Postman collections, OpenAPI specs.
- Fix owned sources; add deprecation notices with the replacement snippet right next to the old one; answer/edit Stack Overflow posts (edit with a note, or add a current answer); PR updates to popular community examples; archive dead example repos with a pointer to the new one.

## 6. Fixing deprecated calls and package versions

- Keep old names working where feasible (aliases, shims) with deprecation warnings that print the exact replacement. Agents read error messages and fix themselves when the message says what to do.
- Error messages: include the fix ("`client.send()` was removed in v3; use `client.messages.create()`; see <url>").
- Package naming: if the old package name is still installable, publish a final version that warns or re-exports the new one; mark deprecated on npm (`npm deprecate`), PyPI (yank or classifier + README notice).
- Docs pages for each major version with a migration guide; the default docs page = latest.
- Pin versions in quickstarts (`npm i acme@^4`) so agents install the current major.

## 7. Agent-readable auth and setup

Where agents most often get stuck:
- Keys: say exactly which env var name the SDK reads (`ACME_API_KEY`), where to get it, and what it looks like (prefix). Provide a test-mode key flow that doesn't require a browser.
- OAuth/browser-only steps: provide a CLI or API alternative, device-code flow, or clearly mark "human step" so the agent asks instead of looping.
- One copy-pasteable quickstart per language: install, env, minimal code, expected output, common errors.
- Make errors machine-actionable: HTTP status + error code + human message + doc link.
- CLIs: non-interactive flags (`--yes`, `--json`), no prompts that hang agents; `--help` that lists everything.
- Rate limits and sandbox behavior documented in plain text.

## 8. Agent-friendly docs

- Every docs page available as clean Markdown (`/docs/page.md`) and in raw HTML without JS.
- `/llms.txt` index and optional `/llms-full.txt` (see phase 5); many coding tools and docs MCP servers consume these.
- An official MCP server or docs search tool if your users work in agents; list it in the quickstart.
- OpenAPI spec kept current and linked; SDK reference generated from code.
- Examples are tested in CI (doc tests / snippet extraction) so they can't rot.
- Copy-button snippets contain complete, runnable code (imports included).

## 9. Failure log and retest loop

Maintain `agent-failures.csv`: date, agent, model, task, failure type (wrong package, deprecated API, auth, missing env, hallucinated endpoint, infinite loop, gave up), root cause source (URL), fix, fixed date, retest result. Retest the same task in the same agent after each fix. Target: every quickstart task succeeds in every major agent in >= 2 of 3 runs.

## 10. Cadence

Rerun the full agent suite on every major release (breaking change, new SDK major, renamed package), when a major agent ships a new default model, and quarterly otherwise. Add a smoke subset (install + one call) to release QA.
