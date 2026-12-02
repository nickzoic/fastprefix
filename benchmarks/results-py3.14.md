Python 3.14.6 on x86_64, Linux; best of 5 repeats

### Two strings sharing a prefix of N characters — ASCII (1 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 56 ns | 195 ns | 393 ns | 3× | 7× |
| 1 | 39 ns | 61 ns | 217 ns | 424 ns | 4× | 7× |
| 8 | 39 ns | 71 ns | 334 ns | 543 ns | 5× | 8× |
| 64 | 41 ns | 75 ns | 1.2 µs | 1.4 µs | 16× | 19× |
| 512 | 56 ns | 103 ns | 9.1 µs | 9.4 µs | 89× | 92× |
| 4,096 | 116 ns | 204 ns | 76.7 µs | 77.8 µs | 376× | 381× |
| 50,000 | 1.1 µs | 2.0 µs | 943.9 µs | 949.3 µs | 469× | 471× |

### Two strings sharing a prefix of N characters — UCS-2 (2 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 56 ns | 196 ns | 394 ns | 3× | 7× |
| 1 | 39 ns | 74 ns | 269 ns | 480 ns | 4× | 6× |
| 8 | 40 ns | 79 ns | 607 ns | 811 ns | 8× | 10× |
| 64 | 44 ns | 85 ns | 3.0 µs | 3.2 µs | 35× | 38× |
| 512 | 64 ns | 134 ns | 23.1 µs | 23.2 µs | 173× | 174× |
| 4,096 | 169 ns | 281 ns | 190.0 µs | 190.9 µs | 676× | 679× |
| 50,000 | 2.1 µs | 4.1 µs | 2.31 ms | 2.31 ms | 565× | 566× |

### Two strings sharing a prefix of N characters — UCS-4 (4 B/char)

| N | fast.find_shared_prefix | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 37 ns | 56 ns | 196 ns | 394 ns | 3× | 7× |
| 1 | 39 ns | 74 ns | 277 ns | 490 ns | 4× | 7× |
| 8 | 40 ns | 81 ns | 604 ns | 811 ns | 7× | 10× |
| 64 | 60 ns | 103 ns | 2.9 µs | 3.2 µs | 28× | 31× |
| 512 | 88 ns | 161 ns | 22.8 µs | 23.1 µs | 141× | 143× |
| 4,096 | 267 ns | 632 ns | 188.8 µs | 189.4 µs | 298× | 299× |
| 50,000 | 4.1 µs | 8.0 µs | 2.31 ms | 2.34 ms | 287× | 291× |

### find_shared_suffix vs Python (ASCII)

| N | fast.find_shared_suffix | py (reversed-loop) | speed-up |
|---:|---:|---:|---:|
| 0 | 37 ns | 101 ns | 3× |
| 1 | 38 ns | 134 ns | 3× |
| 8 | 39 ns | 401 ns | 10× |
| 64 | 41 ns | 2.2 µs | 55× |
| 512 | 55 ns | 20.4 µs | 370× |
| 4,096 | 117 ns | 176.4 µs | 1,514× |
| 50,000 | 1.2 µs | 2.16 ms | 1,826× |

### Many strings (8) sharing an N-character ASCII prefix

| N | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |
|---:|---:|---:|---:|---:|---:|
| 0 | 84 ns | 323 ns | 612 ns | 4× | 7× |
| 1 | 99 ns | 337 ns | 641 ns | 3× | 6× |
| 8 | 111 ns | 463 ns | 754 ns | 4× | 7× |
| 64 | 135 ns | 1.4 µs | 1.7 µs | 10× | 12× |
| 512 | 305 ns | 9.3 µs | 9.7 µs | 30× | 32× |
| 4,096 | 752 ns | 77.8 µs | 78.4 µs | 104× | 104× |
| 50,000 | 8.3 µs | 957.9 µs | 960.4 µs | 115× | 115× |

### Mixed storage width (slow path): N ASCII chars then 'é' vs '€'

| N | fast.find_shared_prefix | py helper | speed-up |
|---:|---:|---:|---:|
| 64 | 68 ns | 1.4 µs | 21× |
| 4,096 | 1.1 µs | 85.7 µs | 76× |
| 50,000 | 13.2 µs | 1.05 ms | 79× |

