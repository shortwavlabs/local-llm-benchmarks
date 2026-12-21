#!/usr/bin/env python3
"""The frozen harness/collect.py, run unchanged with this cohort's schedule, environment and results folder.

Same commands as harness/collect.py (watch, runs, save). It refuses to run if harness/collect.py differs from protocol
revision 2's commit, and changes nothing in the frozen harness: only the folder the collector calls its root."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SOURCE = REPO / "harness/collect.py"
FROZEN_AT = "37c19eb"  # protocol revision 2


def frozen_source():
    source = SOURCE.read_bytes()
    if source != subprocess.run(["git", "-C", str(REPO), "show", f"{FROZEN_AT}:harness/collect.py"], capture_output=True, check=True).stdout:
        sys.exit("harness/collect.py differs from protocol revision 2; nothing was run")
    return source


if __name__ == "__main__":
    sys.path.insert(0, str(SOURCE.parent))
    # The collector sets ROOT from __file__; a path one level inside this folder makes ROOT this folder.
    exec(compile(frozen_source(), str(SOURCE), "exec"), {"__name__": "__main__", "__file__": str(HERE / "harness" / "collect.py")})
