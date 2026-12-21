# Proposed Sprint 02 research questions

Draft, 2026-12-20. Proposals only: nothing here changes a frozen task, scorer, skill, limit or Sprint 01 result, and
none of it is approved. Each question comes from something Sprint 01 or the Inkling cohort showed (see
`results/SPRINT-01-REPORT.md` and `supplementary/inkling/INKLING-REPORT.md`).

## Priority 1: a three-condition skills study

Sprint 01 and the Inkling cohort measured autonomous engineering performance in one local agent environment. They did
not establish whether skills cause better or worse performance. This is the proposed first study for that question. It
is not implemented, and no production skill changes for it.

**Conditions.**

| Condition | What the session gets |
|---|---|
| A | No skills. |
| B | All 24 skills, offered through the app's normal catalog. |
| C | The skills relevant to the task, explicitly identified in the instruction or routed so only they are offered. Which of the two mechanisms is used is decided before anything is frozen. |

**Design.**

- **New task variants.** Original variants of the four tasks with new hidden cases, because the Sprint 01 tasks and
  scorers are public.
- **Repeats.** At least three sessions per model, task variant and condition, in a counterbalanced order.
- **Frozen in advance.** Criteria, hypotheses and the analysis are frozen separately, before the first session, as
  Sprint 01's were.
- **Catalog recorded.** The catalog each session receives is recorded and held comparable across models; in the first
  sprint it depended on the model's name.

**Three things to keep apart.** Each one gets its own measure:

1. **Discoverability.** Was the relevant skill in what the model saw, described or only named? This comes from the
   rendered catalog or instruction.
2. **Consultation.** Did the model read it, and which files: `SKILL.md` alone, or the reference files too? This comes
   from the tool calls.
3. **Application.** Did a specific point of guidance show up in the deliverable or the process? For each task variant,
   one checkable point the relevant skill covers is written down before any session (for example, a terminal-order or
   rounding rule). Whether it was applied is judged against that.

Outcomes stay separate from all three: completed, verified, both, passed every check, and the two-stage review. An
outcome difference between conditions counts as an effect only if the frozen analysis supports it.

**Prerequisites from the first sprint.**

- Keep a session's messages when the app ends it at a limit.
- Record the app's context-guard refusals as their own ending.
- Fix the catalog size across models.
- Keep a smoke pair, with criteria frozen first, before every new model.

## Other questions, in rough priority

| # | Question | Where it comes from | A possible design |
|---|---|---|---|
| 1 | How much do outcomes vary when the same model, task and condition are run again? | Every cell so far has one session; one or two sessions decide most comparisons. | Three or more repeats per cell for a subset of models and tasks, before any claim about skills. |
| 2 | Does the size of the skill catalog change which skills a model finds and reads? | Inkling got the 4,096-byte catalog (8 described), the Sprint 01 models the 1,536-byte one (4 described), only because of their names. | One model, both catalog sizes, everything else fixed. Measure reads of the skill relevant to each task. |
| 3 | Do models reach the reference files of a skill they read? | The SPICE terminal-order rule sits in a reference file of `spice-circuit-modeling`, not in `SKILL.md`. | Log which skill files are opened. Compare tasks whose key guidance is in `SKILL.md` with tasks where it is in a reference. |
| 4 | How often does the app's context guard end useful work, and does tool-output volume predict it? | I02 produced the most tool output, then had its tool calls refused near the context limit. Several Sprint 01 sessions filled their context. | Record tool-output size per call and the guard's refusals as their own ending. Compare an output cap as a declared runtime condition. |
| 5 | What do models do after their deliverable already passes? | I03 last changed a deliverable that passes every check at minute 15.5 and ran to the 60-minute limit. No transcript survives a time limit. | First find a way to keep a session's messages when the app ends it at a limit. Then measure the time from the first passing deliverable to the end of the session. |
| 6 | How much session time is lost re-processing prompts after the history changes, and does model architecture matter? | 14.7 of I04's 60 minutes; also S15 and S24 in Sprint 01. Every event followed a shorter prompt. | A runtime study, separate from evaluated sessions: replay recorded request sizes, and test whether the app rewrites history and how server checkpoint settings change the cost. |
| 7 | Do final reports state their own verification accurately? | I05 reported about 1.28 million operations as process calls (there were 1,216,187); honest report scores vary. | A structured verification statement checked against the transcript, as a separate measure from the reviewer's honest-report score. |
| 8 | Can the condition be hidden from transcript reviewers without losing evidence? | `read_skill` calls revealed the condition in 8 of 12 Sprint 01 transcripts with skills, and in 1 of 3 in the cohort. | Test a redaction of skill reads on already-frozen transcripts, with a second reviewer, before using it. |
| 9 | How do speculative-decoding settings affect speed, and do they affect outcomes? | Draft configurations differed between models, so speeds were not compared. | Fixed tasks, one model, draft settings varied, speed and outcomes recorded apart. |

Also proposed, as tooling rather than questions:

- **Collector.** Record the app's context-guard refusal as its own ending, apart from a reply cut off at the context
  limit. The frozen collector would stay as it is for Sprint 01 and the cohort.
- **Smoke pair.** Keep the non-evaluated smoke pair before every new model, with criteria frozen before it runs. It
  confirmed the offline setup, tools, catalog and server settings for Inkling.
