"""Local replacement for the official DockerEvaluator.

It builds the evaluation script and parses its result with the official
DockerEvaluator's own methods, and only swaps "run in a Docker container" for
"run in a local Python subprocess with a timeout". This avoids needing Docker
while keeping scoring identical.

Note: generated code runs on this machine without Docker's sandboxing.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from typing import Any

from components.evaluator_client import BaseEvaluator, DockerEvaluator

_ENV_SINGLE_THREAD = {  # same environment variables the official container sets
    "OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1", "MKL_NUM_THREADS": "1",
    "VECLIB_MAXIMUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1",
}


class LocalSubprocessEvaluator(BaseEvaluator):
    _RESULT_SEPARATOR = DockerEvaluator._RESULT_SEPARATOR
    _build_script = DockerEvaluator._build_script
    _parse_result = DockerEvaluator._parse_result

    def __init__(self, timeout_seconds: int = 60):
        super().__init__(timeout_seconds)

    def _run(self, code: str, parent_output: Any | None = None) -> Any:
        script = self._build_script(code, parent_output)
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "script.py")
            with open(path, "w") as f:
                f.write(script)
            proc = subprocess.run(
                [sys.executable, path], capture_output=True, text=True, cwd=d,
                timeout=self._timeout_seconds, env={**os.environ, **_ENV_SINGLE_THREAD})
        log = proc.stdout + proc.stderr
        if proc.returncode != 0:
            raise RuntimeError(f"Process exited with code {proc.returncode}: {log[-2000:]}")
        return self._parse_result(proc.stdout)
