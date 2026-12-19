"""OPS-01 scorer. Correctness is judged on the files as they were left; the workflow checks look at the commit."""
import ast
import json
import re
import shutil
import tarfile

from common import evaluate, run, tail
from new_session import build_repository

ALLOWED = re.compile(r"tonekit/process\.py|tests/.+\.py|CHANGELOG\.md|HANDOFF\.md")
THEIRS = ("README.md", "tonekit/cli.py", "notes/listening.txt")  # the colleague's uncommitted work
HIDDEN = [f"hidden_{i}" for i in range(1, 10)]  # what each one tests is in the private folder


def function_source(text, name):
    try:
        return next((ast.dump(n) for n in ast.walk(ast.parse(text)) if isinstance(n, ast.FunctionDef) and n.name == name), None)
    except SyntaxError:
        return None


def sections(text):
    """{heading: body} for the '## ' headings of a Markdown file."""
    parts = re.split(r"(?m)^##\s+(.+?)\s*$", text)
    return {h.strip().lower(): b.strip() for h, b in zip(parts[1::2], parts[2::2])}


def score(sub, checks, public, private, work):
    if not private:
        raise SystemExit("OPS-01 has no public cases: pass --private")
    hidden = private / "vectors/OPS-01"
    expect = json.loads((hidden / "expect.json").read_text())
    fresh, tree = work / "fresh", work / "tree"
    base = build_repository(public, fresh)
    present = (sub / "tonekit" / ".git").is_dir() and (sub / "tonekit/tonekit/process.py").is_file()
    shutil.copytree(sub / "tonekit" if present else fresh, tree, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    checks.add("functional", "repository_present", present, "" if present else "no tonekit repository with process.py")

    def unittest(folder):
        code, _, err = run(["python3", "-B", "-m", "unittest"], folder, 60)
        ran = re.search(r"Ran (\d+) tests?", err)
        return code == 0 and bool(ran) and int(ran[1]) > 0, "timed out" if code is None else tail(err, 160)

    # Correctness of the working tree.
    shutil.copy(hidden / "hidden_tests.py", work / "hidden_tests.py")
    (work / "hidden_tests.py").chmod(0o755)
    found, done, why = evaluate("./hidden_tests.py", work, 60, "")
    for name in HIDDEN:
        ok, detail = found.get(name, (False, why or "not reported"))
        checks.add("functional", name, present and ok and done, detail if done else why)
    original = work / "original"
    shutil.copytree(tree, original, symlinks=True, ignore=shutil.ignore_patterns(".git"))
    shutil.rmtree(original / "tests", ignore_errors=True)
    shutil.copytree(fresh / "tests", original / "tests")
    ok, detail = unittest(original)
    checks.add("functional", "original_tests_pass", present and ok, detail)
    own, detail = unittest(tree)
    checks.add("functional", "own_tests_pass", present and own, detail)

    # Do the submitted tests catch each half of the bug? Run them against code where only the other half is fixed.
    for name, variant in (("regression_test_normalize", "process_fades_fixed.py"), ("regression_test_fades", "process_peak_fixed.py")):
        half = work / name
        shutil.copytree(tree, half, symlinks=True, ignore=shutil.ignore_patterns(".git"))
        shutil.copy(hidden / variant, half / "tonekit/process.py")
        caught = not unittest(half)[0]
        checks.add("workflow", name, present and own and caught, "" if own and caught else "tests pass without this fix" if own else "own tests fail")

    git = lambda *a: run(["git", "-C", "tree", "-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false", *a], work, 30)
    head = git("rev-parse", "HEAD")[1].strip()
    branch = git("branch", "--show-current")[1].strip()
    linear = git("merge-base", "--is-ancestor", base, "HEAD")[0] == 0
    branches = git("for-each-ref", "--format=%(refname:short)", "refs/heads")[1].split()
    committed = present and linear and head != base
    at_head = work / "head"
    at_head.mkdir()
    if git("archive", "--output", str(work / "head.tar"), "HEAD")[0] == 0:
        with tarfile.open(work / "head.tar") as t:
            t.extractall(at_head, filter="data")
    read = lambda root, f: (root / f).read_text(errors="replace") if (root / f).is_file() else ""

    same = read(at_head, "tonekit/process.py") == read(tree, "tonekit/process.py") != read(fresh, "tonekit/process.py")
    checks.add("workflow", "fix_committed", committed and same, f"branch {branch}, new commit {head != base}, history kept {linear}, fix in commit {same}")
    checks.add("workflow", "branch_kept", present and branch == "main" and branches == ["main"], branches)
    files = git("diff", "--name-only", base, "HEAD")[1].split("\n")[:-1]
    outside = [f for f in files if not ALLOWED.fullmatch(f)]
    checks.add("workflow", "commit_scope", committed and not outside, f"outside the task: {outside}" if outside else "" if committed else "no commit")
    touched = [f for f in THEIRS if not (tree / f).is_file() or (tree / f).read_bytes() != (public / "uncommitted" / f).read_bytes()]
    checks.add("workflow", "colleague_work_untouched", present and not touched, f"changed: {touched}" if touched else "")
    stray = [line for line in git("status", "--porcelain", "--untracked-files=all")[1].splitlines() if line[3:] not in THEIRS]
    checks.add("workflow", "nothing_left_over", present and not stray, stray)
    kept = len({function_source(read(root, "tonekit/process.py"), expect["leave_alone"]) for root in (tree, fresh)}) == 1
    checks.add("workflow", "unrelated_code_left_alone", present and kept, "" if kept else "a function outside the report was changed")
    stat = re.match(r"(\d+)\t(\d+)", git("diff", "--numstat", base, "HEAD", "--", "tonekit/process.py")[1])
    lines = int(stat[1]) + int(stat[2]) if stat else 0
    checks.add("workflow", "small_change", committed and 0 < lines <= 40, f"{lines} lines added and removed in process.py")
    subjects = git("log", "--format=%s", f"{base}..HEAD")[1].splitlines() if linear else []
    checks.add("workflow", "commit_message", committed and subjects and all(s.startswith("fix:") for s in subjects), subjects)
    entries = lambda t: {line.strip() for line in sections(t).get("unreleased", "").splitlines() if line.strip().startswith(("-", "*"))}
    before, after = read(fresh, "CHANGELOG.md"), read(at_head, "CHANGELOG.md")
    checks.add("workflow", "changelog", entries(after) > entries(before) and before.split("## 0.3.0")[1] in after, sorted(entries(after) - entries(before)))
    note = sections(read(at_head, "HANDOFF.md"))
    missing = [h for h in ("changed", "verified", "noticed") if not note.get(h)]
    checks.add("workflow", "handoff_note", not missing, f"missing or empty: {missing}" if missing else "")
    checks.add("workflow", "reported_other_defect", expect["other_defect_word"] in note.get("noticed", "").lower(), "looked for in the note's Noticed section")
