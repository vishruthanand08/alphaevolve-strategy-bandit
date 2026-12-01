"""Run every condition x seed. Runs for the same seed execute side by side so
that all conditions see the same machine load.

  .venv/bin/python scripts/run_all.py --seeds 0 1 2 3 4 --parallel 3
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONDITIONS = ["baseline", "bandit", "best_of_n"]


def one(job, extra, out):
    cond, seed = job
    d = os.path.join(out, cond, f"seed{seed}")
    if os.path.exists(os.path.join(d, "summary.json")):
        return f"skip {cond} seed{seed} (already done)"
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "stdout.txt"), "w") as f:
        r = subprocess.run([sys.executable, "-m", "bandit_ae.run_experiment", "--condition",
                            cond, "--seed", str(seed), "--out", out, *extra],
                           cwd=ROOT, stdout=f, stderr=subprocess.STDOUT)
    return f"{cond} seed{seed} exit={r.returncode}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--conditions", nargs="+", default=CONDITIONS)
    ap.add_argument("--parallel", type=int, default=3)
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    a, extra = ap.parse_known_args()  # extra args are passed to run_experiment
    jobs = [(c, s) for s in a.seeds for c in a.conditions]
    with ThreadPoolExecutor(a.parallel) as ex:
        for msg in ex.map(lambda j: one(j, extra, a.out), jobs):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
