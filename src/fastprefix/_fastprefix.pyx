# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
# cython: embedsignature=True, freethreading_compatible=True
"""Fast shared-prefix / shared-suffix helpers for ``str`` (and ``bytes``).

* ``find_shared_prefix(s1, s2)``  -> number of leading characters in common
* ``find_shared_suffix(s1, s2)``  -> number of trailing characters in common
* ``find_shared_prefix_bytes(b1, b2)`` / ``find_shared_suffix_bytes(b1, b2)``
                                  -> the same for ``bytes``
* ``commonprefix(m)``             -> drop-in for ``os.path.commonprefix``
                                     (no DeprecationWarning)

When both strings use the same PEP 393 storage width (the overwhelmingly
common case) the comparison runs directly on the raw buffers: a short
word-at-a-time probe for early mismatches, then ``memcmp`` over large blocks
(libc's memcmp is SIMD-optimised), then a word-at-a-time scan to pin down the
exact mismatching byte.  Strings of different storage widths (e.g. a Latin-1
string against a UCS-2 string) fall back to a plain C character loop.
"""

cimport cython
from cpython.bytes cimport PyBytes_AS_STRING, PyBytes_GET_SIZE
from libc.stdint cimport int32_t, uint32_t, uint64_t, SIZE_MAX
from libc.stdlib cimport calloc, free, malloc, realloc

cdef extern from "Python.h":
    int PyUnicode_Check(object o)
    int PyBytes_Check(object o)
    int PyUnicode_KIND(object o)
    void* PyUnicode_DATA(object o)
    Py_ssize_t PyUnicode_GET_LENGTH(object o)
    Py_UCS4 PyUnicode_READ(int kind, const void* data, Py_ssize_t index)
    object PyOS_FSPath(object path)

cdef extern from *:
    """
    #include <string.h>
    #include <stdint.h>

    #if (defined(__GNUC__) || defined(__clang__)) && defined(__BYTE_ORDER__)
    #  define FP_FAST 1
    #  if __BYTE_ORDER__ == __ORDER_LITTLE_ENDIAN__
    #    define FP_FIRST_DIFF(x) ((int)(__builtin_ctzll(x) >> 3))  /* lowest address  */
    #    define FP_LAST_DIFF(x)  ((int)(__builtin_clzll(x) >> 3))  /* equal bytes at highest addresses */
    #  else
    #    define FP_FIRST_DIFF(x) ((int)(__builtin_clzll(x) >> 3))
    #    define FP_LAST_DIFF(x)  ((int)(__builtin_ctzll(x) >> 3))
    #  endif
    #else
    #  define FP_FAST 0
    #endif

    /* Bytes probed word-by-word before switching to memcmp blocks, and the
       memcmp block size.  Early mismatches stay cheap; long matches go
       through libc's vectorised memcmp. */
    #define FP_PROBE 32
    #define FP_BLOCK 256

    static inline uint64_t fp_load64(const unsigned char *p) {
        uint64_t v;
        memcpy(&v, p, sizeof v);
        return v;
    }

    /* Number of leading bytes that are equal in a[0:n] and b[0:n]. */
    static Py_ssize_t fp_prefix_bytes(const unsigned char *a,
                                      const unsigned char *b, Py_ssize_t n) {
        Py_ssize_t i = 0;
    #if FP_FAST
        while (i + 8 <= n && i < FP_PROBE) {
            uint64_t x = fp_load64(a + i) ^ fp_load64(b + i);
            if (x) return i + FP_FIRST_DIFF(x);
            i += 8;
        }
        while (n - i >= FP_BLOCK && memcmp(a + i, b + i, FP_BLOCK) == 0)
            i += FP_BLOCK;
        while (i + 8 <= n) {
            uint64_t x = fp_load64(a + i) ^ fp_load64(b + i);
            if (x) return i + FP_FIRST_DIFF(x);
            i += 8;
        }
    #endif
        while (i < n && a[i] == b[i]) i++;
        return i;
    }

    /* Number of trailing bytes that are equal, comparing backwards from the
       one-past-the-end pointers a_end / b_end, looking at most n bytes. */
    static Py_ssize_t fp_suffix_bytes(const unsigned char *a_end,
                                      const unsigned char *b_end, Py_ssize_t n) {
        Py_ssize_t i = 0;
    #if FP_FAST
        while (i + 8 <= n && i < FP_PROBE) {
            uint64_t x = fp_load64(a_end - i - 8) ^ fp_load64(b_end - i - 8);
            if (x) return i + FP_LAST_DIFF(x);
            i += 8;
        }
        while (n - i >= FP_BLOCK &&
               memcmp(a_end - i - FP_BLOCK, b_end - i - FP_BLOCK, FP_BLOCK) == 0)
            i += FP_BLOCK;
        while (i + 8 <= n) {
            uint64_t x = fp_load64(a_end - i - 8) ^ fp_load64(b_end - i - 8);
            if (x) return i + FP_LAST_DIFF(x);
            i += 8;
        }
    #endif
        while (i < n && a_end[-i - 1] == b_end[-i - 1]) i++;
        return i;
    }
    """
    Py_ssize_t fp_prefix_bytes(const unsigned char* a, const unsigned char* b,
                               Py_ssize_t n) noexcept nogil
    Py_ssize_t fp_suffix_bytes(const unsigned char* a_end, const unsigned char* b_end,
                               Py_ssize_t n) noexcept nogil


# --------------------------------------------------------------------------
# internal helpers (``limit < 0`` means "no limit")
# --------------------------------------------------------------------------

cdef Py_ssize_t _prefix_str(str a, str b, Py_ssize_t limit) noexcept:
    cdef Py_ssize_t la = PyUnicode_GET_LENGTH(a)
    cdef Py_ssize_t lb = PyUnicode_GET_LENGTH(b)
    cdef Py_ssize_t n = la if la < lb else lb
    cdef int ka, kb
    cdef const void* da
    cdef const void* db
    cdef Py_ssize_t i = 0
    if 0 <= limit < n:
        n = limit
    if n == 0:
        return 0
    ka = PyUnicode_KIND(a)
    kb = PyUnicode_KIND(b)
    da = PyUnicode_DATA(a)
    db = PyUnicode_DATA(b)
    if ka == kb:
        return fp_prefix_bytes(<const unsigned char*>da,
                               <const unsigned char*>db, n * ka) // ka
    while i < n and PyUnicode_READ(ka, da, i) == PyUnicode_READ(kb, db, i):
        i += 1
    return i


cdef Py_ssize_t _suffix_str(str a, str b) noexcept:
    cdef Py_ssize_t la = PyUnicode_GET_LENGTH(a)
    cdef Py_ssize_t lb = PyUnicode_GET_LENGTH(b)
    cdef Py_ssize_t n = la if la < lb else lb
    cdef int ka, kb
    cdef const void* da
    cdef const void* db
    cdef Py_ssize_t i = 0
    if n == 0:
        return 0
    ka = PyUnicode_KIND(a)
    kb = PyUnicode_KIND(b)
    da = PyUnicode_DATA(a)
    db = PyUnicode_DATA(b)
    if ka == kb:
        return fp_suffix_bytes(<const unsigned char*>da + la * ka,
                               <const unsigned char*>db + lb * kb, n * ka) // ka
    while (i < n and PyUnicode_READ(ka, da, la - 1 - i)
                     == PyUnicode_READ(kb, db, lb - 1 - i)):
        i += 1
    return i


cdef inline Py_ssize_t _prefix_bytes(bytes a, bytes b, Py_ssize_t limit) noexcept:
    cdef Py_ssize_t la = PyBytes_GET_SIZE(a)
    cdef Py_ssize_t lb = PyBytes_GET_SIZE(b)
    cdef Py_ssize_t n = la if la < lb else lb
    if 0 <= limit < n:
        n = limit
    if n == 0:
        return 0
    return fp_prefix_bytes(<const unsigned char*>PyBytes_AS_STRING(a),
                           <const unsigned char*>PyBytes_AS_STRING(b), n)


cdef inline Py_ssize_t _suffix_bytes(bytes a, bytes b) noexcept:
    cdef Py_ssize_t la = PyBytes_GET_SIZE(a)
    cdef Py_ssize_t lb = PyBytes_GET_SIZE(b)
    cdef Py_ssize_t n = la if la < lb else lb
    if n == 0:
        return 0
    return fp_suffix_bytes(<const unsigned char*>PyBytes_AS_STRING(a) + la,
                           <const unsigned char*>PyBytes_AS_STRING(b) + lb, n)


# --------------------------------------------------------------------------
# public API
# --------------------------------------------------------------------------

cdef inline int _check_str(object s, str name) except -1:
    # Cython's typed ``str`` arguments reject str subclasses; accept them here.
    if not PyUnicode_Check(s):
        raise TypeError(f"{name} must be str, not {type(s).__name__}")
    return 0


@cython.embedsignature(False)
def find_shared_prefix(s1, s2):
    """find_shared_prefix(s1: str, s2: str) -> int

    Return the number of leading characters shared by *s1* and *s2*.
    """
    _check_str(s1, "s1")
    _check_str(s2, "s2")
    return _prefix_str(<str>s1, <str>s2, -1)


@cython.embedsignature(False)
def find_shared_suffix(s1, s2):
    """find_shared_suffix(s1: str, s2: str) -> int

    Return the number of trailing characters shared by *s1* and *s2*.
    """
    _check_str(s1, "s1")
    _check_str(s2, "s2")
    return _suffix_str(<str>s1, <str>s2)


cdef inline int _check_bytes(object b, str name) except -1:
    if not PyBytes_Check(b):
        raise TypeError(f"{name} must be bytes, not {type(b).__name__}")
    return 0


@cython.embedsignature(False)
def find_shared_prefix_bytes(b1, b2):
    """find_shared_prefix_bytes(b1: bytes, b2: bytes) -> int

    Return the number of leading bytes shared by *b1* and *b2*.
    """
    _check_bytes(b1, "b1")
    _check_bytes(b2, "b2")
    return _prefix_bytes(<bytes>b1, <bytes>b2, -1)


@cython.embedsignature(False)
def find_shared_suffix_bytes(b1, b2):
    """find_shared_suffix_bytes(b1: bytes, b2: bytes) -> int

    Return the number of trailing bytes shared by *b1* and *b2*.
    """
    _check_bytes(b1, "b1")
    _check_bytes(b2, "b2")
    return _suffix_bytes(<bytes>b1, <bytes>b2)


def commonprefix(m, /):
    """Drop-in replacement for ``os.path.commonprefix`` (no deprecation warning).

    Returns the longest *character-wise* prefix shared by every item of *m*,
    exactly as ``os.path.commonprefix`` does: items may be ``str``, ``bytes``
    or ``os.PathLike``, or *m* may be a sequence of lists/tuples (e.g. path
    parts), in which case the common leading elements are returned.  An empty
    *m* gives ``''``.  This is **not** a path-aware operation; use
    ``os.path.commonpath`` for that.
    """
    cdef object first, item
    cdef Py_ssize_t plen
    cdef bint is_str, skip_first = True

    if not m:
        return ''
    first = m[0]
    if isinstance(first, (list, tuple)):
        return _commonprefix_sequences(m)

    first = PyOS_FSPath(first)
    is_str = PyUnicode_Check(first)
    plen = PyUnicode_GET_LENGTH(first) if is_str else PyBytes_GET_SIZE(first)

    for item in m:
        if skip_first:
            skip_first = False
            continue
        item = PyOS_FSPath(item)
        if is_str:
            if not PyUnicode_Check(item):
                raise TypeError("commonprefix() items must be all str or all bytes")
            if plen:
                plen = _prefix_str(<str>first, <str>item, plen)
        else:
            if not PyBytes_Check(item):
                raise TypeError("commonprefix() items must be all str or all bytes")
            if plen:
                plen = _prefix_bytes(<bytes>first, <bytes>item, plen)
    return first[:plen]


def _commonprefix_sequences(m):
    # Same algorithm as os.path.commonprefix for sequences of path parts.
    s1 = min(m)
    s2 = max(m)
    for i, c in enumerate(s1):
        if c != s2[i]:
            return s1[:i]
    return s1


__all__ = [
    "find_shared_prefix",
    "find_shared_suffix",
    "find_shared_prefix_bytes",
    "find_shared_suffix_bytes",
    "commonprefix",
]
