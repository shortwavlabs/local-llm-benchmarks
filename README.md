# Shortwav Labs — Local LLM Benchmarks

An evidence-driven benchmark for engineering agents running locally, with an emphasis on audio DSP, circuit simulation and autonomous engineering workflows.

## Research question

How well can an open-weight model perform specialized engineering tasks with and without the Shortwav Labs agent skills, before any fine-tuning?

We measure working deliverables and independent verification, not just persuasive explanations.

## Sprint 01 and a supplementary cohort: 32 sessions (complete; awaiting the owner's approval to publish)

| Model | Hugging Face repository | Total parameters (model name) | Active parameters (model name) |
| --- | --- | ---: | ---: |
| Qwen4-35B-A3B | [unsloth/Qwen4-35B-A3B-GGUF](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF) | 35B | 3B |
| LFM2.5-24B-A2B | [unsloth/LFM2.5-24B-A2B-GGUF](https://huggingface.co/unsloth/LFM2.5-24B-A2B-GGUF) | 24B | 2B |
| NemoChonk-Nano-95B-A7B-Preview | [unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF](https://huggingface.co/unsloth/NemoChonk-Nano-95B-A7B-Preview-GGUF) | 95B | 7B |

A supplementary cohort later added a fourth model, [unsloth/Inkling-2-Mini-GGUF](https://huggingface.co/unsloth/Inkling-2-Mini-GGUF) UD-Q8_K_XL, in eight sessions with the same frozen tasks, scorers and skills. It is reported separately, with its methodological and runtime differences, in [supplementary/inkling/](supplementary/inkling/INKLING-REPORT.md). Its model name carries no parameter count.

These are the selected GGUF model repositories. Parameter figures are taken from their identifiers, not independently measured. Before running the benchmark, record the exact GGUF filenames, quantization, checkpoint revisions, file digests, runtime, hardware, context window, sampling settings, reasoning configuration and available tools. Initial informal throughput observations are not benchmark results.

### Four engineering challenges

| ID | Task | Evidence of success |
| --- | --- | --- |
| CIR-01 | Convert an original transistor amplifier schematic to a SPICE netlist | Connectivity, operating point, gain and transient behavior independently checked in ngspice |
| DSP-01 | Implement an original real-time audio processor in C++ | Compilation, numerical tests, stability, sanitizer checks and audio-thread allocation checks |
| VDG-01 | Implement a fixed-point feedback processor | Frozen known-answer vectors, rounding, overflow and saturation behavior |
| OPS-01 | Make a bounded repository change | Correct change, checkout coordination, verification, clean handoff and no unauthorized modifications |

The task specifications, scoring tools and protocol are written, tested and **frozen**. All 32 sessions have been run, reviewed in two stages, scored and unblinded: the 24 Sprint 01 sessions in [results/](results/README.md) and the eight supplementary sessions in [supplementary/inkling/](supplementary/inkling/INKLING-REPORT.md). Both have passed an independent technical review. They are drafts until the owner approves publication. All circuits and fixtures are original; no third-party firmware, proprietary code or product assets are used. Each task is in `tasks/<ID>/TASK.md`.

### Conditions

- A: Fresh session with no Shortwav Labs skills.
- B: Fresh session with the same frozen Shortwav Labs skill revision available.
- Identical task text, tools, resource limits and evaluation criteria within each pair.
- Record any differences in global instructions, runtime, tool access and context management.
- Verify actual skill discovery and use rather than assuming installation implies use.
- Keep reference solutions, hidden scoring vectors and other sessions' artifacts inaccessible to the evaluated models.
- Prefer a preflight demonstrating isolation. If isolation cannot be enforced, record the run as non-blind and disclose the exposure.
- Randomize or counterbalance condition order when feasible.

The initial design is three models × four tasks × two conditions = 24 sessions. The supplementary cohort added one model for 32 sessions in all, as a separate, later cohort. One session per cell is exploratory and cannot establish statistical significance or general model superiority.

### What the experiment measured

It measured autonomous engineering performance of local models in one particular agent environment: Unsloth Studio's scheduled tasks, its tools, sandbox and skill catalog, on one machine, offline. It did not establish that the skills cause better or worse performance. With one session per model, task and condition, differences between conditions are observations, not effects.

### Scoring

The evaluator freezes task texts, reference implementations, executable checks and acceptance criteria before the first run. The model must deliver code or other required artifacts; explanation alone is not sufficient.

Report task-level correctness, first-attempt success, failed checks, time to verified solution, input/output tokens, throughput, peak memory where measurable, tool usage, interventions and adherence to operational constraints. Record missing measurements rather than estimating them. Keep objective checks separate from independent code review and listening judgments.

Use anonymous submission IDs for independent review when practical. Publish negative results and any deviations without retroactively relaxing criteria.

## Repository layout

```text
protocol/          Procedure, scoring rules, environment record, session order and capability assessment
tasks/             Original task specifications and public fixtures
harness/           Scoring, validation, session, collection and preflight tools (Python standard library)
results/           Sprint 01: sanitized per-run summaries, tables, report and the public-export policy
supplementary/     The Inkling cohort: its frozen record, results, tables and four-model comparison
proposals/         Proposed Sprint 02 questions (not approved, nothing frozen changed)
```

Start with [protocol/PROTOCOL.md](protocol/PROTOCOL.md); the steps for the first six sessions are in [protocol/PILOT.md](protocol/PILOT.md). What this machine and the app can and cannot do is in [protocol/ASSESSMENT.md](protocol/ASSESSMENT.md).

Try the tools without the private folder:

```bash
python3 harness/test_harness.py
```

`score.py` without `--private` uses the small public cases for DSP-01 and VDG-01. CIR-01 has no hidden cases. OPS-01 needs the private tests.

The repository is public: keep withheld solutions, hidden test vectors, raw transcripts, private model files and credentials in an approved private location outside this repository. Publish content digests where useful for reproducibility, not secrets or private artifacts. Public tasks and scorers may become discoverable by connected models; record that limitation and disable network access for controlled runs where feasible.

## Weekend deliverable: Shortwav Labs blog post

The outcome of Sprint 01 should be a public, evidence-led article on the Shortwav Labs website about engineering with local LLMs and reusable agent skills.

The article will introduce the three models and test environment, explain the with-skills versus without-skills experiment, present objective results and selected independent code-review findings, and discuss what the evidence suggests about the need for fine-tuning. Include negative results, limitations, actual timings and tested configurations, and link to reproducible public benchmark materials. Distinguish measured outcomes from informal impressions and avoid generalizing from a single run per condition.

Prepare the article after results have been reviewed; publication is subject to owner review. Do not publish private transcripts, withheld solutions, credentials, or unsupported performance claims.

## Dependencies and next steps

1. **Complete:** integration and installation of all 24 skills were reported verified against [agent-skills revision `43fb6cf28cacc089f7037b8d0dc4774abe05bec4`](https://github.com/shortwavlabs/agent-skills/commit/43fb6cf28cacc089f7037b8d0dc4774abe05bec4) on 2026-12-19. The two new specialist skills have not been independently agent-qualified.
2. **Freeze for Sprint 01:** use that exact 24-skill content revision in condition B. Verify the actual local runtime can access the intended skills, record model/runtime configurations, and document any differences in exposure before running. No skill edits during the pilot.
3. **Complete, awaiting review:** four original challenges with scorers, tested against known-good and deliberately defective solutions.
4. **Complete:** all 24 original sessions were run as one experimental campaign (batch 1 under `protocol/freeze.json`, batch 2 under `protocol/freeze-2.json`), reviewed blind in two stages, scored and unblinded. The draft results are in [results/](results/README.md).
5. **Complete:** the supplementary cohort of eight sessions with Inkling-2-Mini, using the same frozen tasks, scorers and skills, run, reviewed in two stages (the reviewer knew the model), scored and unblinded. The draft results are in [supplementary/inkling/](supplementary/inkling/INKLING-REPORT.md).
6. **Next:** the owner's approval of the results and the public export ([results/EXPORT-INVENTORY.md](results/EXPORT-INVENTORY.md)), then the Shortwav Labs blog article from the reviewed evidence.
7. Decide whether additional benchmarks or fine-tuning are warranted. Proposed Sprint 02 questions, led by a three-condition skills study, are in [proposals/](proposals/sprint-02-questions.md).

Later work may include hosted-model comparisons (Claude, GLM and MiniMax), repeated runs and a controlled measurement of the effect of the skills on the same hosted-model setup. Those are not part of Sprint 01.

No results are published and no performance claims are made here.
