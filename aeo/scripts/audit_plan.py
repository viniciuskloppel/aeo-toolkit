#!/usr/bin/env python3
"""Preview an approved audit, export its exact questions, or normalize collected answers."""
import argparse
import csv
import json
import sys
from pathlib import Path

from build_prompt_matrix import pid


def required_text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} needs a nonempty string")
    return value


def prepare(plan):
    for field in ("goal", "audience"):
        required_text(plan[field], field)
    repeats = plan["repeats"]
    if type(repeats) is not int or repeats < 1:
        raise ValueError("repeats must be a positive integer")
    questions = {}
    for q in plan["questions"]:
        for field in ("prompt", "language"):
            required_text(q[field], field)
        country = q.get("country", "")
        if not isinstance(country, str) or type(q["branded"]) is not bool:
            raise ValueError("country must be text and branded must be a boolean")
        key = pid(q["prompt"], country)
        if key in questions:
            raise ValueError(f"duplicate prompt for country: {key}")
        questions[key] = dict(q, prompt_id=key, country=country)
    environments = {}
    for env in plan["environments"]:
        for field in ("provider", "model", "search"):
            required_text(env[field], field)
        key = env["provider"]
        if env["surface"] not in ("api", "harness", "app") or key in environments or key == "all":
            raise ValueError("use distinct provider labels and api, harness, or app surfaces")
        environments[key] = env
    if not questions or not environments:
        raise ValueError("choose at least one question and environment")
    return questions, environments, repeats


def normalize(path, questions, environments, repeats, run_id):
    seen = set()
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        key = (r["prompt_id"], r["provider"], r["repeat"])
        q, env = questions[key[0]], environments[key[1]]
        if type(key[2]) is not int or not 1 <= key[2] <= repeats or key in seen:
            raise ValueError(f"duplicate or invalid repeat: {key}")
        if env["surface"] == "api":
            raise ValueError("use run_prompts.py for API collection")
        required_text(r["answer"], "answer")
        required_text(r["ts"], "ts")
        for field in ("citations", "sources"):
            for link in r.get(field, []):
                required_text(link["url"], "url")
        seen.add(key)
        row = {**q, **env}
        rows.append(dict(row, run_id=run_id, repeat=key[2], ts=r["ts"],
                         model=required_text(r.get("model", env["model"]), "model"),
                         answer=r["answer"], citations=r.get("citations", []),
                         sources=r.get("sources", []), error=None))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path, nargs="?")
    p.add_argument("--dry-run", action="store_true", help="preview the bundled example")
    actions = p.add_mutually_exclusive_group()
    actions.add_argument("--csv", action="store_true", help="print API runner input")
    actions.add_argument("--responses", type=Path, help="normalize captured JSONL to stdout")
    p.add_argument("--run-id", help="distinct run label for normalized responses")
    a = p.parse_args()
    path = a.plan or (Path(__file__).resolve().parents[1] / "assets/audit-plan.example.json" if a.dry_run else None)
    if not path:
        p.error("provide a plan or --dry-run")
    try:
        questions, envs, repeats = prepare(json.loads(path.read_text()))
        if a.csv:
            fields = ["prompt_id", "prompt", "country", "language", "branded", "intent", "persona"]
            w = csv.DictWriter(sys.stdout, fields, extrasaction="ignore")
            w.writeheader()
            for q in questions.values():
                w.writerow(dict(q, branded=str(q["branded"]).lower()))
        elif a.responses:
            if not a.run_id:
                p.error("--responses needs --run-id")
            rows = normalize(a.responses, questions, envs, repeats, a.run_id)
            expected = len(questions) * sum(e["surface"] != "api" for e in envs.values()) * repeats
            print(f"Captured {len(rows)}/{expected} non-API answers", file=sys.stderr)
            for row in rows:
                print(json.dumps(row, ensure_ascii=False))
        else:
            for key, q in questions.items():
                print(f"{key} [{q['language']} {q['country']}] {q['prompt']}")
            print(f"{len(questions)} questions x {len(envs)} environments x {repeats} repeats = "
                  f"{len(questions) * len(envs) * repeats} answers")
    except (OSError, ValueError, KeyError, TypeError) as error:
        p.error(str(error))


if __name__ == "__main__":
    main()
