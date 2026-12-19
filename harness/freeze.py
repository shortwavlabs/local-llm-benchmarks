#!/usr/bin/env python3
"""Record or check the frozen benchmark: every public file that decides a result, and the private ones by digest only.

    freeze.py PRIVATE_DIR            check against protocol/freeze.json; exit 1 on any difference
    freeze.py PRIVATE_DIR --write    record the current state (before the owner approves it, never after)"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PUBLIC = ("tasks", "harness", "protocol/PROTOCOL.md", "protocol/PILOT.md", "protocol/SCORING.md", "protocol/schedule.csv", "protocol/environment.json")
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


def state(private):
    hidden = digests(private, PRIVATE)
    one = lambda prefix: hashlib.sha256("".join(f"{k}\0{v}\n" for k, v in sorted(hidden.items()) if k.startswith(prefix)).encode()).hexdigest()
    return {"public": digests(ROOT, PUBLIC), "private": {p: {"files": sum(k.startswith(p) for k in hidden), "sha256": one(p)} for p in PRIVATE}}


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("private", type=Path)
    a.add_argument("--write", action="store_true")
    a = a.parse_args()
    target, now = ROOT / "protocol/freeze.json", state(a.private)
    if a.write:
        target.write_text(json.dumps({"schema": "llm-bench-freeze/1", **now}, indent=1) + "\n")
        print(f"recorded {len(now['public'])} public files")
        sys.exit(0)
    then = json.loads(target.read_text())
    changed = sorted(k for k in then["public"].keys() | now["public"].keys() if then["public"].get(k) != now["public"].get(k))
    changed += [f"private {k}" for k in PRIVATE if then["private"][k] != now["private"][k]]
    print("\n".join(f"CHANGED {c}" for c in changed) or "frozen state intact")
    sys.exit(1 if changed else 0)
