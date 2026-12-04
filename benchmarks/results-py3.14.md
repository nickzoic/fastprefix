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
