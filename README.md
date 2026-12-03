# fastprefix

Fast shared prefix / suffix and longest common substring for `str` and `bytes`,
written in Cython, plus a drop-in
replacement for `os.path.commonprefix` for code that uses it on plain strings
rather than paths.

`os.path.commonprefix` is deprecated as of Python 3.15 (it's character-wise, so
`commonprefix(['/usr/lib', '/usr/local/lib'])` is `'/usr/l'`, which is rarely
what you want for paths — use `os.path.commonpath` for that).  There's no
stdlib successor for the genuine *string* use case, which is what this fills.

```python
from fastprefix import (
    find_shared_prefix, find_shared_suffix,
    find_shared_prefix_bytes, find_shared_suffix_bytes,
    find_longest_common_substring, find_longest_common_substring_bytes,
    longest_common_substring,
    commonprefix,
)

find_shared_prefix("interstellar", "internet")   # 5
find_shared_suffix("walking", "talking")         # 6
find_shared_prefix_bytes(b"interstellar", b"internet")  # 5
find_longest_common_substring("the quick brown fox", "a quick brown dog")  # (3, 1, 13)
longest_common_substring("the quick brown fox", "a quick brown dog")       # ' quick brown '
commonprefix(["Python is great!", "Python is not bad", "Python helps"])  # 'Python '
```

| function | description |
|---|---|
| `find_shared_prefix(s1: str, s2: str) -> int` | number of leading characters in common |
| `find_shared_suffix(s1: str, s2: str) -> int` | number of trailing characters in common |
| `find_shared_prefix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` (and subclasses; not `bytearray`/`memoryview`) |
| `find_shared_suffix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` |
| `find_longest_common_substring(s1: str, s2: str) -> (start1, start2, length)` | longest substring occurring in both strings; `(0, 0, 0)` if there is none |
| `find_longest_common_substring_bytes(b1: bytes, b2: bytes) -> (start1, start2, length)` | same, for `bytes` |
| `longest_common_substring(a, b)` | the substring itself, for two `str` or two `bytes` |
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

### Longest common substring

Uses a suffix automaton of the shorter string, scanned with the longer one, so
the time is O(n + m) whatever the alphabet (transitions live in one hash table,
so large alphabets such as full Unicode text cost no more than DNA).  Inputs
that are tiny (`n·m` ≲ 16·(n+m)) use a small rolling-row DP instead, which is
faster there, and the GIL is released on large inputs.  Memory is roughly
150–250 bytes per character of the *shorter* string; that string must be
shorter than 2³⁰ characters.

The result matches
`difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match()`
exactly, ties included: the longest match wins, then the one starting earliest
in `s1`, then earliest in `s2`.

## Performance

Python 3.14.6, x86-64 Linux (3.14 so that `os.path.commonprefix` isn't paying
for the `warnings.warn` call it gained in 3.15).  Two ASCII strings sharing a
prefix of N characters; best of 5:

| N | `find_shared_prefix` | `commonprefix` | simple Python helper | `os.path.commonprefix` | speed-up vs `os.path.commonprefix` |
|---:|---:|---:|---:|---:|---:|
| 0 | 38 ns | 56 ns | 195 ns | 393 ns | 7× |
| 64 | 41 ns | 75 ns | 1.2 µs | 1.4 µs | 19× |
| 512 | 56 ns | 103 ns | 9.1 µs | 9.4 µs | 92× |
| 4,096 | 116 ns | 204 ns | 76.7 µs | 77.8 µs | 381× |
| 50,000 | 1.1 µs | 2.0 µs | 943.9 µs | 949.3 µs | 471× |

`bytes` behave the same way (50,000 shared bytes: `find_shared_prefix_bytes`
785 ns, `commonprefix` 1.8 µs, `os.path.commonprefix` 1.14 ms, about 635×).

Longest common substring of two ~N-character strings of random pseudo-text
(identical answers to `difflib`, which is the usual way to get this in pure
Python):

| N | `find_longest_common_substring` | `difflib` | speed-up |
|---:|---:|---:|---:|
| 100 | 1.6 µs | 41.3 µs | 26× |
| 1,000 | 19.9 µs | 4.43 ms | 223× |
| 10,000 | 536 µs | 438 ms | 817× |
| 50,000 | 4.60 ms | 10.98 s | 2,388× |

UCS-2 / UCS-4 strings, the suffix functions, other text types, many-string lists and the
mixed-width slow path are in [`benchmarks/results-py3.14.md`](benchmarks/results-py3.14.md).
Reproduce with `python benchmarks/bench.py` (use Python ≤ 3.14).

## Development

```sh
pip install -e . pytest      # builds the extension (needs Cython and a C compiler)
pytest
```

CI builds and tests on Linux, macOS and Windows for Python 3.10–3.14 (plus
3.15-dev, allowed to fail); tagged releases build an sdist and wheels with
cibuildwheel and upload them as workflow artifacts.
