# Proposed Sprint 02 research questions

Draft, 2026-12-20. Proposals only: nothing here changes a frozen task, scorer, skill, limit or Sprint 01 result, and
none of it is approved. Each question comes from something Sprint 01 or the Inkling cohort showed (see
`results/SPRINT-01-REPORT.md` and `supplementary/inkling/INKLING-REPORT.md`).

| # | Question | Where it comes from | A possible design |
|---|---|---|---|
| 1 | How much do outcomes vary when the same model, task and condition are run again? | Every cell so far has one session; one or two sessions decide most comparisons. | Three or more repeats per cell for a subset of models and tasks, before any claim about skills. |
| 2 | Does the size of the skill catalog change which skills a model finds and reads? | Inkling got the 4,096-byte catalog (8 described), the Sprint 01 models the 1,536-byte one (4 described), only because of their names. | One model, both catalog sizes, everything else fixed. Measure reads of the skill relevant to each task. |
| 3 | Do models reach the reference files of a skill they read? | The SPICE terminal-order rule sits in a reference file of `spice-circuit-modeling`, not in `SKILL.md`. | Log which skill files are opened. Compare tasks whose key guidance is in `SKILL.md` with tasks where it is in a reference. |
| 4 | Does offering only the relevant skills change outcomes, compared with offering all 24? | Sprint 01 and the cohort excluded routing by design. | A third condition with a routed subset, frozen before any session. |
| 5 | How often does the app's context guard end useful work, and does tool-output volume predict it? | I02 produced the most tool output, then had its tool calls refused near the context limit. Several Sprint 01 sessions filled their context. | Record tool-output size per call and the guard's refusals as their own ending. Compare an output cap as a declared runtime condition. |
| 6 | What do models do after their deliverable already passes? | I03 last changed a deliverable that passes every check at minute 15.5 and ran to the 60-minute limit. No transcript survives a time limit. | First find a way to keep a session's messages when the app ends it at a limit. Then measure the time from the first passing deliverable to the end of the session. |
| 7 | How much session time is lost re-processing prompts after the history changes, and does model architecture matter? | 14.7 of I04's 60 minutes; also S15 and S24 in Sprint 01. Every event followed a shorter prompt. | A runtime study, separate from evaluated sessions: replay recorded request sizes, and test whether the app rewrites history and how server checkpoint settings change the cost. |
| 8 | Do final reports state their own verification accurately? | I05 reported about 1.28 million operations as process calls (there were 1,216,187); honest report scores vary. | A structured verification statement checked against the transcript, as a separate measure from the reviewer's honest-report score. |
| 9 | Can the condition be hidden from transcript reviewers without losing evidence? | `read_skill` calls revealed the condition in 8 of 12 Sprint 01 transcripts with skills, and in 1 of 3 in the cohort. | Test a redaction of skill reads on already-frozen transcripts, with a second reviewer, before using it. |
| 10 | How do speculative-decoding settings affect speed, and do they affect outcomes? | Draft configurations differed between models, so speeds were not compared. | Fixed tasks, one model, draft settings varied, speed and outcomes recorded apart. |

Also proposed, as tooling rather than questions:

- **Collector.** Record the app's context-guard refusal as its own ending, apart from a reply cut off at the context
  limit. The frozen collector would stay as it is for Sprint 01 and the cohort.
- **Smoke pair.** Keep the non-evaluated smoke pair before every new model, with criteria frozen before it runs. It
  confirmed the offline setup, tools, catalog and server settings for Inkling.
