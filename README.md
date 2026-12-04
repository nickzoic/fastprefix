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
    find_shared_prefix_many, find_shared_suffix_many,
    CommonSubstringIndex,
    commonprefix,
)

find_shared_prefix("interstellar", "internet")   # 5
find_shared_suffix("walking", "talking")         # 6
find_shared_prefix_bytes(b"interstellar", b"internet")  # 5
find_longest_common_substring("the quick brown fox", "a quick brown dog")  # (3, 1, 13)
longest_common_substring("the quick brown fox", "a quick brown dog")       # ' quick brown '

# one string against many
find_shared_prefix_many("hello", ["help", "he", "world"])   # [3, 2, 0]
index = CommonSubstringIndex(open("big_document.txt").read())   # build once...
index.find("a quick brown dog")        # ...then each lookup only scans the query
index.find_many(queries)               # list of (start_in_document, start_in_query, length)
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
| `find_shared_prefix_many(s, others)` / `find_shared_suffix_many(s, others)` | `[find_shared_prefix(s, t) for t in others]` (or suffix) without the per-call overhead; `str` or `bytes` |
| `CommonSubstringIndex(reference)` | index a `str`/`bytes` once; `.find(other)` and `.find_many(others)` return what `find_longest_common_substring(reference, other)` would, scanning only `other`; thread-safe |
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
shorter than 2³⁰ characters (about 8 million on 32-bit builds).

The result matches
`difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match()`
exactly, ties included: the longest match wins, then the one starting earliest
in `s1`, then earliest in `s2`.

### One string against many

Prefix and suffix have nothing to precompute, so the `_many` functions only
remove the per-call Python overhead: about 3× faster for short strings, 2× at
a couple of hundred characters, and no gain once the strings are long enough
that the comparison itself dominates.

The longest common substring *can* reuse work: `CommonSubstringIndex` builds
the suffix automaton of the reference once, and every `find` then costs
O(len(other)) however long the reference is.  That is a large win when the
reference is much longer than the strings tested against it, and about 2× when
they are similar in size.  It makes no difference when the reference is tiny
and the other strings are long.  See the table below.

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
| 100 | 1.6 µs | 41.9 µs | 26× |
| 1,000 | 20.7 µs | 4.50 ms | 217× |
| 10,000 | 542 µs | 437 ms | 808× |
| 50,000 | 4.58 ms | 10.94 s | 2,389× |

One string against many (per string tested; "loop" is a Python loop over the
single-pair function):

| scenario | loop | one-vs-many | speed-up |
|---|---:|---:|---:|
| prefix, 100,000 strings of 20 chars | 25 ns | 9 ns | 2.9× |
| prefix, 20,000 strings of 200 chars | 31 ns | 17 ns | 1.8× |
| LCS: 50,000-char document vs 1,000 queries of 20–50 chars | 420 µs | 0.84 µs | 501× |
| LCS: 1,000-char reference vs 20,000 strings of 30 chars | 12.1 µs | 0.55 µs | 22× |
| LCS: 1,000-char reference vs 1,000 strings of 1,000 chars | 28.1 µs | 15.4 µs | 1.8× |
| LCS: 20-char reference vs 1,000 strings of 10,000 chars | 123 µs | 122 µs | 1.0× |

The index takes about 2.8 ms to build for the 50,000-character document, and
pays for itself after ~7 queries.

UCS-2 / UCS-4 strings, the suffix functions, other text types, many-string lists and the
mixed-width slow path are in [`benchmarks/results-py3.14.md`](benchmarks/results-py3.14.md).
Reproduce with `python benchmarks/bench.py` (use Python ≤ 3.14).

## Development

```sh
pip install -e . pytest      # builds the extension (needs Cython and a C compiler)
pytest
```

CI builds and tests on Linux, macOS and Windows for Python 3.10–3.14 (plus
3.15-dev, allowed to fail).  Tagged releases build an sdist and wheels for
Linux (x86_64, i686, aarch64, ppc64le, s390x; manylinux and musllinux),
macOS (x86_64, arm64) and Windows (AMD64, x86, ARM64) with cibuildwheel, and
publish them to PyPI with Trusted Publishing; see [RELEASING.md](RELEASING.md).

## License

[CC0 1.0 Universal](LICENSE): dedicated to the public domain, to the extent
possible under law.
