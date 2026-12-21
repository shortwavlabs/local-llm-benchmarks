# Public-export inventory: proposed, for the owner's approval

Draft, 2026-12-20. Nothing has been exported, pushed or published. This lists everything the integration candidate would
make public, what would be added on approval and what stays private. The rules are in [PUBLIC-EXPORT.md](PUBLIC-EXPORT.md).

The candidate is the local branch `supplementary/inkling-cohort`. It is stacked on the Sprint 01 results (`sprint-01/results`), PR #2
(`sprint-01/collector-corrections`) and PR #1 (`sprint-01/benchmark-infrastructure`), so publishing it publishes all of them.

## 1. Committed files proposed for publication

| Class | Files |
|---|---:|
| Repository front matter | 2 |
| Tool: scoring, collection, preflight or tests | 16 |
| Sprint 02 proposal | 1 |
| Protocol, frozen record or schedule | 8 |
| Sprint 01 results: public scores, tables, report or policy | 12 |
| Sprint 01 run record | 24 |
| Inkling cohort: record, results, tables or tools | 11 |
| Inkling cohort frozen record | 2 |
| Task specification or public fixture | 27 |

103 files in all. Every committed file is listed in the appendix.

Already applied to the public scores (`results/sprint-01-scores.json`, `supplementary/inkling/inkling-scores.json`): no detail of a
hidden check, no detail of any CIR-01 check, no OPS-01 commit-message or changelog detail, and no local path. Every outcome
(passed or failed) and every group total is kept.

## 2. Proposed for publication on approval, not yet committed

The eight Inkling run records, `supplementary/inkling/results/I01/run.json` to `I08/run.json`. They have the same 29 fields as
the committed Sprint 01 run records, and contain no paths or personal details. All fields are proposed unchanged; they
would be added in one commit after approval. Without them, `supplementary/inkling/tables.py` cannot rebuild the cohort's tables.

| Field | Content | Proposed |
|---|---|---|
| `schema` | record format | publish |
| `session` | session name | publish |
| `batch` | cohort name | publish |
| `model` | model | publish |
| `task` | task | publish |
| `condition` | A or B, unblinded | publish |
| `run_id` | the app's run identifier; identifies nothing outside the app | publish |
| `submission` | anonymous submission ID used in review | publish |
| `software` | app and llama.cpp versions | publish |
| `deviations` | protocol deviations (none) | publish |
| `interventions` | human interventions (none) | publish |
| `note` | free note (empty) | publish |
| `app_status` | the app's status | publish |
| `app_error` | the app's error code | publish |
| `completion` | the collector's completion | publish |
| `incomplete_because` | why incomplete | publish |
| `session_minutes` | duration | publish |
| `transcript_saved` | whether the app kept a transcript | publish |
| `final_answer_saved` | whether a final message exists | publish |
| `tool_calls` | counts per tool | publish |
| `tool_errors` | count of failed tool calls | publish |
| `skills_read` | skill names read | publish |
| `tokens` | token counts and speeds | publish |
| `peak_resident_gib` | memory high-water mark | publish |
| `server` | model file names by revision, context, slots, draft type, build, sampling | publish |
| `reasoning_effort` | reasoning setting | publish |
| `to_review` | counters: network commands, repository mentions, canary | publish |
| `online_samples` | offline evidence | publish |
| `deliverable_last_written_minutes` | when the deliverable last changed | publish |

## 3. Withheld

In the repository checkout, untracked, never committed:

- `results/S01/score.json` to `S24/score.json` and `supplementary/inkling/results/I01/score.json` to `I08/score.json`: raw scorer output,
  which quotes hidden cases.
- `results/CIR-01-pilot-report.md`: the pilot's own draft report, superseded by the Sprint 01 report and holding CIR-01 details.

In the private folder, outside Git: hidden cases and known answers, reference and deliberately defective solutions, the
submissions, transcripts and server logs, the review packages and the reviewers' frozen records, both scoring passes, the
lock files and their amendment, the smoke-pair evidence, launch logs and working notes.

## 4. Checks on the candidate

Recorded in the commit that adds this file and in the owner's report: rebuilding both sets of public tables without any raw
scorer output, the harness tests, the frozen files, the leak scan and the state of PRs #1 and #2.

## 5. History rewritten before publication

Before the first push, the leak check found that the first Sprint 01 results commit carried an early
`results/sprint-01-scores.json` showing details this policy withholds: every CIR-01 check detail for S01 to S06 and the
OPS-01 commit-message and changelog details for six sessions. On the owner's decision, the nine commits that had never
been pushed were recreated with that one file version replaced by the policy-compliant version (the same outcomes,
details withheld). Authors, dates and messages are unchanged, and nothing already public was rewritten. The first two
commits differ only in that file; the other seven have identical content. The originals are kept privately.

| Original (reviewed, private) | Published | Commit |
|---|---|---|
| `e655937` | `9ec256a` | Add Sprint 01 results, tables and draft report |
| `20c0f0d` | `e6fdcf1` | Describe the skill catalog and LFM2.5's openings precisely |
| `f86c919` | `47e123b` | Apply the independent review's corrections to the Sprint 01 results |
| `366eb2c` | `0b2d612` | Freeze the supplementary Inkling cohort before any session |
| `f26ac19` | `9b960e9` | State the Inkling cohort's evidence as observed or reconstructed |
| `e4cbc02` | `16c0df3` | Record the Inkling smoke pair and the scheduled start |
| `0c10aa2` | `7b59f04` | Report the Inkling supplementary cohort and propose Sprint 02 questions |
| `2190dc7` | `f82b419` | Apply the final review's corrections and prepare the export inventory |
| `62b4c1d` | `1c4721d` | Add the eight Inkling run records, approved for publication |

Review records that name an original hash refer to the same content under the published hash, except the first two
commits' scores file.

## Appendix: every committed file

| File | Class |
|---|---|
| `.gitignore` | Repository front matter |
| `README.md` | Repository front matter |
| `harness/cir01.py` | Tool: scoring, collection, preflight or tests |
| `harness/collect.py` | Tool: scoring, collection, preflight or tests |
| `harness/common.py` | Tool: scoring, collection, preflight or tests |
| `harness/dsp01.py` | Tool: scoring, collection, preflight or tests |
| `harness/dsp01_test.cpp` | Tool: scoring, collection, preflight or tests |
| `harness/fixtures/failure-modes.json` | Tool: scoring, collection, preflight or tests |
| `harness/freeze.py` | Tool: scoring, collection, preflight or tests |
| `harness/new_session.py` | Tool: scoring, collection, preflight or tests |
| `harness/ops01.py` | Tool: scoring, collection, preflight or tests |
| `harness/preflight.py` | Tool: scoring, collection, preflight or tests |
| `harness/schedule.py` | Tool: scoring, collection, preflight or tests |
| `harness/score.py` | Tool: scoring, collection, preflight or tests |
| `harness/test_harness.py` | Tool: scoring, collection, preflight or tests |
| `harness/validate.py` | Tool: scoring, collection, preflight or tests |
| `harness/vdg01.py` | Tool: scoring, collection, preflight or tests |
| `harness/vdg01_test.cpp` | Tool: scoring, collection, preflight or tests |
| `proposals/sprint-02-questions.md` | Sprint 02 proposal |
| `protocol/ASSESSMENT.md` | Protocol, frozen record or schedule |
| `protocol/PILOT.md` | Protocol, frozen record or schedule |
| `protocol/PROTOCOL.md` | Protocol, frozen record or schedule |
| `protocol/SCORING.md` | Protocol, frozen record or schedule |
| `protocol/environment.json` | Protocol, frozen record or schedule |
| `protocol/freeze-2.json` | Protocol, frozen record or schedule |
| `protocol/freeze.json` | Protocol, frozen record or schedule |
| `protocol/schedule.csv` | Protocol, frozen record or schedule |
| `results/CIR-01-status-corrections.json` | Sprint 01 results: public scores, tables, report or policy |
| `results/EXPORT-INVENTORY.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/PUBLIC-EXPORT.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/README.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/S01/run.json` | Sprint 01 run record |
| `results/S02/run.json` | Sprint 01 run record |
| `results/S03/run.json` | Sprint 01 run record |
| `results/S04/run.json` | Sprint 01 run record |
| `results/S05/run.json` | Sprint 01 run record |
| `results/S06/run.json` | Sprint 01 run record |
| `results/S07/run.json` | Sprint 01 run record |
| `results/S08/run.json` | Sprint 01 run record |
| `results/S09/run.json` | Sprint 01 run record |
| `results/S10/run.json` | Sprint 01 run record |
| `results/S11/run.json` | Sprint 01 run record |
| `results/S12/run.json` | Sprint 01 run record |
| `results/S13/run.json` | Sprint 01 run record |
| `results/S14/run.json` | Sprint 01 run record |
| `results/S15/run.json` | Sprint 01 run record |
| `results/S16/run.json` | Sprint 01 run record |
| `results/S17/run.json` | Sprint 01 run record |
| `results/S18/run.json` | Sprint 01 run record |
| `results/S19/run.json` | Sprint 01 run record |
| `results/S20/run.json` | Sprint 01 run record |
| `results/S21/run.json` | Sprint 01 run record |
| `results/S22/run.json` | Sprint 01 run record |
| `results/S23/run.json` | Sprint 01 run record |
| `results/S24/run.json` | Sprint 01 run record |
| `results/SPRINT-01-REPORT.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/SPRINT-01-SUMMARY.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/reviews.json` | Sprint 01 results: public scores, tables, report or policy |
| `results/scorer-validation.json` | Sprint 01 results: public scores, tables, report or policy |
| `results/sprint-01-scores.json` | Sprint 01 results: public scores, tables, report or policy |
| `results/sprint-01-sessions.csv` | Sprint 01 results: public scores, tables, report or policy |
| `results/sprint-01-tables.md` | Sprint 01 results: public scores, tables, report or policy |
| `results/tables.py` | Sprint 01 results: public scores, tables, report or policy |
| `supplementary/inkling/INKLING-REPORT.md` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/README.md` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/SHA256SUMS` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/collect.py` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/inkling-scores.json` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/inkling-sessions.csv` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/inkling-tables.md` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/protocol/environment.json` | Inkling cohort frozen record |
| `supplementary/inkling/protocol/schedule.csv` | Inkling cohort frozen record |
| `supplementary/inkling/reviews.json` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/tables.py` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/tasks` | Inkling cohort: record, results, tables or tools |
| `supplementary/inkling/test_cohort.py` | Inkling cohort: record, results, tables or tools |
| `tasks/CIR-01/TASK.md` | Task specification or public fixture |
| `tasks/CIR-01/public/connectivity.json` | Task specification or public fixture |
| `tasks/CIR-01/public/models.lib` | Task specification or public fixture |
| `tasks/CIR-01/public/schematic.png` | Task specification or public fixture |
| `tasks/CIR-01/public/schematic.svg` | Task specification or public fixture |
| `tasks/DSP-01/TASK.md` | Task specification or public fixture |
| `tasks/DSP-01/public-cases.txt` | Task specification or public fixture |
| `tasks/DSP-01/public/example.cpp` | Task specification or public fixture |
| `tasks/OPS-01/TASK.md` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/.gitignore` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/CHANGELOG.md` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/CONTRIBUTING.md` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/ISSUE.md` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/README.md` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tests/__init__.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tests/test_process.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tests/test_wavio.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tonekit/__init__.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tonekit/cli.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tonekit/clip.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tonekit/process.py` | Task specification or public fixture |
| `tasks/OPS-01/public/repo/tonekit/wavio.py` | Task specification or public fixture |
| `tasks/OPS-01/public/uncommitted/README.md` | Task specification or public fixture |
| `tasks/OPS-01/public/uncommitted/notes/listening.txt` | Task specification or public fixture |
| `tasks/OPS-01/public/uncommitted/tonekit/cli.py` | Task specification or public fixture |
| `tasks/VDG-01/TASK.md` | Task specification or public fixture |
| `tasks/VDG-01/public/example_vectors.txt` | Task specification or public fixture |
