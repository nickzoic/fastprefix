# fastprefix

Fast shared prefix / suffix and longest common substring functions.

Includes a direct replacement for `os.path.commonprefix`, which 
is deprecated in Python 3.15 as it isn't really all that useful for paths
(if you're working with paths, try `os.path.commonpath` instead!)

But it was sometimes used in bioinformatics where wanting to find
the common prefix of strings of nucleotides is quite common,
and perhaps your code uses it too.  There's no 'official' replacement
for `commonprefix`, so this library includes a direct replacement as a wrapper
around a fast Cython implementation of `find_shared_prefix`.

```python
>>> from fastprefix import find_shared_prefix, commonprefix
>>> find_shared_prefix("interstellar", "internet")
5
>>> commonprefix(["ATGGACGACGACGACGACGAC","ATGGACGACGACGACGACGAC"])
'ATGGACGACG'
```

There's also a `find_shared_suffix` and function, and equivalent
`find_shared_prefix_bytes` and `find_shared_suffix_bytes` functions
which work on `bytes` (and subclasses)

| function | description |
|---|---|
| `find_shared_prefix(s1: str, s2: str) -> int` | number of leading characters in common |
| `find_shared_suffix(s1: str, s2: str) -> int` | number of trailing characters in common |
| `find_shared_prefix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` (and subclasses; not `bytearray`/`memoryview`) |
| `find_shared_suffix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` |
| `commonprefix(m)` | same results as `os.path.commonprefix(m)`, without the `DeprecationWarning`; accepts `str`, `bytes`, `os.PathLike`, `str` subclasses, and sequences of lists/tuples |

## How it works

When both strings use the same PEP 393 storage width (the common case) the
comparison runs on the raw buffers: a short word-at-a-time probe for early
mismatches, then `memcmp` over 256-byte blocks (libc's `memcmp` is SIMD
optimised), then a word-at-a-time scan to find the exact mismatching byte.
Strings of different storage widths (e.g. Latin-1 vs UCS-2) use a plain C
character loop, which is slower but still much faster than Python.

The word/`memcmp` fast path is compiled for GCC and Clang; other compilers
fall back to a byte loop.

## Performance

The general advice is to replace `commonprefix` with a Python loop, however
this is very much slower than `commonprefix` on Python 3.14.
This code provides a highly optimized version
which is quite a lot faster than a Python loop for large common prefixes:

| N | `find_shared_prefix` | `commonprefix` | simple Python helper | `os.path.commonprefix` | speed-up vs `os.path.commonprefix` |
|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 56 ns | 195 ns | 393 ns | 7× |
| 64 | 41 ns | 75 ns | 1.2 µs | 1.4 µs | 19× |
| 512 | 56 ns | 103 ns | 9.1 µs | 9.4 µs | 92× |
| 4,096 | 116 ns | 204 ns | 76.7 µs | 77.8 µs | 381× |
| 50,000 | 1.1 µs | 2.0 µs | 943.9 µs | 949.3 µs | 471× |

*Comparing two ASCII strings sharing a prefix of N characters,
on Python 3.14.6, x86-64 Linux, best of 5*

Performance is slightly less for non-ASCII strings (UCS-2
and UCS-4) but still comparable to Python 3.14's `commonprefix`
and much better than a Python loop.

## Development

Building required Cython and a C compiler.

```sh
pip install -e . pytest
pytest
```

## License

[CC0 1.0 Universal](LICENSE): dedicated to the public domain, to the extent
possible under law.

This code was generated with Claude, based on a some
very specific prompting from me, an actual human with
a use for a fast string prefix function.
