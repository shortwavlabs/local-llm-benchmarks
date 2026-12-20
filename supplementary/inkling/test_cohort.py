#!/usr/bin/env python3
"""Checks that the cohort record stays what was frozen: python3 supplementary/inkling/test_cohort.py"""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


class Cohort(unittest.TestCase):
    def test_schedule_is_eight_balanced_pairs(self):
        rows = list(csv.DictReader((HERE / "protocol/schedule.csv").read_text().splitlines()))
        self.assertEqual([r["session"] for r in rows], [f"I{i:02d}" for i in range(1, 9)])
        pairs = [rows[i:i + 2] for i in range(0, 8, 2)]
        self.assertEqual([p[0]["task"] for p in pairs], ["CIR-01", "DSP-01", "VDG-01", "OPS-01"])
        self.assertTrue(all({r["condition"] for r in p} == {"A", "B"} and p[0]["task"] == p[1]["task"] for p in pairs))
        self.assertEqual(sum(p[0]["condition"] == "A" for p in pairs), 2)
        self.assertEqual({r["model"] for r in rows}, {"Inkling-2-Mini"})

    def test_session_settings_equal_sprint_01_except_the_model(self):
        mine, theirs = (json.loads(p.read_text()) for p in (HERE / "protocol/environment.json", REPO / "protocol/environment.json"))
        for key in ("tools", "prompt", "skills", "limits"):
            self.assertEqual(mine["session"][key], theirs["session"][key], key)
        self.assertEqual(list(mine["session"]["sampling"]), ["Inkling-2-Mini"])
        self.assertEqual(mine["software"], theirs["software"])
        self.assertEqual(mine["sandbox"], theirs["sandbox"])
        self.assertTrue(any(f["role"] == "weights" for m in mine["models"] for f in m["files"]))

    def test_collector_runs_the_frozen_source_with_this_root(self):
        out = subprocess.run([sys.executable, str(HERE / "collect.py"), "save", "S07", "--run", "x", "--private", "/nonexistent"], capture_output=True, text=True)
        self.assertIn("S07 is not in protocol/schedule.csv", out.stdout + out.stderr)  # this cohort's schedule, not Sprint 01's
        self.assertTrue((HERE / "tasks" / "CIR-01" / "TASK.md").samefile(REPO / "tasks/CIR-01/TASK.md"))


if __name__ == "__main__":
    unittest.main()
