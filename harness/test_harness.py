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
import common  # noqa: E402
import new_session  # noqa: E402
import schedule  # noqa: E402

ENVIRONMENT = json.loads((collect.ROOT / "protocol/environment.json").read_text())
WANT = ENVIRONMENT["session"]
BORN = 1_800_000_000


class CollectTest(unittest.TestCase):
    watched = {"runs": ["r"], "since": BORN * 1000, "peak_resident_gib": 1.5, "samples": 9, "online_samples": 0}

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        (self.base / "studio/logs/llama-server").mkdir(parents=True)
        (self.base / "work").mkdir()
        self.slot = next(s for s in schedule.sessions() if s["condition"] == "B")
        self.assertEqual(self.slot["task"], "CIR-01")
        (self.base / "work/TASK.md").write_bytes((collect.ROOT / "tasks/CIR-01/TASK.md").read_bytes())
        for name, minute in (("amp.cir", 1.5), ("report.json", 1.75)):  # after the start
            (self.base / "work" / name).write_text("x")
            os.utime(self.base / "work" / name, (BORN + 60 + minute * 60,) * 2)
        model = next(m for m in ENVIRONMENT["models"] if self.slot["model"] in m["repo"])
        self.weights = f"{model['revision']}/{model['files'][0]['name']}"

    def tearDown(self):
        self.tmp.cleanup()

    def app(self, name=None, context=WANT["limits"]["context_tokens"], weights=None, run_change=None, answer=None, extra_log=(), **change):
        """A database with the columns the collector reads, as the app defines them, holding one finished run."""
        name = name or self.slot["session"].lower()
        task = {"id": "t", "prompt": WANT["prompt"], "model": "m", "reasoning_effort": None, "tools_json": json.dumps(WANT["tools"]),
                "skills_json": json.dumps(WANT["skills"]["names"]), "access": "sandboxed", "sandbox_level": "high", "max_tool_calls": WANT["limits"]["tool_calls"],
                "max_run_minutes": WANT["limits"]["minutes"], "mcp_server_ids_json": "[]", "web_search": 0, "thread_id": None, "project_id": "p", **change}
        project = {"id": "p", "name": name, "root_path": str(self.base), "working_folder": str(self.base / "work")}
        run = {"id": "r", "task_id": "t", "status": "succeeded", "started_at": (BORN + 60) * 1000, "finished_at": (BORN + 180) * 1000,
               "thread_id": "c", "model": f"unsloth/{self.slot['model']}-GGUF", "error_code": None, "error": None, "created_at": BORN * 1000, **(run_change or {})}
        one_round = {"provenance": {"source": "local", "round_id": 0}}
        answer = answer or [{"type": "tool-call", "toolName": "read_skill", "args": {"name": "dsp"}, "result": "ok", **one_round},
                  {"type": "tool-call", "toolName": "terminal", "args": {"command": "curl https://example.com"}, "result": "Error: no", **one_round}, {"type": "text", "text": "done"}]
        with contextlib.closing(sqlite3.connect(self.base / "studio/studio.db")) as db:
            for name, row in (("scheduled_tasks", task), ("scheduled_task_runs", run), ("chat_projects", project)):
                db.execute(f"CREATE TABLE {name} ({', '.join(row)})")
                db.execute(f"INSERT INTO {name} VALUES ({', '.join('?' * len(row))})", list(row.values()))
            db.execute("CREATE TABLE chat_messages (thread_id, role, content_json, metadata_json, created_at)")
            db.executemany("INSERT INTO chat_messages VALUES ('c', ?, ?, '{}', ?)", [("user", json.dumps([{"type": "text", "text": "q"}]), 1), ("assistant", json.dumps(answer), 2)])
            db.commit()
        def request(minute, second, task, prompt, output, context):
            at, (prompt_ms, prompt_tokens), (output_ms, output_tokens) = f"{minute}.{second:02}.000.00", prompt, output
            return (f"{at}0 I slot launch_slot_: id  0 | task {task} | processing task, is_child = 0\n"
                    f"{at}1 I slot print_timing: id  0 | task {task} | prompt eval time = {prompt_ms} ms / {prompt_tokens} tokens (x)\n"
                    f"{at}2 I slot print_timing: id  0 | task {task} |        eval time = {output_ms} ms / {output_tokens} tokens (x)\n"
                    f"{at}3 I slot      release: id  0 | task {task} | stop processing: n_tokens = {context}, truncated = 0\n")
        log = self.base / f"studio/logs/llama-server/llama-{BORN}-port-1-try0.log"
        sampler = "0.00.000.000 I print_info: build 1 (abc) with x\n0.00.100.000 I srv load_model: loading model '/x/snapshots/{}'\n0.10.000.000 I srv load_model: initializing, n_slots = 1, n_ctx_slot = {}, x\n".format(weights or self.weights, context)
        values = " top_k = {top_k:.0f}, top_p = {top_p:.3f}, min_p = {min_p:.3f}, xtc_probability = 0.000, temp = {temp:.3f}\n"
        log.write_text(
            sampler + request(0, 30, 1, (10, 999), (10, 999), 99999)                                          # before the run
            + "1.29.000.000 I slot launch_slot_: sampler params:\n" + values.format(**WANT["sampling"][self.slot["model"]])
            + request(1, 30, 2, (500.0, 1000), (2000.0, 100), 1100) + request(2, 30, 3, (500.0, 500), (2000.0, 60), 1660)
            + "".join(f"{x}\n" for x in extra_log) + request(9, 0, 4, (10, 999), (10, 999), 99999))               # and after it
        os.utime(log, (BORN + 600, BORN + 600))

    def save(self):
        argv = ["--studio", str(self.base / "studio"), "save", self.slot["session"], "--run", "r", "--private", str(self.base / "private")]
        if self.watched:
            argv += ["--watch", str(self.base / "watch.json")]
        (self.base / "watch.json").write_text(json.dumps(self.watched))
        (self.base / "private").mkdir(exist_ok=True)
        (self.base / "repo").mkdir(exist_ok=True)
        real = collect.ROOT
        with mock.patch.object(collect, "ROOT", self.base / "repo"), contextlib.redirect_stdout(io.StringIO()):
            if not (self.base / "repo/protocol").exists():
                (self.base / "repo/protocol").symlink_to(real / "protocol")
                (self.base / "repo/tasks").symlink_to(real / "tasks")
            collect.save(collect.arguments(argv))
        return json.loads((self.base / "repo/results" / self.slot["session"] / "run.json").read_text())

    def test_figures(self):
        self.app()
        got = self.save()
        self.assertEqual(got["deviations"], [])
        self.assertEqual(got["tokens"], {"requests": 2, "prompt_evaluated": 1500, "output": 160, "longest_reply": 100, "largest_context": 1660, "prompt_per_second": 1500.0, "output_per_second": 40.0})
        self.assertEqual((got["session_minutes"], got["tool_calls"], got["tool_errors"], got["skills_read"]), (2.0, {"read_skill": 1, "terminal": 1}, 1, ["dsp"]))
        self.assertEqual(got["to_review"]["commands_that_name_a_network_tool_or_url"], 2)
        self.assertTrue((self.base / "private/submissions" / got["submission"] / "amp.cir").is_file())
        self.assertEqual((got["server"]["context_tokens"], got["server"]["slots"], got["server"]["build"]), (131072, 1, "1 (abc)"))
        self.assertEqual((got["app_status"], got["app_error"], got["completion"], got["incomplete_because"]), ("succeeded", None, "complete", []))
        self.assertEqual((got["run_id"], got["deliverable_last_written_minutes"], got["server"]["files"]), ("r", 1.75, [self.weights]))
        self.assertEqual((got["tokens"]["longest_reply"], got["schema"]), (100, "llm-bench-run/3"))
        self.assertEqual((got["transcript_saved"], got["final_answer_saved"]), (True, True))
        self.assertNotIn("verified_solution", got)  # only score.json says that
        with self.assertRaises(SystemExit):
            self.save()  # never overwrites a collected session

    def test_deviations_are_reported(self):
        self.app(context=65536, skills_json=json.dumps(["dsp"]), tools_json=json.dumps(["code", "web_search"]), sandbox_level="low", prompt="Something else")
        self.assertEqual({d.split(":")[0] for d in self.save()["deviations"]}, {"skills", "tools", "sandbox level", "prompt", "context"})

    def refused(self, **change):
        self.app(**change)
        with self.assertRaises(SystemExit):
            self.save()
        self.assertFalse((self.base / "private/submissions").exists() or (self.base / "repo/results").exists())

    def test_no_project_is_refused(self):
        self.refused(project_id=None)

    def test_another_session_is_refused(self):
        self.refused(name="S99")

    def test_another_model_is_refused(self):
        self.refused(run_change={"model": "unsloth/Another-GGUF"})

    def test_another_quantization_is_refused(self):
        self.refused(weights=self.weights.replace("Q8", "Q4"))

    def test_another_task_is_refused(self):
        (self.base / "work/TASK.md").write_text("# DSP-01: stereo modulated delay\n")
        self.refused()

    def test_an_unfinished_or_unknown_run_is_refused(self):
        self.refused(run_change={"status": "running"})
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            collect.arguments(["save", "S01", "--private", "x"])  # no run id

    def test_missing_variant_evidence_and_a_changed_task_are_deviations(self):
        (self.base / "work/TASK.md").write_text((self.base / "work/TASK.md").read_text() + "edited")
        self.app(weights="elsewhere.gguf")
        self.assertEqual({d.split(":")[0] for d in self.save()["deviations"]}, {"model file evidence in the server log", "TASK.md is as it was given"})

    def watch_deviations(self, watched):
        self.app()
        self.watched = watched
        return [d.split(":")[0] for d in self.save()["deviations"]]

    def test_an_online_run_is_a_deviation(self):
        self.assertEqual(self.watch_deviations({**self.watched, "online_samples": 1}), ["samples with a route to the internet"])

    def test_the_watch_file_of_another_run_is_a_deviation(self):
        self.assertEqual(self.watch_deviations({**self.watched, "runs": ["another"]}), ["watched from before it started"])

    def test_a_watcher_started_late_is_a_deviation(self):
        self.assertEqual(self.watch_deviations({**self.watched, "since": (BORN + 61) * 1000}), ["watched from before it started"])

    def test_an_unwatched_run_is_filed_with_deviations(self):
        self.assertEqual(self.watch_deviations(None), ["watched from before it started", "samples with a route to the internet"])

    def test_a_run_that_timed_out_is_kept(self):
        """The app saves no chat for a failed run."""
        self.app(run_change={"status": "failed", "error_code": "time_limit", "thread_id": None, "model": None})
        (self.base / "work/report.json").unlink()
        got = self.save()
        self.assertEqual((got["app_status"], got["app_error"], got["completion"], got["transcript_saved"], got["deviations"]), ("failed", "time_limit", "incomplete", False, []))
        self.assertEqual(got["incomplete_because"], ["app_reported_failure", "deliverable_missing_or_untouched"])
        self.assertEqual([got[k] for k in ("final_answer_saved", "tool_calls", "tool_errors", "skills_read", "to_review", "deliverable_last_written_minutes")], [None] * 6)
        self.assertEqual((got["session_minutes"], got["tokens"]["output"]), (2.0, 160))
        self.assertTrue((self.base / "private/submissions" / got["submission"] / "amp.cir").is_file())


    def mode(self, name, files=("amp.cir", "report.json")):
        """Save a run that ended in one of the ways in the fixtures, leaving only these deliverables. The app calls each one succeeded."""
        mode = json.loads((Path(__file__).parent / "fixtures/failure-modes.json").read_text())[name]
        for f in {"amp.cir", "report.json"} - set(files):
            (self.base / "work" / f).unlink()
        self.app(answer=mode["parts"], extra_log=mode["log"])
        got = self.save()
        self.assertEqual((got["app_status"], got["transcript_saved"]), ("succeeded", True))
        return got

    def test_a_run_ended_by_an_unknown_tool_is_incomplete(self):
        got = self.mode("unknown-tool", files=())
        self.assertEqual((got["completion"], got["incomplete_because"], got["tool_calls"]), ("incomplete", ["deliverable_missing_or_untouched"], {"terminal": 1}))

    def test_a_full_context_is_incomplete_and_keeps_what_there_is(self):
        got = self.mode("context-full", files=("amp.cir",))
        self.assertEqual((got["completion"], got["incomplete_because"]), ("incomplete", ["context_full", "deliverable_missing_or_untouched"]))
        self.assertEqual((got["tokens"]["longest_reply"], got["tokens"]["largest_context"]), (90000, 131050))
        self.assertTrue((self.base / "private/submissions" / got["submission"] / "amp.cir").is_file())  # the half that was written
        kept = json.loads((self.base / "private/transcripts" / f"{self.slot['session']}.json").read_text())
        self.assertIn("I will write the file now", json.dumps(kept["messages"]))

    def test_a_full_context_is_incomplete_even_with_both_files(self):
        got = self.mode("context-full")
        self.assertEqual((got["completion"], got["incomplete_because"]), ("incomplete", ["context_full"]))

    def test_reasoning_and_tool_calls_are_not_a_final_answer(self):
        """Nor is text before the last tool call, or blank text after it."""
        got = self.mode("no-final-answer")
        self.assertEqual((got["completion"], got["incomplete_because"], got["final_answer_saved"]), ("incomplete", ["no_final_answer"], False))

    def test_a_reply_without_an_end_in_the_log_leaves_completion_unknown(self):
        got = self.mode("reply-without-an-end")
        self.assertEqual((got["completion"], got["incomplete_because"]), ("unknown", ["server_log_incomplete"]))

    def test_a_log_with_fewer_replies_than_the_session_leaves_completion_unknown(self):
        got = self.mode("log-shorter-than-the-session")
        self.assertEqual((got["completion"], got["incomplete_because"]), ("unknown", ["server_log_incomplete"]))

    def test_a_known_reason_outweighs_an_incomplete_log(self):
        got = self.mode("log-shorter-than-the-session", files=())
        self.assertEqual((got["completion"], got["incomplete_because"]), ("incomplete", ["deliverable_missing_or_untouched"]))

    def written(self, amp, report):
        """What last_written says when the two files were written so many seconds after the start."""
        for name, seconds in (("amp.cir", amp), ("report.json", report)):
            os.utime(self.base / "work" / name, (BORN + 60 + seconds,) * 2)
        return collect.last_written(self.base / "work", "CIR-01", (BORN + 60) * 1000)

    def test_every_deliverable_must_be_written_in_the_session(self):
        self.assertIsNone(self.written(-30, 60))
        self.assertIsNone(self.written(60, -30))
        self.assertEqual(self.written(30, 60), 1.0)

    def test_the_start_is_compared_before_rounding(self):
        self.assertEqual(self.written(0.1, 0.05), 0.0)  # both at once after the start: delivered
        self.assertIsNone(self.written(-0.1, 0.1))  # rounds to the start, but was there before

    def test_an_immediate_delivery_is_complete(self):
        self.written(0.1, 0.1)
        self.app()
        got = self.save()
        self.assertEqual((got["completion"], got["deliverable_last_written_minutes"]), ("complete", 0.0))

    def test_without_a_server_log_completion_is_unknown(self):
        self.app()
        for log in (self.base / "studio/logs/llama-server").iterdir():
            log.unlink()
        got = self.save()
        self.assertEqual((got["completion"], got["incomplete_because"], got["tokens"]), ("unknown", ["no_server_log"], None))

    def test_a_repository_without_a_new_commit_is_not_a_deliverable(self):
        """OPS-01 starts with a repository, so the path exists from the beginning."""
        log = self.base / "work/tonekit/.git/logs/HEAD"
        log.parent.mkdir(parents=True)
        log.write_text("first commit")
        os.utime(log, (BORN,) * 2)  # before the run
        self.assertIsNone(collect.last_written(self.base / "work", "OPS-01", (BORN + 60) * 1000))
        os.utime(log, (BORN + 120,) * 2)
        self.assertEqual(collect.last_written(self.base / "work", "OPS-01", (BORN + 60) * 1000), 1.0)

    def test_the_server_log_is_kept(self):
        """The status rests on it, and the app may delete its logs."""
        self.app()
        self.save()
        kept = self.base / "private/server-logs" / self.slot["session"]
        self.assertEqual([f.name for f in kept.iterdir()], [f"llama-{BORN}-port-1-try0.log"])


class WatchTest(unittest.TestCase):
    def test_it_samples_only_while_a_run_is_active(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "studio.db").touch()
            states = iter(["succeeded", "running", "running", "running", "succeeded"])  # an old run, then this one
            connected = iter([False, False, True, False])  # before the run, then one sample each
            with contextlib.closing(sqlite3.connect(Path(tmp) / "studio.db")) as db:
                db.execute("CREATE TABLE scheduled_task_runs (id, status)")
                db.execute("INSERT INTO scheduled_task_runs VALUES ('r', ?)", (next(states),))
                db.commit()

                def sleep(_):
                    db.execute("UPDATE scheduled_task_runs SET status = ?", (next(states),))
                    db.commit()
                with mock.patch.object(collect.time, "sleep", sleep), mock.patch.object(collect, "online", lambda: next(connected)), contextlib.redirect_stdout(io.StringIO()):
                    collect.watch(collect.arguments(["--studio", tmp, "watch", f"{tmp}/out.json"]))
            got = json.loads((Path(tmp) / "out.json").read_text())
        self.assertEqual((got["runs"], got["samples"], got["online_samples"]), (["r"], 3, 1))


class RestTest(unittest.TestCase):
    def test_revision_2_changes_nothing_that_decides_a_score(self):
        one, two = (json.loads((collect.ROOT / "protocol" / f).read_text()) for f in ("freeze.json", "freeze-2.json"))
        changed = {f for f in one["public"].keys() | two["public"].keys() if one["public"].get(f) != two["public"].get(f)}
        self.assertEqual(changed, {"harness/collect.py", "harness/freeze.py", "harness/test_harness.py", "harness/fixtures/failure-modes.json", "protocol/PROTOCOL.md"})
        self.assertEqual(one["private"], two["private"])  # references, hidden cases and defective submissions

    def test_excluded_checks(self):
        c = common.Checks()
        c.add("functional", "a", True), c.add("functional", "b", False), c.add("workflow", "w", False)
        self.assertIs(c.report("T")["verified_solution"], False)
        got = c.report("T", {"b": "no ngspice"})
        self.assertEqual((got["verified_solution"], got["groups"]["functional"], got["excluded"]), (None, {"passed": 1, "total": 1}, {"b": "no ngspice"}))
        self.assertIs(c.report("T", {"w": "no git"})["verified_solution"], False)
        self.assertIs(c.report("T", {"a": "x", "b": "x"})["verified_solution"], False)  # nothing left to judge
        self.assertRaises(ValueError, c.report, "T", {"c": "x"})

    def test_schedule(self):
        rows = schedule.sessions()
        self.assertEqual(len(rows), 24)
        self.assertEqual([r["task"] for r in rows[:6]], ["CIR-01"] * 6)
        self.assertEqual({r["model"] for r in rows[:6]}, set(schedule.MODELS))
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
        for text in ("{R}", "", "k3", "1 k", "5mil"):
            self.assertRaises(ValueError, cir01.number, text)

    def test_spice_sources(self):
        for text in ("DC 0 AC 1 SIN(0 50m 1k)", "0 ac 1 sin 0 0.05 1k", "SIN(0 50m 1k 0 0 0) AC 1 0", "ac=1 dc=0 sin(0,50m,1k)"):
            self.assertTrue(cir01.right_source("VIN", text), text)
        for text in ("DC 2 AC 1 SIN(0 50m 1k)", "AC 1 90 SIN(0 50m 1k)", "AC 1", "SIN(0 50m 1k)", "AC 1 SIN(0 50m 1k 0 0 90)", "AC 2 SIN(0 50m 1k)"):
            self.assertFalse(cir01.right_source("VIN", text), text)
        self.assertTrue(cir01.right_source("VCC", "12") and cir01.right_source("VCC", "DC 12"))
        self.assertFalse(cir01.right_source("VCC", "DC 12 AC 1"))
        for text in ("DC 0 DC 0", "pulse(0 1)", "DC 0 AC 1 SIN(0 50m 1k) trnoise(1)", "DC"):
            self.assertRaises(ValueError, cir01.source, text)


if __name__ == "__main__":
    unittest.main()
