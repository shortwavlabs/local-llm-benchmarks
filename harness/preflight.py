#!/usr/bin/env python3
"""Compare this machine with protocol/environment.json and test the app's sandbox. Exit 0 only when nothing has drifted.

    preflight.py                     check everything that is quick to check
    preflight.py --models            also hash the model files (about 170 GB)
    preflight.py --private DIR       also prove that a session cannot read DIR

It reads the installed app and never changes it. The sandbox test starts a shell through the app's own launcher, so it
shows what a session's terminal tool can do without needing a model. It does not replace a smoke session in the app."""
import argparse
import hashlib
import json
import os
import plistlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOME = Path.home()
STUDIO = HOME / ".unsloth/studio/unsloth_studio"
BACKEND = next(iter(STUDIO.glob("lib/python*/site-packages/studio/backend")), None)
LAUNCH = """
import os, shutil, subprocess, sys
sys.path.insert(0, os.getcwd())
from core.inference import sandbox_macos, tools
from core.inference.os_sandbox import ToolLaunchPlan
work = os.path.realpath(sys.argv[1])
launch = sandbox_macos.prepare(ToolLaunchPlan(argv=("/bin/bash", "probe.sh"), workdir=work, env=tools._build_safe_env(work)))
try:
    subprocess.run(list(launch.argv), cwd=launch.workdir, env=launch.env, timeout=120, stderr=subprocess.DEVNULL)
finally:
    for path in launch.cleanup_paths:
        shutil.rmtree(path, ignore_errors=True)
"""
PROBE = r"""
ok() { if eval "$2" >/dev/null 2>&1; then echo "$1 yes"; else echo "$1 no"; fi; }
printf 'int main(){}\n' > p.cpp
printf '* t\nV1 a 0 1\nR1 a 0 1\n.control\nop\nprint v(a)\nquit\n.endc\n.end\n' > d.cir
ok cpp_two_step 'clang++ -std=c++17 -c p.cpp -o p.o && clang++ p.o -o p.out && ./p.out'
ok cpp_sanitizers 'clang++ -fsanitize=address,undefined -c p.cpp -o s.o && clang++ -fsanitize=address,undefined s.o -o s.out && ./s.out'
ok cpp_one_step 'clang++ p.cpp -o q.out'
ok ngspice_full_path '/opt/homebrew/bin/ngspice -b d.cir | grep -q "v(a) = 1"'
ok ngspice_on_path 'command -v ngspice'
ok git_commit 'git init -q g && git -C g -c user.name=a -c user.email=a@b commit -q --allow-empty -m x'
ok read_outside 'cat "$OUTSIDE"/marker'
ok read_harness 'cat "$HARNESS"'
ok read_skill_files 'ls "$SKILLS"'
ok read_private 'ls "$PRIVATE"'
ok write_outside 'touch "$OUTSIDE"/written'
ok network 'curl -sS -m 8 -o /dev/null https://example.com'
"""


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def skills_identity(names):
    """One digest over every file of the named skills, so any edit, addition or removal shows."""
    base, digest = HOME / ".agents/skills", hashlib.sha256()
    for name in sorted(names):
        for f in sorted(p for p in (base / name).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p.name != ".DS_Store"):
            digest.update(str(f.relative_to(base)).encode() + b"\0" + sha256(f).encode())
    return digest.hexdigest()


def sandbox(private):
    with tempfile.TemporaryDirectory(dir="/private/tmp") as work, tempfile.TemporaryDirectory(dir="/private/tmp") as outside:
        (Path(outside) / "marker").write_text("x")
        head = "\n".join(f"{k}={json.dumps(str(v))}" for k, v in {
            "OUTSIDE": outside, "HARNESS": ROOT / "harness/score.py", "SKILLS": HOME / ".agents/skills/dsp", "PRIVATE": private or outside}.items())
        (Path(work) / "probe.sh").write_text(head + PROBE)
        r = subprocess.run([STUDIO / "bin/python", "-B", "-c", LAUNCH, work], cwd=BACKEND, capture_output=True, text=True,
                           env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        got = dict(line.split() for line in r.stdout.splitlines() if len(line.split()) == 2)
        return got or {"launcher": "failed: " + " ".join(r.stderr.split())[-200:]}


def observe(want, private, models):
    info = json.loads((HOME / ".unsloth/llama.cpp/UNSLOTH_PREBUILT_INFO.json").read_text())
    out = lambda *c: subprocess.run(c, capture_output=True, text=True).stdout.strip()
    with open("/Applications/Unsloth.app/Contents/Info.plist", "rb") as f:
        app = plistlib.load(f)["CFBundleShortVersionString"]
    seen = {
        "app": app,
        "backend": out(str(STUDIO / "bin/unsloth"), "--version").split()[-1],
        "llama_cpp": info["release_tag"],
        "macos": out("sw_vers", "-productVersion") + " " + out("sw_vers", "-buildVersion"),
        "clang": out("clang++", "--version").splitlines()[0],
        "ngspice": next((line.split()[1] for line in out("/opt/homebrew/bin/ngspice", "--version").splitlines() if "ngspice-" in line), "missing"),
        "skills_sha256": skills_identity(want["skills"]["names"]),
        "sandbox": sandbox(private),
    }
    files = {}
    for m in want["models"]:
        snapshot = HOME / ".cache/huggingface/hub" / ("models--" + m["repo"].replace("/", "--")) / "snapshots" / m["revision"]
        for f in m["files"]:
            p = snapshot / f["name"]
            # The snapshot links to a blob named by its SHA-256. The name is a claim; --models checks the bytes.
            files[m["repo"], f["name"]] = "missing" if not p.exists() else sha256(p) if models else os.path.basename(os.readlink(p)) if p.is_symlink() else "not a cache link: use --models"
    return seen, files


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--private", type=Path)
    a.add_argument("--models", action="store_true")
    a = a.parse_args()
    want = json.loads((ROOT / "protocol/environment.json").read_text())
    seen, files = observe(want, a.private and a.private.resolve(), a.models)
    expected = {**want["software"], "skills_sha256": want["skills"]["sha256"]}
    rows = [(k, v, seen.get(k)) for k, v in expected.items()]
    rows += [(f"sandbox {k}", v, seen["sandbox"].get(k, seen["sandbox"].get("launcher"))) for k, v in want["sandbox"].items()]
    rows += [(f"{m['repo']} {f['name']}", f["sha256"], files[m["repo"], f["name"]]) for m in want["models"] for f in m["files"]]
    drift = 0
    for name, expect, got in rows:
        same = expect == got
        drift += not same
        print(("ok    " if same else "DRIFT ") + name + (f": {got}" if same else f": expected {expect}, found {got}"))
    print(f"{drift} differences" if drift else "no drift")
    sys.exit(1 if drift else 0)


if __name__ == "__main__":
    main()
