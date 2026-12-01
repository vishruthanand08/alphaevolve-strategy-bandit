"""Prompt samplers: the official one (baseline) and our UCB bandit.

The official TemplatePromptSampler fills three slots of its prompt template by
sampling from fixed distributions (PROMPT_FORMAT_ARGS):
  task_instruction          5 options, 0.2 each   <- our bandit replaces THIS
  focus_sentence            2 options (0.2 / 0.8)  (unchanged)
  trigger_chain_of_thought  2 options (0.5 / 0.5)  (unchanged)

BanditPromptSampler builds the prompt exactly the way the official sampler
does, except the task_instruction is chosen by UCB1. The reward is 1 if the
resulting child program scores higher than the parent it was edited from,
otherwise 0 (including failed edits and invalid programs).
"""
from __future__ import annotations

import json
import math
import random
from collections.abc import Sequence

from components import evolution_database, prompting

_ARGS = json.loads(prompting.PROMPT_FORMAT_ARGS)
INSTRUCTIONS = [text for text, _ in _ARGS["task_instruction"]]
# Short names used in logs, plots and slides.
ARM_NAMES = ["combine", "crazy", "very_crazy", "new_idea", "optimization"]


def arm_of(prompt: str) -> str | None:
    """Recover which official task_instruction a prompt contains (for logging)."""
    # check longer instructions first ("crazy ... capital C" contains "crazy idea")
    for i in sorted(range(len(INSTRUCTIONS)), key=lambda i: -len(INSTRUCTIONS[i])):
        if INSTRUCTIONS[i] in prompt:
            return ARM_NAMES[i]
    return None


class OfficialPromptSampler(prompting.TemplatePromptSampler):
    """The unmodified official sampler; also reports the arm it happened to use."""

    def sample_prompt_and_arm(self, problem_description, root, previous):
        prompt = self.sample_prompt(problem_description, root, previous)
        return prompt, arm_of(prompt)

    def update(self, arm, reward):  # baseline does not learn
        pass

    def state(self):
        return None


class UCB1:
    def __init__(self, n_arms: int, c: float = 1.0):
        self.c = c
        self.n = [0] * n_arms
        self.s = [0.0] * n_arms
        self.t = 0
        self.pending = [0] * n_arms  # selected but not yet rewarded (async workers)

    def select(self) -> int:
        # Play each arm once first (counting in-flight pulls so parallel
        # workers do not all start on the same arm).
        for a in range(len(self.n)):
            if self.n[a] + self.pending[a] == 0:
                self.pending[a] += 1
                return a
        logt = math.log(max(self.t, 1))
        def ucb(a):
            if self.n[a] == 0:
                return float("inf")
            return self.s[a] / self.n[a] + self.c * math.sqrt(logt / self.n[a])
        best = max(range(len(self.n)), key=ucb)
        self.pending[best] += 1
        return best

    def update(self, a: int, reward: float) -> None:
        self.pending[a] -= 1
        self.n[a] += 1
        self.s[a] += reward
        self.t += 1


class BanditPromptSampler(prompting.TemplatePromptSampler):
    def __init__(self, c: float = 1.0):
        self.bandit = UCB1(len(INSTRUCTIONS), c=c)

    def sample_prompt_and_arm(
        self,
        problem_description: str,
        root_individual: evolution_database.Program,
        previous_individuals: Sequence[evolution_database.Program],
    ):
        # --- identical to the official TemplatePromptSampler.sample_prompt ---
        code = root_individual.render()
        previous_programs = set()
        for individual in previous_individuals:
            new_code = individual.render()
            if new_code not in previous_programs and new_code != code:
                previous_programs.add(new_code)
        format_kwargs = {}
        for name, options in _ARGS.items():
            values, probabilities = zip(*options)
            idx = random.choices(range(len(values)), weights=probabilities, k=1)[0]
            format_kwargs[name] = values[int(idx)]
        # --- the only change: the bandit picks the task instruction ---
        arm = self.bandit.select()
        format_kwargs["task_instruction"] = INSTRUCTIONS[arm]
        prompt = prompting.PROMPT_TEMPLATE.format(
            code=code,
            previous_programs="\n".join(previous_programs),
            problem_description=problem_description,
            **format_kwargs,
            **prompting._DIFF_PARAMS,  # noqa: SLF001
        )
        return prompt, ARM_NAMES[arm]

    def sample_prompt(self, problem_description, root_individual, previous_individuals):
        return self.sample_prompt_and_arm(problem_description, root_individual,
                                          previous_individuals)[0]

    def update(self, arm_name: str, reward: float) -> None:
        self.bandit.update(ARM_NAMES.index(arm_name), reward)

    def state(self):
        b = self.bandit
        return {ARM_NAMES[a]: {"pulls": b.n[a], "mean": (b.s[a] / b.n[a]) if b.n[a] else None}
                for a in range(len(ARM_NAMES))}
