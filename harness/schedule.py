#!/usr/bin/env python3
"""Write protocol/schedule.csv: 24 sessions, counterbalanced. The output is the same every time.

The plan has four rounds. In each round every model gets one task and runs both conditions of it back to back, so the two
sessions that are compared run close together on an already loaded model. Over the rounds every model meets every task,
the order of the models rotates, and A comes first in half of the pairs: for every model twice, for every task and in
every round at least once.

The three CIR-01 pairs are then moved to the front as batch 1, the pilot. Moving whole pairs changes neither the order
inside a pair nor the balance above."""
import csv
import itertools
from pathlib import Path

MODELS = ("Qwen4-35B-A3B", "LFM2.5-24B-A2B", "NemoChonk-Nano-95B-A7B-Preview")
TASKS = ("CIR-01", "DSP-01", "VDG-01", "OPS-01")
PILOT = "CIR-01"


def balanced(a_first):
    """a_first[round][model] is 1 when condition A runs first."""
    by_task = [sum(a_first[r][m] for r in range(4) for m in range(3) if (r + m) % 4 == t) for t in range(4)]
    return (all(sum(a_first[r][m] for r in range(4)) == 2 for m in range(3)) and all(0 < n < 3 for n in by_task)
            and all(0 < sum(row) < 3 for row in a_first))


def sessions():
    grids = (tuple(bits[r * 3:r * 3 + 3] for r in range(4)) for bits in itertools.product((1, 0), repeat=12))
    a_first = next(g for g in grids if balanced(g))
    rows = []
    for r in range(4):
        for m in ((r + i) % 3 for i in range(3)):
            for condition in "AB" if a_first[r][m] else "BA":
                rows.append({"batch": 1 if TASKS[(r + m) % 4] == PILOT else 2, "model": MODELS[m], "task": TASKS[(r + m) % 4], "condition": condition})
    rows = [{"session": f"S{i:02}", **row} for i, row in enumerate(sorted(rows, key=lambda row: row["batch"]), 1)]
    assert len({(s["model"], s["task"], s["condition"]) for s in rows}) == 24
    return rows


if __name__ == "__main__":
    out = Path(__file__).resolve().parent.parent / "protocol/schedule.csv"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, ["session", "batch", "model", "task", "condition"], lineterminator="\n")
        w.writeheader()
        w.writerows(sessions())
    print("wrote", out.name)
