# Benchmark 20261214-180006

task=warehouse, context_window=16000, max_turns=200, runs=3

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v0 | 3 | 3/3 | 1.00 | 1,908,282 | 1,899,571 | 8,711 | 97% | 60,297 | 62 | - | 81 |
| v1-eager | 3 | 1/3 | 1.00 | 683,095 | 665,753 | 17,342 | 81% | 10,856 | 64 | 15/15 | 102 |
| v1-lazy | 3 | 2/3 | 1.00 | 506,974 | 493,740 | 13,234 | 78% | 10,780 | 68 | 10/4 | 90 |
| v1-lazy-nocompact | 3 | 3/3 | 1.00 | 2,078,704 | 2,068,838 | 9,866 | 97% | 62,509 | 64 | 0/0 | 80 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v0-1 | True | 1.0 | 1,870,682 | 62 | done |
| v0-2 | True | 1.0 | 1,973,260 | 63 | done |
| v0-3 | True | 1.0 | 1,908,282 | 62 | done |
| v1-eager-1 | False | 1.0 | 681,480 | 64 | done |
| v1-eager-2 | False | 1.0 | 683,095 | 64 | done |
| v1-eager-3 | True | 1.0 | 694,690 | 65 | done |
| v1-lazy-1 | True | 1.0 | 585,888 | 74 | done |
| v1-lazy-2 | False | 1.0 | 501,384 | 68 | done |
| v1-lazy-3 | True | 1.0 | 506,974 | 68 | done |
| v1-lazy-nocompact-1 | True | 1.0 | 2,198,389 | 66 | done |
| v1-lazy-nocompact-2 | True | 1.0 | 2,078,704 | 64 | done |
| v1-lazy-nocompact-3 | True | 1.0 | 2,070,470 | 64 | done |
