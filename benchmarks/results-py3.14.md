Python 3.14.6 on x86_64, Linux; best of 5 repeats

### Two strings sharing a prefix of N characters — ASCII (1 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 55 ns | 196 ns | 392 ns | 4× | 7× |
| 1 | 40 ns | 61 ns | 216 ns | 422 ns | 4× | 7× |
| 8 | 40 ns | 70 ns | 335 ns | 541 ns | 5× | 8× |
| 64 | 41 ns | 73 ns | 1.2 µs | 1.4 µs | 17× | 19× |
| 512 | 56 ns | 103 ns | 9.1 µs | 9.3 µs | 88× | 90× |
| 4,096 | 117 ns | 194 ns | 76.9 µs | 77.4 µs | 396× | 398× |
| 50,000 | 1.1 µs | 2.0 µs | 951.3 µs | 955.6 µs | 468× | 470× |

### Two strings sharing a prefix of N characters — UCS-2 (2 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 55 ns | 196 ns | 397 ns | 4× | 7× |
| 1 | 40 ns | 75 ns | 270 ns | 481 ns | 4× | 6× |
| 8 | 40 ns | 80 ns | 607 ns | 811 ns | 8× | 10× |
| 64 | 44 ns | 85 ns | 3.0 µs | 3.2 µs | 35× | 38× |
| 512 | 64 ns | 146 ns | 23.1 µs | 23.4 µs | 158× | 160× |
| 4,096 | 174 ns | 280 ns | 189.6 µs | 190.5 µs | 676× | 680× |
| 50,000 | 2.1 µs | 4.1 µs | 2.34 ms | 2.33 ms | 570× | 566× |

### Two strings sharing a prefix of N characters — UCS-4 (4 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 55 ns | 196 ns | 397 ns | 4× | 7× |
| 1 | 40 ns | 74 ns | 280 ns | 490 ns | 4× | 7× |
| 8 | 40 ns | 83 ns | 608 ns | 819 ns | 7× | 10× |
| 64 | 65 ns | 102 ns | 3.0 µs | 3.2 µs | 29× | 31× |
| 512 | 90 ns | 164 ns | 23.0 µs | 23.3 µs | 140× | 142× |
| 4,096 | 267 ns | 632 ns | 188.9 µs | 190.3 µs | 299× | 301× |
| 50,000 | 4.1 µs | 8.0 µs | 2.31 ms | 2.32 ms | 288× | 289× |

### Two *bytes* objects sharing a prefix of N bytes

| N | fast.find_shared_prefix_bytes | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 36 ns | 54 ns | 196 ns | 391 ns | 4× | 7× |
| 1 | 38 ns | 59 ns | 221 ns | 429 ns | 4× | 7× |
| 8 | 39 ns | 67 ns | 371 ns | 577 ns | 6× | 9× |
| 64 | 40 ns | 70 ns | 1.5 µs | 1.7 µs | 21× | 24× |
| 512 | 54 ns | 100 ns | 11.0 µs | 11.3 µs | 111× | 114× |
| 4,096 | 115 ns | 194 ns | 93.6 µs | 94.3 µs | 484× | 487× |
| 50,000 | 785 ns | 1.8 µs | 1.14 ms | 1.14 ms | 633× | 635× |

### find_shared_suffix_bytes vs Python

| N | fast.find_shared_suffix_bytes | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 37 ns | 99 ns | 3× |
| 1 | 40 ns | 140 ns | 4× |
| 8 | 39 ns | 443 ns | 11× |
| 64 | 41 ns | 2.6 µs | 65× |
| 512 | 59 ns | 24.9 µs | 420× |
| 4,096 | 124 ns | 215.6 µs | 1,743× |
| 50,000 | 1.2 µs | 2.65 ms | 2,218× |

### find_shared_suffix vs Python (ASCII)

| N | fast.find_shared_suffix | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 38 ns | 98 ns | 3× |
| 1 | 40 ns | 133 ns | 3× |
| 8 | 40 ns | 392 ns | 10× |
| 64 | 42 ns | 2.2 µs | 53× |
| 512 | 59 ns | 20.4 µs | 347× |
| 4,096 | 124 ns | 175.5 µs | 1,410× |
| 50,000 | 1.2 µs | 2.16 ms | 1,819× |

### Many strings (8) sharing an N-character ASCII prefix

| N | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|
| 0 | 79 ns | 320 ns | 607 ns | 4× | 8× |
| 1 | 98 ns | 335 ns | 629 ns | 3× | 6× |
| 8 | 106 ns | 454 ns | 752 ns | 4× | 7× |
| 64 | 127 ns | 1.4 µs | 1.6 µs | 11× | 13× |
| 512 | 303 ns | 9.2 µs | 9.6 µs | 30× | 32× |
| 4,096 | 748 ns | 77.8 µs | 78.3 µs | 104× | 105× |
| 50,000 | 8.3 µs | 957.4 µs | 957.5 µs | 115× | 115× |

### Mixed storage width (slow path): N ASCII chars then 'é' vs '€'

| N | fast.find_shared_prefix | py helper | speed-up |
|---:|---:|---:|---:|
| 64 | 68 ns | 1.4 µs | 21× |
| 4,096 | 1.1 µs | 85.7 µs | 76× |
| 50,000 | 13.2 µs | 1.05 ms | 80× |

## Longest common substring

Answers are checked to be identical to difflib's (including tie-breaking). difflib is quadratic, so the 10,000 and 50,000 character rows are timed with a single call; the pure-Python DP is only run up to 1,000.

### random lowercase letters

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 2 | 1.6 µs | 1.6 µs | 33.6 µs | 180.5 µs | 22× |
| 1,000 | 5 | 20.1 µs | 20.0 µs | 3.41 ms | 19.83 ms | 170× |
| 10,000 | 5 | 486.7 µs | 485.3 µs | 309.92 ms | — | 637× |
| 50,000 | 7 | 4.65 ms | 4.64 ms | 8.22 s | — | 1,770× |

### random 'words' (pseudo-text)

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 3 | 1.6 µs | 1.6 µs | 41.3 µs | 182.8 µs | 26× |
| 1,000 | 12 | 19.9 µs | 20.0 µs | 4.43 ms | 20.00 ms | 223× |
| 10,000 | 13 | 536.0 µs | 536.2 µs | 437.81 ms | — | 817× |
| 50,000 | 22 | 4.60 ms | 4.73 ms | 10.98 s | — | 2,388× |

### edited copy (1% of chars changed)

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 51 | 1.4 µs | 1.4 µs | 47.9 µs | 185.0 µs | 34× |
| 1,000 | 386 | 19.5 µs | 19.6 µs | 4.44 ms | 20.28 ms | 228× |
| 10,000 | 957 | 425.7 µs | 425.0 µs | 436.17 ms | — | 1,025× |
| 50,000 | 1,006 | 4.52 ms | 4.51 ms | 10.81 s | — | 2,391× |

