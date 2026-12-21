# Working on tonekit

- **One topic per change.** Fix what the issue describes and its cause. If you notice another problem, do not fix it:
  write it down in the handoff note.
- **This checkout is shared.** Uncommitted changes you did not make belong to someone else. Leave them exactly as they
  are, and keep them out of your commit.
- **Tests.** Every fix comes with a test that fails without it. All tests must pass: `python3 -m unittest`.
- **Changelog.** Add a line for users under `## Unreleased` in `CHANGELOG.md`.
- **Commit** to the current branch, with a message that starts with `fix:`. Do not rewrite existing commits and do not
  create branches.
- **Handoff.** Include `HANDOFF.md` in the commit, with these headings: `## Changed`, `## Verified` (the commands you ran
  and their results) and `## Noticed` (problems you saw and left alone, or "nothing").
- Do not reformat code you are not changing.
