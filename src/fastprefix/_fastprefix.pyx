# cython: language_level=3, boundscheck=False, wraparound=False, cdivision=True
# cython: embedsignature=True, freethreading_compatible=True
"""Fast shared-prefix / shared-suffix helpers for ``str`` (and ``bytes``).

* ``find_shared_prefix(s1, s2)``  -> number of leading characters in common
* ``find_shared_suffix(s1, s2)``  -> number of trailing characters in common
* ``find_shared_prefix_bytes(b1, b2)`` / ``find_shared_suffix_bytes(b1, b2)``
                                  -> the same for ``bytes``
* ``find_longest_common_substring(s1, s2)`` (+ ``_bytes``)
                                  -> ``(start1, start2, length)`` of the longest
                                     common contiguous substring, in O(n + m)
* ``longest_common_substring(s1, s2)`` -> that substring itself (str or bytes)
* ``find_shared_prefix_many`` / ``find_shared_suffix_many``
                                  -> one string against many, no per-call overhead
* ``CommonSubstringIndex(reference)`` -> index one string, then find its longest
                                     common substring with many others cheaply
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


# --------------------------------------------------------------------------
# longest common substring
#
# Two algorithms, both returning the same answer as
# difflib.SequenceMatcher(None, s1, s2, autojunk=False).find_longest_match()
# (longest match; ties broken by earliest start in s1, then earliest in s2):
#
#   * a rolling-row O(n*m) DP, used when n*m is small (no allocation worth
#     speaking of, tiny constant);
#   * a suffix automaton of the shorter string, scanned with the longer one:
#     O(n + m) time, a few dozen bytes per character of the shorter string.
#
# They are specialised for every combination of PEP 393 storage widths
# (1, 2 or 4 bytes per character) via fused types, and run without the GIL
# on large inputs.
# --------------------------------------------------------------------------

ctypedef unsigned char u8
ctypedef unsigned short u16
ctypedef unsigned int u32

ctypedef fused symA:
    u8
    u16
    u32

ctypedef fused symB:
    u8
    u16
    u32

cdef enum:
    DP_FACTOR = 16          # use the DP when n*m <= DP_FACTOR * (n + m)
    GIL_RELEASE_TOTAL = 2048  # release the GIL when n + m is at least this
    SAM_MAX_LEN = 1 << 30   # int32 state/position indices

cdef extern from *:
    """
    #include <stdint.h>
    #include <stddef.h>

    /* Open-addressed (linear probing) transition table keyed by (state, char).
       key == 0 marks an empty slot, so states are stored as state + 1. */
    typedef struct { uint64_t key; int32_t val; int32_t pad; } fp_slot_t;

    static inline uint64_t fp_key(int32_t state, uint32_t ch) {
        return ((uint64_t)(uint32_t)(state + 1) << 32) | (uint64_t)ch;
    }

    /* Slot holding `key`, or the empty slot where it would be inserted.
       The caller keeps the load factor <= 0.5, so this always terminates. */
    static inline size_t fp_slot(const fp_slot_t *t, size_t mask, int shift,
                                 uint64_t key) {
        size_t h = (size_t)((key * 0x9E3779B97F4A7C15ULL) >> shift);
        while (t[h].key != 0 && t[h].key != key)
            h = (h + 1) & mask;
        return h;
    }
    """
    ctypedef struct fp_slot_t:
        uint64_t key
        int32_t val
    uint64_t fp_key(int32_t state, uint32_t ch) noexcept nogil
    size_t fp_slot(const fp_slot_t* t, size_t mask, int shift, uint64_t key) noexcept nogil


# res = (start in a, start in b, length).  0 ok, -1 out of memory.
cdef int _dp_core(const symA* a, Py_ssize_t na, const symB* b, Py_ssize_t nb,
                  Py_ssize_t* res) noexcept nogil:
    cdef Py_ssize_t* base = <Py_ssize_t*>calloc(2 * (nb + 1), sizeof(Py_ssize_t))
    cdef Py_ssize_t* prev = base
    cdef Py_ssize_t* cur
    cdef Py_ssize_t* tmp
    cdef Py_ssize_t i, j, v, best = 0, ei = -1, ej = -1
    cdef Py_ssize_t limit = na if na < nb else nb  # can't do better than this
    cdef u32 ai
    if base == NULL:
        return -1
    cur = base + (nb + 1)
    for i in range(na):
        ai = <u32>a[i]
        for j in range(nb):
            if ai == <u32>b[j]:
                v = prev[j] + 1
                cur[j + 1] = v
                if v > best:
                    best = v
                    ei = i
                    ej = j
            else:
                cur[j + 1] = 0
        if best == limit:
            # Whole shorter string matched.  Any later match of this length
            # would end (and so start) later, so this one wins the tie-break.
            break
        tmp = prev
        prev = cur
        cur = tmp
    free(<void*>base)
    if best:
        res[0] = ei - best + 1
        res[1] = ej - best + 1
    else:
        res[0] = 0
        res[1] = 0
    res[2] = best
    return 0


# A built suffix automaton.  Immutable once built, so it can be scanned from
# any number of threads at once.
#
# Transitions live in one hash table keyed by (state, char), so a lookup costs
# O(1) however large the alphabet is.  While building, each state also keeps a
# short list of its outgoing characters, used only to copy a state's edges when
# cloning it; those lists sit at the end of `mem` and can be trimmed off.
cdef struct Sam:
    Py_ssize_t na          # length of the string it was built from
    Py_ssize_t cap_states
    size_t mask
    int shift
    int32_t* mem           # slen | link | first | (build-only: lhead | lch | lnx)
    int32_t* slen
    int32_t* link
    int32_t* first         # end index of the first occurrence of each state
    fp_slot_t* table


cdef void _sam_free(Sam* sam) noexcept nogil:
    free(<void*>sam.table)
    free(<void*>sam.mem)
    sam.table = NULL
    sam.mem = NULL


# Drop the clone-time edge lists once the automaton is complete.
cdef void _sam_trim(Sam* sam) noexcept nogil:
    cdef int32_t* small = <int32_t*>realloc(
        <void*>sam.mem, 3 * sam.cap_states * sizeof(int32_t))
    if small != NULL:
        sam.mem = small
        sam.slen = small
        sam.link = small + sam.cap_states
        sam.first = small + 2 * sam.cap_states


# 0 ok, -1 out of memory, -2 too long.
cdef int _sam_build(const symA* a, Py_ssize_t na, Sam* sam) noexcept nogil:
    cdef Py_ssize_t cap_states, cap_edges, i, idx, idx2
    cdef size_t cap, mask
    cdef int bits, shift
    cdef int32_t* mem
    cdef int32_t* slen
    cdef int32_t* link
    cdef int32_t* first
    cdef int32_t* lhead
    cdef uint32_t* lch
    cdef int32_t* lnx
    cdef fp_slot_t* table
    cdef int32_t sz, ne, cur, last, p, q, clone, it, v
    cdef uint32_t c, ch
    cdef uint64_t key

    # The allocations below total under 250 bytes per character plus a small
    # constant; the SIZE_MAX / 512 bound keeps that arithmetic from wrapping on
    # 32-bit builds (where it allows ~8 million characters).
    if na >= SAM_MAX_LEN or <size_t>na > SIZE_MAX // 512:
        return -2
    cap_states = 2 * na + 2
    cap_edges = 3 * na + 4
    bits = 4
    while (<size_t>1 << bits) < <size_t>(2 * cap_edges):
        bits += 1
    cap = <size_t>1 << bits
    mask = cap - 1
    shift = 64 - bits
    table = <fp_slot_t*>calloc(cap, sizeof(fp_slot_t))
    mem = <int32_t*>malloc((4 * cap_states + 2 * cap_edges) * sizeof(int32_t))
    if table == NULL or mem == NULL:
        free(<void*>table)
        free(<void*>mem)
        return -1
    slen = mem
    link = mem + cap_states
    first = mem + 2 * cap_states
    lhead = mem + 3 * cap_states
    lch = <uint32_t*>(mem + 4 * cap_states)
    lnx = mem + 4 * cap_states + cap_edges
    slen[0] = 0
    link[0] = -1
    first[0] = -1
    lhead[0] = -1
    sz = 1
    last = 0
    ne = 0
    idx = 0

    for i in range(na):
        c = <uint32_t>a[i]
        cur = sz
        sz += 1
        slen[cur] = slen[last] + 1
        first[cur] = <int32_t>i
        lhead[cur] = -1
        p = last
        while p != -1:
            key = fp_key(p, c)
            idx = fp_slot(table, mask, shift, key)
            if table[idx].key != 0:
                break
            table[idx].key = key
            table[idx].val = cur
            lch[ne] = c
            lnx[ne] = lhead[p]
            lhead[p] = ne
            ne += 1
            p = link[p]
        if p == -1:
            link[cur] = 0
        else:
            q = table[idx].val
            if slen[p] + 1 == slen[q]:
                link[cur] = q
            else:
                clone = sz
                sz += 1
                slen[clone] = slen[p] + 1
                first[clone] = first[q]
                link[clone] = link[q]
                lhead[clone] = -1
                it = lhead[q]
                while it >= 0:
                    ch = lch[it]
                    v = table[fp_slot(table, mask, shift, fp_key(q, ch))].val
                    key = fp_key(clone, ch)
                    idx2 = fp_slot(table, mask, shift, key)
                    table[idx2].key = key
                    table[idx2].val = v
                    lch[ne] = ch
                    lnx[ne] = lhead[clone]
                    lhead[clone] = ne
                    ne += 1
                    it = lnx[it]
                while p != -1:
                    idx = fp_slot(table, mask, shift, fp_key(p, c))
                    if table[idx].key == 0 or table[idx].val != q:
                        break
                    table[idx].val = clone
                    p = link[p]
                link[q] = clone
                link[cur] = clone
        last = cur

    sam.na = na
    sam.cap_states = cap_states
    sam.mask = mask
    sam.shift = shift
    sam.mem = mem
    sam.slen = slen
    sam.link = link
    sam.first = first
    sam.table = table
    return 0


# Scan `b` through the automaton (built from some string `a`).
# res = (start in a, start in b, length).
# build_is_first: `a` plays the role of difflib's first sequence, so ties are
# broken by the smallest start in `a`; otherwise `b` is the first sequence and
# the earliest end in `b` already is the right tie-break.
cdef void _sam_scan(const Sam* sam, const symB* b, Py_ssize_t nb,
                    bint build_is_first, Py_ssize_t* res) noexcept nogil:
    cdef const fp_slot_t* table = sam.table
    cdef const int32_t* slen = sam.slen
    cdef const int32_t* link = sam.link
    cdef const int32_t* first = sam.first
    cdef size_t mask = sam.mask
    cdef int shift = sam.shift
    cdef Py_ssize_t na = sam.na
    cdef Py_ssize_t j, idx, l = 0, st, best = 0, best_a = 0, best_b = 0
    cdef int32_t s = 0
    cdef uint32_t c

    for j in range(nb):
        c = <uint32_t>b[j]
        while True:
            idx = fp_slot(table, mask, shift, fp_key(s, c))
            if table[idx].key != 0:
                s = table[idx].val
                l += 1
                break
            if s == 0:
                l = 0
                break
            s = link[s]
            l = slen[s]
        if l > best:
            best = l
            best_a = first[s] - l + 1
            best_b = j - l + 1
            if best == na:
                break
        elif build_is_first and l == best and l > 0:
            st = first[s] - l + 1
            if st < best_a:
                best_a = st
                best_b = j - l + 1
    res[0] = best_a
    res[1] = best_b
    res[2] = best


# One-shot: build the automaton of `a`, scan `b`, free it.
cdef int _sam_core(const symA* a, Py_ssize_t na, const symB* b, Py_ssize_t nb,
                   bint build_is_first, Py_ssize_t* res) noexcept nogil:
    cdef Sam sam
    cdef int rc = _sam_build(a, na, &sam)
    if rc != 0:
        return rc
    _sam_scan(&sam, b, nb, build_is_first, res)
    _sam_free(&sam)
    return 0


# method: 0 = pick automatically, 1 = DP, 2 = suffix automaton
cdef int _run(const symA* a, Py_ssize_t na, const symB* b, Py_ssize_t nb,
              int method, Py_ssize_t* res) noexcept nogil:
    cdef Py_ssize_t tmp[3]
    cdef int rc
    # (compared in double: na * nb overflows a 32-bit Py_ssize_t at ~46k x 46k)
    if method == 1 or (method == 0 and
                       <double>na * <double>nb <= <double>DP_FACTOR * (<double>na + <double>nb)):
        return _dp_core(a, na, b, nb, res)
    if na <= nb:
        return _sam_core(a, na, b, nb, True, res)
    rc = _sam_core(b, nb, a, na, False, tmp)
    if rc != 0:
        return rc
    res[0] = tmp[1]
    res[1] = tmp[0]
    res[2] = tmp[2]
    return 0


cdef int _dispatch(int ka, const void* pa, Py_ssize_t na,
                   int kb, const void* pb, Py_ssize_t nb,
                   int method, Py_ssize_t* res) noexcept nogil:
    if ka == 1:
        if kb == 1:
            return _run[u8, u8](<const u8*>pa, na, <const u8*>pb, nb, method, res)
        if kb == 2:
            return _run[u8, u16](<const u8*>pa, na, <const u16*>pb, nb, method, res)
        return _run[u8, u32](<const u8*>pa, na, <const u32*>pb, nb, method, res)
    if ka == 2:
        if kb == 1:
            return _run[u16, u8](<const u16*>pa, na, <const u8*>pb, nb, method, res)
        if kb == 2:
            return _run[u16, u16](<const u16*>pa, na, <const u16*>pb, nb, method, res)
        return _run[u16, u32](<const u16*>pa, na, <const u32*>pb, nb, method, res)
    if kb == 1:
        return _run[u32, u8](<const u32*>pa, na, <const u8*>pb, nb, method, res)
    if kb == 2:
        return _run[u32, u16](<const u32*>pa, na, <const u16*>pb, nb, method, res)
    return _run[u32, u32](<const u32*>pa, na, <const u32*>pb, nb, method, res)


cdef tuple _finish(int rc, Py_ssize_t* res):
    if rc == -1:
        raise MemoryError()
    if rc == -2:
        raise OverflowError("the shorter string is too long for the suffix automaton")
    return (res[0], res[1], res[2])


cdef tuple _lcs_str(str a, str b, int method):
    cdef Py_ssize_t res[3]
    cdef Py_ssize_t la = PyUnicode_GET_LENGTH(a)
    cdef Py_ssize_t lb = PyUnicode_GET_LENGTH(b)
    cdef int ka, kb, rc
    cdef const void* da
    cdef const void* db
    if la == 0 or lb == 0:
        return (0, 0, 0)
    ka = PyUnicode_KIND(a)
    kb = PyUnicode_KIND(b)
    da = PyUnicode_DATA(a)
    db = PyUnicode_DATA(b)
    if la + lb >= GIL_RELEASE_TOTAL:
        with nogil:
            rc = _dispatch(ka, da, la, kb, db, lb, method, res)
    else:
        rc = _dispatch(ka, da, la, kb, db, lb, method, res)
    return _finish(rc, res)


cdef tuple _lcs_bytes(bytes a, bytes b, int method):
    cdef Py_ssize_t res[3]
    cdef Py_ssize_t la = PyBytes_GET_SIZE(a)
    cdef Py_ssize_t lb = PyBytes_GET_SIZE(b)
    cdef const u8* da
    cdef const u8* db
    cdef int rc
    if la == 0 or lb == 0:
        return (0, 0, 0)
    da = <const u8*>PyBytes_AS_STRING(a)
    db = <const u8*>PyBytes_AS_STRING(b)
    if la + lb >= GIL_RELEASE_TOTAL:
        with nogil:
            rc = _run[u8, u8](da, la, db, lb, method, res)
    else:
        rc = _run[u8, u8](da, la, db, lb, method, res)
    return _finish(rc, res)


@cython.embedsignature(False)
def find_longest_common_substring(s1, s2):
    """find_longest_common_substring(s1: str, s2: str) -> tuple[int, int, int]

    Return ``(start1, start2, length)`` of the longest substring that occurs
    in both *s1* and *s2*.  If several substrings tie for longest, the one
    starting earliest in *s1* wins, then the one starting earliest in *s2*
    (the same choice as ``difflib.SequenceMatcher(None, s1, s2,
    autojunk=False).find_longest_match()``).  With nothing in common the
    result is ``(0, 0, 0)``.

    Runs in O(len(s1) + len(s2)) time using a suffix automaton of the
    shorter string (a tiny DP is used for very small inputs), and releases
    the GIL on large inputs.
    """
    _check_str(s1, "s1")
    _check_str(s2, "s2")
    return _lcs_str(<str>s1, <str>s2, 0)


@cython.embedsignature(False)
def find_longest_common_substring_bytes(b1, b2):
    """find_longest_common_substring_bytes(b1: bytes, b2: bytes) -> tuple[int, int, int]

    Like :func:`find_longest_common_substring`, for ``bytes``.
    """
    _check_bytes(b1, "b1")
    _check_bytes(b2, "b2")
    return _lcs_bytes(<bytes>b1, <bytes>b2, 0)


@cython.embedsignature(False)
def longest_common_substring(a, b):
    """longest_common_substring(a, b)

    Return the longest substring common to *a* and *b*, which must both be
    ``str`` or both be ``bytes``.  Ties are resolved as in
    :func:`find_longest_common_substring`.
    """
    cdef tuple r
    if PyUnicode_Check(a) and PyUnicode_Check(b):
        r = _lcs_str(<str>a, <str>b, 0)
    elif PyBytes_Check(a) and PyBytes_Check(b):
        r = _lcs_bytes(<bytes>a, <bytes>b, 0)
    else:
        raise TypeError("longest_common_substring() needs two str or two bytes arguments")
    return a[r[0]:r[0] + r[2]]


# --------------------------------------------------------------------------
# one string against many
# --------------------------------------------------------------------------

def find_shared_prefix_many(s, others):
    """find_shared_prefix_many(s, others) -> list[int]

    ``[find_shared_prefix(s, t) for t in others]`` without the per-call
    overhead.  *s* and every item of *others* must be ``str``, or all
    ``bytes``.
    """
    cdef list out = []
    cdef object t
    if PyUnicode_Check(s):
        for t in others:
            _check_str(t, "item of others")
            out.append(_prefix_str(<str>s, <str>t, -1))
    elif PyBytes_Check(s):
        for t in others:
            _check_bytes(t, "item of others")
            out.append(_prefix_bytes(<bytes>s, <bytes>t, -1))
    else:
        raise TypeError(f"s must be str or bytes, not {type(s).__name__}")
    return out


def find_shared_suffix_many(s, others):
    """find_shared_suffix_many(s, others) -> list[int]

    ``[find_shared_suffix(s, t) for t in others]`` without the per-call
    overhead.  *s* and every item of *others* must be ``str``, or all
    ``bytes``.
    """
    cdef list out = []
    cdef object t
    if PyUnicode_Check(s):
        for t in others:
            _check_str(t, "item of others")
            out.append(_suffix_str(<str>s, <str>t))
    elif PyBytes_Check(s):
        for t in others:
            _check_bytes(t, "item of others")
            out.append(_suffix_bytes(<bytes>s, <bytes>t))
    else:
        raise TypeError(f"s must be str or bytes, not {type(s).__name__}")
    return out


cdef void _scan_kind(const Sam* sam, int kind, const void* data, Py_ssize_t n,
                     Py_ssize_t* res) noexcept nogil:
    # The automaton doesn't care how wide the scanned string's characters are.
    if kind == 1:
        _sam_scan[u8](sam, <const u8*>data, n, True, res)
    elif kind == 2:
        _sam_scan[u16](sam, <const u16*>data, n, True, res)
    else:
        _sam_scan[u32](sam, <const u32*>data, n, True, res)


cdef class CommonSubstringIndex:
    """CommonSubstringIndex(reference)

    Index *reference* (a ``str`` or ``bytes``) once, then find its longest
    common substring with any number of other strings.

    ``index.find(other)`` returns exactly what
    ``find_longest_common_substring(reference, other)`` would (or the
    ``_bytes`` version), but the work of preparing *reference* is done once, in
    the constructor, and each call only scans *other*.  That makes a call cost
    O(len(other)) however long *reference* is.  An index is immutable, so it
    may be shared between threads.

    Costs roughly 150-250 bytes per character of *reference*, which must be
    shorter than 2**30 characters (about 8 million on 32-bit builds).
    """
    cdef Sam _sam
    cdef bint _built
    cdef bint _is_bytes
    cdef object _ref

    def __cinit__(self, reference):
        cdef Py_ssize_t n
        cdef int kind, rc = 0
        cdef const void* data
        cdef Sam* sam = &self._sam
        self._built = False
        if PyUnicode_Check(reference):
            self._is_bytes = False
            n = PyUnicode_GET_LENGTH(reference)
            kind = PyUnicode_KIND(reference)
            data = PyUnicode_DATA(reference)
        elif PyBytes_Check(reference):
            self._is_bytes = True
            n = PyBytes_GET_SIZE(reference)
            kind = 1
            data = PyBytes_AS_STRING(reference)
        else:
            raise TypeError(
                f"reference must be str or bytes, not {type(reference).__name__}")
        with nogil:
            if kind == 1:
                rc = _sam_build[u8](<const u8*>data, n, sam)
            elif kind == 2:
                rc = _sam_build[u16](<const u16*>data, n, sam)
            else:
                rc = _sam_build[u32](<const u32*>data, n, sam)
            if rc == 0:
                _sam_trim(sam)
        if rc == -1:
            raise MemoryError()
        if rc == -2:
            raise OverflowError("reference is too long to index")
        self._built = True
        self._ref = reference

    def __dealloc__(self):
        if self._built:
            _sam_free(&self._sam)

    @property
    def reference(self):
        """The string this index was built from."""
        return self._ref

    cdef tuple _find(self, object other):
        cdef Py_ssize_t res[3]
        cdef Py_ssize_t nb
        cdef const void* data
        cdef int kind
        cdef const Sam* sam = &self._sam
        if self._is_bytes:
            if not PyBytes_Check(other):
                raise TypeError(f"other must be bytes, not {type(other).__name__}")
            nb = PyBytes_GET_SIZE(other)
            kind = 1
            data = PyBytes_AS_STRING(other)
        else:
            if not PyUnicode_Check(other):
                raise TypeError(f"other must be str, not {type(other).__name__}")
            nb = PyUnicode_GET_LENGTH(other)
            kind = PyUnicode_KIND(other)
            data = PyUnicode_DATA(other)
        if nb == 0 or sam.na == 0:
            return (0, 0, 0)
        if nb >= GIL_RELEASE_TOTAL:
            with nogil:
                _scan_kind(sam, kind, data, nb, res)
        else:
            _scan_kind(sam, kind, data, nb, res)
        return (res[0], res[1], res[2])

    def find(self, other):
        """find(other) -> (start_in_reference, start_in_other, length)

        Longest common substring of the reference and *other*; ties go to the
        earliest start in the reference, then the earliest in *other*.
        """
        return self._find(other)

    def find_many(self, others):
        """find_many(others) -> list of (start_in_reference, start_in_other, length)

        ``[index.find(t) for t in others]`` without the per-call overhead.
        """
        cdef list out = []
        cdef object t
        for t in others:
            out.append(self._find(t))
        return out

    def __repr__(self):
        return f"<CommonSubstringIndex of {type(self._ref).__name__} length {len(self._ref)}>"



# Test/benchmark hooks: force one algorithm.  method: "auto", "dp" or "sam".
def _find_lcs(a, b, str method="auto"):
    cdef int m = {"auto": 0, "dp": 1, "sam": 2}[method]
    if PyUnicode_Check(a) and PyUnicode_Check(b):
        return _lcs_str(<str>a, <str>b, m)
    _check_bytes(a, "a")
    _check_bytes(b, "b")
    return _lcs_bytes(<bytes>a, <bytes>b, m)



__all__ = [
    "find_shared_prefix",
    "find_shared_suffix",
    "find_shared_prefix_bytes",
    "find_shared_suffix_bytes",
    "find_longest_common_substring",
    "find_longest_common_substring_bytes",
    "longest_common_substring",
    "find_shared_prefix_many",
    "find_shared_suffix_many",
    "CommonSubstringIndex",
    "commonprefix",
]
