# Sprint 01: research summary

Draft notes for a technical article, not for publication until the results are independently reviewed. Details,
limitations and every number: [SPRINT-01-REPORT.md](SPRINT-01-REPORT.md).

## The question

Can a local model on one workstation do real engineering work on its own: a SPICE netlist, real-time DSP code,
bit-exact fixed-point code, and a fix in a shared git repository? And does a set of written engineering skills change
what it does?

## The setup in one paragraph

Three open models ran locally in Unsloth Studio on an Apple M5 Max with 128 GiB: Qwen4-35B-A3B and
NemoChonk-Nano-95B-A7B-Preview at 8-bit dynamic quantization, LFM2.5-24B-A2B at 16 bits. Each did four tasks once without
and once with 24 engineering skills: 24 sessions, offline, 60 minutes and 200 tool calls each, nobody answering
questions. Hidden test cases decided correctness. ChatGPT reviewed the work blind in two stages, and the review was
frozen before anyone matched sessions to models.

## Four measures, kept apart

| Model | Completed | Verified | Completed and verified | Passed every automated check |
| --- | --- | --- | --- | --- |
| Qwen4 | 8 of 8 | 8 of 8 | 8 of 8 | 6 of 8 |
| NemoChonk | 7 of 8 | 8 of 8 | 7 of 8 | 7 of 8 |
| LFM2.5 | 2 of 8 | 0 of 8 | 0 of 8 | 0 of 8 |

Completed: the session ran to its own end and delivered. Verified: every functional and numerical check passed. Every
automated check: also the quality and workflow checks. A session can be verified without completing (NemoChonk once)
and complete without being verified (LFM2.5 twice).

## What we saw

- **Two models solved everything they were given.** Qwen4 and NemoChonk produced verified solutions in all 16 of their
  sessions, with or without skills. NemoChonk completed 7 of 8 sessions: once it delivered a correct header and then ran
  out of context before reporting.
- **One model mostly did not get started.** LFM2.5 produced no verified solution in eight sessions and completed only
  two. Five of its sessions ended in one runaway reply, four of them by filling the context.
- **Verification is a capability of its own.** The strongest sessions built independent reference models, measured
  whether their random tests reached the hard arithmetic cases, caught real undefined behavior with sanitizers, found
  bugs in their own test harnesses, and showed regression tests failing before the fix.
- **Passing tests is not the same as being right.** One delay's "fractional-delay" test used a whole-sample delay. One
  OPS-01 fix passed its old tests while its own experiment showed the bug was still there, and its report said it was
  fixed.
- **Reports overstate more often than code fails.** The most common deduction was for the final message claiming more
  than the tests showed, in sessions whose code passed every hidden check.
- **Repository manners differ sharply.** Four sessions committed only their own change and left a colleague's
  unfinished work alone. One committed the colleague's work with its own, despite being told not to.

## Skills: available is not the same as used

Skills were offered in 12 sessions, but the app's catalog, capped for models it rates as small, described only four
Blender guitar-product skills and listed the relevant ones by name only. A relevant skill was read in 2, and its guidance shows in the reasoning of one:
NemoChonk on the delay task read the DSP skill's fractional-delay reference, checked its own interpolation figures
against it and followed its warning about interpolation inside a feedback loop. It had already chosen its design before
reading. Two other sessions read Blender skills unrelated to their task, one after its code was finished.

For LFM2.5, offering skills went with a different failure: all four of its sessions with skills ran into a refused
request for a file-reading tool that does not exist, three of them at the very start, and none delivered anything. One
read an unrelated skill before it acknowledged the refusal. None of its sessions without skills shows this. In the three
that failed at the start no skill had been read, and their openings are identical: one near-deterministic behavior
reproduced, not independent results. Why the extra prompt and tool lead there is open.

What we cannot say from this sprint: that skills improved or harmed any model. One session per condition cannot show
that, and in most sessions with skills no skill was opened.

## Caveats to keep in the article

One session per model, task and condition; different precisions; one machine and one runtime; skills offered only as a
catalog, without routing; app-level statuses that call a stalled session a success; one AI agent built the tasks,
scorers and report.

## What comes next

Repeated sessions per cell, and skill routing as a separate condition, to test the skill question properly. Any further
models belong in a separately identified benchmark, not in this cohort.
