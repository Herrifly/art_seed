# Benchmark 20261214-175743

task=warehouse, context_window=16000, max_turns=200, runs=1

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v0 | 1 | 0/1 | 1.00 | 1,990,619 | 1,982,891 | 7,728 | 97% | 59,459 | 64 | - | 76 |
| v1-eager | 1 | 1/1 | 1.00 | 681,078 | 663,816 | 17,262 | 80% | 10,810 | 64 | 15/15 | 104 |
| v1-lazy | 1 | 1/1 | 1.00 | 497,562 | 484,818 | 12,744 | 78% | 10,820 | 66 | 10/4 | 81 |
| v1-lazy-nocompact | 1 | 1/1 | 1.00 | 2,051,636 | 2,042,486 | 9,150 | 97% | 61,695 | 64 | 0/0 | 73 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v0-1 | False | 1.0 | 1,990,619 | 64 | done |
| v1-eager-1 | True | 1.0 | 681,078 | 64 | done |
| v1-lazy-1 | True | 1.0 | 497,562 | 66 | done |
| v1-lazy-nocompact-1 | True | 1.0 | 2,051,636 | 64 | done |
