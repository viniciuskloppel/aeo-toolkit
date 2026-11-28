# Set up a visibility audit

Run the wizard conversationally. Use the host's choice UI if available, or offer the same choices in chat. Reuse answers already given. For an ambiguous “Run AEO”, start with the goal: discovery, branded accuracy, competitor comparison, or a site check. Route a site check directly to phase 5. A request to inspect the offline sample goes directly to the sample.

## Design the run

1. Infer the brand, competitors, audience, language, and market from the project. Ask for the domain or audience if you cannot identify them. Draft buyer questions in the selected language. Keep discovery prompts unbranded. For accuracy use branded questions and verified product facts. For a comparison, distinguish spontaneous recommendations from prompts that name the competitors.
2. Offer the available collection methods below. Explain which assistant experience each measures. Suggest the current harness for a quick check when isolation is available. Surface search availability, model, and target market. Distinguish the market named in a question from the answering session's actual location.
3. Offer a quick check (five questions, one environment, one repeat) or a baseline (propose a question set, environments, and three repeats). Let the user edit those values. For imported data, preview the observed questions, coverage, and missing metadata instead.
4. Show the actual questions, editable defaults, and total answers before collection. Count each localized question once. Identify paid API/search usage, host quota usage, or zero new calls for imports. Offer **Run audit**, **Edit questions**, or **Change setup**. After an edit, update the preview. If the user supplied the exact questions and settings and explicitly authorized execution, proceed without another confirmation.

In a fresh project run directory, save the accepted plan as `plan.json` and the scoring config as `brand.json`. Start from `assets/audit-plan.example.json` and `assets/brand-config.example.json`. Each environment has a distinct provider label, surface, model, and search setting. Use an explicit provider model for APIs and record unknown settings as unknown for imports. Use `python3 <skill>/scripts/audit_plan.py plan.json` for stable prompt IDs and the exact count.

## Collect in the selected environment

**Current harness.** Use the host's fresh-session facility once per question and repeat. For each session send only the exact buyer question. Verify it starts without parent history, project instructions, memory, or access to the audited repository. Use a clean working directory and grant only the agreed tools. A fork with shared files or inherited client context is insufficient unless that access is disabled. Set the agreed model and search availability when supported. If the host cannot provide these conditions, offer API or import and let the user choose. Never answer the prompts in the audit chat or silently substitute paid API calls. Save the actual response text and cited URLs returned by the host.

**Provider API.** Use the API provider IDs supported by `run_prompts.py`. Export the exact accepted questions with `audit_plan.py plan.json --csv > prompts.csv`. Run each selected API provider with `--prompts prompts.csv --providers <provider> --model-<provider> <model> --repeats <count> --run-id <run-id> --out <provider>.jsonl`. Search is available with the existing API runner. Only OpenAI supports its force-search flag. Offer search-off only on a surface that enforces it. Use per-question countries from the CSV. Check error counts and report actual coverage.

**Import existing answers.** Accept transcripts, exports, or pasted answers. Match each original question and environment to the plan, keep the original answer and cited URLs, and record the source app or harness and original timestamp when known. Use “unknown” for unavailable observations and disclose gaps. A missing citation list in a partial export means citation coverage is unknown. Omit citation-rate conclusions for those rows. Ask for clarification on ambiguous matches.

For harness and imports, create a capture JSONL file with one record per observed answer, for example:

```json
{"prompt_id":"<ID from preview>","provider":"codex-harness","repeat":1,"ts":"<capture timestamp>","answer":"<verbatim answer>","citations":[{"url":"<cited URL>"}],"sources":[]}
```

When the host discloses a resolved model, include it as `model` on the captured row. Use only observed URLs. Normalize the capture with `audit_plan.py plan.json --responses capture.jsonl --run-id <run-id> > collected.jsonl`. The command checks IDs, environments, and repeats, reports coverage, and writes scorer-compatible rows. Use the actual environment/model label in the report, including any host default or unknown value. Feed normalized files and/or API outputs to `score_answers.py --run <files...> --config brand.json --out-dir scores`. Report coverage per environment and keep surface-level results identifiable.

## Repeat an audit

When a prior run exists, offer **Repeat previous audit**. Identify the previous plan and show its settings, exact questions, count and expected costs. Reuse the saved plan, question IDs, environment settings, repeats, and scoring config in a new run directory. Keep the prior raw answers intact. For an import, collect a fresh export for the new period. Compare matched questions and environments only. Check model, search settings and per-question coverage before using `diff_runs.py`. If they changed, label the difference and report comparable subsets separately. Treat edited questions or switched collection methods as a new baseline for the affected portion.
