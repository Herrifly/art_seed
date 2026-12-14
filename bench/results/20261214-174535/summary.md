# Benchmark 20261214-174535

context_window=16000, max_turns=60, runs=5

| config | runs | success | score | total tokens | prompt | completion | cache hit | peak prompt | turns | compactions s1/s2 | time, s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v0 | 5 | 4/5 | 0.83 | 627,458 | 619,840 | 4,977 | 83% | 73,999 | 12 | - | 32 |
| v1-eager | 5 | 4/5 | 0.97 | 222,064 | 212,624 | 9,440 | 85% | 11,296 | 24 | 4/4 | 46 |
| v1-lazy | 5 | 5/5 | 1.00 | 112,113 | 106,368 | 5,745 | 72% | 9,362 | 17 | 3/1 | 29 |
| v1-lazy-nocompact | 5 | 5/5 | 1.00 | 141,349 | 136,405 | 4,405 | 88% | 16,340 | 13 | 0/0 | 24 |

Per run:

| run | success | score | total tokens | turns | stop |
|---|---|---|---|---|---|
| v0-1 | True | 1.0 | 857,938 | 16 | done |
| v0-2 | True | 1.0 | 652,326 | 13 | done |
| v0-3 | False | 0.17 | 711 | 2 | crash: HTTPError: {"error":{"message":"The `reasoning_content` in the thinking m |
| v0-4 | True | 1.0 | 436,074 | 10 | done |
| v0-5 | True | 1.0 | 627,458 | 12 | done |
| v1-eager-1 | False | 0.83 | 219,769 | 24 | done |
| v1-eager-2 | True | 1.0 | 346,285 | 38 | done |
| v1-eager-3 | True | 1.0 | 218,508 | 22 | done |
| v1-eager-4 | True | 1.0 | 269,775 | 29 | done |
| v1-eager-5 | True | 1.0 | 222,064 | 22 | done |
| v1-lazy-1 | True | 1.0 | 81,952 | 10 | done |
| v1-lazy-2 | True | 1.0 | 119,500 | 17 | done |
| v1-lazy-3 | True | 1.0 | 52,807 | 9 | done |
| v1-lazy-4 | True | 1.0 | 112,113 | 17 | done |
| v1-lazy-5 | True | 1.0 | 187,505 | 27 | done |
| v1-lazy-nocompact-1 | True | 1.0 | 74,143 | 7 | done |
| v1-lazy-nocompact-2 | True | 1.0 | 141,349 | 13 | done |
| v1-lazy-nocompact-3 | True | 1.0 | 64,856 | 7 | done |
| v1-lazy-nocompact-4 | True | 1.0 | 199,889 | 17 | done |
| v1-lazy-nocompact-5 | True | 1.0 | 211,619 | 17 | done |
