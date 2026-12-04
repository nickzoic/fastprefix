Python 3.14.6 on x86_64, Linux; best of 5 repeats

### Two strings sharing a prefix of N characters — ASCII (1 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 39 ns | 55 ns | 199 ns | 394 ns | 4× | 7× |
| 1 | 41 ns | 63 ns | 219 ns | 425 ns | 4× | 7× |
| 8 | 40 ns | 73 ns | 337 ns | 542 ns | 5× | 7× |
| 64 | 43 ns | 76 ns | 1.2 µs | 1.4 µs | 16× | 19× |
| 512 | 55 ns | 99 ns | 9.1 µs | 9.3 µs | 91× | 94× |
| 4,096 | 114 ns | 194 ns | 76.8 µs | 77.5 µs | 397× | 400× |
| 50,000 | 1.1 µs | 2.0 µs | 944.9 µs | 947.8 µs | 461× | 462× |

### Two strings sharing a prefix of N characters — UCS-2 (2 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 39 ns | 55 ns | 198 ns | 394 ns | 4× | 7× |
| 1 | 41 ns | 77 ns | 271 ns | 477 ns | 4× | 6× |
| 8 | 41 ns | 83 ns | 608 ns | 807 ns | 7× | 10× |
| 64 | 45 ns | 88 ns | 3.0 µs | 3.2 µs | 34× | 37× |
| 512 | 63 ns | 127 ns | 23.3 µs | 23.5 µs | 183× | 185× |
| 4,096 | 166 ns | 274 ns | 191.5 µs | 192.4 µs | 700× | 703× |
| 50,000 | 2.1 µs | 4.1 µs | 2.34 ms | 2.33 ms | 574× | 573× |

### Two strings sharing a prefix of N characters — UCS-4 (4 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 39 ns | 55 ns | 198 ns | 393 ns | 4× | 7× |
| 1 | 40 ns | 77 ns | 279 ns | 488 ns | 4× | 6× |
| 8 | 41 ns | 86 ns | 607 ns | 808 ns | 7× | 9× |
| 64 | 49 ns | 93 ns | 3.0 µs | 3.2 µs | 32× | 34× |
| 512 | 84 ns | 154 ns | 23.0 µs | 23.3 µs | 150× | 151× |
| 4,096 | 261 ns | 641 ns | 190.3 µs | 191.2 µs | 297× | 298× |
| 50,000 | 4.2 µs | 8.1 µs | 2.32 ms | 2.32 ms | 285× | 286× |

### Two *bytes* objects sharing a prefix of N bytes

| N | fast.find_shared_prefix_bytes | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 37 ns | 54 ns | 196 ns | 392 ns | 4× | 7× |
| 1 | 39 ns | 59 ns | 220 ns | 428 ns | 4× | 7× |
| 8 | 39 ns | 66 ns | 368 ns | 575 ns | 6× | 9× |
| 64 | 40 ns | 68 ns | 1.5 µs | 1.7 µs | 21× | 25× |
| 512 | 53 ns | 94 ns | 11.1 µs | 11.3 µs | 118× | 121× |
| 4,096 | 104 ns | 185 ns | 93.2 µs | 93.8 µs | 503× | 506× |
| 50,000 | 1.0 µs | 1.9 µs | 1.14 ms | 1.14 ms | 587× | 588× |

### find_shared_suffix_bytes vs Python

| N | fast.find_shared_suffix_bytes | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 37 ns | 101 ns | 3× |
| 1 | 39 ns | 140 ns | 4× |
| 8 | 39 ns | 446 ns | 11× |
| 64 | 41 ns | 2.7 µs | 65× |
| 512 | 56 ns | 25.1 µs | 445× |
| 4,096 | 117 ns | 216.2 µs | 1,852× |
| 50,000 | 1.2 µs | 2.67 ms | 2,214× |

### find_shared_suffix vs Python (ASCII)

| N | fast.find_shared_suffix | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 40 ns | 99 ns | 3× |
| 1 | 41 ns | 133 ns | 3× |
| 8 | 41 ns | 393 ns | 10× |
| 64 | 43 ns | 2.2 µs | 51× |
| 512 | 58 ns | 20.5 µs | 353× |
| 4,096 | 123 ns | 176.3 µs | 1,437× |
| 50,000 | 1.2 µs | 2.17 ms | 1,812× |

### Many strings (8) sharing an N-character ASCII prefix

| N | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|
| 0 | 78 ns | 320 ns | 608 ns | 4× | 8× |
| 1 | 97 ns | 343 ns | 632 ns | 4× | 7× |
| 8 | 110 ns | 457 ns | 755 ns | 4× | 7× |
| 64 | 124 ns | 1.3 µs | 1.7 µs | 11× | 13× |
| 512 | 242 ns | 9.3 µs | 9.7 µs | 39× | 40× |
| 4,096 | 706 ns | 77.7 µs | 78.6 µs | 110× | 111× |
| 50,000 | 8.1 µs | 955.7 µs | 955.3 µs | 118× | 118× |

### Mixed storage width (slow path): N ASCII chars then 'é' vs '€'

| N | fast.find_shared_prefix | py helper | speed-up |
|---:|---:|---:|---:|
| 64 | 69 ns | 1.4 µs | 21× |
| 4,096 | 1.1 µs | 86.0 µs | 76× |
| 50,000 | 13.2 µs | 1.05 ms | 79× |

## Longest common substring

Answers are checked to be identical to difflib's (including tie-breaking). difflib is quadratic, so the 10,000 and 50,000 character rows are timed with a single call; the pure-Python DP is only run up to 1,000.

### random lowercase letters

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 2 | 1.6 µs | 1.7 µs | 33.9 µs | 183.4 µs | 21× |
| 1,000 | 5 | 21.1 µs | 21.0 µs | 3.43 ms | 19.57 ms | 162× |
| 10,000 | 5 | 494.9 µs | 494.7 µs | 312.23 ms | — | 631× |
| 50,000 | 7 | 4.69 ms | 4.67 ms | 8.31 s | — | 1,771× |

### random 'words' (pseudo-text)

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 3 | 1.6 µs | 1.6 µs | 41.9 µs | 184.1 µs | 26× |
| 1,000 | 12 | 20.7 µs | 20.8 µs | 4.50 ms | 19.98 ms | 217× |
| 10,000 | 13 | 541.5 µs | 539.6 µs | 437.46 ms | — | 808× |
| 50,000 | 22 | 4.58 ms | 4.57 ms | 10.94 s | — | 2,389× |

### edited copy (1% of chars changed)

| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | speed-up vs difflib |
|---:|---:|---:|---:|---:|---:|---:|
| 100 | 51 | 1.5 µs | 1.5 µs | 48.5 µs | 185.2 µs | 32× |
| 1,000 | 386 | 20.3 µs | 20.9 µs | 4.47 ms | 20.13 ms | 221× |
| 10,000 | 957 | 430.8 µs | 431.1 µs | 463.25 ms | — | 1,075× |
| 50,000 | 1,006 | 4.59 ms | 4.59 ms | 10.86 s | — | 2,368× |

## One string against many

Per-item time for a Python loop over the single-pair function vs the one-vs-many version. Results are checked to be identical.

### Prefix / suffix

| strings | count | shared | loop (prefix) | `_many` (prefix) | speed-up | loop (suffix) | `_many` (suffix) | speed-up |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 20 chars | 100,000 | 8 | 25 ns | 9 ns | 2.9× | 25 ns | 10 ns | 2.6× |
| 200 chars | 20,000 | 150 | 31 ns | 17 ns | 1.8× | 33 ns | 18 ns | 1.8× |
| 4,000 chars | 5,000 | 3,000 | 161 ns | 150 ns | 1.1× | 171 ns | 151 ns | 1.1× |

### Longest common substring: `CommonSubstringIndex` vs a loop

| scenario | loop of `find_longest_common_substring` | `index.find_many` | speed-up | index build | pays for itself after |
|---|---:|---:|---:|---:|---:|
| 50,000-char document vs 1,000 queries of 20–50 chars | 419.7 µs/string | 837 ns/string | 501.2× | 2.82 ms | 6.7 strings |
| 1,000-char reference vs 20,000 strings of 30 chars | 12.1 µs/string | 545 ns/string | 22.2× | 13.3 µs | 1.2 strings |
| 1,000-char reference vs 1,000 strings of 1,000 chars | 28.1 µs/string | 15.4 µs/string | 1.8× | 13.3 µs | 1.0 strings |
| 100-char reference vs 10,000 strings of 100 chars | 2.1 µs/string | 1.1 µs/string | 1.9× | 1.1 µs | 1.1 strings |
| 10,000-char reference vs 100 strings of 10,000 chars | 508.4 µs/string | 241.0 µs/string | 2.1× | 258.1 µs | 1.0 strings |
| 20-char reference vs 1,000 strings of 10,000 chars | 122.9 µs/string | 122.2 µs/string | 1.0× | 312 ns | no gain |

