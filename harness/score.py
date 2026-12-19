#!/usr/bin/env python3
"""Score one submission: score.py TASK SUBMISSION [--private DIR] [--out FILE]. Exit 0 when every check passes."""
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


def score(task, submission, private=None):
    checks = Checks()
    with tempfile.TemporaryDirectory(prefix="score-") as d:
        importlib.import_module(MODULES[task]).score(
            Path(submission).resolve(), checks, ROOT / "tasks" / task / "public", Path(private).resolve() if private else None, Path(d).resolve())
    return checks.report(task)


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("task", choices=MODULES)
    a.add_argument("submission", type=Path)
    a.add_argument("--private", type=Path, help="folder with the hidden cases; without it only the public cases run")
    a.add_argument("--out", type=Path)
    a = a.parse_args()
    if not a.submission.is_dir():
        sys.exit(f"no such submission folder: {a.submission}")
    result = score(a.task, a.submission, a.private)
    result["hidden_cases"] = bool(a.private)
    text = json.dumps(result, indent=1) + "\n"
    a.out.write_text(text) if a.out else print(text, end="")
    sys.exit(0 if result["verified_solution"] else 1)
