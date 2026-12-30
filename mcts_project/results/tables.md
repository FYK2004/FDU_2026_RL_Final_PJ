# MCTS experiment tables (auto-generated from JSON)

## A. Tournament records (raw numbers)

Test seed base 10000; tuned baseline epsilon* = 0.30 (selected on the disjoint validation seeds). W / D / L are from agent A's perspective.

| id | A vs B | sims | games | W / D / L | A score | 95% CI | A ms/move |
|---|---|---:|---:|---|---:|---|---:|
| `ttt_uct_vs_random_200` | uct vs random | 200 | 100 | 95 / 4 / 1 | 97.0% | [94.3%, 99.7%] | 2.53 |
| `ttt_uct_vs_minimax_800` | uct vs minimax | 800 | 50 | 0 / 50 / 0 | 50.0% | [50.0%, 50.0%] | 9.16 |
| `ttt_eg_default_vs_minimax_800` | mcts_epsilon vs minimax | 800 | 50 | 0 / 44 / 6 | 44.0% | [39.5%, 48.5%] | 8.06 |
| `c4_greedy_vs_random` | greedy vs random | 1 | 100 | 100 / 0 / 0 | 100.0% | [100.0%, 100.0%] | 0.07 |
| `c4_uct_vs_random_300` | uct vs random | 300 | 30 | 30 / 0 / 0 | 100.0% | [100.0%, 100.0%] | 16.58 |
| `c4_eg_tuned_vs_random_300` | mcts_epsilon vs random | 300 | 30 | 30 / 0 / 0 | 100.0% | [100.0%, 100.0%] | 15.84 |
| `c4_uct_vs_greedy_300` | uct vs greedy | 300 | 60 | 33 / 2 / 25 | 56.7% | [44.2%, 69.1%] | 12.82 |
| `c4_eg_default_vs_greedy_300` | mcts_epsilon vs greedy | 300 | 60 | 26 / 3 / 31 | 45.8% | [33.4%, 58.2%] | 12.58 |
| `c4_eg_tuned_vs_greedy_300` | mcts_epsilon vs greedy | 300 | 60 | 32 / 2 / 26 | 55.0% | [42.5%, 67.5%] | 12.47 |
| `c4_uct_vs_greedy_1000` | uct vs greedy | 1000 | 60 | 54 / 1 / 5 | 90.8% | [83.7%, 98.0%] | 43.45 |
| `c4_eg_default_vs_greedy_1000` | mcts_epsilon vs greedy | 1000 | 60 | 40 / 0 / 20 | 66.7% | [54.6%, 78.7%] | 41.76 |
| `c4_eg_tuned_vs_greedy_1000` | mcts_epsilon vs greedy | 1000 | 60 | 40 / 3 / 17 | 69.2% | [57.7%, 80.6%] | 41.06 |
| `c4_uct_vs_eg_tuned_300` | uct vs mcts_epsilon | 300 | 40 | 26 / 0 / 14 | 65.0% | [50.0%, 80.0%] | 14.06 |
| `c4_uct_vs_eg_tuned_1000` | uct vs mcts_epsilon | 1000 | 40 | 25 / 3 / 12 | 66.2% | [52.0%, 80.5%] | 44.45 |

### Paired score differences on identical test seeds

Differences use per-game scores (UCT minus baseline) matched by game index. Positive means UCT scored more in that paired game.

| budget | comparison | mean diff | 95% CI of diff | UCT better / tied / baseline better |
|---:|---|---:|---|---|
| 300 | UCT vs MCTS-eps default | +0.108 | [-0.071, +0.287] | 21 / 26 / 13 |
| 300 | UCT vs MCTS-eps tuned | +0.017 | [-0.158, +0.191] | 16 / 29 / 15 |
| 1000 | UCT vs MCTS-eps default | +0.242 | [+0.095, +0.388] | 19 / 36 / 5 |
| 1000 | UCT vs MCTS-eps tuned | +0.217 | [+0.069, +0.365] | 20 / 34 / 6 |

## B. Simulation-budget scaling

Connect Four vs Greedy: 40 games per point, base seed 20000, MCTS-eps uses epsilon* = 0.30. Timing is sequential CPU time of agent A.

| method | sims | games | W / D / L | score | 95% CI | ms/move | sims/s |
|---|---:|---:|---|---:|---|---:|---:|
| UCT | 10 | 40 | 4 / 0 / 36 | 10.0% | [0.6%, 19.4%] | 0.6 | 18,164 |
| MCTS-eps (0.30) | 10 | 40 | 2 / 0 / 38 | 5.0% | [0.0%, 11.8%] | 0.6 | 17,901 |
| UCT | 30 | 40 | 5 / 0 / 35 | 12.5% | [2.1%, 22.9%] | 1.6 | 18,480 |
| MCTS-eps (0.30) | 30 | 40 | 3 / 1 / 36 | 8.8% | [0.2%, 17.3%] | 1.6 | 19,285 |
| UCT | 100 | 40 | 13 / 3 / 24 | 36.2% | [21.8%, 50.7%] | 4.6 | 21,791 |
| MCTS-eps (0.30) | 100 | 40 | 10 / 2 / 28 | 27.5% | [13.9%, 41.1%] | 4.6 | 21,874 |
| UCT | 300 | 40 | 28 / 2 / 10 | 72.5% | [58.9%, 86.1%] | 12.9 | 23,171 |
| MCTS-eps (0.30) | 300 | 40 | 18 / 0 / 22 | 45.0% | [29.4%, 60.6%] | 12.5 | 24,085 |
| UCT | 1000 | 40 | 38 / 0 / 2 | 95.0% | [88.2%, 100.0%] | 44.5 | 22,459 |
| MCTS-eps (0.30) | 1000 | 40 | 29 / 3 / 8 | 76.2% | [63.6%, 88.9%] | 40.0 | 24,970 |
| UCT | 2000 | 40 | 37 / 1 / 2 | 93.8% | [86.6%, 100.0%] | 85.9 | 23,281 |
| MCTS-eps (0.30) | 2000 | 40 | 35 / 1 / 4 | 88.8% | [79.1%, 98.4%] | 79.4 | 25,173 |

### Paired difference along the budget curve (UCT minus MCTS-eps*)

| sims | mean diff | 95% CI of diff | UCT better / tied / baseline better |
|---:|---:|---|---|
| 10 | +0.050 | [-0.071, +0.171] | 4 / 34 / 2 |
| 30 | +0.037 | [-0.086, +0.161] | 4 / 33 / 3 |
| 100 | +0.087 | [-0.104, +0.279] | 11 / 21 / 8 |
| 300 | +0.275 | [+0.068, +0.482] | 17 / 18 / 5 |
| 1000 | +0.188 | [+0.053, +0.322] | 10 / 29 / 1 |
| 2000 | +0.050 | [-0.076, +0.176] | 5 / 32 / 3 |

Tic-Tac-Toe vs perfect Minimax: 50 games per point, default epsilon=0.10 for both sanity-check methods.

| method | sims | games | W / D / L | non-loss rate | ms/move |
|---|---:|---:|---|---:|---:|
| UCT | 10 | 50 | 0 / 11 / 39 | 22.0% | 0.16 |
| MCTS-eps (0.10) | 10 | 50 | 0 / 16 / 34 | 32.0% | 0.14 |
| UCT | 30 | 50 | 0 / 28 / 22 | 56.0% | 0.39 |
| MCTS-eps (0.10) | 30 | 50 | 0 / 26 / 24 | 52.0% | 0.38 |
| UCT | 100 | 50 | 0 / 37 / 13 | 74.0% | 1.15 |
| MCTS-eps (0.10) | 100 | 50 | 0 / 34 / 16 | 68.0% | 1.12 |
| UCT | 300 | 50 | 0 / 42 / 8 | 84.0% | 3.45 |
| MCTS-eps (0.10) | 300 | 50 | 0 / 37 / 13 | 74.0% | 3.11 |
| UCT | 800 | 50 | 0 / 47 / 3 | 94.0% | 9.24 |
| MCTS-eps (0.10) | 800 | 50 | 0 / 40 / 10 | 80.0% | 8.08 |

## C. Validation-seed parameter sensitivity

Connect Four vs Greedy, 1000 simulations, 30 games per setting, validation base seed 30000. Selected epsilon* = 0.30.

| UCT c | W / D / L | score | 95% CI |
|---:|---|---:|---|
| 0.000 | 3 / 0 / 27 | 10.0% | [0.0%, 20.9%] |
| 0.250 | 14 / 1 / 15 | 48.3% | [30.5%, 66.2%] |
| 0.500 | 15 / 0 / 15 | 50.0% | [31.8%, 68.2%] |
| 1.000 | 25 / 1 / 4 | 85.0% | [72.4%, 97.6%] |
| 1.414 | 27 / 0 / 3 | 90.0% | [79.1%, 100.0%] |
| 2.000 | 27 / 1 / 2 | 91.7% | [82.2%, 100.0%] |
| 4.000 | 24 / 0 / 6 | 80.0% | [65.4%, 94.6%] |

| MCTS-eps epsilon | W / D / L | score | 95% CI |
|---:|---|---:|---|
| 0.00 | 5 / 0 / 25 | 16.7% | [3.1%, 30.2%] |
| 0.05 | 11 / 2 / 17 | 40.0% | [22.8%, 57.2%] |
| 0.10 | 23 / 1 / 6 | 78.3% | [63.7%, 93.0%] |
| 0.20 | 24 / 0 / 6 | 80.0% | [65.4%, 94.6%] |
| 0.30 (selected) | 25 / 0 / 5 | 83.3% | [69.8%, 96.9%] |
| 0.50 | 23 / 1 / 6 | 78.3% | [63.7%, 93.0%] |

## D. Root visit allocation (empty Connect Four board)

1000 simulations per search, averaged over 30 independent search seeds.

| policy | col0 | col1 | col2 | col3 (center) | col4 | col5 | col6 | center chosen | mean nodes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| UCT (c=sqrt(2)) | 8.3% | 10.0% | 11.7% | 42.1% | 13.2% | 8.1% | 6.6% | 28/30 | 1001.0 |
| MCTS-eps (eps=0.10) | 7.2% | 8.7% | 12.3% | 44.1% | 18.7% | 6.2% | 2.8% | 17/30 | 988.2 |
| MCTS-eps* (eps=0.30) | 6.2% | 8.2% | 13.4% | 42.8% | 12.6% | 10.0% | 6.8% | 19/30 | 1000.6 |

