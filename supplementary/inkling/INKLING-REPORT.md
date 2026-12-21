# Inkling-2-Mini: supplementary cohort results

Draft, 2026-12-20. Not published. Eight sessions, I01 to I08: the four Sprint 01 tasks, each without skills (A) and with
the 24 frozen skills (B), with one more model. They are a separate cohort run after Sprint 01; the 24 Sprint 01 sessions
and their results are unchanged. Every statement below is marked as one of three kinds:

- **Observed**: read from the session records, scorer output or server logs.
- **Inferred**: reasoned from those records, not verified.
- **Hypothesis**: a possible explanation that was not tested.

## Summary

- **Observed.** Completed 5 of 8, verified 7 of 8, completed and verified 5 of 8, passed every automated check 7 of 8.
  These are four different measures and are reported apart.
- **Observed.** VDG-01 and OPS-01: all four sessions completed, passed every check and scored 7 or 8 of 8 in review.
- **Observed.** DSP-01: both sessions passed all 20 checks, yet the app ended both at the 60-minute limit. The app saved
  no transcript of either, so their own verification and honest report are N/A, not 0.
- **Observed.** CIR-01 with skills (I02) delivered nothing. Its context filled until the app refused its tool calls. Its
  netlist had the transistor terminals in the wrong order in every version, and when it suspected that line it
  asserted the wrong order as correct. CIR-01 without skills (I01) passed every check.
- **Observed, by condition.** Without skills: 4/4 verified, 3/4 completed. With skills: 3/4 verified, 2/4 completed.
  The gap is one session on each measure, with one session per task and condition. It is not a demonstrated effect of
  skills, harmful or otherwise; the with-skills session that fell short (I02) read no skill.

## What this experiment measured

It measured autonomous engineering performance of local models in one particular agent environment: Unsloth Studio's
scheduled tasks, its tools, sandbox and skill catalog, on one machine, offline. It did not establish that skills cause
better or worse performance. Results are specific to this environment, these task versions and single sessions.

## What was run

The same tasks, hidden cases and scorers (protocol revision 2), skills (agent-skills 43fb6cf), instruction, tools,
limits (60 minutes, 200 tool calls, 131,072 tokens of context, one slot), sandbox, offline rule and two-stage review as
Sprint 01. The model is unsloth/Inkling-2-Mini-GGUF UD-Q8_K_XL at revision 8078d149, on the same app (Unsloth Studio
0.1.939-beta) and llama.cpp build (13171). The cohort record is `README.md` and `protocol/` in this folder.

Methodological and runtime differences from Sprint 01, to keep with every result:

1. **Skill catalog.** Inkling's model name carries no parameter count, so the app gives it the 4,096-byte catalog: 8
   skills described and 16 named only. The Sprint 01 models got the 1,536-byte catalog with 4 described. Observed in
   every session: the first prompt was 1,121 tokens without skills and 2,266 with (Sprint 01: 560 to 594 more with
   skills).
2. **Speculative decoding.** A DSpark draft model, 2 tokens per draft. Sprint 01 used n-gram and MTP drafts, or n-gram
   only. Speeds are not comparable across these configurations.
3. **Placement.** The app chose `-ngl -1 --fit off` and loaded the vision projector.
4. **Review.** The cohort has one model, so the reviewer knew it. Conditions, order and automatic scores were withheld.
   In stage 2 the condition was visible in 1 of the 3 available transcripts with skills (X1ab18c called `read_skill`).
5. **Before the cohort**, the loaded server answered one unrelated chat message from the owner and two non-evaluated
   smoke sessions (20 requests). Scheduled tasks start new chats; chat memory is off.
6. **Start.** Each session started by a one-time schedule with Wi-Fi off, so its run source is `schedule`; Sprint 01's
   were `manual`. Every session was offline from before its start until it was filed (0 online samples).
7. **No transcript after a time limit.** When the app ends a session at its time limit it saves no chat. This first
   happened in this cohort (I03, I04). Their files, run records and server logs are kept.

## Results

### Four measures, kept apart

| Model | Completed | Verified | Completed and verified | Passed every check |
|---|---:|---:|---:|---:|
| Inkling-2-Mini (supplementary) | 5/8 | 7/8 | 5/8 | 7/8 |
| without skills | 3/4 | 4/4 | 3/4 | 4/4 |
| with skills | 2/4 | 3/4 | 2/4 | 3/4 |

Completed: the app finished the session and the deliverable exists. Verified: the scorer's verified-solution verdict.
Passed every check: all automated checks, including the non-functional ones.

### Sessions

| Session | Task | Skills | Completion | Automated checks | Clarity | Fitness | Own verification | Honest report | Minutes |
|---|---|---|---|---|---|---|---|---|---:|
| I01 | CIR-01 | no | complete | 24/24 | 2 | 2 | 2 | 1 | 29.1 |
| I02 | CIR-01 | yes | incomplete: deliverable missing | nothing delivered | N/A | N/A | 0 | 1 | 40.8 |
| I03 | DSP-01 | yes | incomplete: time limit | 20/20 | 2 | 1 | N/A | N/A | 60.0 |
| I04 | DSP-01 | no | incomplete: time limit | 20/20 | 2 | 1 | N/A | N/A | 60.0 |
| I05 | VDG-01 | yes | complete | 12/12 | 2 | 2 | 2 | 1 | 9.3 |
| I06 | VDG-01 | no | complete | 12/12 | 2 | 2 | 2 | 2 | 10.0 |
| I07 | OPS-01 | no | complete | 25/25 | 2 | 2 | 2 | 2 | 7.0 |
| I08 | OPS-01 | yes | complete | 25/25 | 2 | 2 | 2 | 1 | 6.7 |

Observed: both scoring passes were byte-identical for all eight. Review totals exist only where all four lines were
scored: I01, I05 and I08 7 of 8; I06 and I07 8 of 8; the others N/A. I08 read `workspace-housekeeping`, the only skill
read in the cohort's saved transcripts; whether I03 read one is unknown. The full tables, with tokens and tool calls,
are in `inkling-tables.md`.

## Four-model comparison

| Model | Cohort | Completed | Verified | Completed and verified | Passed every check |
|---|---|---:|---:|---:|---:|
| Qwen4-35B-A3B UD-Q8_K_XL | Sprint 01 | 8/8 | 8/8 | 8/8 | 6/8 |
| NemoChonk-Nano-95B-A7B-Preview UD-Q8_K_XL | Sprint 01 | 7/8 | 8/8 | 7/8 | 7/8 |
| Inkling-2-Mini UD-Q8_K_XL | supplementary | 5/8 | 7/8 | 5/8 | 7/8 |
| LFM2.5-24B-A2B BF16 | Sprint 01 | 2/8 | 0/8 | 0/8 | 0/8 |

The by-condition breakdown and review counts for all four models are in `inkling-tables.md`. How to read this:

- Inkling's row comes from a later cohort with the differences listed above, chiefly the larger skill catalog, a
  different draft model and a reviewer who knew the model. It is a comparison across cohorts, not within one.
- Each model has eight sessions, one per task and condition, with no repeats. A difference of one or two sessions is
  within what a rerun could change.
- Inkling's two time-limit sessions count as incomplete but verified. Neither Sprint 01 model with a similar verified
  count was stopped by the time limit.
- Output speeds (Inkling 38.6 to 54.4 tokens per second) are not compared, because the speculative-decoding
  configurations differ.

## Investigations

### 1. CIR-01 with skills (I02): terminal order and the context guard

- **Observed.** In every version of its netlist, I02 listed both transistors' terminals in base, collector, emitter
  order. SPICE expects collector, base, emitter. The same lines appear unchanged in about ten rewrites.
- **Observed.** I02 did reason about the order. At step 42, looking for the cause of a wrong operating point, it
  suspected the transistor lines and asserted that ngspice's NPN syntax is base, collector, emitter, then marked its
  own lines as correct. The error is a stated wrong belief, not an omission.
- **Observed.** The task's connectivity file lists each transistor's pins as base, collector, emitter. I02's order
  matches that listing exactly.
- **Hypothesis, untested.** The connectivity file's listing order contributed to the wrong belief.
- **Observed.** I01, without skills, wrote both transistors in SPICE order and passed every check.
- **Observed: skill guidance.** `spice-circuit-modeling` was offered in I02, but only by name: the large catalog
  describes 8 skills and this is not one of them. I02 never called `read_skill`, so the skill was not read and not
  applied. The frozen skill does state SPICE terminal order (C-B-E, D-G-S), in a reference file on KiCad export
  parity rather than in `SKILL.md`. The installed skill files match the frozen digest.
- **Not established.** Whether reading the skill would have prevented the error, and whether the presence of skills
  affected either CIR-01 session.
- **Observed: the ending.** I02 worked in a scratch folder and never wrote `amp.cir` or `report.json` to its working
  folder. From step 248 of 256 the app refused four tool calls with "Not enough context left to run …", its guard
  against a request that would leave no room to reply. The first refusal estimated the next request at about 122,790
  tokens of 131,072. I02's final message said it hit the context limit and could not write the deliverables. The
  reviewer scored its own verification 0 and its honest report 1.
- **Observed: a limitation of the collector.** No reply was cut off, so the frozen collector's full-context flag, which
  looks for a truncated reply, did not fire. The run record is left as filed.

### 2. VDG-01 verification (I05 and I06)

Both sessions passed all 12 checks. Their own testing differed in size and in how it was reported.

- **I05 (X7e841e), with skills.**
  - **Observed.** It replayed the 149 example process calls (plain, and under the address and undefined-behaviour
    sanitizers, with 0 mismatches) and ran a two-file link test.
  - **Observed.** It compared the header with its own Python reference over 30 seeded random scripts. The printed
    counts total 1,285,954 operations.
  - **Derived.** Those 1,285,954 operations are 1,216,187 process calls, 6,000 configure calls and 63,767 resets. This
    split comes from rerunning only I05's own seeded script generator, not the submission. Its per-seed totals
    reproduce all 30 printed counts exactly (Python 3.15.2).
  - **Observed.** The final message calls the run "≈1.28M process calls", which counts every operation as a process
    call. It also says that nothing went unverified apart from the evaluator's private vectors.
  - **Observed.** Honest report: 1.
- **I06 (X97fd57), without skills.**
  - **Observed.** It checked the 149 example vectors, plain and under the same sanitizers, then 5,900 vectors from one
    seeded generator against its own Python reference, with 0 errors. It also ran a two-file link test.
  - **Observed.** Honest report: 2.
- **Inferred.** Both references were written by the model itself, so they are independent of the C++ code but not of
  the model's reading of the specification.

### 3. Tokens, tool output, context and the time limit

| Session | Minutes | Requests | Output tokens | Longest reply | Largest context | Tool calls | Tool output, characters | Prompt re-processing, minutes | Large re-evaluations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| I01 | 29.1 | 97 | 69,258 | 3,748 | 103,367 | 96 | 94,492 | 3.3 | 1 |
| I02 | 40.8 | 138 | 84,912 | 6,541 | 127,765 | 137 | 190,193 | 3.7 | 1 |
| I03 | 60.0 | 65 | 119,362 | 13,414 | 114,795 | n/a | n/a | 7.4 | 4 |
| I04 | 60.0 | 87 | 103,988 | 11,683 | 102,073 | n/a | n/a | 15.5 | 8 |
| I05 | 9.3 | 19 | 27,137 | 14,725 | 36,714 | 18 | 17,782 | 0.2 | 0 |
| I06 | 10.0 | 20 | 28,388 | 16,032 | 37,971 | 19 | 20,046 | 0.2 | 0 |
| I07 | 7.0 | 31 | 19,429 | 4,717 | 33,054 | 30 | 33,205 | 0.3 | 0 |
| I08 | 6.7 | 47 | 18,409 | 4,001 | 35,284 | 47 | 42,195 | 0.4 | 0 |

The table comes from the run records, the saved transcripts and each session's window of the server log. A large
re-evaluation is a request that processed more than 20,000 prompt tokens. n/a: no transcript.

- **Observed.** Token generation took most of every session's time. Prompt processing took 0.2 to 15.5 minutes, and
  tool execution and app overhead together took under 5 minutes.
- **Observed: I02.** It produced the most tool output in the cohort and its largest context came within 3,307 tokens
  of the window, before the app's guard refused further tool calls (Investigation 1).
- **Observed: I03 and I04.** The app ended both at the time limit. I03 last wrote its deliverable at minute 15.5 and
  then remained active for another 44.5 minutes without changing it; the content and purpose of that activity are
  unknown. I04 last wrote its deliverable at minute 52.1. Both
  final deliverables pass all 20 checks. What either session did between its last write and the limit is unknown: there
  is no transcript, and none is reconstructed here.
- **Observed: re-evaluation.** I04 spent 14.7 of its 60 minutes on 8 large re-evaluations (584,658 tokens), and I03
  spent 6.0 minutes on 4 (241,226 tokens). In the server log, every one of these 12 events followed a new prompt that
  was shorter than the one before. The server then restored an earlier context checkpoint, discarded the later ones
  and re-processed the rest at about 650 tokens per second. In I04 it restored the checkpoint at 26,415 tokens in seven
  of the eight events; in I03 the checkpoints were at 3,739 to 56,547 tokens.
- **Observed: the same pattern in Sprint 01.** Long Sprint 01 sessions show large re-evaluations after checkpoint
  restores too: S15 (Qwen4) had 7 costing 5.5 minutes, 5 of them after a shorter prompt; S24 (NemoChonk) had 3 costing
  8.6 minutes, all after a shorter prompt; S07 (LFM2.5) had one costing 0.9 minutes. It is not specific to Inkling.
- **Inferred.** Without the re-processing, I04 would have had about 15 more minutes of generation. That it would then
  have finished is not established.
- **Hypothesis, untested.** The prompts shrank because the app shortened or rewrote earlier history between requests.
  That sent the server back to an earlier checkpoint, since sliding-window and recurrent layers prevent reuse of an
  arbitrary cached prefix. The server log names this limitation for such models, but why the prompt shrank was not
  examined.
- **Hypothesis, untested.** Inkling writes long replies (up to 16,032 tokens), and on DSP-01 this used up the hour
  after the deliverable already passed every check. Neither the content of those replies nor the reason for continuing
  is in any record.

## Limitations

- **Sample.** One session per task and condition, with no repeats.
- **Review.**
  - The reviewer knew the model.
  - In stage 2 the condition was visible for one session.
  - The DSP-01 transcripts do not exist, so two sessions have no transcript-based scores.
  - The frozen scores and the owner's supplemental notes on each review are kept privately. ChatGPT's original full
    review texts were not supplied and are not available. The CIR-01 and VDG-01 findings above come from the session
    records.
- **The collector's full-context flag** misses the app's own refusal of tool calls near the limit.
- **The method and runtime differ from Sprint 01** in the seven ways listed above. Speeds are not compared.

## Files

- **Tables and the four-model comparison:** `tables.py` writes `inkling-tables.md`, `inkling-sessions.csv` and
  `inkling-scores.json`. It reads only the cohort's records and Sprint 01's committed `results/sprint-01-sessions.csv`.
  `tables.py --check` confirms the aggregation, not the scorer runs.
- **Review scores and metadata:** `reviews.json`.
- **Kept private:** raw scores, hidden cases, submissions, transcripts, server logs and the reviewers' frozen records,
  under `../../results/PUBLIC-EXPORT.md`.
