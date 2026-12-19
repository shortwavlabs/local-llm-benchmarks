#!/usr/bin/env python3
"""Record or check the frozen benchmark: every public file that decides a result, and the private ones by digest only.

    freeze.py PRIVATE_DIR            check against the current revision, protocol/freeze-2.json; exit 1 on any difference
    freeze.py PRIVATE_DIR --pilot    check revision 1, protocol/freeze.json, against the commit that batch 1 ran with
    freeze.py PRIVATE_DIR --write    record the current revision (before the owner approves it, never after)

Revision 1 is the record of batch 1. Nothing here writes it."""
import argparse
import hashlib
import io
import json
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ("tasks", "harness", "protocol/PROTOCOL.md", "protocol/PILOT.md", "protocol/SCORING.md", "protocol/schedule.csv", "protocol/environment.json")
CURRENT, PILOT, PILOT_COMMIT = "protocol/freeze-2.json", "protocol/freeze.json", "09fc12a2dbbfe68f7fff3521ba771b6e75f7509f"
PRIVATE = ("references", "vectors", "defective")


def digests(base, names):
    files = {}
    for name in names:
        top = base / name
        for f in [top] if top.is_file() else sorted(top.rglob("*")):
            parts = f.relative_to(base).parts
            if f.is_file() and not {"__pycache__", ".git"} & set(parts) and f.name != ".DS_Store":
                files["/".join(parts)] = hashlib.sha256(f.read_bytes()).hexdigest()
    return files


def state(private, root=ROOT):
    hidden = digests(private, PRIVATE)
    one = lambda prefix: hashlib.sha256("".join(f"{k}\0{v}\n" for k, v in sorted(hidden.items()) if k.startswith(prefix)).encode()).hexdigest()
    return {"public": digests(root, PUBLIC), "private": {p: {"files": sum(k.startswith(p) for k in hidden), "sha256": one(p)} for p in PRIVATE}}


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("private", type=Path)
    g = a.add_mutually_exclusive_group()
    g.add_argument("--write", action="store_true")
    g.add_argument("--pilot", action="store_true")
    a = a.parse_args()
    target = ROOT / (PILOT if a.pilot else CURRENT)
    with tempfile.TemporaryDirectory() as tmp:
        if a.pilot:
            tarfile.open(fileobj=io.BytesIO(subprocess.run(["git", "archive", PILOT_COMMIT], cwd=ROOT, capture_output=True, check=True).stdout)).extractall(tmp, filter="data")
        now = state(a.private, Path(tmp) if a.pilot else ROOT)
    if a.write:
        target.write_text(json.dumps({"schema": "llm-bench-freeze/1", "revision": 2, "replaces": {"file": PILOT, "commit": PILOT_COMMIT}, **now}, indent=1) + "\n")
        print(f"recorded {len(now['public'])} public files")
        sys.exit(0)
    then = json.loads(target.read_text())
    changed = sorted(k for k in then["public"].keys() | now["public"].keys() if then["public"].get(k) != now["public"].get(k))
    changed += [f"private {k}" for k in PRIVATE if then["private"][k] != now["private"][k]]
    print("\n".join(f"CHANGED {c}" for c in changed) or "frozen state intact")
    sys.exit(1 if changed else 0)
