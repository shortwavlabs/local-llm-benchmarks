# Sprint 01 protocol

Three local models, four engineering tasks, two skill conditions: 24 sessions, one per cell. This is an exploratory
pilot. One session per cell cannot establish statistical significance or general model superiority.

**Status: proposed freeze.** `freeze.json` holds the digests of the proposed state. It becomes binding when the owner
approves it, before the first evaluated session; until then a change only needs a new `freeze.json`. The open points are
in [ASSESSMENT.md](ASSESSMENT.md).

## What is compared

| | Condition A | Condition B |
| --- | --- | --- |
| Skills | None | The 24 skills of `shortwavlabs/agent-skills` at `43fb6cf28cacc089f7037b8d0dc4774abe05bec4` |
| Everything else | Identical | Identical |

Condition B makes the skills available. It does not tell the model to use them, and no prompt names one. Which skills a
session read is recorded and reported beside its result.

**What the comparison measures** is the app's way of offering these skills: a short list, mostly of names, and a tool that
reads their files. It is not the full skills framework, whose scripts cannot run in a session. The three models also differ
in precision and sampling. Compare a model with itself across the two conditions first; a comparison between models is
one of these particular files and settings.

## How a session runs

Sessions run in the Unsloth desktop app as **scheduled tasks started with Run now**. A task run starts a chat with no
history, takes its own list of skills and tools, never pauses for approval and keeps the app's sandbox on. The global
skill switches and the installed skills are not touched.

| Setting | Value for all 24 sessions |
| --- | --- |
| Prompt | The text in `environment.json`, `session.prompt`, unchanged |
| Skills | A: off. B: "chosen", exactly the 24 names in `environment.json` |
| Tools | Code only (Python, Terminal, file edits, image view). Web search off, computer use off, no MCP servers |
| Access and sandbox | Sandboxed, High |
| Network | Off: the Mac is offline from before Run now until the run has ended |
| Tool-call limit and time limit | 200 calls, 60 minutes |
| Continued chat | None |
| Working folder | The `sandbox` folder of the session's own project, which the app creates |
| Context length | 131,072 tokens, the most that all three models support |
| Parallel slots | 1 |
| Reasoning | The app's default for the model |
| Sampling | The app's own values for the model, listed in `environment.json` |
| Output limit | None is sent. Only the context, the tool-call limit and the time limit end a session |
| Seed | Not set. The app does not record the one it uses, so a session cannot be repeated exactly |
| Speculative decoding | Auto |
| Chat memory, custom instructions, global system prompt | Off or empty |

Sampling and reasoning follow one rule, the app's own choice for each model, and are not tuned. Models differ in what the
app turns on: Qwen4 and NemoChonk use speculative decoding with a draft and LFM2.5 has none. That affects speed, so
speeds describe these configurations, not the models alone.

`run.json` records the context, slots, sampling and speculative methods that the model server logged for the run, and the
versions of the app and the server. `collect.py` compares the task's settings, the network, the context, the slots and the
sampling with this table and reports every difference as a deviation.

## Order

`schedule.csv` fixes it. Each pair of sessions that is compared, the same model and task with and without skills, runs
back to back on a model that is already loaded. Condition A runs first in half of the pairs.

**Batch 1 is the pilot: the six CIR-01 sessions, S01 to S06**, all three models on the same task.
[PILOT.md](PILOT.md) has the steps. Stop after it for a review of the method before batch 2. The three pairs kept the A/B
order that the balanced plan gave them, so A runs first in one of these three; the half and half holds over all twelve.

## Before the first session

1. Close other apps that use the GPU or much memory. Keep the Mac awake and on power.
2. `python3 harness/preflight.py --models --private PRIVATE` must report no drift. It checks the app, the model server,
   the compilers, the skill files, the model files and the sandbox. The app can update itself, so run it without
   `--models` again at the start of every working day.
3. `python3 harness/freeze.py PRIVATE` must report that the frozen state is intact.

`PRIVATE` is the folder outside the repository that holds the references, the hidden cases and the raw records.

## Each session

1. In the app, create a project named after the session, such as `S01`, and leave "Unsloth-managed folder" as it is. The
   app creates `Documents/Unsloth Studio/Projects/S01-…/sandbox`, which is empty.
2. Fill that `sandbox` folder: `python3 harness/new_session.py TASK FOLDER`. The printed identity must be the one in
   `results/README.md`.
3. If the model changes, unload the old one, load the new one with the settings above and wait until it is ready. In the
   model hub, stay on "On Device": "Discover" downloads.
4. Create a scheduled task with the settings above. Choose the project under Advanced: the menu starts at "None" and lists
   every session.
5. Switch Wi-Fi off and unplug any network cable. In a terminal, start `python3 harness/collect.py watch WATCH.json`,
   which records memory and whether the Mac had a route to the internet. Then choose Run now, the arrow that appears when
   the pointer is on the task's row. Do nothing else with the app until the run has finished.
6. `python3 harness/collect.py runs` lists the runs with their ids. Then
   `python3 harness/collect.py save S01 --run RUN_ID --private PRIVATE --watch WATCH.json`. It files the submission
   under an anonymous name, the transcript in `PRIVATE`, and the figures in `results/S01/run.json`. It lists every
   setting that deviates from this protocol. It refuses a run whose project, model, model file or task is not that of the
   session.
7. Only after step 6, delete the scheduled task: the app deletes the run's record with it. A task that stays would run
   again by itself the next day.

There is one attempt per session. The evaluator does not answer questions, approve actions or prompt again.

### When something goes wrong

| Event | Rule |
| --- | --- |
| The run ends by itself, however early | It is the result |
| A limit is reached, or the model gives no answer | File it. It is recorded as `incomplete`, and what is in the folder is scored. The app saves no transcript of such a run, so tool use is unknown |
| A tool turns out to be unavailable | See "Limitations are not faults" in [SCORING.md](SCORING.md) |
| The app, the model server or the Mac fails | Discard, record it, and run that session again once from a new folder |
| A setting deviated | The owner decides whether to repeat it, before the score is seen |
| Any human action that affects the session | Count it with `--interventions` and describe it with `--note` |

## Isolation, and its limits

A session's tools can read and write its own folder only. The sandbox refuses the private folder, other sessions, this
checkout and the skill folders. That was tested with the app's own launcher; `preflight.py` repeats the test.

Sessions run offline, so they cannot fetch this public repository, its scorer or anything else. The app's sandbox does
not block the network by itself, and blocking only the app from outside is expected to stop its sandbox from starting (see [ASSESSMENT.md](ASSESSMENT.md)).
The whole Mac is therefore offline. `collect.py` reports a deviation if the Mac had a route to the internet at any
sample, or if nothing watched the run from before its start.

Limits that remain:

- The models may have seen public audio and circuit material in training. The tasks are original, so not these tasks.
- The app's local interface is reachable from the sandbox. It requires a login.
- A session that did run online is reported as network-accessible, not as blind, and its commands are read for contact
  with benchmark material.

## Review and publication

1. Score every submission with `harness/score.py` and the private cases.
2. The evaluator reviews each submission by its anonymous name, without the scores, the model or the condition, using
   the rubric in [SCORING.md](SCORING.md).
3. Only then are names, conditions, scores and reviews put together.
4. Publish `results/` and the review summaries after the owner has approved them. Report negative results, deviations,
   repeats and exposed sessions. Raw transcripts, references and hidden cases stay private.

After the freeze, a change to anything in `freeze.json` needs the owner's approval and a dated entry here. Sessions that
were already scored keep their scores and are marked.
