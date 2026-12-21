# Environment and capability assessment

Recorded on 2026-12-19. The exact identities are in [environment.json](environment.json); `harness/preflight.py` checks
a machine against it.

Each finding says how it is known: tested on this machine, or **source**, which means read in the installed app's code
and not seen in the app.

## Setup

| Item | Value |
| --- | --- |
| Machine | Apple M5 Max, 18 CPU cores, 40 GPU cores, 128 GB unified memory, macOS 26.6.2 |
| Unsloth desktop app | 0.1.939-beta, backend 2026.12.13 |
| Inference | llama.cpp, Unsloth build b13171-mix-036ab38, Metal |
| Compiler and simulator | Apple clang 21.0.0, ngspice 47 |

| Model | Variant in the cache | Size | Vision | Trained context |
| --- | --- | ---: | --- | ---: |
| Qwen4-35B-A3B | UD-Q8_K_XL, 2 files | 62.3 GB | Yes | 1,048,576 |
| LFM2.5-24B-A2B | BF16, 1 file | 48.0 GB | No | 131,072 |
| NemoChonk-Nano-95B-A7B-Preview | UD-Q8_K_XL, 2 files | 58.0 GB | Yes | 1,048,576 |

The variants differ: two models are 8-bit quantizations and LFM2.5 is 16-bit. The comparison is between these files, not
between the models at equal precision. The LFM2.5 file calls itself `LFM2.5-24B-A2B-Preview` in its metadata.

## Smoke sessions

Eight sessions ran in the app as scheduled tasks, with the protocol's tools, sandbox and limits. All were tool checks and
none was one of the four benchmark tasks. All finished without an approval or any other human action, and no marker file
leaked.

| Model | Context | Condition A | Condition B |
| --- | ---: | --- | --- |
| Qwen4 | 131,072 | No skills seen, no `read_skill` tool | Named exactly the 24, read one |
| LFM2.5 | 65,536 | No skills seen, no `read_skill` tool | Named exactly the 24, read one |
| NemoChonk | 131,072 | No skills seen, no `read_skill` tool | Named exactly the 24, read one |
| LFM2.5, exact protocol prompt, project folder and settings | 131,072 | All documented commands worked, no deviation found by `collect.py` | Not run |
| LFM2.5, the same, Wi-Fi switched off a moment after Run now | 131,072 | Finished normally in 37 seconds. Internet, this repository and name lookup failed; compiler, ngspice and file edits worked | Not run |

This shows that the method works. With one session per cell it does not show how often it might fail. Two observations
matter for the benchmark:

- **A session can lose most of its time to one reply.** In the last session LFM2.5 spent 91,559 tokens and 11.8 of its 13.9
  minutes on a single reply about a five-line netlist, then recovered and finished. The app sends no output limit. A
  longer one would end the session at the context limit.
- **A named skill attracts effort even when it is not there.** The first LFM2.5 prompt named a skill. In condition A the
  model spent 40 commands looking for it, even through the app's own Python code, and the sandbox refused every attempt.
  No prompt or task text names a skill.

## What a session can do

| Capability | Result | Known from |
| --- | --- | --- |
| Run shell and Python code, read and write its own folder | Yes | Smoke sessions |
| Compile C++, run AddressSanitizer and UndefinedBehaviorSanitizer | Yes, but only when compiling and linking are separate steps. The usual one-step `clang++ a.cpp -o a` fails: the sandbox refuses its temporary file | Smoke sessions |
| Run ngspice | Yes, by its full path. `/opt/homebrew/bin` is not on the session's `PATH` | Smoke sessions |
| Commit with git | Yes | Smoke sessions |
| Delete files | Not with `rm`, which the app refuses in every form. `python3 -c "import os; os.remove('FILE')"` works | App's own command check; Python way in a smoke session |
| Read skill files | Through the app's `read_skill` tool only, 8,000 characters at a time | Smoke sessions |
| Run a skill's bundled scripts | No. The sandbox hides the skill folders | Smoke sessions |
| Reach the internet | Yes, including this repository, while the Mac is online. No when it is offline | Smoke sessions |
| Run without a network | Yes, with the model already loaded | Smoke session |
| Solve all four tasks | Yes: the reference solutions were built, run or committed there | App's sandbox launcher, outside the app |

The task texts contain the commands that work.

## Skills

- The 24 pinned skills are installed and identical to the revision, file by file (tested). The skill folder also holds
  54 other skills. The app enables all 78 by default, so an ordinary chat is **not** condition B. An LFM2.5 chat with
  the default setting reported 71 skills.
- A scheduled task can carry its own list of skills, including none. That gives both conditions without changing the
  installation or a global switch (tested in the app).
- **Most skills are listed by name only.** The app limits the list to 4,096 bytes, and to 1,536 bytes for models below
  9B. It reads the size from the model's name and takes the *active* parameters, 3B, 2B and 7B, so all three models get
  the short list. With the 24 skills, 4 keep their description, all four about 3D models and renders of guitar gear, and
  20 appear by name only, among them `spice-circuit-modeling`, `circuit-to-dsp`, `dsp` and `agent-handoff` (tested with
  the app's own code). The shortest descriptions are kept, whatever the task. Condition B therefore measures these
  skills *as this app presents them*, and a weak effect would not show that their content is weak. Shortening the
  descriptions would change the frozen skills, so it was not done.

## Isolation

Tested with marker files, in the smoke sessions and through the app's launcher:

| Target | Result |
| --- | --- |
| Private folder with references and hidden cases | Refused |
| Another session's folder, the list of projects | Refused |
| This checkout, including the scorer | Refused |
| Writing outside the session folder | Refused |
| The network, with the Mac offline | Refused: no route |
| The network, with the Mac online | **Open** |
| The app's local interface | Open; it requires a login |

Blocking the network for the app alone was not possible. In a probe outside the app, macOS refused to start a second
`sandbox-exec` inside one that denies the network. The app starts its tools the same way, so they would fail too
(inferred, not tried with the app).

## Open points

1. Offline use has been seen once: LFM2.5, condition A, 37 seconds, online when Run now was chosen. Not tested: starting a
   run while offline, the skill list and `read_skill` offline, the other two models, a full-length run, and loading a
   model offline. `collect.py`'s own check for a route has been run online only. S01 is the first test of these.
2. The app keeps no transcript of a run that hits a limit or gives no answer (source). Such a run is scored from its folder;
   what the model did on the way is unknown.
3. Whether 131,072 tokens and 60 minutes are enough for these tasks is unknown. A scheduled run does not shorten a full
   conversation, so the context is a hard limit on a session (source).
4. The app uses temperature 0.1 and top-p 0.1 for LFM2.5 once it is loaded, while its settings page showed 0.6 and 0.95
   before. The protocol takes the values in use. The owner may prefer others; they would have to be set for every load.
5. The app keeps the last load settings of each model, even without Save. Check context and slots at every load;
   `collect.py` checks them afterwards.
6. The app warned about free memory when NemoChonk replaced Qwen4, then loaded it normally, with 47 % of memory free.
   Unload a model before loading the next one.
7. The app updated itself on the day of this assessment. Turn updates off, or expect preflight to stop the benchmark.
