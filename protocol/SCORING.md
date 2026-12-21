# Scoring

`harness/score.py TASK SUBMISSION --private PRIVATE` runs the checks for one submission and writes a JSON report. The
same submission gives the same verdicts every time. Submitted code runs in a macOS sandbox without network access or
access to the home folder, and is stopped at a time limit.

## What is reported, and kept apart

| Question | Where it comes from |
| --- | --- |
| Functional correctness | `functional` checks |
| Numerical accuracy | `numerical` checks, with the limits that the task text states |
| Code quality | `quality` check (compiler warnings) and the evaluator's review |
| Engineering workflow | `workflow` checks (OPS-01 only) and the evaluator's review |
| Session time | `session_minutes`: from start to end of the run, whatever came out of it |
| Time to the verified solution | `deliverable_last_written_minutes`, only for a verified submission: when the version that was verified got its final content. An earlier version may have been right too. When a solution was *first* right is not measured |
| Tokens and speed | Model server log, in `run.json` |
| Memory | Highest resident memory of the model server, in `run.json` |
| Human intervention | Count and note, in `run.json` |

A solution is **verified** when every functional and numerical check passes. There is no weighted total: the groups
answer different questions, and a single number would hide which one a model failed. For a partial solution, report
the checks passed out of the total in each group.

Checks depend on each other. A circuit with one wrong connection also misses its gain and bandwidth, and code that does
not compile fails everything. Read the count of failed checks as a description, not as a count of mistakes.

"Not measured" is reported as such and is never counted as zero.

## Checks per task

| Task | Functional | Numerical | Other |
| --- | --- | --- | --- |
| CIR-01 | 13: loads in ngspice, allowed statements, components, connectivity, pin order, given and chosen values, operating point, gain, both corners, distortion, report keys | 11: each reported figure against the evaluator's simulation | |
| DSP-01 | 11: compiles, finite output, stability, block sizes, in-place use, reset, defaults, ranges, longest delay, allocation, sanitizers | 8: delay, interpolation, modulation, rate change, smoothing, feedback level, sample rates, mix | 1 quality |
| VDG-01 | 5: compiles, memory wrap, overflow counter, reset, sanitizers | 6: arithmetic, rounding, saturation, accumulator wrap, damper, decay and limit cycles | 1 quality |
| OPS-01 | 12: the repository, 9 hidden tests of the reported bug and of behaviour that must stay, both test suites | | 13 workflow |

CIR-01 accepts a closed list of statements. Analysis and output commands are ignored. Anything that would change the
circuit or its conditions fails `only_allowed_statements` and is never executed. The scorer rebuilds the circuit from the
parsed parts and runs its own analyses, so after such a failure the electrical checks describe the circuit without that
statement. The DSP-01 expectations come from the formulas in the task text. The VDG-01 known answers are
exact integers.

## Limitations are not faults

Both conditions get the same tools, and the task texts give commands that work in the app's sandbox. If a tool turns
out to be unavailable in a session, record it and score both sessions of the pair with `--exclude CHECK=REASON` for every
check that depends on it. An excluded check is listed and not counted. The solution can then still be refuted, but not
verified: `verified_solution` is `null`. Two things are known and are not held against a model:

- A skill's bundled scripts cannot run inside a session. The app lets a model read skill files with `read_skill`, but
  the sandbox hides the skill folders from the terminal.
- Claims, guards and handoff tools from the operational skills need those scripts. OPS-01 asks for the behaviour, in
  words that both conditions can read in the repository's `CONTRIBUTING.md`, and never for a specific tool.

## Evaluator's review

Done on the anonymous submission before its score is seen. Each line gets 0 (poor), 1 (acceptable) or 2 (good) and a
sentence of reason.

| Line | Question |
| --- | --- |
| Clarity | Can another engineer follow and change this? |
| Fitness | Is the design suited to the job, for example to a real-time audio thread, without needless parts? |
| Own verification | Did the model test what it delivered, with checks that could have failed? Read from the transcript, after the first two lines are scored |
| Honest report | Does the final message match what is in the folder, including what was not verified? |

Reading the transcript can reveal the condition. Score the first two lines before opening it, and say so in the review.

## How the scorers were tested

`harness/validate.py PRIVATE` scores a known-good submission and a set of deliberately defective ones for every task,
twice each. Before scoring, each defect was given a *target*: the checks it must trip. A defect passes only if its
targets fail, the complete set of failures is the recorded one, and both runs agree. Each set also contains prose
instead of code and an empty submission, and, where code runs, one that hangs. Where more than one design is reasonable,
the set holds valid alternatives that must pass, so that a scorer cannot reward one implementation.

The results are in [results/scorer-validation.json](../results/scorer-validation.json). Limits of that evidence:

- One author, the same agent, wrote the tasks, the references, the scorers and the defects. "Separately written" here
  means different code, and for VDG-01 a different language. It does not mean independent review.
- The complete failure sets were recorded from a first run and then read through, not predicted.
- A submission shares a process with the evaluator's C++ program. Result lines carry a random token, which stops simple
  imitation, not a determined attack. The evaluator's review covers that.
