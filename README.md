# AEO Toolkit

Find out when AI assistants recommend your product, which competitors they pick, and which sources they cite. Use the skill in your coding agent to audit a single page or track a set of buyer questions over time.

## Install

From your project directory, run:

```bash
npx skills add viniciuskloppel/aeo-toolkit --skill aeo
```

Choose your agent when prompted. Add `-g` to use the skill across projects.

## Run your first audit

Ask your agent **“Run AEO for my product.”** The [setup wizard](aeo/references/audit-wizard.md) helps you choose a goal, review the buyer questions, pick where to test, and set the run size. You can edit the audience, competitors, language, market, and available search settings together.

| Where to test | What you measure | What it uses |
| --- | --- | --- |
| Current agent harness | How the agent answers each question in a fresh, isolated session | Your host's existing access and quota, when isolation is supported |
| Provider APIs | Answers from the providers and models you select | Provider keys and billable requests |
| Import answers | The responses you already captured in an app or harness | Existing transcripts or exports |

Before collection you'll see the questions and total. Five questions in one environment, asked once each, gives five answers. Choose **Run audit**, **Edit questions**, or **Change setup**. On a later visit, ask **“Repeat the previous audit”** to reuse the same setup. A specific request such as “Check this pricing URL for crawlability” goes straight to that task.

## Try the sample

Ask your agent:

> Use AEO with the bundled sample. Show me a buyer question where a competitor beat Ledgerly. Quote the recommendation and show which sources that answer cited.

The sample uses fictional products and recorded mock answers. You can explore it offline without API keys. Here’s one result from the [sample baseline](aeo/assets/sample/run_baseline.jsonl) (prompt `c2f516cb54`, mock OpenAI, US, repeat 1):

| Buyer question | What's the best invoice app for a bookkeeper serving small businesses? |
| --- | --- |
| Answer excerpt | “I'd recommend BillFlow for most people in your situation.” |
| Where Ledgerly appeared | Fourth in the list. The answer described it as “great for agencies.” |
| Sources listed in this answer | billflow.example, paynimbus.example, G2, Reddit |

## Try it on your product

- **Check one page.** “Use AEO to check whether AI search crawlers can read the pricing on [your pricing URL].” This needs network access and Python for the crawler check.
- **Try five buyer questions.** “Use AEO to test five unbranded buyer questions about [category] in [country] using OpenAI, once each. Compare [brand] with [competitors] and show me the raw answers.” This smoke test requests **five model calls** and needs one provider API key. API and web-search charges may apply.
- **Run a baseline.** Once the questions look right, repeat them across your chosen providers and markets. The runner automates OpenAI, Anthropic, Gemini, and Perplexity API queries. The [testing guide](aeo/references/02-multi-model-testing.md) covers sampling consumer apps and Google AI Overviews separately.

### Requirements

The installer above uses Node.js with `npx`. The analysis scripts need **Python 3.9+ in the environment where the agent runs them**. They use the standard library, so there are no Python packages to install. You can use the written playbooks and inspect the bundled answers directly without Python. Set credentials only for the providers you query.

<details>
<summary>Manual installation without npx</summary>

From your project root, choose the destination for your agent and run the block once:

```bash
git clone https://github.com/viniciuskloppel/aeo-toolkit.git
skills_dir=.agents/skills  # Codex; use .claude/skills for Claude Code or .cursor/skills for Cursor
mkdir -p "$skills_dir"
cp -R aeo-toolkit/aeo "$skills_dir/"
```

For another client, copy the same `aeo/` folder into its skills directory. You can also point an agent directly at [SKILL.md](aeo/SKILL.md).

</details>

## Run the scripts yourself

From a clone of this repository, score the bundled answers offline:

```bash
cd aeo
python3 scripts/score_answers.py --dry-run --out-dir scores/sample
```

Open `scores/sample/summary.md` for the scorecard. For a live smoke test, stay in the same directory and prepare the inputs:

```bash
cp assets/brand-config.example.json brand.json
cp assets/prompt-seeds-template.csv seeds.csv
```

Edit both files for your product and market. Set `OPENAI_API_KEY` and `AEO_OPENAI_MODEL` in your environment. Use a fresh output path for each experiment. The runner resumes an existing file.

```bash
python3 scripts/build_prompt_matrix.py --seeds seeds.csv --config brand.json --out prompts.csv
python3 scripts/run_prompts.py --prompts prompts.csv --only-unbranded --limit 5 \
  --providers openai --repeats 1 --out runs/smoke.jsonl
python3 scripts/score_answers.py --run runs/smoke.jsonl --config brand.json --out-dir scores/smoke
```

With at least five unbranded prompts, this requests five answers. For a multi-provider baseline, see the [full workflow](aeo/SKILL.md#the-end-to-end-workflow).

## Explore the toolkit

The [phase guide](aeo/SKILL.md#phases-and-which-file-to-read) links the playbooks, from discovering buyer questions to comparing runs. The [scripts](aeo/scripts/) support `--help` and `--dry-run`. The [assets](aeo/assets/) include templates, sample data, and evaluation scenarios. See [checklist coverage](CHECKLIST-COVERAGE.md) for the mapping to the original AEO checklist.

## Contributor checks

From the repository root:

```bash
python3 -m unittest discover -s tests -v
```

To validate the skill format after editing its metadata:

```bash
uv tool install "git+https://github.com/agentskills/agentskills#subdirectory=skills-ref"
skills-ref validate ./aeo
```

## Limitations

- Scoring is heuristic. Hand-check a sample before reporting (the skill tells the agent how).
- APIs aren't the consumer apps. The skill explains how to add a consumer-app sample or a tracking vendor.
- Crawler names, API shapes and model names change. Facts were checked against official docs in November 2026; `references/05` and `assets/ai-bots.json` link the sources so you can re-check.

## Credits

- Checklist inspiration: [@spreadjam on X](https://x.com/spreadjam/status/2126441489412808894).
- Format: [Agent Skills specification](https://agentskills.io/specification).

## License

MIT © Vinicius Kloppel. See [LICENSE](LICENSE).
