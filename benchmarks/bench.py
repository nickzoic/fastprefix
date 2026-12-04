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
    out("| N | fast.find_shared_prefix | py helper | os.path.commonprefix | speed-up |")
    out("|---:|---:|---:|---:|---:|")
    for n in [64, 4096, 50_000]:
        a, b = "a" * n + "é", "a" * n + "€"
        assert fp.find_shared_prefix(a, b) == n
        t_f = timeit(lambda: fp.find_shared_prefix(a, b))
        t_p = timeit(lambda: py_helper([a, b]), budget=0.15)
        t_o = timeit(lambda: os.path.commonprefix([a,b]))
        out(f"| {n:,} | {fmt(t_f)} | {fmt(t_p)} | {fmt(t_o)} | {t_p / t_f:,.0f}× |")
    out()

    if args.markdown:
        with open(args.markdown, "w") as fh:
            fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
