"""Re-score every run's best program several times.

The official evaluator runs each program once (60 s limit; we allow 300 s here
so slow programs are not counted as failures). Many evolved programs call
np.random without a seed, so the logged best score can be a lucky draw.
This script re-runs each results/<cond>/seed<k>/best_program.py with the
official evaluate() (validity checks included) under different NumPy seeds.

  .venv/bin/python scripts/verify_best.py [--reps 10]
"""
import argparse
import glob
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")

RUNNER = r"""
import json, math, sys, runpy
import numpy as np
np.random.seed(int(sys.argv[2]))
import random; random.seed(int(sys.argv[2]))
g = runpy.run_path(sys.argv[1])
s = g["evaluate"](28)["scores_to_maximize"]["sum_of_radii"]
print(json.dumps(None if not math.isfinite(s) else s))
"""


def _one(path, k, timeout):
    try:
        p = subprocess.run([sys.executable, "-c", RUNNER, path, str(1000 + k)],
                           capture_output=True, text=True, timeout=timeout,
                           env={**os.environ, "OMP_NUM_THREADS": "1",
                                "OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1"})
        return json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else None
    except (subprocess.TimeoutExpired, IndexError, json.JSONDecodeError):
        return None


def rescore(path, reps, timeout=300, workers=8):
    with ThreadPoolExecutor(workers) as ex:
        return list(ex.map(lambda k: _one(path, k, timeout), range(reps)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reps", type=int, default=10)
    a = ap.parse_args()
    rows = {}
    for p in sorted(glob.glob(os.path.join(RES, "*", "seed*", "summary.json"))):
        d = os.path.dirname(p)
        cond, seed = d.split(os.sep)[-2], d.split(os.sep)[-1]
        logged = json.load(open(p))["best_score"]
        prog = os.path.join(d, "best_program.py")
        src = open(prog).read()
        scores = rescore(prog, a.reps)
        ok = [s for s in scores if s is not None]
        rows[f"{cond}/{seed}"] = {
            "logged": logged, "rescores": scores,
            "valid_share": len(ok) / len(scores),
            "mean_valid": sum(ok) / len(ok) if ok else None,
            "min": min(ok) if ok else None, "max": max(ok) if ok else None,
            "uses_random": "random" in src.split("EVOLVE-BLOCK-END")[0],
        }
        r = rows[f"{cond}/{seed}"]
        print(f"{cond:10s} {seed}: logged {logged:.3f} | re-scored valid {r['valid_share']:.0%}"
              + (f", mean {r['mean_valid']:.3f} (min {r['min']:.3f}, max {r['max']:.3f})" if ok else "")
              + (" | random" if r["uses_random"] else " | deterministic"), flush=True)
    with open(os.path.join(RES, "rescore.json"), "w") as f:
        json.dump(rows, f, indent=2)


if __name__ == "__main__":
    main()
