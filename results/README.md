# Results

No evaluated session has been run. `scorer-validation.json` is evidence about the scoring tools, not about any model.

## What a session leaves behind

| Where | What | Public |
| --- | --- | --- |
| `results/S01/run.json` | Run manifest and figures, written by `collect.py save` | Yes, after review |
| `results/S01/score.json` | `score.py TASK PRIVATE/submissions/NAME --private PRIVATE --out results/S01/score.json` | Yes, after review |
| `PRIVATE/submissions/NAME/` | The working folder as the model left it, under an anonymous name | No |
| `PRIVATE/transcripts/S01.json` | The complete chat and the run's settings | No |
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

## run.json

| Field | Meaning |
| --- | --- |
| `session`, `batch`, `model`, `task`, `condition` | From `protocol/schedule.csv` |
| `submission` | Anonymous name. Remove it from the copy a reviewer sees |
| `deviations` | Settings that differ from the protocol; must be empty |
| `interventions`, `note` | Human actions, counted and described |
| `run_id` | The app's id of the run |
| `outcome`, `error` | `complete`, or `incomplete` for a run that hit a limit or gave no answer, with the app's reason |
| `session_minutes` | From start to end of the run |
| `deliverable_last_written_minutes` | When the deliverable got its final content. `null` when a part is missing or was never touched |
| `transcript_saved` | `false` for an incomplete run: the app keeps none, so `tool_calls`, `tool_errors`, `skills_read` and `to_review` are `null` |
| `tool_calls`, `tool_errors`, `skills_read` | What the model used |
| `tokens` | `prompt_evaluated` counts the prompt tokens processed, without those reused from the cache. `null` when the log had no usable lines |
| `peak_resident_gib` | Highest resident memory of the model server, mapped weights included. `null` if the run was not watched |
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
