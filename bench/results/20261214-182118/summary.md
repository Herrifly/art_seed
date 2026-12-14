# Benchmark 20261214-182118

task=warehouse, context_window=16000, max_turns=200, runs=3

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1-lazy | 3 | 3/3 | 1.00 | 547,685 | 532,679 | 16,185 | 78% | 11,076 | 67 | 10/7 | 98 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v1-lazy-1 | True | 1.0 | 551,088 | 67 | done |
| v1-lazy-2 | True | 1.0 | 547,685 | 68 | done |
| v1-lazy-3 | True | 1.0 | 545,505 | 67 | done |
