"""Run one AlphaEvolve experiment under one condition.

The step loop below is the official `alpha_evolve.step_loop` with three
additions that do not change its behaviour: (1) it asks the prompt sampler
which arm it used, (2) it gives the sampler a reward after evaluation, and
(3) it writes a JSON line per step for analysis.

Conditions
  baseline   official AlphaEvolve: GreedyAndIslandsDatabase + official
             TemplatePromptSampler (task instruction chosen uniformly at random)
  bandit     identical, but the task instruction is chosen by UCB1 (ours)
  best_of_n  no evolution: every prompt edits the initial program, with no
             other programs shown (equal-budget sampling baseline)

  python -m bandit_ae.run_experiment --condition bandit --seed 0
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import random
import time
import traceback

import numpy as np

from . import OFFICIAL_SRC, ROOT
from components import configuration, evolution_database, exceptions, parsing_utils
from components.logging import BaseLogger

from .local_evaluator import LocalSubprocessEvaluator
from .ollama_client import OllamaLLMClient
from .prompt_samplers import BanditPromptSampler, OfficialPromptSampler

CONDITIONS = ["baseline", "bandit", "best_of_n"]
OFFICIAL_CONFIG = os.path.join(OFFICIAL_SRC, "data", "problem_config", "circle_packing.yaml")


class BestOfNDatabase(evolution_database.GreedyDatabase):
    """Always hands back only the initial program: independent samples, no evolution."""

    def sample_programs(self, k: int = 5):
        return [self._initial_population[0]]


class JsonlLogger(BaseLogger):
    """Official BaseLogger bookkeeping + one JSON line per step."""

    def __init__(self, path: str, condition: str, seed: int):
        super().__init__()
        self.f = open(path, "w")
        self.condition, self.seed = condition, seed
        self.best = -math.inf
        self.t0 = time.time()

    def record(self, **rec):
        child = rec.get("child_score")
        if child is not None and child > self.best:
            self.best = child
        rec.update(step=self.total_steps, condition=self.condition, seed=self.seed,
                   best_so_far=self.best, elapsed=round(time.time() - self.t0, 1))
        self.f.write(json.dumps(rec) + "\n")
        self.f.flush()

    def close(self):
        self.f.close()


def _score(scores, metric):
    v = None if scores is None else scores.get(metric)
    return -math.inf if v is None else float(v)


async def step_loop(database, prompt_sampler, llm, evaluator, logger,
                    problem_description, total_steps, metric):
    """Official step loop + bandit reward + JSON logging."""
    while logger.total_steps < total_steps:
        root_individual, *previous_individuals = database.sample_programs()
        llm_sample, code = None, None
        prompt, arm = prompt_sampler.sample_prompt_and_arm(
            problem_description, root_individual, previous_individuals)
        parent_score = _score(root_individual.scores, metric)
        try:
            llm_sample = await llm.generate_async(prompt)
            code = parsing_utils.apply_diffs(root_individual.text, llm_sample)
            scores, output = await evaluator.run_async(code, root_individual.output)
        except (exceptions.CodeExecutionError, exceptions.LLMInferenceError,
                exceptions.DiffParsingError, TypeError, ValueError) as e:
            logger.log_error(code, e, traceback.format_exc(), prompt, llm_sample)
            prompt_sampler.update(arm, 0.0)
            logger.record(arm=arm, parent_score=parent_score, child_score=None,
                          error=type(e).__name__, error_msg=str(e)[-300:],
                          sampled_from=root_individual.sampled_from,
                          code_changed=None, reward=0.0)
            continue
        program = evolution_database.Program(
            text=code, scores=scores, output=output,
            sampled_from=root_individual.sampled_from,
            island_index=root_individual.island_index)
        database.register_program(program)
        logger.log_step(program, prompt, llm_sample)
        child_score = _score(scores, metric)
        reward = 1.0 if child_score > parent_score else 0.0
        prompt_sampler.update(arm, reward)
        logger.record(arm=arm, parent_score=parent_score, child_score=child_score,
                      error=None, sampled_from=root_individual.sampled_from,
                      code_changed=code != root_individual.text, reward=reward)


async def async_run(condition, seed, out_dir, model, num_llm_calls, num_coroutines,
                    eval_timeout):
    random.seed(seed)
    np.random.seed(seed)
    os.makedirs(out_dir, exist_ok=True)

    cwd = os.getcwd()
    os.chdir(OFFICIAL_SRC)  # official config uses paths relative to src/
    try:
        config = configuration.from_yaml(open(OFFICIAL_CONFIG).read())
    finally:
        os.chdir(cwd)
    spec = config.problem_spec
    num_llm_calls = num_llm_calls or config.budget.num_llm_calls
    num_coroutines = num_coroutines or config.budget.num_coroutines

    prompt_sampler = BanditPromptSampler() if condition == "bandit" else OfficialPromptSampler()
    llm = OllamaLLMClient(model=model, seed=seed)
    evaluator = LocalSubprocessEvaluator(timeout_seconds=eval_timeout)
    logger = JsonlLogger(os.path.join(out_dir, "log.jsonl"), condition, seed)

    initial_scores, output = evaluator.run(spec.initial_program)
    initial = evolution_database.Program(text=spec.initial_program,
                                         scores=initial_scores, output=output)
    db_cls = BestOfNDatabase if condition == "best_of_n" else \
        evolution_database.GreedyAndIslandsDatabase
    database = db_cls(initial_population=[initial], main_metric_name=spec.main_metric_name)

    t0 = time.time()
    futures = []
    async with asyncio.TaskGroup() as tg:
        for _ in range(num_coroutines):
            futures.append(tg.create_task(step_loop(
                database, prompt_sampler, llm, evaluator, logger,
                spec.problem_description, num_llm_calls, spec.main_metric_name)))
        _, pending = await asyncio.wait(futures, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
    logger.close()

    best = database.get_best_program()
    with open(os.path.join(out_dir, "best_program.py"), "w") as f:
        f.write(best.text)
    summary = {
        "condition": condition, "seed": seed, "model": model,
        "num_llm_calls": num_llm_calls, "num_coroutines": num_coroutines,
        "initial_score": _score(initial_scores, spec.main_metric_name),
        "best_score": _score(best.scores, spec.main_metric_name),
        "step_stats": logger.step_stats, "error_stats": logger.error_stats,
        "llm_usage": llm.usage, "wall_seconds": round(time.time() - t0, 1),
        "bandit_final": prompt_sampler.state(),
    }
    with open(os.path.join(out_dir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--condition", choices=CONDITIONS, required=True)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--model", default="qwen2.5-coder:7b")
    ap.add_argument("--num_llm_calls", type=int, default=None,
                    help="default: official config (100)")
    ap.add_argument("--num_coroutines", type=int, default=None,
                    help="default: official config (4)")
    ap.add_argument("--eval_timeout", type=int, default=60)
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    a = ap.parse_args()
    out_dir = os.path.join(a.out, a.condition, f"seed{a.seed}")
    s = asyncio.run(async_run(a.condition, a.seed, out_dir, a.model, a.num_llm_calls,
                              a.num_coroutines, a.eval_timeout))
    print(json.dumps(s, indent=2))


if __name__ == "__main__":
    main()
