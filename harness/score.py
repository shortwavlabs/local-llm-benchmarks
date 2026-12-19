#!/usr/bin/env python3
"""Score one submission: score.py TASK SUBMISSION [--private DIR] [--out FILE] [--exclude CHECK=REASON ...]

Exit 0 when the solution is verified. An excluded check is reported but not counted, and with one the solution can be
refuted but not verified: verified_solution is then null. Exclude the same checks for both sessions of a pair."""
import argparse
import importlib
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from common import Checks  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MODULES = {"CIR-01": "cir01", "DSP-01": "dsp01", "VDG-01": "vdg01", "OPS-01": "ops01"}


def score(task, submission, private=None, exclude=None):
    checks = Checks()
    with tempfile.TemporaryDirectory(prefix="score-") as d:
        importlib.import_module(MODULES[task]).score(
            Path(submission).resolve(), checks, ROOT / "tasks" / task / "public", Path(private).resolve() if private else None, Path(d).resolve())
    return checks.report(task, exclude)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("task", choices=MODULES)
    a.add_argument("submission", type=Path)
    a.add_argument("--private", type=Path, help="folder with the hidden cases; without it only the public cases run")
    a.add_argument("--out", type=Path)
    a.add_argument("--exclude", action="append", default=[], metavar="CHECK=REASON", help="a check that needs a tool the session did not have")
    a = a.parse_args()
    if not a.submission.is_dir():
        sys.exit(f"no such submission folder: {a.submission}")
    exclude = dict(e.partition("=")[::2] for e in a.exclude)
    if not all(exclude.values()):
        sys.exit("give a reason: --exclude CHECK=REASON")
    result = score(a.task, a.submission, a.private, exclude)
    result["hidden_cases"] = bool(a.private)
    text = json.dumps(result, indent=1) + "\n"
    a.out.write_text(text) if a.out else print(text, end="")
    sys.exit(0 if result["verified_solution"] else 1)
