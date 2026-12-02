"""Aggregate results/ into a summary table and figures (results/figures/).

  .venv/bin/python scripts/analyze.py
"""
import glob
import json
import math
import os
from collections import Counter, defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy.stats import mannwhitneyu  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
FIG = os.path.join(RES, "figures")
CONDS = ["baseline", "bandit", "best_of_n"]
LABEL = {"baseline": "AlphaEvolve (official, uniform instructions)",
         "bandit": "AlphaEvolve + UCB instruction bandit (ours)",
         "best_of_n": "Best-of-N (no evolution)"}
SHORT = {"baseline": "Baseline", "bandit": "Bandit (ours)", "best_of_n": "Best-of-N"}
# Georgia Tech palette: navy, gold, gray
COLOR = {"baseline": "#003057", "bandit": "#B3A369", "best_of_n": "#8C8C8C"}
ARMS = ["combine", "crazy", "very_crazy", "new_idea", "optimization"]
ARM_COLOR = {"combine": "#003057", "crazy": "#008C95", "very_crazy": "#B3A369",
             "new_idea": "#EAAA00", "optimization": "#64CCC9"}
OUTCOMES = ["error", "invalid", "unchanged", "no_gain", "improved"]
OUT_LABEL = {"error": "Edit/run error", "invalid": "Invalid packing (-inf)",
             "unchanged": "Diff did not apply (same code)",
             "no_gain": "Changed, not better than parent", "improved": "Beat its parent"}
OUT_COLOR = {"error": "#B9B9B9", "invalid": "#8C8C8C", "unchanged": "#D6DBD4",
             "no_gain": "#008C95", "improved": "#857437"}

plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})


def outcome(r):
    if r["error"]:
        return "error"
    if r["child_score"] == -math.inf:
        return "invalid"
    if r["code_changed"] is False:
        return "unchanged"
    return "improved" if r["reward"] > 0 else "no_gain"


def load():
    runs = defaultdict(dict)
    for p in sorted(glob.glob(os.path.join(RES, "*", "seed*", "summary.json"))):
        d = os.path.dirname(p)
        cond, seed = d.split(os.sep)[-2], int(d.split(os.sep)[-1][4:])
        s = json.load(open(p))
        recs = [json.loads(l) for l in open(os.path.join(d, "log.jsonl")) if l.strip()]
        best, curve = s["initial_score"], []
        for r in recs:
            if r["child_score"] is not None:
                best = max(best, r["child_score"])
            curve.append(best)
        runs[cond][seed] = {"summary": s, "recs": recs, "curve": curve}
    return runs


def curve_matrix(runs, cond):
    n = min(len(v["curve"]) for v in runs[cond].values())
    return np.array([v["curve"][:n] for v in runs[cond].values()])


def main():
    os.makedirs(FIG, exist_ok=True)
    runs = load()
    conds = [c for c in CONDS if c in runs]
    init = next(iter(runs[conds[0]].values()))["summary"]["initial_score"]
    out = {"initial_score": init, "conditions": {}}
    L = [f"Initial program score: {init:.4f}", "",
         "| Condition | Seeds | Final best, mean ± sd | Min / max | Steps that beat parent | "
         "Diff did not apply | Errors | Invalid | Output tokens / run |",
         "|---|---|---|---|---|---|---|---|---|"]
    for c in conds:
        finals = [v["summary"]["best_score"] for v in runs[c].values()]
        oc = Counter(outcome(r) for v in runs[c].values() for r in v["recs"])
        tot = sum(oc.values())
        toks = np.mean([v["summary"]["llm_usage"]["output_tokens"] for v in runs[c].values()])
        sd = float(np.std(finals, ddof=1)) if len(finals) > 1 else 0.0
        out["conditions"][c] = {"finals": finals, "mean": float(np.mean(finals)), "sd": sd,
                                "outcomes": {k: oc[k] / tot for k in OUTCOMES},
                                "output_tokens_per_run": float(toks)}
        L.append(f"| {LABEL[c]} | {len(finals)} | {np.mean(finals):.4f} ± {sd:.4f} | "
                 f"{min(finals):.4f} / {max(finals):.4f} | {oc['improved']/tot:.1%} | "
                 f"{oc['unchanged']/tot:.1%} | {oc['error']/tot:.1%} | {oc['invalid']/tot:.1%} | "
                 f"{toks:,.0f} |")

    # significance tests (two-sided Mann-Whitney U on final best scores)
    L += ["", "| Comparison | Mann-Whitney U p-value (two-sided) |", "|---|---|"]
    out["tests"] = {}
    for a, b in [("bandit", "baseline"), ("baseline", "best_of_n"), ("bandit", "best_of_n")]:
        if a in runs and b in runs:
            fa = out["conditions"][a]["finals"]
            fb = out["conditions"][b]["finals"]
            p = mannwhitneyu(fa, fb, alternative="two-sided").pvalue
            out["tests"][f"{a}_vs_{b}"] = float(p)
            L.append(f"| {SHORT[a]} vs {SHORT[b]} | {p:.3f} |")

    # per-arm statistics
    L += ["", "| Condition | Instruction (arm) | Times used | Share | P(beat parent) | "
          "P(diff applied & ran) |", "|---|---|---|---|---|---|"]
    out["arms"] = {}
    for c in [c for c in ("baseline", "bandit") if c in runs]:
        recs = [r for v in runs[c].values() for r in v["recs"]]
        out["arms"][c] = {}
        for a in ARMS:
            xs = [r for r in recs if r["arm"] == a]
            if not xs:
                continue
            pb = np.mean([outcome(r) == "improved" for r in xs])
            pa = np.mean([outcome(r) in ("improved", "no_gain", "invalid") for r in xs])
            out["arms"][c][a] = {"n": len(xs), "share": len(xs) / len(recs),
                                 "p_improve": float(pb), "p_applied": float(pa)}
            L.append(f"| {SHORT[c]} | {a} | {len(xs)} | {len(xs)/len(recs):.0%} | {pb:.1%} | {pa:.1%} |")

    with open(os.path.join(RES, "summary_table.md"), "w") as f:
        f.write("\n".join(L) + "\n")
    with open(os.path.join(RES, "summary.json"), "w") as f:
        json.dump(out, f, indent=2)
    print("\n".join(L))

    # Fig 1: best-so-far
    fig, ax = plt.subplots(figsize=(6.2, 3.4))
    for c in conds:
        m = curve_matrix(runs, c)
        x = np.arange(1, m.shape[1] + 1)
        mu, sd = m.mean(0), m.std(0)
        ax.plot(x, mu, color=COLOR[c], lw=2, label=SHORT[c])
        ax.fill_between(x, mu - sd, mu + sd, color=COLOR[c], alpha=0.15, lw=0)
    ax.axhline(init, color="k", ls=":", lw=1)
    ax.text(x[-1], init, "initial program", ha="right", va="bottom", fontsize=8)
    ax.set_xlabel("LLM calls")
    ax.set_ylabel("Best sum of radii so far")
    ax.set_title(f"Search progress, mean ± sd over {len(next(iter(runs.values())))} seeds")
    ax.legend(frameon=False, loc="upper left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "best_so_far.png"), dpi=220)

    # Fig 2: final best per seed
    fig, ax = plt.subplots(figsize=(4.6, 3.2))
    for i, c in enumerate(conds):
        f = out["conditions"][c]["finals"]
        ax.scatter(np.full(len(f), i) + np.linspace(-0.12, 0.12, len(f)), f,
                   color=COLOR[c], zorder=3, s=28)
        ax.hlines(np.mean(f), i - 0.3, i + 0.3, color=COLOR[c], lw=2.5)
    ax.set_xticks(range(len(conds)), [SHORT[c] for c in conds])
    ax.set_ylabel("Final best sum of radii")
    ax.set_title("Final result per seed (bar = mean)")
    ax.grid(alpha=0.25, axis="y")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "final_scores.png"), dpi=220)

    # Fig 3: what happened to each LLM call
    fig, ax = plt.subplots(figsize=(6.2, 2.6))
    left = np.zeros(len(conds))
    for o in OUTCOMES:
        vals = np.array([out["conditions"][c]["outcomes"][o] for c in conds])
        ax.barh([SHORT[c] for c in conds], vals, left=left, color=OUT_COLOR[o], label=OUT_LABEL[o])
        for i, v in enumerate(vals):
            if v > 0.06:
                ax.text(left[i] + v / 2, i, f"{v:.0%}", ha="center", va="center", fontsize=7,
                        color="white" if o in ("error", "invalid", "no_gain", "improved") else "black")
        left += vals
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xlabel("Share of LLM calls")
    ax.legend(frameon=False, fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.32))
    ax.set_title("Outcome of every LLM call")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "outcomes.png"), dpi=220)

    # Fig 4: arms
    if "bandit" in runs:
        fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.0))
        recs = [v["recs"] for v in runs["bandit"].values()]
        n = min(len(r) for r in recs)
        win = 20
        bins = list(range(0, n, win))
        bottom = np.zeros(len(bins))
        for a in ARMS:
            share = []
            for b in bins:
                chunk = [r[i]["arm"] for r in recs for i in range(b, min(b + win, n))]
                share.append(chunk.count(a) / len(chunk))
            axs[0].bar([f"{b+1}-{min(b+win, n)}" for b in bins], share, bottom=bottom,
                       color=ARM_COLOR[a], label=a)
            bottom += np.array(share)
        axs[0].set_title("Bandit: share of each instruction over time")
        axs[0].set_xlabel("LLM call")
        axs[0].legend(frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0))
        w = 0.38
        for j, c in enumerate([c for c in ("baseline", "bandit") if c in runs]):
            rates = [out["arms"][c].get(a, {}).get("p_improve", 0) for a in ARMS]
            axs[1].bar(np.arange(len(ARMS)) + (j - 0.5) * w, rates, w, color=COLOR[c], label=SHORT[c])
        axs[1].set_xticks(range(len(ARMS)), ARMS, rotation=20, fontsize=8)
        axs[1].set_title("P(child beats parent) by instruction")
        axs[1].legend(frameon=False, fontsize=7)
        fig.tight_layout()
        fig.savefig(os.path.join(FIG, "bandit_arms.png"), dpi=220)

    # Fig 5: slide version (progress + final scores side by side)
    fig, axs = plt.subplots(1, 2, figsize=(8.4, 3.72), gridspec_kw={"width_ratios": [1.6, 1]})
    for c in conds:
        m = curve_matrix(runs, c)
        x = np.arange(1, m.shape[1] + 1)
        axs[0].plot(x, m.mean(0), color=COLOR[c], lw=2.2, label=SHORT[c])
    axs[0].axhline(init, color="k", ls=":", lw=1)
    axs[0].set_xlabel("LLM calls")
    axs[0].set_ylabel("Best sum of radii so far")
    axs[0].set_title("Mean progress over 5 seeds")
    axs[0].legend(frameon=False, loc="upper left")
    axs[0].grid(alpha=0.25)
    for i, c in enumerate(conds):
        f = out["conditions"][c]["finals"]
        axs[1].scatter(np.full(len(f), i) + np.linspace(-0.12, 0.12, len(f)), f,
                       color=COLOR[c], zorder=3, s=30)
        axs[1].hlines(np.mean(f), i - 0.3, i + 0.3, color=COLOR[c], lw=2.5)
    axs[1].set_xticks(range(len(conds)), [SHORT[c] for c in conds], fontsize=8)
    axs[1].set_title("Final score of each run")
    axs[1].grid(alpha=0.25, axis="y")
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "slide_results.png"), dpi=220)
    print("figures ->", FIG)


if __name__ == "__main__":
    main()
