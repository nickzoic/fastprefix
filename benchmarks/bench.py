"""Benchmark fastprefix against pure-Python alternatives.

    python benchmarks/bench.py [--markdown results.md]

Run this on Python <= 3.14: since 3.15, os.path.commonprefix() calls
warnings.warn() on every call, which would swamp the comparison.

Contestants
  fast.find_shared_prefix   2 strings -> int           (Cython)
  fast.commonprefix         list of strings -> str     (Cython)
  py helper                 min/max + Python loop      (the "simple helper")
  os.path.commonprefix      the stdlib function (same algorithm as py helper)

One string against many
  find_shared_prefix_many / _suffix_many   vs a Python loop over the single-pair function
  CommonSubstringIndex.find_many           vs a Python loop over find_longest_common_substring

Longest common substring
  fast.find_longest_common_substring[_bytes]   suffix automaton / tiny DP (Cython)
  difflib                   SequenceMatcher(None, a, b, autojunk=False)
                            .find_longest_match()  -- same answer, ties included
  py DP                     rolling-row O(n*m) dynamic programme
"""
import argparse
import difflib
import os
import random
import platform
import time
import warnings

import fastprefix as fp

warnings.simplefilter("ignore")


def py_helper(strs):
    if not strs:
        return ""
    lo, hi = min(strs), max(strs)
    for i, c in enumerate(lo):
        if c != hi[i]:
            return lo[:i]
    return lo


def py_suffix(a, b):
    i = 0
    la, lb = len(a), len(b)
    n = min(la, lb)
    while i < n and a[la - 1 - i] == b[lb - 1 - i]:
        i += 1
    return i


def py_find_shared_prefix(a, b):
    lo, hi = (a, b) if a < b else (b, a)
    for i, c in enumerate(lo):
        if c != hi[i]:
            return i
    return len(lo)


def timeit(fn, budget=0.25, repeat=5):
    """Best-of-`repeat` seconds per call, ~`budget` seconds per repeat.

    Calls that take over a second are timed once.
    """
    t = time.perf_counter()
    fn()
    first = time.perf_counter() - t
    if first > 1.0:
        return first
    n = 1
    while True:
        t = time.perf_counter()
        for _ in range(n):
            fn()
        dt = time.perf_counter() - t
        if dt >= budget / 5 or n >= 1 << 24:
            break
        n *= 2
    n = max(1, int(n * (budget / max(dt, 1e-9))))
    best = float("inf")
    for _ in range(repeat):
        t = time.perf_counter()
        for _ in range(n):
            fn()
        best = min(best, (time.perf_counter() - t) / n)
    return best


def fmt(sec):
    if sec < 1e-6:
        return f"{sec * 1e9:,.0f} ns"
    if sec < 1e-3:
        return f"{sec * 1e6:,.1f} µs"
    if sec < 1:
        return f"{sec * 1e3:,.2f} ms"
    return f"{sec:,.2f} s"


def py_lcs_dp(a, b):
    """Rolling-row DP; same tie-break as difflib (earliest in a, then in b)."""
    best = ei = ej = 0
    prev = [0] * (len(b) + 1)
    for i, ca in enumerate(a):
        cur = [0] * (len(b) + 1)
        for j, cb in enumerate(b):
            if ca == cb:
                v = prev[j] + 1
                cur[j + 1] = v
                if v > best:
                    best, ei, ej = v, i, j
        prev = cur
    return (ei - best + 1, ej - best + 1, best) if best else (0, 0, 0)


def difflib_lcs(a, b):
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(
        0, len(a), 0, len(b))
    return (m.a, m.b, m.size)


def lcs_datasets(n):
    """Name -> (a, b) pairs of ~n characters."""
    rng = random.Random(2024)
    letters = "abcdefghijklmnopqrstuvwxyz"
    a = "".join(rng.choice(letters) for _ in range(n))
    b = "".join(rng.choice(letters) for _ in range(n))
    vocab = ["".join(rng.choice(letters) for _ in range(rng.randint(2, 9)))
             for _ in range(2000)]

    def text():
        out, size = [], 0
        while size < n:
            w = rng.choice(vocab)
            out.append(w)
            size += len(w) + 1
        return " ".join(out)[:n]

    t1, t2 = text(), text()
    chars = list(t1)
    for _ in range(max(1, n // 100)):          # ~1% of characters edited
        chars[rng.randrange(len(chars))] = "#"
    return {
        "random lowercase letters": (a, b),
        "random 'words' (pseudo-text)": (t1, t2),
        "edited copy (1% of chars changed)": (t1, "".join(chars)),
    }


def make_pair(prefix_len, fill):
    base = fill * prefix_len
    return base + "x", base + "y"  # separate objects, mismatch at the end


def make_list(prefix_len, fill, count):
    base = fill * prefix_len
    return [base + chr(ord("a") + i) + "tail" for i in range(count)]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--markdown")
    args = ap.parse_args()

    lines = []

    def out(s=""):
        print(s)
        lines.append(s)

    out(f"Python {platform.python_version()} on {platform.machine()}, "
        f"{platform.system()}; best of 5 repeats\n")

    lengths = [0, 1, 8, 64, 512, 4096, 50_000]
    fills = [("ASCII (1 B/char)", "a"), ("UCS-2 (2 B/char)", "€"), ("UCS-4 (4 B/char)", "😀")]

    # sanity: every contestant must agree before we time anything
    for n in lengths:
        for _, f in fills:
            a, b = make_pair(n, f)
            assert fp.find_shared_prefix(a, b) == py_find_shared_prefix(a, b) == n
            lst = [a, b]
            assert fp.commonprefix(lst) == py_helper(lst) == os.path.commonprefix(lst)

    for label, fill in fills:
        out(f"### Two strings sharing a prefix of N characters — {label}\n")
        out("| N | fast.find_shared_prefix | fast.commonprefix | py helper | "
            "os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |")
        out("|---:|---:|---:|---:|---:|---:|---:|")
        for n in lengths:
            a, b = make_pair(n, fill)
            lst = [a, b]
            t_fsp = timeit(lambda: fp.find_shared_prefix(a, b))
            t_fcp = timeit(lambda: fp.commonprefix(lst))
            t_py = timeit(lambda: py_helper(lst))
            t_os = timeit(lambda: os.path.commonprefix(lst))
            out(f"| {n:,} | {fmt(t_fsp)} | {fmt(t_fcp)} | {fmt(t_py)} | {fmt(t_os)} | "
                f"{t_py / t_fcp:,.0f}× | {t_os / t_fcp:,.0f}× |")
        out()

    out("### Two *bytes* objects sharing a prefix of N bytes\n")
    out("| N | fast.find_shared_prefix_bytes | fast.commonprefix | py helper | "
        "os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |")
    out("|---:|---:|---:|---:|---:|---:|---:|")
    for n in lengths:
        base = b"a" * n
        a, b = base + b"x", base + b"y"
        lst = [a, b]
        assert fp.find_shared_prefix_bytes(a, b) == n
        assert fp.commonprefix(lst) == py_helper(lst) == os.path.commonprefix(lst)
        t_fsp = timeit(lambda: fp.find_shared_prefix_bytes(a, b))
        t_fcp = timeit(lambda: fp.commonprefix(lst))
        t_py = timeit(lambda: py_helper(lst))
        t_os = timeit(lambda: os.path.commonprefix(lst))
        out(f"| {n:,} | {fmt(t_fsp)} | {fmt(t_fcp)} | {fmt(t_py)} | {fmt(t_os)} | "
            f"{t_py / t_fcp:,.0f}\u00d7 | {t_os / t_fcp:,.0f}\u00d7 |")
    out()

    out("### find_shared_suffix_bytes vs Python\n")
    out("| N | fast.find_shared_suffix_bytes | py (reversed-loop) | speed-up |")
    out("|---:|---:|---:|---:|")
    for n in lengths:
        a = b"x" + b"a" * n
        b = b"y" + b"a" * n
        assert fp.find_shared_suffix_bytes(a, b) == n
        t_f = timeit(lambda: fp.find_shared_suffix_bytes(a, b))
        t_p = timeit(lambda: py_suffix(a, b), budget=0.15)
        out(f"| {n:,} | {fmt(t_f)} | {fmt(t_p)} | {t_p / t_f:,.0f}\u00d7 |")
    out()

    out("### find_shared_suffix vs Python (ASCII)\n")
    out("| N | fast.find_shared_suffix | py (reversed-loop) | speed-up |")
    out("|---:|---:|---:|---:|")

    for n in lengths:
        a = "x" + "a" * n
        b = "y" + "a" * n
        assert fp.find_shared_suffix(a, b) == py_suffix(a, b) == n
        t_f = timeit(lambda: fp.find_shared_suffix(a, b))
        t_p = timeit(lambda: py_suffix(a, b), budget=0.15)
        out(f"| {n:,} | {fmt(t_f)} | {fmt(t_p)} | {t_p / t_f:,.0f}× |")
    out()

    out("### Many strings (8) sharing an N-character ASCII prefix\n")
    out("| N | fast.commonprefix | py helper | os.path.commonprefix | speed-up vs py helper | vs os.path.commonprefix |")
    out("|---:|---:|---:|---:|---:|---:|")
    for n in lengths:
        lst = make_list(n, "a", 8)
        t_f = timeit(lambda: fp.commonprefix(lst))
        t_p = timeit(lambda: py_helper(lst))
        t_o = timeit(lambda: os.path.commonprefix(lst))
        out(f"| {n:,} | {fmt(t_f)} | {fmt(t_p)} | {fmt(t_o)} | {t_p / t_f:,.0f}× | {t_o / t_f:,.0f}× |")
    out()

    out("### Mixed storage width (slow path): N ASCII chars then 'é' vs '€'\n")
    out("| N | fast.find_shared_prefix | py helper | speed-up |")
    out("|---:|---:|---:|---:|")
    for n in [64, 4096, 50_000]:
        a, b = "a" * n + "é", "a" * n + "€"
        assert fp.find_shared_prefix(a, b) == n
        t_f = timeit(lambda: fp.find_shared_prefix(a, b))
        t_p = timeit(lambda: py_helper([a, b]), budget=0.15)
        out(f"| {n:,} | {fmt(t_f)} | {fmt(t_p)} | {t_p / t_f:,.0f}× |")
    out()

    out("## Longest common substring\n")
    out("Answers are checked to be identical to difflib's (including tie-breaking). "
        "difflib is quadratic, so the 10,000 and 50,000 character rows are timed with "
        "a single call; the pure-Python DP is only run up to 1,000.\n")
    lcs_sizes = [100, 1_000, 10_000, 50_000]
    for dname in ["random lowercase letters", "random 'words' (pseudo-text)",
                  "edited copy (1% of chars changed)"]:
        out(f"### {dname}\n")
        out("| length of each string | LCS length | fast (str) | fast (bytes) | difflib | py DP | "
            "speed-up vs difflib |")
        out("|---:|---:|---:|---:|---:|---:|---:|")
        for n in lcs_sizes:
            a, b = lcs_datasets(n)[dname]
            ba, bb = a.encode(), b.encode()
            got = fp.find_longest_common_substring(a, b)
            assert fp.find_longest_common_substring_bytes(ba, bb) == got
            t_fast = timeit(lambda: fp.find_longest_common_substring(a, b))
            t_fastb = timeit(lambda: fp.find_longest_common_substring_bytes(ba, bb))
            if n <= 1_000:
                assert difflib_lcs(a, b) == got
                t_dl = timeit(lambda: difflib_lcs(a, b), budget=0.25)
            else:
                t0 = time.perf_counter()
                res_dl = difflib_lcs(a, b)
                t_dl = time.perf_counter() - t0
                assert res_dl == got
            dl, sp = fmt(t_dl), f"{t_dl / t_fast:,.0f}\u00d7"
            if n <= 1_000:
                assert py_lcs_dp(a, b) == got
                dp = fmt(timeit(lambda: py_lcs_dp(a, b), budget=0.25))
            else:
                dp = "\u2014"
            out(f"| {n:,} | {got[2]:,} | {fmt(t_fast)} | {fmt(t_fastb)} | {dl} | {dp} | {sp} |")
        out()

    out("## One string against many\n")
    out("Per-item time for a Python loop over the single-pair function vs the one-vs-many version. "
        "Results are checked to be identical.\n")
    rng = random.Random(5)
    letters = "abcdefghijklmnopqrstuvwxyz"

    def rs(n):
        return "".join(rng.choice(letters) for _ in range(n))

    out("### Prefix / suffix\n")
    out("| strings | count | shared | loop (prefix) | `_many` (prefix) | speed-up | loop (suffix) | `_many` (suffix) | speed-up |")
    out("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for label, count, length, shared in [("20 chars", 100_000, 20, 8),
                                         ("200 chars", 20_000, 200, 150),
                                         ("4,000 chars", 5_000, 4000, 3000)]:
        base = rs(shared)
        s_p = base + rs(length - shared)
        others_p = [base + rs(length - shared) for _ in range(count)]
        s_s = rs(length - shared) + base
        others_s = [rs(length - shared) + base for _ in range(count)]
        f, g = fp.find_shared_prefix, fp.find_shared_suffix
        assert fp.find_shared_prefix_many(s_p, others_p) == [f(s_p, t) for t in others_p]
        assert fp.find_shared_suffix_many(s_s, others_s) == [g(s_s, t) for t in others_s]
        tl_p = timeit(lambda: [f(s_p, t) for t in others_p]) / count
        tm_p = timeit(lambda: fp.find_shared_prefix_many(s_p, others_p)) / count
        tl_s = timeit(lambda: [g(s_s, t) for t in others_s]) / count
        tm_s = timeit(lambda: fp.find_shared_suffix_many(s_s, others_s)) / count
        out(f"| {label} | {count:,} | {shared:,} | {fmt(tl_p)} | {fmt(tm_p)} | {tl_p / tm_p:.1f}\u00d7 | "
            f"{fmt(tl_s)} | {fmt(tm_s)} | {tl_s / tm_s:.1f}\u00d7 |")
    out()

    out("### Longest common substring: `CommonSubstringIndex` vs a loop\n")
    out("| scenario | loop of `find_longest_common_substring` | `index.find_many` | speed-up | index build | pays for itself after |")
    out("|---|---:|---:|---:|---:|---:|")
    f = fp.find_longest_common_substring
    doc = rs(50_000)
    queries = []
    for _ in range(1000):
        i = rng.randrange(len(doc) - 60)
        q = doc[i:i + rng.randint(20, 50)]
        if rng.random() < 0.5:
            j = rng.randrange(len(q))
            q = q[:j] + "#" + q[j + 1:]
        queries.append(q)
    scenarios = [
        ("50,000-char document vs 1,000 queries of 20\u201350 chars", doc, queries),
        ("1,000-char reference vs 20,000 strings of 30 chars", rs(1000), [rs(30) for _ in range(20_000)]),
        ("1,000-char reference vs 1,000 strings of 1,000 chars", rs(1000), [rs(1000) for _ in range(1000)]),
        ("100-char reference vs 10,000 strings of 100 chars", rs(100), [rs(100) for _ in range(10_000)]),
        ("10,000-char reference vs 100 strings of 10,000 chars", rs(10_000), [rs(10_000) for _ in range(100)]),
        ("20-char reference vs 1,000 strings of 10,000 chars", rs(20), [rs(10_000) for _ in range(1000)]),
    ]
    for label, ref, others in scenarios:
        ix = fp.CommonSubstringIndex(ref)
        assert ix.find_many(others) == [f(ref, t) for t in others]
        k = len(others)
        t_loop = timeit(lambda: [f(ref, t) for t in others]) / k
        t_idx = timeit(lambda: ix.find_many(others)) / k
        t_build = timeit(lambda: fp.CommonSubstringIndex(ref))
        saved = t_loop - t_idx
        be = f"{t_build / saved:,.1f} strings" if saved > 0.1 * t_loop else "no gain"
        out(f"| {label} | {fmt(t_loop)}/string | {fmt(t_idx)}/string | {t_loop / t_idx:,.1f}\u00d7 | "
            f"{fmt(t_build)} | {be} |")
    out()

    if args.markdown:
        with open(args.markdown, "w") as fh:
            fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
