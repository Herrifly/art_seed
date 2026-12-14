# Benchmark 20261214-181932

task=warehouse, context_window=16000, max_turns=200, runs=3

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1-lazy | 3 | 3/3 | 1.00 | 540,422 | 525,376 | 14,587 | 76% | 11,049 | 65 | 10/8 | 93 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v1-lazy-1 | True | 1.0 | 541,723 | 66 | done |
| v1-lazy-2 | True | 1.0 | 530,504 | 65 | done |
| v1-lazy-3 | True | 1.0 | 540,422 | 65 | done |
