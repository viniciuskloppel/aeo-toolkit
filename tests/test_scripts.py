"""Offline tests for the aeo skill scripts. Run: python3 -m unittest discover -s tests -v"""
import json, os, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "aeo", "scripts")
A = os.path.join(ROOT, "aeo", "assets")
sys.path.insert(0, S)
import run_prompts as rp  # noqa: E402
import score_answers as sa  # noqa: E402
import check_crawlability as cc  # noqa: E402


class Opts:
    force_search = False; max_searches = 3; pplx_location = True


# Response shapes copied from the providers' public docs (abbreviated)
OPENAI = {"model": "m", "output": [
    {"type": "web_search_call", "status": "completed", "action": {"type": "search", "query": "q"}},
    {"type": "message", "content": [{"type": "output_text", "text": "Use Acme.",
      "annotations": [{"type": "url_citation", "url": "https://acme.example/p", "title": "Acme"}]}]}]}
ANTHROPIC = {"model": "m", "content": [
    {"type": "server_tool_use", "name": "web_search"},
    {"type": "web_search_tool_result", "content": [{"type": "web_search_result", "url": "https://a.example", "title": "A"},
                                                   {"type": "web_search_result", "url": "https://b.example", "title": "B"}]},
    {"type": "text", "text": "Acme is good.", "citations": [{"type": "web_search_result_location", "url": "https://a.example", "title": "A"}]}]}
GEMINI = {"modelVersion": "g", "candidates": [{"content": {"parts": [{"text": "Spain won."}]},
    "groundingMetadata": {"groundingChunks": [
        {"web": {"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc", "title": "uefa.com"}},
        {"web": {"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/def", "title": "aljazeera.com"}}],
      "groundingSupports": [{"groundingChunkIndices": [1]}]}}]}
PPLX = {"model": "openai/x", "effort": "low@2026-11-11.0", "output": [
    {"type": "search_results", "results": [{"id": 1, "title": "T", "url": "https://arxiv.org/x"}, {"id": 2, "url": "https://b.example"}]},
    {"type": "message", "content": [{"type": "output_text", "text": "Attention... [web:1]", "annotations": []}]}]}


class ProviderParsing(unittest.TestCase):
    def run_p(self, fn, payload, env):
        with mock.patch.dict(os.environ, env), mock.patch.object(rp, "http_json", return_value=payload) as m:
            out = fn("q", "BR", "model-x", Opts())
            return out, m.call_args

    def test_openai(self):
        (text, cites, srcs, model), call = self.run_p(rp.call_openai, OPENAI, {"OPENAI_API_KEY": "k"})
        self.assertEqual(text, "Use Acme."); self.assertEqual(cites[0]["url"], "https://acme.example/p")
        body = call.args[1]; self.assertEqual(body["tools"][0]["user_location"]["country"], "BR")

    def test_anthropic(self):
        (text, cites, srcs, model), call = self.run_p(rp.call_anthropic, ANTHROPIC, {"ANTHROPIC_API_KEY": "k"})
        self.assertEqual([c["url"] for c in cites], ["https://a.example"]); self.assertEqual(len(srcs), 2)
        self.assertEqual(call.args[2]["anthropic-version"], "2023-06-01")

    def test_gemini_redirect_titles(self):
        (text, cites, srcs, model), _ = self.run_p(rp.call_gemini, GEMINI, {"GEMINI_API_KEY": "k"})
        self.assertEqual(cites, [{"url": "https://aljazeera.com/", "title": "aljazeera.com",
                                  "redirect": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/def"}])
        self.assertEqual(len(srcs), 2)

    def test_perplexity_web_refs(self):
        (text, cites, srcs, model), call = self.run_p(rp.call_perplexity, PPLX, {"PERPLEXITY_API_KEY": "k"})
        self.assertEqual([c["url"] for c in cites], ["https://arxiv.org/x"]); self.assertIn("effort", model)
        self.assertEqual(call.args[1]["tools"][0]["filters"]["user_location"]["country"], "BR")


class Scoring(unittest.TestCase):
    def setUp(self):
        self.cfg = json.load(open(os.path.join(A, "brand-config.example.json")))
        self.ents = sa.load_entities(self.cfg)

    def s(self, text, cites=()):
        return sa.score_answer({"answer": text, "citations": [{"url": u} for u in cites]}, self.ents, self.cfg["scoring"])[0]

    def test_negation_and_clause(self):
        r = self.s("I wouldn't recommend Invoicr; go with Ledgerly instead.")
        self.assertTrue(r["Ledgerly"]["recommendation"]); self.assertFalse(r["Invoicr"]["recommendation"])

    def test_url_is_not_mention_but_is_citation(self):
        r = self.s("See https://ledgerly.example/pricing. BillFlow is the best choice.", ["https://www.ledgerly.example/pricing"])
        self.assertFalse(r["Ledgerly"]["mention"]); self.assertTrue(r["Ledgerly"]["citation"]); self.assertTrue(r["BillFlow"]["recommendation"])

    def test_position_and_list_rank(self):
        r = self.s("Options:\n1. **Invoicr** - fine\n2. **Ledgerly** - easy\n")
        self.assertEqual(r["Invoicr"]["position"], 1); self.assertEqual(r["Ledgerly"]["list_rank"], 2)

    def test_price_flag(self):
        rec = {"answer": "Ledgerly costs $19 per month. Invoicr costs $5.", "branded": True}
        _, sents = sa.score_answer(rec, self.ents, self.cfg["scoring"])
        flags = sa.accuracy_flags(rec, self.ents, sents, self.cfg["facts"])
        self.assertEqual([f["detail"] for f in flags if f["type"] == "possible_wrong_price"], ["$19"])


class Robots(unittest.TestCase):
    def test_rfc9309(self):
        g = cc.parse_robots("User-agent: *\nDisallow: /\n\nUser-agent: OAI-SearchBot\nAllow: /\nDisallow: /private\nAllow: /private/ok$\n")
        self.assertTrue(cc.allowed(g, "OAI-SearchBot", "/pricing")[0])
        self.assertFalse(cc.allowed(g, "OAI-SearchBot", "/private/x")[0])
        self.assertTrue(cc.allowed(g, "OAI-SearchBot", "/private/ok")[0])
        self.assertFalse(cc.allowed(g, "GPTBot", "/")[0])
        self.assertTrue(cc.allowed(g, "__usage_ai-training", "/")[0])  # * must not match policy tokens


class DryRuns(unittest.TestCase):
    def test_all_scripts_dry_run(self):
        with tempfile.TemporaryDirectory() as d:
            env = dict(os.environ, TMPDIR=d)
            for cmd in (["build_prompt_matrix.py", "--dry-run", "--out", os.path.join(d, "p.csv")],
                        ["run_prompts.py", "--dry-run", "--out", os.path.join(d, "r.jsonl")],
                        ["score_answers.py", "--dry-run", "--out-dir", os.path.join(d, "s")],
                        ["cited_domains.py", "--dry-run"],
                        ["check_crawlability.py", "--dry-run"],
                        ["parse_ai_bot_logs.py", "--dry-run"],
                        ["diff_runs.py", "--dry-run"]):
                p = subprocess.run([sys.executable, os.path.join(S, cmd[0]), *cmd[1:]], capture_output=True, text=True, env=env)
                self.assertEqual(p.returncode, 0, f"{cmd[0]} failed: {p.stderr[-800:]}")
                h = subprocess.run([sys.executable, os.path.join(S, cmd[0]), "--help"], capture_output=True, text=True)
                self.assertEqual(h.returncode, 0)


if __name__ == "__main__":
    unittest.main()
