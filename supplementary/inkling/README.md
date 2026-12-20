# Supplementary cohort: Inkling-2-Mini

Eight sessions, I01 to I08, with one more model. They are a separate cohort: the 24 Sprint 01 sessions are unchanged, and
results are always reported with the cohort named. Draft; nothing here is published.

## What is the same as Sprint 01

The tasks, hidden cases and scorers at protocol revision 2 (`protocol/freeze-2.json`, commit 37c19eb); the 24 skills at
agent-skills 43fb6cf, all offered in condition B; the instruction, tools, limits (60 minutes, 200 tool calls, 131,072
tokens of context, one slot), the sandbox, the offline rule and the two-stage review rubric. Sessions are filed by the
frozen `harness/collect.py`, run unchanged through `collect.py` here with this folder's schedule and environment.

## The model

| | |
| --- | --- |
| Repository | unsloth/Inkling-2-Mini-GGUF at 8078d149286eec7193795413b9e0643da6d11fa1, the current `main` |
| Weights | `Inkling-2-Mini-UD-Q8_K_XL.gguf`, 22,867,452,896 bytes, SHA-256 2da51788…78b68 (equal to upstream) |
| Draft model | `dspark-Inkling-2-Mini-Q8_0.gguf`, SHA-256 3da00cf7…d72e0, loaded as `draft-dspark` |
| Vision projector | `mmproj-F16.gguf`, SHA-256 3bff75ff…a2c5f, loaded |
| Architecture | `inkling2_loop`: 24 blocks, 128 experts with 8 used, layers 6 to 18 run three times; trained context 1,048,576 |
| Runtime | Unsloth Studio 0.1.939-beta, llama.cpp build 13171: the same as Sprint 01. It loads the model and its draft |
| Server | `--parallel 1 -c 131072 --flash-attn on -ngl -1 --fit off --spec-type draft-dspark --spec-draft-n-max 2`, reasoning effort `high` |
| Sampling | temperature 1.0, top-p 1.0, top-k off, min-p 0: the app's recommended sampling for this model. A scheduled task sends none of its own; the app's resolution gives these values and reproduces all three Sprint 01 models' observed sampling. Observed in both smoke runs |

## Differences from Sprint 01, to report with every result

1. **Skill catalog.** The app sizes the catalog by the parameter count in the model's name. Inkling's name has none,
   so it gets the 4,096-byte catalog, which describes 8 skills (`dsp-engineer`, `firmware-reverse-engineering`, the four
   `guitar-gear-*` skills, `plugdata-patch`, `vcv-rack-plugin`) and names the other 16. The three Sprint 01 models got the
   1,536-byte catalog with 4 described. `dsp` and `spice-circuit-modeling` are named only, as before. The prompt is not
   logged; the smoke pair shows it: the first prompt was 1,145 tokens larger with skills than without (Sprint 01: 560 to
   594), and the model's own copy of its catalog has the same 8 described skills. Its copy left out the last name,
   `workspace-housekeeping`, which the app's rendering includes. The catalog is kept as it is.
2. **Speculative decoding.** A DSpark draft model (2 tokens per draft). Sprint 01 used n-gram and MTP drafts, or n-gram
   only. Speeds are not comparable across these configurations.
3. **Placement.** The app chose `-ngl -1 --fit off` and loads the vision projector.
4. **Review.** The cohort has one model, so the reviewer knows it. Condition labels, automatic scores and the order are
   still withheld; it is not model-identity blinded.
5. **Before the cohort** the owner sent Inkling one chat message, unrelated to the tasks, with the app's default load
   (4 slots, 65,536 tokens), and the two smoke sessions below ran on the loaded server (20 requests). Scheduled tasks start
   new chats and do not see either; chat memory is off.
6. **Start.** Each session starts by a one-time schedule set a few minutes ahead, so the run is recorded with source
   `schedule`; Sprint 01's were `manual` (Run now). Run now needs the app's signed-in window, which cannot be used once
   Wi-Fi is off. In the app's code a scheduled run differs only in first waiting for any other inference to finish and in
   how it would swap models, which a task that uses the loaded model never does. A script switches Wi-Fi off 90 seconds
   before the start and on again once the run is filed; the frozen watcher and collector are unchanged.

## Smoke pair, 2026-12-20

Two non-evaluated sessions, ISMOKE-A (no skills) and ISMOKE-B (the 24 skills), with the cohort's settings and a task of
their own that shares nothing with the four benchmark tasks: a three-object Pure Data patch, one edit and a short parser.
Their pass criteria were frozen before either ran, and both passed every one: started offline with no sample online,
the curl check inside the session failed, `terminal` and `edit_file` worked, the server used the frozen sampling,
context, single slot, `draft-dspark` and reasoning effort, and ISMOKE-B read `plugdata-patch`. Nothing was changed
because of them. Their records are private and separate from the cohort's.

## Isolation and network, checked 2026-12-20

From a sandbox built by the app's own launcher, with its working folder where a project's folder lives, these were
unreadable: the Sprint 01 project folders (which still hold the original sessions' files), the app's database and logs,
the private evidence folder, the raw scores and `/private/tmp`. The session's own folder was readable and writable. The
standard preflight found no drift. The sandbox does not block the network: sessions are offline only because Wi-Fi is
switched off, which the collector verifies every 2 seconds.

## Schedule

`protocol/schedule.csv`: CIR-01, DSP-01, VDG-01, OPS-01 in that order, both conditions back to back, condition A first in
two of the four pairs (A B, B A, B A, A B). Fixed before any session ran.

## Running a session

The model stays loaded for all eight. Do not quit Unsloth between sessions: a restart loads Inkling with the app's
default of 65,536 tokens and 4 slots. Before each session the loaded server is compared with the reference load.
The session's task is set to run once a few minutes ahead and resumed; a script then runs the frozen watcher, switches
Wi-Fi off 90 seconds before the start, waits for the run to end, files it with:

```bash
python3 supplementary/inkling/collect.py save I01 --run RUN_ID --private ~/Workspace/shortwavlabs/local-llm-benchmarks-private --watch /tmp/I01.json
```

and switches Wi-Fi on only once no run is queued or running. Each session is filed before the next is armed. The
collector writes `supplementary/inkling/results/`, which stays untracked until publication is approved. Do not
repeat an incomplete session. Scoring and condition unblinding wait until both review stages are frozen.

## Checks

```bash
python3 supplementary/inkling/test_cohort.py
shasum -a 256 -c supplementary/inkling/SHA256SUMS
python3 harness/freeze.py ~/Workspace/shortwavlabs/local-llm-benchmarks-private
```

`SHA256SUMS` freezes this folder's schedule, environment, collector wrapper, test and this README.
