Python 3.14.6 on x86_64, Linux; best of 5 repeats

### Two strings sharing a prefix of N characters — ASCII (1 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 57 ns | 196 ns | 394 ns | 3× | 7× |
| 1 | 40 ns | 62 ns | 220 ns | 430 ns | 4× | 7× |
| 8 | 40 ns | 71 ns | 334 ns | 550 ns | 5× | 8× |
| 64 | 42 ns | 74 ns | 1.2 µs | 1.4 µs | 17× | 20× |
| 512 | 57 ns | 111 ns | 9.1 µs | 9.4 µs | 82× | 84× |
| 4,096 | 118 ns | 205 ns | 76.8 µs | 77.5 µs | 375× | 378× |
| 50,000 | 1.1 µs | 2.0 µs | 941.3 µs | 946.0 µs | 462× | 465× |

### Two strings sharing a prefix of N characters — UCS-2 (2 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 57 ns | 197 ns | 394 ns | 3× | 7× |
| 1 | 40 ns | 76 ns | 269 ns | 489 ns | 4× | 6× |
| 8 | 40 ns | 80 ns | 605 ns | 820 ns | 8× | 10× |
| 64 | 44 ns | 87 ns | 3.0 µs | 3.2 µs | 34× | 37× |
| 512 | 64 ns | 132 ns | 23.0 µs | 23.4 µs | 175× | 177× |
| 4,096 | 173 ns | 280 ns | 189.9 µs | 191.8 µs | 677× | 684× |
| 50,000 | 2.1 µs | 4.1 µs | 2.34 ms | 2.35 ms | 569× | 572× |

### Two strings sharing a prefix of N characters — UCS-4 (4 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 57 ns | 197 ns | 394 ns | 3× | 7× |
| 1 | 40 ns | 75 ns | 276 ns | 497 ns | 4× | 7× |
| 8 | 40 ns | 84 ns | 603 ns | 810 ns | 7× | 10× |
| 64 | 60 ns | 104 ns | 3.0 µs | 3.2 µs | 28× | 31× |
| 512 | 90 ns | 163 ns | 22.9 µs | 23.2 µs | 140× | 142× |
| 4,096 | 266 ns | 623 ns | 188.6 µs | 190.4 µs | 303× | 306× |
| 50,000 | 4.2 µs | 8.0 µs | 2.30 ms | 2.32 ms | 288× | 290× |

### Two *bytes* objects sharing a prefix of N bytes

| N | fast.find_shared_prefix_bytes | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 36 ns | 57 ns | 194 ns | 393 ns | 3× | 7× |
| 1 | 38 ns | 59 ns | 219 ns | 430 ns | 4× | 7× |
| 8 | 38 ns | 67 ns | 365 ns | 575 ns | 5× | 9× |
| 64 | 39 ns | 70 ns | 1.5 µs | 1.7 µs | 21× | 24× |
| 512 | 55 ns | 99 ns | 11.0 µs | 11.3 µs | 111× | 114× |
| 4,096 | 110 ns | 190 ns | 92.8 µs | 93.3 µs | 488× | 490× |
| 50,000 | 785 ns | 1.8 µs | 1.14 ms | 1.14 ms | 634× | 635× |

### find_shared_suffix_bytes vs Python

| N | fast.find_shared_suffix_bytes | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 36 ns | 99 ns | 3× |
| 1 | 38 ns | 140 ns | 4× |
| 8 | 38 ns | 442 ns | 12× |
| 64 | 40 ns | 2.6 µs | 66× |
| 512 | 57 ns | 25.0 µs | 439× |
| 4,096 | 125 ns | 215.3 µs | 1,719× |
| 50,000 | 1.2 µs | 2.65 ms | 2,217× |

### find_shared_suffix vs Python (ASCII)

| N | fast.find_shared_suffix | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 38 ns | 98 ns | 3× |
| 1 | 40 ns | 132 ns | 3× |
| 8 | 40 ns | 392 ns | 10× |
| 64 | 42 ns | 2.2 µs | 54× |
| 512 | 59 ns | 20.5 µs | 347× |
| 4,096 | 125 ns | 176.5 µs | 1,415× |
| 50,000 | 1.2 µs | 2.16 ms | 1,812× |

### Many strings (8) sharing an N-character ASCII prefix

| N | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|
| 0 | 78 ns | 321 ns | 611 ns | 4× | 8× |
| 1 | 100 ns | 335 ns | 633 ns | 3× | 6× |
| 8 | 112 ns | 456 ns | 763 ns | 4× | 7× |
| 64 | 133 ns | 1.4 µs | 1.7 µs | 10× | 12× |
| 512 | 324 ns | 9.3 µs | 9.6 µs | 29× | 30× |
| 4,096 | 741 ns | 77.9 µs | 78.4 µs | 105× | 106× |
| 50,000 | 8.3 µs | 956.7 µs | 956.3 µs | 115× | 115× |

### Mixed storage width (slow path): N ASCII chars then 'é' vs '€'

| N | fast.find_shared_prefix | py helper | speed-up |
|---:|---:|---:|---:|
| 64 | 68 ns | 1.4 µs | 21× |
| 4,096 | 1.1 µs | 85.2 µs | 75× |
| 50,000 | 13.2 µs | 1.05 ms | 79× |

