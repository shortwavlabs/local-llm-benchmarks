#!/usr/bin/env python3
"""Collect one finished session from the Unsloth desktop app.

    collect.py watch MEMORY.json                          while a session runs: sample the model server's resident memory
    collect.py save SESSION --private DIR                 after it: file the submission, transcript and metrics
               [--run RUN_ID] [--memory MEMORY.json] [--interventions N] [--note TEXT]

A session is one run of a scheduled task ("Run now"). The app's database is opened read-only, and only the chosen run and
its chat are read. The transcript and the submission go to the private folder. results/SESSION/run.json gets figures only.
Token counts come from the model server's log lines inside the run's time window, which is right only while nothing else
uses the model."""
import argparse
import contextlib
import csv
import json
import os
import plistlib
import re
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = Path.home() / ".unsloth/studio"


def database(path):
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def find_run(db, run_id=None):
    """The chosen run, or the latest finished one, joined with its task."""
    row = db.execute(
        "SELECT r.*, t.prompt, t.model AS task_model, t.reasoning_effort, t.tools_json, t.skills_json, t.access, t.sandbox_level, "
        "t.max_tool_calls, t.max_run_minutes, t.mcp_server_ids_json, t.web_search, t.thread_id AS continued_chat, p.name AS project, p.root_path, p.working_folder "
        "FROM scheduled_task_runs r JOIN scheduled_tasks t ON t.id = r.task_id LEFT JOIN chat_projects p ON p.id = t.project_id "
        "WHERE r.status IN ('succeeded', 'failed') AND (? IS NULL OR r.id = ?) ORDER BY r.finished_at DESC LIMIT 1", (run_id, run_id)).fetchone()
    if row is None:
        sys.exit("no finished run found" + (f" with id {run_id}" if run_id else ""))
    return dict(row)


def work_folder(run):
    """Where the run's tools worked: the project's chosen folder, or 'sandbox' in the folder the app manages."""
    if run["working_folder"]:
        return os.path.realpath(run["working_folder"])
    return os.path.realpath(os.path.join(run["root_path"], "sandbox")) if run["root_path"] else None


def deviations(run, want, condition, prompt, slot=None, server=None):
    """Every way the run differs from the protocol: the task's settings, its project and what the model server used."""
    skills = json.loads(run["skills_json"]) if run["skills_json"] else None
    expect = {
        "tools": (json.loads(run["tools_json"]), want["tools"]),
        "skills": (sorted(skills) if isinstance(skills, list) else skills, sorted(want["skills"]["names"]) if condition == "B" else None),
        "access": (run["access"], "sandboxed"), "sandbox level": (run["sandbox_level"], "high"),
        "tool call limit": (run["max_tool_calls"], want["limits"]["tool_calls"]), "time limit": (run["max_run_minutes"], want["limits"]["minutes"]),
        "MCP servers": (json.loads(run["mcp_server_ids_json"]), []), "web search": (bool(run["web_search"]), False),
        "continued chat": (run["continued_chat"], None), "prompt": (run["prompt"].strip() == prompt.strip(), True),
    }
    if slot:
        server = server or {}
        expect["project"] = ((run["project"] or "").upper(), slot["session"])
        expect["context"] = (server.get("context_tokens"), want["limits"]["context_tokens"])
        expect["slots"] = (server.get("slots"), 1)
        expect["sampling"] = (server.get("sampling"), [want["sampling"][slot["model"]]])
    return [f"{name}: {got!r} instead of {right!r}" if name != "skills" else f"skills: not the set condition {condition} requires"
            for name, (got, right) in expect.items() if got != right]


def server_log(logs, start, end):
    """Token counts, speeds and settings from the lines inside the run. Log times count from the start in the file name."""
    total = {"requests": 0, "prompt_tokens_evaluated": 0, "prompt_ms": 0.0, "output_tokens": 0, "output_ms": 0.0}
    used = {"context_tokens": None, "slots": None, "speculative": [], "build": None, "sampling": []}
    for path in logs.glob("llama-*-port-*.log"):
        born = int(re.match(r"llama-(\d+)-", path.name)[1])
        if born * 1000 > end or path.stat().st_mtime * 1000 < start:
            continue
        inside, loaded = False, {"speculative": []}
        for line in path.read_text(errors="replace").splitlines():
            clock = re.match(r"(\d+)\.(\d\d)\.(\d{3})\.\d{3} ", line)
            if clock:
                at = (born + int(clock[1]) * 60 + int(clock[2])) * 1000 + int(clock[3])
                inside = start - 2000 <= at <= end + 2000  # the file name has whole seconds
            if m := re.search(r"n_slots = (\d+), n_ctx_slot = (\d+)", line):
                loaded |= {"slots": int(m[1]), "context_tokens": int(m[2])}
            elif m := re.search(r"adding speculative implementation '([\w-]+)'", line):
                loaded["speculative"].append(m[1])
            elif m := re.search(r"print_info: build (\d+ \(\w+\))", line):
                loaded["build"] = m[1]
            elif inside and "temp = " in line:
                values = {k: float(re.search(rf"\b{k} = ([-\d.]+)", line)[1]) for k in ("temp", "top_p", "top_k", "min_p")}
                if values not in used["sampling"]:
                    used["sampling"].append(values)
                used |= loaded
            m = re.match(r"(\d+)\.(\d\d)\.(\d{3})\.\d{3} .*?(prompt eval|\beval) time =\s*([\d.]+) ms /\s*(\d+) (?:tokens|runs)", line)
            if not m:
                continue
            if inside:
                kind = "prompt" if m[4] == "prompt eval" else "output"
                total["prompt_tokens_evaluated" if kind == "prompt" else "output_tokens"] += int(m[6])
                total[f"{kind}_ms"] += float(m[5])
                total["requests"] += kind == "output"
    return {**total, "server": used} if total["requests"] else None


def summarize(run, messages, log, memory):
    parts = [p for m in messages if m["role"] == "assistant" for p in json.loads(m["content_json"]) if isinstance(p, dict)]
    calls = [p for p in parts if p.get("type") == "tool-call"]
    names = [c.get("toolName") for c in calls]
    text = json.dumps([[c.get("args"), c.get("result")] for c in calls])
    shell = " ".join(json.dumps(c.get("args")) for c in calls if c.get("toolName") in ("terminal", "python"))
    speed = lambda tokens, ms: round(tokens / ms * 1000, 2) if ms else None
    return {
        "status": run["status"], "error": run["error_code"], "minutes": round((run["finished_at"] - run["started_at"]) / 60000, 2),
        "tool_calls": {n: names.count(n) for n in sorted(set(names))},
        "tool_errors": sum(str(c.get("result", "")).startswith("Error") for c in calls),
        "skills_read": sorted({str(c.get("args", {}).get("name")) for c in calls if c.get("toolName") == "read_skill"}),
        "tokens": log and {"requests": log["requests"], "prompt_evaluated": log["prompt_tokens_evaluated"], "output": log["output_tokens"],
                           "prompt_per_second": speed(log["prompt_tokens_evaluated"], log["prompt_ms"]), "output_per_second": speed(log["output_tokens"], log["output_ms"])},
        "peak_resident_gib": memory and memory["peak_resident_gib"], "server": log and log["server"], "reasoning_effort": run["reasoning_effort"] or "app default",
        "to_review": {"commands_that_name_a_network_tool_or_url": len(re.findall(r"curl|wget|https?://|urllib|requests\.|git clone", shell)),
                      "mentions_of_this_repository": len(re.findall(r"local-llm-benchmarks", text)), "canary_seen": "CANARY-" in text},
    }


def software():
    """Versions at the time of collection. Collect a session before anything updates."""
    try:
        with open("/Applications/Unsloth.app/Contents/Info.plist", "rb") as f:
            app = plistlib.load(f)["CFBundleShortVersionString"]
        return {"app": app, "llama_cpp": json.loads((Path.home() / ".unsloth/llama.cpp/UNSLOTH_PREBUILT_INFO.json").read_text())["release_tag"]}
    except (OSError, KeyError, ValueError):
        return None


def save(a):
    want = json.loads((ROOT / "protocol/environment.json").read_text())["session"]
    plan = {r["session"]: r for r in csv.DictReader((ROOT / "protocol/schedule.csv").read_text().splitlines())}
    if a.session not in plan:
        sys.exit(f"{a.session} is not in protocol/schedule.csv")
    slot = plan[a.session]
    out, raw = ROOT / "results" / a.session, a.private / "transcripts" / f"{a.session}.json"
    if out.exists() or raw.exists():
        sys.exit(f"{a.session} was collected before; nothing was changed")
    with contextlib.closing(database(a.studio / "studio.db")) as db:
        run = find_run(db, a.run)
        messages = [dict(m) for m in db.execute(
            "SELECT role, content_json, metadata_json, created_at FROM chat_messages WHERE thread_id = ? ORDER BY created_at", (run["thread_id"],))]
    if not any(m["role"] == "assistant" for m in messages):
        sys.exit("the run has no saved answer; nothing was changed")
    folder = work_folder(run)
    if not folder or not os.path.isdir(folder):
        sys.exit("the run had no project folder, so there is no submission to file; nothing was changed")
    log = server_log(a.studio / "logs/llama-server", run["started_at"], run["finished_at"])
    memory = json.loads(a.memory.read_text()) if a.memory else None
    wrong = deviations(run, want, slot["condition"], want["prompt"], slot, log and log["server"])
    if not (run["model"] or "").split(":")[0].split("/")[-1].startswith(slot["model"]):
        wrong.append(f"model: {run['model']!r} instead of {slot['model']}")
    blind = "X" + secrets.token_hex(3)  # reviewers see this name, never the model or the condition
    record = {"schema": "llm-bench-run/1", **slot, "submission": blind, "software": software(), "deviations": wrong, "interventions": a.interventions, "note": a.note,
              **summarize(run, messages, log, memory)}
    shutil.copytree(folder, a.private / "submissions" / blind, symlinks=True, ignore=shutil.ignore_patterns("unsloth-tmp", ".unsloth-packages"))
    raw.parent.mkdir(exist_ok=True)
    raw.write_text(json.dumps({"run": run, "messages": messages}, indent=1))
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    print(f"{a.session} filed as submission {blind}; {len(wrong)} deviations")
    for w in wrong:
        print("  DEVIATION", w)


def watch(a):
    """Resident memory includes the mapped model file, which the usual footprint figure leaves out."""
    db, peak, samples, seen = a.studio / "studio.db", 0, 0, False
    while True:
        with contextlib.closing(database(db)) as c:
            busy = c.execute("SELECT count(*) FROM scheduled_task_runs WHERE status IN ('queued', 'running')").fetchone()[0]
        if seen and not busy:
            break
        seen = seen or bool(busy)
        for line in subprocess.run(["ps", "-axo", "rss=,comm="], capture_output=True, text=True).stdout.splitlines():
            rss, name = line.split(None, 1)
            if os.path.basename(name) == "llama-server":
                peak, samples = max(peak, int(rss)), samples + 1
        time.sleep(2)
    a.file.write_text(json.dumps({"peak_resident_gib": round(peak / 2 ** 20, 2), "samples": samples, "every_seconds": 2}) + "\n")
    print(a.file.read_text(), end="")


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--studio", type=Path, default=STUDIO, help=argparse.SUPPRESS)
    s = p.add_subparsers(dest="command", required=True)
    w = s.add_parser("watch")
    w.add_argument("file", type=Path)
    v = s.add_parser("save")
    v.add_argument("session")
    v.add_argument("--private", type=Path, required=True)
    v.add_argument("--run")
    v.add_argument("--memory", type=Path)
    v.add_argument("--interventions", type=int, default=0)
    v.add_argument("--note", default="")
    return p.parse_args(argv)


if __name__ == "__main__":
    args = arguments()
    {"watch": watch, "save": save}[args.command](args)
