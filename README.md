# fastprefix

Fast shared prefix / suffix and longest common substring functions.

Includes a direct replacement for [`os.path.commonprefix`](https://docs.python.org/3/library/os.path.html#os.path.commonprefix), which is
[deprecated in Python 3.15](https://github.com/python/cpython/issues/74453)
as it isn't really all that useful for paths.
If you're working with paths, try
[`os.path.commonpath`](https://docs.python.org/3/library/os.path.html#os.path.commonpath) instead!

But it was sometimes used in bioinformatics where it's pretty common
to wanting to find the common prefix of strings of nucleotides etc.
Perhaps your code uses it too.  There's no 'official' replacement
for `commonprefix`, so this library includes a direct `commonprefix`
replacement which is both faster and won't generate annoying deprecation
warnings.

`commonprefix` is a wrapper around `find_shared_prefix`, which is
implemented in Cython for speed.  It takes a list (etc) of strings (etc)
and returns the string (etc) common to all of them.
If what you actually want is just a *count* of the length of the common
prefix of 2 strings, you can call `find_shared_prefix` directly and it'll
return the count as an integer.

```python
>>> from fastprefix import find_shared_prefix, commonprefix
>>> find_shared_prefix("interstellar", "internet")
5
>>> commonprefix(["ATGGACGACGACGACGACGAC","ATGGACGACGACGACGACGAC"])
'ATGGACGACG'
```

There's also an efficient `find_shared_suffix` function, and equivalent
`find_shared_prefix_bytes` and `find_shared_suffix_bytes` functions
which work on `bytes` (and subclasses) in case that's what you've got.

| function | description |
|---|---|
| `find_shared_prefix(s1: str, s2: str) -> int` | number of leading characters in common |
| `find_shared_suffix(s1: str, s2: str) -> int` | number of trailing characters in common |
| `find_shared_prefix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` (and subclasses; not `bytearray`/`memoryview`) |
| `find_shared_suffix_bytes(b1: bytes, b2: bytes) -> int` | same, for `bytes` |
| `commonprefix(m)` | same results as `os.path.commonprefix(m)`, without the `DeprecationWarning`; accepts `str`, `bytes`, `os.PathLike`, `str` subclasses, and sequences of lists/tuples |

## Performance

The general advice is to replace `commonprefix` with a Python loop, however
this is quite slow so this code provides a highly optimized version which is
faster even for short prefixes and very much faster for long ones:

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
and UCS-4) than for ASCII strings or bytes, but still very much
faster than a Python loop.

## Development

Building required Cython and a C compiler.

```sh
pip install -e . pytest
pytest
```

## License

[CC0 1.0 Universal](LICENSE): dedicated to the public domain, to the extent
possible under law.

This code and the test cases were generated with [Claude](https://claude.ai/),
based on a some very specific prompting from me, [an actual human](https://nick.zoic.org)
with a use for a fast string prefix function.  Take it or leave it.
