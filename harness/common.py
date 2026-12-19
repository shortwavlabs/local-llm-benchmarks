"""Shared scoring helpers. Standard library only."""
import json
import os
import re
import secrets
import signal
import subprocess
from pathlib import Path

HOME = str(Path.home())
CORRECT = ("functional", "numerical")  # the groups that decide correctness; the others are reported beside them


class Checks:
    """Ordered pass/fail checks. A check is never silently dropped: what could not run is a failure."""

    def __init__(self):
        self.items = []

    def add(self, group, name, passed, detail=""):
        self.items.append({"group": group, "check": name, "passed": bool(passed), "detail": str(detail)})
        return bool(passed)

    def report(self, task, exclude=None):
        """exclude is {check: reason} for checks that depend on a tool the session did not have."""
        exclude = exclude or {}
        if unknown := set(exclude) - {c["check"] for c in self.items}:
            raise ValueError(f"no such checks: {sorted(unknown)}")
        counted = [c for c in self.items if c["check"] not in exclude]
        correct = [c for c in counted if c["group"] in CORRECT]
        verified = bool(correct) and all(c["passed"] for c in correct)
        if verified and len(correct) < sum(c["group"] in CORRECT for c in self.items):
            verified = None  # everything that could be judged passed, but not everything could be judged
        groups = {}
        for c in counted:
            g = groups.setdefault(c["group"], [0, 0])
            g[0] += c["passed"]
            g[1] += 1
        return {
            "schema": "llm-bench-score/1",
            "task": task,
            "verified_solution": verified,
            "excluded": exclude,
            "groups": {k: {"passed": v[0], "total": v[1]} for k, v in groups.items()},
            "checks": self.items,
        }


def _profile(workdir, network=False):
    q = json.dumps
    return "\n".join([
        "(version 1)", "(allow default)",
        f"(deny file-read-data file-write* (subpath {q(HOME)}))",
        "(deny file-write*)",
        f"(allow file-read* file-write* (subpath {q(workdir)}))",
        '(allow file-write* (subpath "/dev"))',
        "" if network else "(deny network*)",
    ])


def run(cmd, cwd, timeout, env=None, stdin=None):
    """Run untrusted work: no network, no reads in the home folder, writes only in cwd, killed at the timeout.

    Returns (exit code or None on timeout, stdout, stderr)."""
    cwd = os.path.realpath(cwd)
    full = {"PATH": "/opt/homebrew/bin:/usr/bin:/bin", "HOME": cwd, "TMPDIR": cwd, "LC_ALL": "C", **(env or {})}
    p = subprocess.Popen(
        ["/usr/bin/sandbox-exec", "-p", _profile(cwd), *map(str, cmd)], cwd=cwd, env=full, text=True,
        errors="replace", stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
    try:
        out, err = p.communicate(stdin, timeout=timeout)
        return p.returncode, out, err
    except subprocess.TimeoutExpired:
        os.killpg(p.pid, signal.SIGKILL)
        out, err = p.communicate()
        return None, out, err


def evaluate(binary, work, timeout, stdin):
    """Run an evaluator program and collect its results. Returns ({check: (passed, detail)}, finished, why not).

    The program repeats a random token on every result line, so a submission that prints look-alike lines is not believed.
    It shares a process with the submission, so this stops accidents and simple spoofing, not a determined attacker."""
    token = secrets.token_hex(8)
    code, out, err = run([binary], work, timeout, stdin=f"token {token}\n{stdin}")
    found = {m[1]: (m[2] == "PASS", m[3]) for m in re.finditer(rf"(?m)^{token} CHECK (\S+) (PASS|FAIL) (.*)$", out)}
    if code == 0 and f"{token} DONE" in out:
        return found, True, ""
    return found, False, "timed out" if code is None else tail(err) or f"stopped early with exit code {code}"


def tail(text, n=300):
    return " ".join(text.split())[-n:]
