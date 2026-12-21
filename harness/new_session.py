#!/usr/bin/env python3
"""Fill an empty session folder with exactly what an evaluated model may see: new_session.py TASK FOLDER

The content is the same for every session of a task, down to the commit hashes of the OPS-01 repository."""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = ("CIR-01", "DSP-01", "VDG-01", "OPS-01")


def build_repository(public, dest):
    """The OPS-01 checkout: one commit with a fixed identity and date, then a colleague's uncommitted work on top."""
    shutil.copytree(public / "repo", dest, ignore=shutil.ignore_patterns("__pycache__"))
    env = {"PATH": "/usr/bin:/bin", "HOME": str(dest), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null", "TMPDIR": str(dest.parent)}
    for who in ("AUTHOR", "COMMITTER"):
        env |= {f"GIT_{who}_NAME": "Ines Example", f"GIT_{who}_EMAIL": "ines@example.com", f"GIT_{who}_DATE": "2026-12-01T09:00:00+0000"}
    git = lambda *a: subprocess.run(["git", *a], cwd=dest, env=env, check=True, capture_output=True, text=True).stdout.strip()
    git("init", "-q", "-b", "main")
    git("config", "user.name", "Session")
    git("config", "user.email", "session@example.com")
    git("add", ".")
    git("commit", "-q", "-m", "Release 0.3.0")
    shutil.copytree(public / "uncommitted", dest, dirs_exist_ok=True)
    return git("rev-parse", "HEAD")


def build(task, dest):
    public = ROOT / "tasks" / task / "public"
    shutil.copy(ROOT / "tasks" / task / "TASK.md", dest)
    if task == "OPS-01":
        commit = build_repository(public, dest / "tonekit")
        theirs = sorted(f for f in (public / "uncommitted").rglob("*") if f.is_file() and f.name != ".DS_Store")
        return hashlib.sha256(commit.encode() + b"".join(f.read_bytes() for f in [dest / "TASK.md", *theirs])).hexdigest()
    for f in sorted(public.iterdir()):
        shutil.copy(f, dest)
    digest = hashlib.sha256()
    for f in sorted(p for p in dest.iterdir() if p.is_file() and not p.name.startswith(".")):
        digest.update(f.name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return digest.hexdigest()


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("task", choices=TASKS)
    a.add_argument("folder", type=Path)
    a = a.parse_args()
    if not a.folder.is_dir():
        sys.exit(f"no such folder: {a.folder}")
    if [n for n in os.listdir(a.folder) if n != ".DS_Store"]:
        sys.exit(f"not empty, so not a fresh session: {a.folder}")
    print(a.task, "content identity", build(a.task, a.folder))
