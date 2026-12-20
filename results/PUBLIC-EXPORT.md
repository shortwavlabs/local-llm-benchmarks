# Public export policy

What may leave the private records for this public repository, and when. It applies to Sprint 01 and to the supplementary
cohort, and to anything derived from them: tables, the report, the article and its figures.

## When

Nothing is exported until the supplementary cohort has been run, reviewed, scored and unblinded, the results have had
their independent review, and the owner has approved publication. Until then the results stay on a local branch.

## Never exported

| What | Why |
| --- | --- |
| Hidden cases, known answers, the hidden OPS-01 tests | They decide correctness; a published case can be learned |
| Reference solutions and the deliberately defective submissions | They are solutions |
| Submissions, transcripts, server logs | They hold solutions and are not anonymized for the public |
| Raw scorer output (`results/SNN/score.json`) | Its details quote hidden cases and solutions |
| The reviewers' full text | It quotes submissions and holds internal notes |

## Withheld until a later decision: solution-bearing details

`results/tables.py` writes the public scores without these details; the outcome of every check stays.

| Task | Withheld | Why |
| --- | --- | --- |
| CIR-01 | Every check detail | It holds the component values the solutions chose, which are the task's answer, and the circuit's measured figures, from which they can be worked out |
| OPS-01 | Hidden checks; the commit message and changelog check | They quote hidden tests or the submission's description of its fix |
| DSP-01, VDG-01 | Nothing | The details are error figures and counts, not solutions |

The report and the article describe solutions only in general terms (an interpolation method, a kind of defect) and never
quote component values or code.

## Before any export

1. `python3 results/tables.py --check` passes and the leak scan of every exported file is clean: no local path, user name,
   hidden-case value or withheld detail.
2. Each exported file is read once by a person or the reviewing agent.
3. The owner approves the list of files.

Changing this policy is the owner's decision.
