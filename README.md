# AlphaEvolve + a UCB instruction bandit

Final project for our AlphaEvolve paper analysis (Srikar Nimmagadda, Vishruth Anand, Pranav Nandakumar).

DeepMind's official minimal AlphaEvolve ([google-deepmind/alphaevolve](https://github.com/google-deepmind/alphaevolve), `src/`) picks the
task instruction in every prompt **uniformly at random** from five fixed phrasings
(`combine`, `crazy`, `very_crazy`, `new_idea`, `optimization`). We replace that coin flip
with a **UCB1 bandit** (c = 1) whose reward is 1 when the child program scores strictly higher than its parent.
Nothing else changes: the prompt template, diffs, database, problem and budget are DeepMind's own code.

We compare three conditions on the official bundled task (28 circles in a unit square,
maximise the sum of radii; 100 LLM calls; 4 async workers), with 5 seeds each:

| Condition | What it is |
|---|---|
| `baseline` | Official AlphaEvolve, unmodified (uniform instruction sampling) |
| `bandit` | Identical except the instruction is chosen by UCB1 (ours) |
| `best_of_n` | No evolution: every call edits the initial program (equal-budget baseline) |

Repository: https://github.com/vishruthanand08/alphaevolve-strategy-bandit

Results: `results/summary_table.md`, `results/summary.json`, `results/figures/`; the report is in `report/report.pdf`.

## Layout

```
bandit_ae/
  prompt_samplers.py   OfficialPromptSampler (unchanged behaviour) and BanditPromptSampler (UCB1)
  run_experiment.py    official step loop + logging; BestOfNDatabase; CLI for one run
  ollama_client.py     BaseLLMClient backed by a local Ollama model (replaces Gemini)
  local_evaluator.py   BaseEvaluator running the official Docker evaluator's script in a subprocess
scripts/
  run_all.py           runs all conditions x seeds (skips finished runs)
  analyze.py           summary table, Mann-Whitney U tests, figures
third_party/deepmind_alphaevolve/   official repo at commit c426949, unmodified (not committed here; the ZIP
                                    includes its src/, LICENSE and README; otherwise clone it, see Install)
results/<condition>/seed<k>/        log.jsonl (every LLM call), best_program.py, summary.json, stdout.txt
report/                             report.tex / report.pdf
```

## Install

Requires macOS or Linux, Python 3.11, [Ollama](https://ollama.com) (we used 0.40.19) and about 6 GB for the model.

```bash
git clone --depth 1 https://github.com/google-deepmind/alphaevolve third_party/deepmind_alphaevolve   # only if the folder is missing
git -C third_party/deepmind_alphaevolve checkout c426949
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
ollama pull qwen2.5-coder:7b        # digest dae161e27b0e
```

Start Ollama with enough parallel slots for 3 runs x 4 workers:

```bash
OLLAMA_NUM_PARALLEL=12 OLLAMA_FLASH_ATTENTION=1 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve
```

## Run

All 15 runs (about 1 hour per seed on an Apple M5 Pro, 24 GB; 3 runs at a time):

```bash
.venv/bin/python scripts/run_all.py --seeds 0 1 2 3 4 --parallel 3
.venv/bin/python scripts/analyze.py
```

A single run:

```bash
.venv/bin/python -m bandit_ae.run_experiment --condition bandit --seed 0 --out results_test   # writes results_test/bandit/seed0/
```

Options: `--model`, `--num_llm_calls` (default 100), `--num_coroutines` (default 4), `--eval_timeout` (default 60 s).

## Reproducibility

- Each run seeds Python's `random`, NumPy, and the per-call Ollama seed (drawn from `random.Random(seed)`).
  Model settings: temperature 0.8, `num_predict` 2048, `num_ctx` 8192.
- Runs are **not bit-for-bit reproducible**: AlphaEvolve's workers are asynchronous, so the order in which
  results come back depends on timing, and batched GPU inference is not exactly deterministic.
  This is why we use 5 seeds and report mean ± sd and a rank test.
- The three conditions for a given seed were run at the same time, so they saw the same machine load.
- Everything runs locally at no cost; no API keys are needed.

## Differences from the official setup

1. **LLM.** Gemini via API → `qwen2.5-coder:7b` via Ollama (`OllamaLLMClient` implements the official `BaseLLMClient`).
2. **Sandbox.** Docker → local subprocess (`LocalSubprocessEvaluator` reuses `DockerEvaluator._build_script`
   and `_parse_result`, so scoring is identical). **Generated code runs on your machine without a sandbox.**
3. Everything else, including the configuration in `src/data`, is used as released.

## Licence

`third_party/deepmind_alphaevolve` is under its own licence (Apache 2.0). Our code is for coursework.
