# Benchmark 20261214-180541

task=warehouse, context_window=16000, max_turns=200, runs=5

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1-eager | 5 | 3/5 | 1.00 | 687,924 | 668,089 | 18,678 | 80% | 10,956 | 64 | 15/15 | 107 |
| v1-lazy | 5 | 1/5 | 0.90 | 477,761 | 466,081 | 11,035 | 78% | 10,711 | 65 | 10/4 | 76 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v1-eager-1 | True | 1.0 | 684,274 | 64 | done |
| v1-eager-2 | False | 1.0 | 727,333 | 68 | done |
| v1-eager-3 | True | 1.0 | 687,924 | 63 | done |
| v1-eager-4 | True | 1.0 | 680,780 | 64 | done |
| v1-eager-5 | False | 1.0 | 699,231 | 65 | done |
| v1-lazy-1 | False | 1.0 | 474,359 | 65 | done |
| v1-lazy-2 | False | 1.0 | 492,897 | 66 | done |
| v1-lazy-3 | False | 0.5 | 476,360 | 64 | done |
| v1-lazy-4 | True | 1.0 | 477,761 | 64 | done |
| v1-lazy-5 | False | 1.0 | 483,308 | 65 | done |
