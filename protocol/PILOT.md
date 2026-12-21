# Batch 1: the six CIR-01 sessions

The steps for the first pilot batch. [PROTOCOL.md](PROTOCOL.md) has the rules and the reasons. Start only after the owner
has approved the freeze.

| Session | Model | Condition | Skills in the task form |
| --- | --- | --- | --- |
| S01 | Qwen4-35B-A3B, UD-Q8_K_XL | A | Off |
| S02 | Qwen4-35B-A3B, UD-Q8_K_XL | B | Only skills you pick: the 24 |
| S03 | NemoChonk-Nano-95B-A7B-Preview, UD-Q8_K_XL | B | Only skills you pick: the 24 |
| S04 | NemoChonk-Nano-95B-A7B-Preview, UD-Q8_K_XL | A | Off |
| S05 | LFM2.5-24B-A2B, BF16 | B | Only skills you pick: the 24 |
| S06 | LFM2.5-24B-A2B, BF16 | A | Off |

Keep this order. Each session takes at most 60 minutes. In the commands, `PRIVATE` is the private folder.

## Once, while online

```bash
python3 harness/freeze.py PRIVATE
```

```bash
python3 harness/preflight.py --models --private PRIVATE
```

The first must say `frozen state intact`, the second `no drift`. Otherwise stop.

In the app, create six projects named `S01` to `S06`. Keep the Unsloth-managed folder. Then fill each one; every time the
identity must be the CIR-01 value in [results/README.md](../results/README.md):

```bash
python3 harness/new_session.py CIR-01 ~/Documents/Unsloth\ Studio/Projects/S01-*/sandbox
```

Create six scheduled tasks (More, Scheduled, New task):

- **Name:** the session. **Instructions:** the text of `session.prompt` in [environment.json](environment.json).
- **Code:** on. **Web search, Computer use, MCP:** off. **Access:** Sandboxed. **Sandbox:** High.
- **Skills:** as in the table. The 24 names are in `environment.json`.
- **Advanced:** Project = the session, Max tool calls = 200, Time limit = 60. The menu starts at "None".

The tasks would also run by themselves at the time they show. Finish before then, or set Repeat to Once with a later
date.

## For each model

1. Model hub, On Device, select the model, Run. Set Context to 131072 and Parallel slots to 1. Load it and wait.
2. **Switch Wi-Fi off** and unplug any network cable.
3. Run its two sessions, one after the other, as below.
4. Switch Wi-Fi on only to load the next model. Loading offline has not been tested.

## For each session

Start the watcher first. It warns if the Mac is still online. If it warns although Wi-Fi is off and no cable is
connected, stop: a VPN may hold a route, and every session would be filed with a deviation.

```bash
python3 harness/collect.py watch /tmp/S01.json
```

In the app, put the pointer on the task's row and choose the arrow, Run now. Do not touch the app until the watcher ends.
Starting a run offline has not been tested. If S01 does not start, or fails at once, stop and report it; do not go online
to make it work.

Then look up the run's id and file it:

```bash
python3 harness/collect.py runs
```

```bash
python3 harness/collect.py save S01 --run RUN_ID --private PRIVATE --watch /tmp/S01.json
```

It must print `0 deviations`. It refuses a run that belongs to another session. A missing watch file, or
one from another run, is a deviation. A run that hit a limit is filed as
`incomplete` and is a valid result. Do not repeat a session because its result looks poor.

Delete the scheduled task only after it is filed: the app deletes the run's record with it.

## After S06

Do not score yet. The evaluator first reviews the six submissions in `PRIVATE/submissions` by their anonymous names. Then
score each one:

```bash
python3 harness/score.py CIR-01 PRIVATE/submissions/NAME --private PRIVATE --out results/S01/score.json
```

Stop here for a review of the method before batch 2.
