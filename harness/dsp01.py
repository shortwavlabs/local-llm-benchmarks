"""DSP-01 scorer: builds the submitted header into the evaluator program, plain and sanitized."""
import re
import shutil
from pathlib import Path

from common import evaluate, run, tail

HERE = Path(__file__).resolve().parent
NUMERICAL = ["delay_accuracy", "interpolation", "modulation", "modulation_rate_change", "parameter_smoothing", "feedback_level", "sample_rate_independence", "mix_law"]
FUNCTIONAL = ["finite_output", "feedback_stability", "block_size_independence", "in_place", "reset", "defaults", "range_limits", "longest_delay", "no_allocation"]


def score(sub, checks, public, private, work):
    header = sub / "stereo_mod_delay.h"
    cases = (private / "vectors/DSP-01/cases.txt" if private else public.parent / "public-cases.txt").read_text()
    built, why, warnings = False, "stereo_mod_delay.h missing", 0
    if header.is_file():
        shutil.copy(header, work)
        shutil.copy(HERE / "dsp01_test.cpp", work)
        (work / "second.cpp").write_text('#include "stereo_mod_delay.h"\nint second() { StereoModDelay d; d.prepare(48000); return 0; }\n')
        code, _, err = run(["clang++", "-std=c++17", "-O2", "-Wall", "-Wextra", "dsp01_test.cpp", "second.cpp", "-o", "plain"], work, 120)
        built = code == 0
        warnings = len(re.findall(r"stereo_mod_delay\.h:\d+:\d+: warning", err))
        why = "" if built else tail(err)
    checks.add("functional", "compiles", built, why)

    found, done = {}, False
    if built:
        found, done, why = evaluate("./plain", work, 180, cases)
    for group, names in (("numerical", NUMERICAL), ("functional", FUNCTIONAL)):
        for name in names:
            ok, detail = found.get(name, (False, "not reported"))
            checks.add(group, name, ok and done, detail if done else why)

    clean = False
    if built and why != "timed out":  # a program that hangs plain hangs sanitized too
        code, _, err = run(["clang++", "-std=c++17", "-O1", "-g", "-DSANITIZED", "-fsanitize=address,undefined", "-fno-sanitize-recover=all",
                            "dsp01_test.cpp", "-o", "san"], work, 180)
        why = tail(err)
        if code == 0:
            _, clean, why = evaluate("./san", work, 420, cases)
    checks.add("functional", "sanitizers", clean, "" if clean else why)
    checks.add("quality", "no_warnings", built and not warnings, f"{warnings} warnings" if built else "not built")
