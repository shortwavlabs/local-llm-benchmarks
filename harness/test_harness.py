#!/usr/bin/env python3
"""Checks for the parts of the harness that validate.py does not cover. Run: python3 harness/test_harness.py"""
import contextlib
import io
import json
import os
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))
import cir01  # noqa: E402
import collect  # noqa: E402
import new_session  # noqa: E402
import schedule  # noqa: E402

WANT = json.loads((collect.ROOT / "protocol/environment.json").read_text())["session"]
BORN = 1_800_000_000


class CollectTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        (self.base / "studio/logs/llama-server").mkdir(parents=True)
        (self.base / "work").mkdir()
        (self.base / "work/amp.cir").write_text("x")
        self.slot = next(s for s in schedule.sessions() if s["condition"] == "B")

    def tearDown(self):
        self.tmp.cleanup()

    def app(self, name=None, context=WANT["limits"]["context_tokens"], **change):
        """A database with the columns the collector reads, as the app defines them, holding one finished run."""
        name = name or self.slot["session"].lower()
        task = {"id": "t", "prompt": WANT["prompt"], "model": "m", "reasoning_effort": None, "tools_json": json.dumps(WANT["tools"]),
                "skills_json": json.dumps(WANT["skills"]["names"]), "access": "sandboxed", "sandbox_level": "high", "max_tool_calls": WANT["limits"]["tool_calls"],
                "max_run_minutes": WANT["limits"]["minutes"], "mcp_server_ids_json": "[]", "web_search": 0, "thread_id": None, "project_id": "p", **change}
        project = {"id": "p", "name": name, "root_path": str(self.base), "working_folder": str(self.base / "work")}
        run = {"id": "r", "task_id": "t", "status": "succeeded", "started_at": (BORN + 60) * 1000, "finished_at": (BORN + 180) * 1000,
               "thread_id": "c", "model": f"unsloth/{self.slot['model']}-GGUF:Q8", "error_code": None, "error": None}
        answer = [{"type": "tool-call", "toolName": "read_skill", "args": {"name": "dsp"}, "result": "ok"},
                  {"type": "tool-call", "toolName": "terminal", "args": {"command": "curl https://example.com"}, "result": "Error: no"}, {"type": "text", "text": "done"}]
        with contextlib.closing(sqlite3.connect(self.base / "studio/studio.db")) as db:
            for name, row in (("scheduled_tasks", task), ("scheduled_task_runs", run), ("chat_projects", project)):
                db.execute(f"CREATE TABLE {name} ({', '.join(row)})")
                db.execute(f"INSERT INTO {name} VALUES ({', '.join('?' * len(row))})", list(row.values()))
            db.execute("CREATE TABLE chat_messages (thread_id, role, content_json, metadata_json, created_at)")
            db.executemany("INSERT INTO chat_messages VALUES ('c', ?, ?, '{}', ?)", [("user", json.dumps([{"type": "text", "text": "q"}]), 1), ("assistant", json.dumps(answer), 2)])
            db.commit()
        line = "{}.{:02}.000.000 I slot print_timing: id  0 | task 1 | {} time =  {} ms /  {} tokens (x)\n"
        log = self.base / f"studio/logs/llama-server/llama-{BORN}-port-1-try0.log"
        sampler = "0.00.000.000 I print_info: build 1 (abc) with x\n0.10.000.000 I srv load_model: initializing, n_slots = 1, n_ctx_slot = {}, x\n".format(context)
        values = " top_k = {top_k:.0f}, top_p = {top_p:.3f}, min_p = {min_p:.3f}, xtc_probability = 0.000, temp = {temp:.3f}\n"
        log.write_text(
            sampler + line.format(0, 30, "prompt eval", 10, 999) + line.format(0, 30, "       eval", 10, 999)         # before the run
            + "1.29.000.000 I slot launch_slot_: sampler params:\n" + values.format(**WANT["sampling"][self.slot["model"]]) + line.format(1, 30, "prompt eval", 500.0, 1000) + line.format(1, 31, "       eval", 2000.0, 100)
            + line.format(2, 30, "prompt eval", 500.0, 500) + line.format(2, 31, "       eval", 2000.0, 60)
            + line.format(9, 0, "       eval", 10, 999))                                                    # after it
        os.utime(log, (BORN + 600, BORN + 600))

    def save(self):
        argv = ["--studio", str(self.base / "studio"), "save", self.slot["session"], "--private", str(self.base / "private")]
        (self.base / "private").mkdir(exist_ok=True)
        (self.base / "repo").mkdir(exist_ok=True)
        real = collect.ROOT
        with mock.patch.object(collect, "ROOT", self.base / "repo"), contextlib.redirect_stdout(io.StringIO()):
            if not (self.base / "repo/protocol").exists():
                (self.base / "repo/protocol").symlink_to(real / "protocol")
            collect.save(collect.arguments(argv))
        return json.loads((self.base / "repo/results" / self.slot["session"] / "run.json").read_text())

    def test_figures(self):
        self.app()
        got = self.save()
        self.assertEqual(got["deviations"], [])
        self.assertEqual(got["tokens"], {"requests": 2, "prompt_evaluated": 1500, "output": 160, "prompt_per_second": 1500.0, "output_per_second": 40.0})
        self.assertEqual((got["minutes"], got["tool_calls"], got["tool_errors"], got["skills_read"]), (2.0, {"read_skill": 1, "terminal": 1}, 1, ["dsp"]))
        self.assertEqual(got["to_review"]["commands_that_name_a_network_tool_or_url"], 2)
        self.assertTrue((self.base / "private/submissions" / got["submission"] / "amp.cir").is_file())
        self.assertEqual((got["server"]["context_tokens"], got["server"]["slots"], got["server"]["build"]), (131072, 1, "1 (abc)"))
        with self.assertRaises(SystemExit):
            self.save()  # never overwrites a collected session

    def test_deviations_are_reported(self):
        self.app(name="S99", context=65536, skills_json=json.dumps(["dsp"]), tools_json=json.dumps(["code", "web_search"]), sandbox_level="low", prompt="Something else")
        self.assertEqual({d.split(":")[0] for d in self.save()["deviations"]}, {"skills", "tools", "sandbox level", "prompt", "context", "project"})

    def test_no_project_is_refused(self):
        self.app(project_id=None)
        with self.assertRaises(SystemExit):
            self.save()
        self.assertFalse((self.base / "private/submissions").exists())


class RestTest(unittest.TestCase):
    def test_schedule(self):
        rows = schedule.sessions()
        self.assertEqual(len(rows), 24)
        for a, b in zip(rows[::2], rows[1::2]):
            self.assertEqual((a["model"], a["task"], a["condition"] + b["condition"] in ("AB", "BA")), (b["model"], b["task"], True))
        firsts = [(r["model"], r["task"]) for r in rows[::2] if r["condition"] == "A"]
        self.assertEqual([sum(m == f[0] for f in firsts) for m in schedule.MODELS], [2, 2, 2])
        self.assertTrue(all(0 < sum(t == f[1] for f in firsts) < 3 for t in schedule.TASKS))

    def test_sessions_are_identical(self):
        for task in new_session.TASKS:
            with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
                self.assertEqual(new_session.build(task, Path(a)), new_session.build(task, Path(b)))

    def test_spice_numbers(self):
        for text, value in (("3.3k", 3300), ("47u", 47e-6), ("1MEG", 1e6), ("1m", 1e-3), ("10uF", 1e-5), ("2.2e3", 2200), ("390", 390), (".5p", .5e-12)):
            self.assertAlmostEqual(cir01.number(text) / value, 1)
        for text in ("{R}", "", "k3", "1 k"):
            self.assertRaises(ValueError, cir01.number, text)


if __name__ == "__main__":
    unittest.main()
