#!/usr/bin/env python3
"""Prove the scorers: every known-good submission passes, and every defective one fails exactly the checks it should.

    validate.py PRIVATE_DIR [--task T] [--out results/scorer-validation.json]

PRIVATE_DIR/references/TASK            the known-good submission
PRIVATE_DIR/defective/TASK/NAME        a submission with one planted defect
PRIVATE_DIR/defective/TASK/expected.json   {NAME: {"why", "target", "fails"}}
      target: the checks the defect was planted to trip, written before scoring
      fails:  the complete failure set, target plus its physical consequences, reviewed and then frozen

Each submission is scored twice; the two reports must be identical. The output names defects and checks, never contents."""
import argparse
import concurrent.futures as cf
import json
import sys
from pathlib import Path

from score import MODULES, score


def one(job):
    task, name, path, want, private = job
    first, second = score(task, path, private), score(task, path, private)
    failed = sorted(c["check"] for c in first["checks"] if not c["passed"])
    return {
        "task": task, "submission": name, "expected_failures": sorted(want["fails"]), "failed": failed, "why": want["why"], "target": want["target"],
        "repeatable": [(c["check"], c["passed"]) for c in first["checks"]] == [(c["check"], c["passed"]) for c in second["checks"]],
        "details": {c["check"]: c["detail"] for c in first["checks"] if not c["passed"]},
    }


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("private", type=Path)
    a.add_argument("--task", choices=MODULES)
    a.add_argument("--jobs", type=int, default=4)
    a.add_argument("--out", type=Path)
    a = a.parse_args()
    jobs = []
    for task in [a.task] if a.task else MODULES:
        jobs.append((task, "reference", a.private / "references" / task, {"why": "known good", "target": [], "fails": []}, a.private))
        folder = a.private / "defective" / task
        expected = json.loads((folder / "expected.json").read_text())
        present = {p.name for p in folder.iterdir() if p.is_dir()}
        if present != set(expected):
            sys.exit(f"{task}: expected.json and the folders disagree: {sorted(present ^ set(expected))}")
        jobs += [(task, n, folder / n, w, a.private) for n, w in sorted(expected.items())]
    with cf.ThreadPoolExecutor(a.jobs) as pool:
        rows = list(pool.map(one, jobs))
    bad = 0
    for r in rows:
        ok = r["failed"] == r["expected_failures"] and set(r["target"]) <= set(r["failed"]) and r["repeatable"]
        bad += not ok
        print(("ok   " if ok else "WRONG"), r["task"], r["submission"], "->", ", ".join(r["failed"]) or "all checks pass")
        if not ok:
            print("      expected", r["expected_failures"], "repeatable", r["repeatable"], r["details"])
        r["as_expected"] = ok
        del r["details"], r["why"]  # the reasons describe the answers, so they stay private
    if a.out:
        a.out.write_text(json.dumps({"schema": "llm-bench-validation/1", "submissions": rows}, indent=1) + "\n")
    print(f"{len(rows) - bad} of {len(rows)} behave as expected")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
