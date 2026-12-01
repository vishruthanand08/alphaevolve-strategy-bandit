Initial program score: 0.9598

| Condition | Seeds | Final best, mean ± sd | Min / max | Steps that beat parent | Diff did not apply | Errors | Invalid | Output tokens / run |
|---|---|---|---|---|---|---|---|---|
| AlphaEvolve (official, uniform instructions) | 5 | 1.9660 ± 0.5720 | 1.2904 / 2.5151 | 2.8% | 45.6% | 34.0% | 6.6% | 102,933 |
| AlphaEvolve + UCB instruction bandit (ours) | 5 | 2.1935 ± 0.0923 | 2.0468 / 2.2713 | 3.8% | 41.8% | 37.6% | 6.6% | 109,301 |
| Best-of-N (no evolution) | 5 | 1.7080 ± 0.4543 | 1.2100 / 2.4075 | 3.2% | 44.4% | 39.6% | 7.2% | 107,745 |

| Comparison | Mann-Whitney U p-value (two-sided) |
|---|---|
| Bandit (ours) vs Baseline | 0.841 |
| Baseline vs Best-of-N | 0.421 |
| Bandit (ours) vs Best-of-N | 0.151 |

| Condition | Instruction (arm) | Times used | Share | P(beat parent) | P(diff applied & ran) |
|---|---|---|---|---|---|
| Baseline | combine | 98 | 20% | 1.0% | 24.5% |
| Baseline | crazy | 94 | 19% | 4.3% | 20.2% |
| Baseline | very_crazy | 98 | 20% | 3.1% | 16.3% |
| Baseline | new_idea | 102 | 20% | 2.9% | 26.5% |
| Baseline | optimization | 108 | 22% | 2.8% | 14.8% |
| Bandit (ours) | combine | 96 | 19% | 4.2% | 24.0% |
| Bandit (ours) | crazy | 98 | 20% | 3.1% | 24.5% |
| Bandit (ours) | very_crazy | 92 | 18% | 1.1% | 10.9% |
| Bandit (ours) | new_idea | 114 | 23% | 7.0% | 27.2% |
| Bandit (ours) | optimization | 100 | 20% | 3.0% | 15.0% |
