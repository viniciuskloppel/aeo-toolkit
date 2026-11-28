import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "aeo"
SCRIPT = ROOT / "scripts/audit_plan.py"
PLAN = ROOT / "assets/audit-plan.example.json"


class AuditPlan(unittest.TestCase):
    def test_preview_repeat_and_import_scoring(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            plan = json.loads(PLAN.read_text())
            plan["environments"].append(dict(provider="chatgpt-app", model="unknown",
                                             surface="app", search="unknown"))
            path = base / "plan.json"
            path.write_text(json.dumps(plan))
            def run(*args):
                return subprocess.check_output([sys.executable, SCRIPT, path, *args], text=True)
            preview = run()
            self.assertIn("2 answers", preview)
            q = next(csv.DictReader(run("--csv").splitlines()))
            self.assertEqual(q["branded"], "false")
            capture = base / "capture.jsonl"
            records = [dict(prompt_id=q["prompt_id"], provider=e["provider"], repeat=1,
                            ts="unknown", answer="I recommend Ledgerly.") for e in plan["environments"]]
            capture.write_text("\n".join(map(json.dumps, records)))
            for run_id in ("before", "after"):
                dest = base / (run_id + ".jsonl")
                dest.write_text(run("--responses", capture, "--run-id", run_id))
                rows = [json.loads(line) for line in dest.read_text().splitlines()]
                self.assertEqual([r["surface"] for r in rows], ["harness", "app"])
                self.assertTrue(all(r["run_id"] == run_id and r["prompt_id"] == q["prompt_id"] for r in rows))
                subprocess.run([sys.executable, ROOT / "scripts/score_answers.py", "--run", dest,
                                "--config", ROOT / "assets/brand-config.example.json",
                                "--out-dir", base / run_id], check=True)
            result = subprocess.check_output([sys.executable, ROOT / "scripts/diff_runs.py",
                "--before", base / "before/answers.jsonl", "--after", base / "after/answers.jsonl"], text=True)
            self.assertIn("Common prompts: 1", result)
            self.assertEqual(preview, run())
            capture.write_text("\n".join(map(json.dumps, records * 2)))
            bad = subprocess.run([sys.executable, SCRIPT, path, "--responses", capture, "--run-id", "bad"],
                                 capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn("duplicate", bad.stderr)
            self.assertFalse(bad.stdout)
