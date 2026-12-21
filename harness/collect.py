#!/usr/bin/env python3
"""Collect one finished session from the Unsloth desktop app.

    collect.py watch WATCH.json                           while a session runs: sample the model server's memory and the network
    collect.py runs                                       list the app's latest runs with their ids
    collect.py save SESSION --run RUN_ID --private DIR    after it: file the submission, transcript and metrics
               [--watch WATCH.json] [--interventions N] [--note TEXT]

save refuses a run that is not this session: another project, model, model file or task. Any other difference from the
protocol is filed as a deviation.

Three statuses are kept apart. app_status is what the app says about its run. completion says whether the session ran to
its own end and delivered: a full context, a missing deliverable or no final answer makes it incomplete, even if the app
says "succeeded". It is unknown when the server log does not cover the whole run, so that a full context is possible.
Whether the solution is right is verified_solution in score.json, never here. An incomplete run is filed like any other,
with the transcript if the app kept one; what a missing transcript would show is null, never zero.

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
import socket
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STUDIO = Path.home() / ".unsloth/studio"
DELIVERABLES = {"CIR-01": ["amp.cir", "report.json"], "DSP-01": ["stereo_mod_delay.h"], "VDG-01": ["fixed_comb.h"], "OPS-01": ["tonekit/.git/logs/HEAD"]}


def database(path):
    c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    c.row_factory = sqlite3.Row
    return c


def find_run(db, run_id):
    """The chosen run, joined with its task."""
    row = db.execute(
        "SELECT r.*, t.prompt, t.model AS task_model, t.reasoning_effort, t.tools_json, t.skills_json, t.access, t.sandbox_level, "
        "t.max_tool_calls, t.max_run_minutes, t.mcp_server_ids_json, t.web_search, t.thread_id AS continued_chat, p.name AS project, p.root_path, p.working_folder "
        "FROM scheduled_task_runs r JOIN scheduled_tasks t ON t.id = r.task_id LEFT JOIN chat_projects p ON p.id = t.project_id "
        "WHERE r.id = ?", (run_id,)).fetchone()
    if row is None:
        sys.exit(f"no run {run_id}: 'collect.py runs' lists them")
    if row["status"] not in ("succeeded", "failed"):
        sys.exit(f"run {run_id} has not finished: {row['status']}")
    return dict(row)


def work_folder(run):
    """Where the run's tools worked: the project's chosen folder, or 'sandbox' in the folder the app manages."""
    if run["working_folder"]:
        return os.path.realpath(run["working_folder"])
    return os.path.realpath(os.path.join(run["root_path"], "sandbox")) if run["root_path"] else None


def not_this_session(run, slot, server, folder, environment):
    """Evidence that the run belongs to another session. Filing it here would mix up results, so save refuses it."""
    model = next(m for m in environment["models"] if m["repo"].split("/")[-1].startswith(slot["model"]))
    weights = f"{model['revision']}/{next(f['name'] for f in model['files'] if f['role'] == 'weights')}"
    wrong = []
    if (run["project"] or "").upper() != slot["session"]:
        wrong.append(f"its project is {run['project']!r}, not {slot['session']}")
    if run["model"] and not run["model"].split("/")[-1].startswith(slot["model"]):
        wrong.append(f"its model is {run['model']}, not {slot['model']}")
    if server and server["files"] and weights not in server["files"]:
        wrong.append(f"the server had loaded {server['files'][0]}, not {weights}")
    heading = re.match(r"# (\w+-\d+):", (folder / "TASK.md").read_text(errors="replace")) if (folder / "TASK.md").is_file() else None
    if heading and heading[1] != slot["task"]:
        wrong.append(f"its folder holds task {heading[1]}, not {slot['task']}")
    return wrong


def deviations(run, want, condition, prompt, slot=None, server=None, folder=None, watched=None):
    """Every way the run differs from the protocol: the task's settings, its folder and what the model server used."""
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
        expect["watched from before it started"] = (bool(watched) and run["id"] in watched["runs"] and watched["since"] <= run["started_at"], True)
        expect["samples with a route to the internet"] = (watched and watched["online_samples"], 0)
        expect["model file evidence in the server log"] = (bool(server.get("files")), True)
        task, given = folder / "TASK.md", ROOT / "tasks" / slot["task"] / "TASK.md"
        expect["TASK.md is as it was given"] = (task.is_file() and task.read_bytes() == given.read_bytes(), True)
        expect["context"] = (server.get("context_tokens"), want["limits"]["context_tokens"])
        expect["slots"] = (server.get("slots"), 1)
        expect["sampling"] = (server.get("sampling"), [want["sampling"][slot["model"]]])
    return [f"{name}: {got!r} instead of {right!r}" if name != "skills" else f"skills: not the set condition {condition} requires"
            for name, (got, right) in expect.items() if got != right]


def server_log(logs, start, end):
    """Token counts, speeds and settings from the lines inside the run. Log times count from the start in the file name."""
    total = {"requests": 0, "prompt_tokens_evaluated": 0, "prompt_ms": 0.0, "output_tokens": 0, "output_ms": 0.0,
             "longest_reply": 0, "largest_context": 0, "context_full": False, "paths": []}
    begun, ended = set(), set()  # (log, request): each reply is logged when it begins, with its timings, and when it ends
    used = {"files": [], "context_tokens": None, "slots": None, "speculative": [], "build": None, "sampling": []}
    for path in logs.glob("llama-*-port-*.log"):
        born = int(re.match(r"llama-(\d+)-", path.name)[1])
        if born * 1000 > end or path.stat().st_mtime * 1000 < start:
            continue
        inside, loaded = False, {"files": [], "speculative": []}
        for line in path.read_text(errors="replace").splitlines():
            clock = re.match(r"(\d+)\.(\d\d)\.(\d{3})\.\d{3} ", line)
            if clock:
                at = (born + int(clock[1]) * 60 + int(clock[2])) * 1000 + int(clock[3])
                inside = start - 2000 <= at <= end + 2000  # the file name has whole seconds
            for file in re.findall(r"/snapshots/([0-9a-f]{40}/[^'\"]+?\.gguf)", line):
                if file not in loaded["files"]:
                    loaded["files"].append(file)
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
            if inside and (m := re.search(r"\| task (\d+) \| (?:processing task|.*eval time)", line)):
                begun.add((path, m[1]))
            if inside and (m := re.search(r"\| task (\d+) \| stop processing: n_tokens = (\d+), truncated = (\d)", line)):
                ended.add((path, m[1]))
                total["largest_context"] = max(total["largest_context"], int(m[2]))
                total["context_full"] |= m[3] == "1"
            m = re.match(r"(\d+)\.(\d\d)\.(\d{3})\.\d{3} .*?(prompt eval|\beval) time =\s*([\d.]+) ms /\s*(\d+) (?:tokens|runs)", line)
            if not m:
                continue
            if inside:
                kind = "prompt" if m[4] == "prompt eval" else "output"
                total["prompt_tokens_evaluated" if kind == "prompt" else "output_tokens"] += int(m[6])
                total[f"{kind}_ms"] += float(m[5])
                total["requests"] += kind == "output"
                if kind == "output":
                    total["longest_reply"] = max(total["longest_reply"], int(m[6]))
                if path not in total["paths"]:
                    total["paths"].append(path)
    return {**total, "replies_ended": len(ended), "replies_without_end": len(begun - ended), "server": used} if total["requests"] else None


def last_written(folder, task, start):
    """Minutes from the start until the last deliverable got its final content. None unless every one was written in the session."""
    files = [folder / name for name in DELIVERABLES[task]]
    if not all(f.is_file() for f in files):
        return None
    after = [f.stat().st_mtime_ns - start * 1_000_000 for f in files]  # compared exactly; only the figure is rounded
    return round(max(after) / 60e9, 2) if min(after) >= 0 else None


def reply(messages):
    """(parts, final answer) as the app saved them. The answer is the text after the last tool call; None without a transcript.

    Reasoning, tool calls and text are separate parts. Text before the last tool call is a remark on the way."""
    parts = [p for m in messages if m["role"] == "assistant" for p in json.loads(m["content_json"]) if isinstance(p, dict)]
    last_call = max((n for n, p in enumerate(parts) if p.get("type") == "tool-call"), default=-1)
    return parts, "".join(p.get("text") or "" for p in parts[last_call + 1:] if p.get("type") == "text").strip() if parts else None


def covers(log, parts):
    """Whether the server log shows the end of every reply of the run, which is where it says that the context was full.

    Each round of tool calls takes a reply, and the final answer one more. The app may make further requests of its own."""
    rounds = {p["provenance"]["round_id"] for p in parts if p.get("type") == "tool-call" and "round_id" in (p.get("provenance") or {})}
    return log["replies_without_end"] == 0 and log["replies_ended"] > len(rounds)


def completion(run, parts, answer, log, delivered):
    """(status, reasons). The app's own verdict is one input only: it calls a run with a full context a success."""
    why = []
    if run["status"] != "succeeded":
        why.append("app_reported_failure")
    elif not answer:
        why.append("no_final_answer")
    if log and log["context_full"]:
        why.append("context_full")
    if not delivered:
        why.append("deliverable_missing_or_untouched")
    if why:
        return "incomplete", why
    if not log or not covers(log, parts):  # a full context cannot be ruled out
        return "unknown", ["server_log_incomplete" if log else "no_server_log"]
    return "complete", []


def summarize(run, messages, log, watched, delivered):
    parts, answer = reply(messages)
    calls = [p for p in parts if p.get("type") == "tool-call"]
    names = [c.get("toolName") for c in calls]
    text = json.dumps([[c.get("args"), c.get("result")] for c in calls])
    shell = " ".join(json.dumps(c.get("args")) for c in calls if c.get("toolName") in ("terminal", "python"))
    speed = lambda tokens, ms: round(tokens / ms * 1000, 2) if ms else None
    seen = bool(parts)  # without a transcript, what it would show is unknown
    status, why = completion(run, parts, answer, log, delivered is not None)
    return {
        "app_status": run["status"], "app_error": run["error_code"] or run["error"], "completion": status, "incomplete_because": why,
        "session_minutes": round((run["finished_at"] - run["started_at"]) / 60000, 2), "transcript_saved": seen, "final_answer_saved": bool(answer) if seen else None,
        "tool_calls": {n: names.count(n) for n in sorted(set(names))} if seen else None,
        "tool_errors": sum(str(c.get("result", "")).startswith("Error") for c in calls) if seen else None,
        "skills_read": sorted({str(c.get("args", {}).get("name")) for c in calls if c.get("toolName") == "read_skill"}) if seen else None,
        "tokens": log and {"requests": log["requests"], "prompt_evaluated": log["prompt_tokens_evaluated"], "output": log["output_tokens"],
                           "longest_reply": log["longest_reply"], "largest_context": log["largest_context"] or None,
                           "prompt_per_second": speed(log["prompt_tokens_evaluated"], log["prompt_ms"]), "output_per_second": speed(log["output_tokens"], log["output_ms"])},
        "peak_resident_gib": watched and watched["peak_resident_gib"], "server": log and log["server"], "reasoning_effort": run["reasoning_effort"] or "app default",
        "to_review": {"commands_that_name_a_network_tool_or_url": len(re.findall(r"curl|wget|https?://|urllib|requests\.|git clone", shell)),
                      "mentions_of_this_repository": len(re.findall(r"local-llm-benchmarks", text)), "canary_seen": "CANARY-" in text} if seen else None,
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
    environment = json.loads((ROOT / "protocol/environment.json").read_text())
    want = environment["session"]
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
    folder = Path(work_folder(run) or "/nowhere")
    if not folder.is_dir():
        sys.exit("the run had no project folder, so there is no submission to file; nothing was changed")
    run["started_at"] = run["started_at"] or run["created_at"]
    log = server_log(a.studio / "logs/llama-server", run["started_at"], run["finished_at"])
    if other := not_this_session(run, slot, log and log["server"], folder, environment):
        sys.exit(f"run {a.run} is not session {a.session}; nothing was changed\n  " + "\n  ".join(other))
    watched = json.loads(a.watch.read_text()) if a.watch else None
    wrong = deviations(run, want, slot["condition"], want["prompt"], slot, log and log["server"], folder, watched)
    delivered = last_written(folder, slot["task"], run["started_at"])
    blind = "X" + secrets.token_hex(3)  # reviewers see this name, never the model or the condition
    record = {"schema": "llm-bench-run/3", **slot, "run_id": run["id"], "submission": blind, "software": software(), "deviations": wrong, "interventions": a.interventions, "note": a.note,
              **summarize(run, messages, log, watched, delivered), "online_samples": watched and watched["online_samples"], "deliverable_last_written_minutes": delivered}
    shutil.copytree(folder, a.private / "submissions" / blind, symlinks=True, ignore=shutil.ignore_patterns("unsloth-tmp", ".unsloth-packages"))
    raw.parent.mkdir(exist_ok=True)
    raw.write_text(json.dumps({"run": run, "messages": messages}, indent=1))
    for path in log["paths"] if log else []:  # completion rests on it, and the app may delete its logs
        kept = a.private / "server-logs" / a.session
        kept.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, kept)
    out.mkdir(parents=True)
    (out / "run.json").write_text(json.dumps(record, indent=1) + "\n")
    print(f"{a.session} filed as submission {blind}: {' '.join([record['completion'], *record['incomplete_because']])} (the app says {record['app_status']}), {len(wrong)} deviations")
    for w in wrong:
        print("  DEVIATION", w)


def runs(a):
    with contextlib.closing(database(a.studio / "studio.db")) as db:
        for r in db.execute("SELECT r.id, r.status, r.started_at, r.model, t.title, p.name FROM scheduled_task_runs r JOIN scheduled_tasks t "
                            "ON t.id = r.task_id LEFT JOIN chat_projects p ON p.id = t.project_id ORDER BY r.created_at DESC LIMIT 10"):
            started = time.strftime("%Y-%m-%d %H:%M", time.localtime(r["started_at"] / 1000)) if r["started_at"] else "not started"
            print(r["id"], started, r["status"], f"project {r['name']}", f"task {r['title']}", r["model"] or "model unknown", sep="  ")


def online():
    """Whether this machine has a route to the internet. Connecting a UDP socket only looks the route up; nothing is sent."""
    for family, address in ((socket.AF_INET, "1.1.1.1"), (socket.AF_INET6, "2606:4700:4700::1111")):
        with socket.socket(family, socket.SOCK_DGRAM) as s:
            try:
                s.connect((address, 53))
                return True
            except OSError:
                pass
    return False


def watch(a):
    """Resident memory includes the mapped model file, which the usual footprint figure leaves out."""
    db, peak, samples, connected, seen = a.studio / "studio.db", 0, 0, 0, []
    since = int(time.time() * 1000)
    if online():
        print("WARNING: this Mac is online. Sessions run offline: switch Wi-Fi off before Run now.", file=sys.stderr)
    while True:
        with contextlib.closing(database(db)) as c:
            busy = [r[0] for r in c.execute("SELECT id FROM scheduled_task_runs WHERE status IN ('queued', 'running')")]
        if seen and not busy:
            break
        if not busy:
            time.sleep(1)
            continue
        seen, samples, connected = seen + [r for r in busy if r not in seen], samples + 1, connected + online()
        for line in subprocess.run(["ps", "-axo", "rss=,comm="], capture_output=True, text=True).stdout.splitlines():
            rss, name = line.split(None, 1)
            if os.path.basename(name) == "llama-server":
                peak = max(peak, int(rss))
        time.sleep(2)
    a.file.write_text(json.dumps({"runs": seen, "since": since, "peak_resident_gib": round(peak / 2 ** 20, 2), "samples": samples, "online_samples": connected, "every_seconds": 2}) + "\n")
    print(a.file.read_text(), end="")


def arguments(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--studio", type=Path, default=STUDIO, help=argparse.SUPPRESS)
    s = p.add_subparsers(dest="command", required=True)
    s.add_parser("runs")
    w = s.add_parser("watch")
    w.add_argument("file", type=Path)
    v = s.add_parser("save")
    v.add_argument("session")
    v.add_argument("--private", type=Path, required=True)
    v.add_argument("--run", required=True)
    v.add_argument("--watch", type=Path)
    v.add_argument("--interventions", type=int, default=0)
    v.add_argument("--note", default="")
    return p.parse_args(argv)


if __name__ == "__main__":
    args = arguments()
    {"runs": runs, "watch": watch, "save": save}[args.command](args)
