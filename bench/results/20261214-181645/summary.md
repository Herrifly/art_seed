# Benchmark 20261214-181645

task=warehouse, context_window=16000, max_turns=200, runs=5

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1-lazy | 5 | 2/5 | 0.80 | 503,222 | 490,133 | 13,483 | 77% | 10,921 | 63 | 10/6 | 82 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v1-lazy-1 | False | 0.5 | 520,798 | 65 | done |
| v1-lazy-2 | True | 1.0 | 503,222 | 64 | done |
| v1-lazy-3 | False | 1.0 | 502,218 | 63 | done |
| v1-lazy-4 | False | 0.5 | 491,800 | 63 | done |
| v1-lazy-5 | True | 1.0 | 516,540 | 63 | done |
