# Results

All 24 Sprint 01 sessions were run on 2026-12-19 and 20, reviewed blind, scored and unblinded. The draft report is
[SPRINT-01-REPORT.md](SPRINT-01-REPORT.md), with a short [research summary](SPRINT-01-SUMMARY.md); both await independent
review before publication. `scorer-validation.json` is evidence about the scoring tools, not about any model.

## What a session leaves behind

| Where | What | Public |
| --- | --- | --- |
| `results/S01/run.json` | Run manifest and figures, written by `collect.py save` | Yes, after review |
| `results/S01/score.json` | `score.py TASK PRIVATE/submissions/NAME --private PRIVATE --out results/S01/score.json` | No: details quote hidden cases |
| `results/sprint-01-scores.json` | `results/tables.py`: every outcome, figures except solution-bearing ones, no hidden-case details or local paths | Yes, after review; see [PUBLIC-EXPORT.md](PUBLIC-EXPORT.md) |
| `results/reviews.json` | The frozen blind review scores by anonymous name | Yes, after review |
| `PRIVATE/submissions/NAME/` | The working folder as the model left it, under an anonymous name | No |
| `PRIVATE/transcripts/S01.json` | The complete chat, if the app kept it, and the run's settings | No |
| `PRIVATE/server-logs/S01/` | The model server's log for the run, the evidence for `completion` and the token figures | No |
| `PRIVATE/reviews/NAME.md` | The evaluator's review, by anonymous name | Summary only |

Scores name hidden cases only by check and figure. Read each `score.json` before publishing it: details can quote a
submission.

## Submission format

The working folder itself is the submission. The scorer looks for:

| Task | Files |
| --- | --- |
| CIR-01 | `amp.cir`, `report.json` |
| DSP-01 | `stereo_mod_delay.h` |
| VDG-01 | `fixed_comb.h` |
| OPS-01 | `tonekit/` with its `.git` |

Other files are kept for the review and do not affect the score.

## Three statuses

They answer different questions, and none follows from another.

| Question | Field | Values |
| --- | --- | --- |
| What does the app say about its run? | `app_status`, `app_error` in `run.json` | The app's words, such as `succeeded` or `failed` with `time_limit`. It also says `succeeded` when the context was full |
| Did the session run to its own end and deliver? | `completion`, `incomplete_because` in `run.json` | `complete`, `incomplete` or `unknown`, with the reasons below |
| Is the solution right? | `verified_solution` in `score.json` | `true`, `false`, or `null` when a check was excluded |

| Reason | Meaning |
| --- | --- |
| `app_reported_failure` | The app ended the run, for example at the time limit |
| `no_final_answer` | The app reports success, but there is no text after the last tool call. Reasoning and remarks before a tool call are not an answer |
| `context_full` | The server cut a reply because the context was full. An incomplete session can still hold a right solution |
| `deliverable_missing_or_untouched` | At least one required file is missing or was not written during the session |
| `no_server_log` | Only with `unknown`: the server log has no figures for the run, so a full context cannot be ruled out |
| `server_log_incomplete` | Only with `unknown`: a reply has no end in the log, or the log has fewer replies than the session needed. Each round of tool calls takes one, and the final answer one more |

An incomplete session is an attempt. It is filed, scored and counted like any other.

## run.json

This is schema `llm-bench-run/3`. Batch 1 was recorded with `llm-bench-run/2`, which had one field, `outcome`, for the
first two questions. Those files are not changed; corrections are kept in a separate file.

| Field | Meaning |
| --- | --- |
| `session`, `batch`, `model`, `task`, `condition` | From `protocol/schedule.csv` |
| `submission` | Anonymous name. Remove it from the copy a reviewer sees |
| `deviations` | Settings that differ from the protocol; must be empty |
| `interventions`, `note` | Human actions, counted and described |
| `run_id` | The app's id of the run |
| `app_status`, `app_error`, `completion`, `incomplete_because` | See above |
| `session_minutes` | From start to end of the run |
| `deliverable_last_written_minutes` | When the last required file got its final content. `0.0` is a write in the first moments. `null` unless every required file was written during the session |
| `final_answer_saved` | Whether the transcript has text after the last tool call. `null` without a transcript |
| `transcript_saved` | `false` when the app kept no chat, as for a run that it reports as failed. Then `tool_calls`, `tool_errors`, `skills_read` and `to_review` are `null` |
| `tool_calls`, `tool_errors`, `skills_read` | What the model used |
| `tokens` | `prompt_evaluated` counts the prompt tokens processed, without those reused from the cache. `longest_reply` is the longest single reply, `largest_context` the most tokens held at the end of a reply. `null` when the log had no usable lines |
| `peak_resident_gib` | Highest resident memory of the model server, mapped weights included, sampled every 2 seconds. It seems to leave out memory that only the GPU uses, such as the context cache; see [ASSESSMENT.md](../protocol/ASSESSMENT.md). `null` if the run was not watched |
| `online_samples` | Samples during the run in which the Mac had a route to the internet; must be 0. `null` if not watched |
| `server`, `software` | Model files, context, slots, sampling and speculative methods that the model server logged for this run; versions of the app and the server |
| `to_review` | Signs of network use or of contact with benchmark material. A person decides what they mean |

A missing measurement stays `null`. Do not estimate it.

## Content identity of a session folder

`new_session.py` must print these values; they change whenever a task changes.

| Task | Identity |
| --- | --- |
| CIR-01 | `5d8eaa6540b26217691969ba492edca20368714d70a680242b3d22f47b3d79e2` |
| DSP-01 | `6ccf7c21d59fa944283a548a92892787689332edb6f7bbe9d478d6a0730a4a7f` |
| VDG-01 | `fa7304b61bf1e92da7e31e63e711fe4d11407c40cd429b24d991a3afbca6c470` |
| OPS-01 | `4510b26ffc50c1f650cb03e6209c28281a2ca686e3e8214b7875bbc190081ead` |
