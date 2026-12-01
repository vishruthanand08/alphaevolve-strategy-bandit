"""Drop-in replacement for the official GenAILLMClient that calls a local
Ollama server instead of the (paid) Gemini API.

It implements the official `BaseLLMClient` interface, so the rest of
AlphaEvolve is unchanged.
"""
from __future__ import annotations

import json
import os
import random
import urllib.request

from components import exceptions
from components.llm_client import BaseLLMClient

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")


class OllamaLLMClient(BaseLLMClient):
    def __init__(self, model: str = "qwen2.5-coder:7b", temperature: float = 0.8,
                 max_tokens: int = 2048, num_ctx: int = 8192, seed: int = 0):
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens
        self.num_ctx = num_ctx
        self._rng = random.Random(seed)  # per-call seeds, reproducible sequence
        self.usage = {"calls": 0, "prompt_tokens": 0, "output_tokens": 0}

    def generate(self, prompt: str, model_name: str | None = None,
                 system_instruction: str | None = None) -> str:
        body = {
            "model": model_name or self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": self.temperature,
                "num_predict": self.max_tokens,
                "num_ctx": self.num_ctx,
                "seed": self._rng.randrange(2**31),
            },
        }
        if system_instruction:
            body["system"] = system_instruction
        req = urllib.request.Request(
            OLLAMA_URL + "/api/generate", data=json.dumps(body).encode(),
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=900) as resp:
                out = json.loads(resp.read())
        except Exception as e:  # noqa: BLE001
            raise exceptions.LLMInferenceError(f"Ollama request failed: {e}") from e
        self.usage["calls"] += 1
        self.usage["prompt_tokens"] += out.get("prompt_eval_count", 0)
        self.usage["output_tokens"] += out.get("eval_count", 0)
        return out.get("response", "")
