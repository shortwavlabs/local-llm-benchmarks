"""VDG-01 scorer: exact known answers, plain and sanitized."""
import re
import shutil
from pathlib import Path

from common import evaluate, run, tail

HERE = Path(__file__).resolve().parent
NUMERICAL = ["arithmetic", "rounding", "saturation", "accumulator_wrap", "damper", "decay_and_limit_cycle"]
FUNCTIONAL = ["memory_wrap", "overflow_count", "reset_and_configure"]


def score(sub, checks, public, private, work):
    header = sub / "fixed_comb.h"
    vectors = (private / "vectors/VDG-01/vectors.txt" if private else public / "example_vectors.txt").read_text()
    built, why, warnings = False, "fixed_comb.h missing", 0
    if header.is_file():
        shutil.copy(header, work)
        shutil.copy(HERE / "vdg01_test.cpp", work)
        (work / "second.cpp").write_text('#include "fixed_comb.h"\nint second() { FixedComb c; return c.process(1); }\n')
        code, _, err = run(["clang++", "-std=c++17", "-O2", "-Wall", "-Wextra", "vdg01_test.cpp", "second.cpp", "-o", "plain"], work, 120)
        built = code == 0
        warnings = len(re.findall(r"fixed_comb\.h:\d+:\d+: warning", err))
        why = "" if built else tail(err)
    checks.add("functional", "compiles", built, why)

    found, done = {}, False
    if built:
        found, done, why = evaluate("./plain", work, 60, vectors)
    for group, names in (("numerical", NUMERICAL), ("functional", FUNCTIONAL)):
        for name in names:
            ok, detail = found.get(name, (False, "not reported"))
            checks.add(group, name, ok and done, detail if done else why)

    clean = False
    if built and why != "timed out":
        code, _, err = run(["clang++", "-std=c++17", "-O1", "-g", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                            "vdg01_test.cpp", "-o", "san"], work, 180)
        why = tail(err)
        if code == 0:
            _, clean, why = evaluate("./san", work, 120, vectors)
    checks.add("functional", "sanitizers", clean, "" if clean else why)
    checks.add("quality", "no_warnings", built and not warnings, f"{warnings} warnings" if built else "not built")
