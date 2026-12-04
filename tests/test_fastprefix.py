import difflib
import os
import pathlib
import random
import threading
import warnings

import sys

import pytest

import fastprefix as fp


def ref_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def ref_suffix(a, b):
    return ref_prefix(a[::-1], b[::-1])


def ref_commonprefix(m):
    """The real os.path.commonprefix, with the 3.15 warning silenced."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return os.path.commonprefix(m)


# alphabets chosen to force each PEP 393 storage width
ALPHABETS = {
    "ascii": "abcdefgh",
    "latin1": "abcdéüÿ",
    "ucs2": "ab€漢字Ā",
    "ucs4": "ab😀𝔘\U0010ffff",
}
KIND_FILL = {"ascii": "a", "latin1": "é", "ucs2": "€", "ucs4": "😀"}

# lengths straddling the 8-byte word, 32-byte probe and 256-byte block edges
EDGE_LENGTHS = sorted(
    {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 15, 16, 17, 31, 32, 33, 39, 40, 41, 63, 64, 65,
     127, 128, 129, 255, 256, 257, 258, 287, 288, 289, 511, 512, 513, 514,
     1000, 4095, 4096, 4097, 50_000}
)


@pytest.mark.parametrize("kind", ALPHABETS)
@pytest.mark.parametrize("length", EDGE_LENGTHS)
def test_prefix_suffix_at_boundaries(kind, length):
    fill = KIND_FILL[kind]
    base = fill * length
    # distinct objects, differing right after / right before the shared part
    for tail_a, tail_b in [("x", "y"), ("x", ""), ("", "y"), ("", "")]:
        a, b = base + tail_a, base + tail_b
        assert fp.find_shared_prefix(a, b) == ref_prefix(a, b)
        a, b = tail_a + base, tail_b + base
        assert fp.find_shared_suffix(a, b) == ref_suffix(a, b)


@pytest.mark.parametrize("kind", ALPHABETS)
def test_every_mismatch_position(kind):
    fill = KIND_FILL[kind]
    n = 700
    base = fill * n
    other = {"ascii": "b", "latin1": "ü", "ucs2": "漢", "ucs4": "𝔘"}[kind]
    for pos in range(n):
        a = base
        b = base[:pos] + other + base[pos + 1:]
        assert fp.find_shared_prefix(a, b) == pos
        assert fp.find_shared_suffix(a, b) == n - pos - 1


def test_mixed_storage_widths():
    pairs = []
    for ka in ALPHABETS.values():
        for kb in ALPHABETS.values():
            pairs.append((ka, kb))
    rng = random.Random(1234)
    for ka, kb in pairs:
        for _ in range(200):
            shared = "".join(rng.choice("ab") for _ in range(rng.randint(0, 40)))
            a = shared + "".join(rng.choice(ka) for _ in range(rng.randint(0, 5)))
            b = shared + "".join(rng.choice(kb) for _ in range(rng.randint(0, 5)))
            assert fp.find_shared_prefix(a, b) == ref_prefix(a, b)
            a2 = "".join(rng.choice(ka) for _ in range(rng.randint(0, 5))) + shared
            b2 = "".join(rng.choice(kb) for _ in range(rng.randint(0, 5))) + shared
            assert fp.find_shared_suffix(a2, b2) == ref_suffix(a2, b2)
    # long shared ASCII run, then a differently-sized final character
    a = "a" * 50_000 + "é"
    b = "a" * 50_000 + "€"
    assert fp.find_shared_prefix(a, b) == 50_000
    assert fp.find_shared_prefix(b, a) == 50_000
    assert fp.find_shared_suffix("é" + "a" * 50_000, "€" + "a" * 50_000) == 50_000


def test_randomised_prefix_suffix():
    rng = random.Random(42)
    for _ in range(5000):
        alpha = rng.choice(list(ALPHABETS.values()))
        shared = "".join(rng.choice(alpha) for _ in range(rng.choice([0, 1, 5, 40, 300, 700])))
        a = shared + "".join(rng.choice(alpha) for _ in range(rng.randint(0, 20)))
        b = shared + "".join(rng.choice(alpha) for _ in range(rng.randint(0, 20)))
        assert fp.find_shared_prefix(a, b) == ref_prefix(a, b)
        a = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 20))) + shared
        b = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 20))) + shared
        assert fp.find_shared_suffix(a, b) == ref_suffix(a, b)


def test_basic_and_edge_cases():
    assert fp.find_shared_prefix("", "") == 0
    assert fp.find_shared_prefix("", "abc") == 0
    assert fp.find_shared_prefix("abc", "abc") == 3
    assert fp.find_shared_prefix("abc", "abcd") == 3
    assert fp.find_shared_prefix("abd", "abc") == 2
    assert fp.find_shared_suffix("", "") == 0
    assert fp.find_shared_suffix("xabc", "yabc") == 3
    assert fp.find_shared_suffix("abc", "xabc") == 3
    assert fp.find_shared_suffix("abc", "abd") == 0
    s = "same" * 1000
    assert fp.find_shared_prefix(s, s) == len(s)
    assert fp.find_shared_suffix(s, s) == len(s)
    # lone surrogates and str subclasses are fine
    assert fp.find_shared_prefix("a\ud800b", "a\ud800c") == 2

    class S(str):
        pass

    assert fp.find_shared_prefix(S("hello"), "help") == 3


def test_type_errors():
    for bad in (None, b"abc", 1, ["a"]):
        with pytest.raises(TypeError):
            fp.find_shared_prefix(bad, "a")
        with pytest.raises(TypeError):
            fp.find_shared_suffix("a", bad)


# ---------------------------------------------------------------------- bytes

@pytest.mark.parametrize("length", EDGE_LENGTHS)
def test_bytes_at_boundaries(length):
    base = b"\xe9" * length  # high-bit bytes, to catch any signedness slip
    for tail_a, tail_b in [(b"x", b"y"), (b"x", b""), (b"", b"y"), (b"", b"")]:
        a, b = base + tail_a, base + tail_b
        assert fp.find_shared_prefix_bytes(a, b) == ref_prefix(a, b)
        a, b = tail_a + base, tail_b + base
        assert fp.find_shared_suffix_bytes(a, b) == ref_suffix(a, b)


def test_bytes_every_mismatch_position():
    n = 700
    base = b"a" * n
    for pos in range(n):
        b = base[:pos] + b"\xff" + base[pos + 1:]
        assert fp.find_shared_prefix_bytes(base, b) == pos
        assert fp.find_shared_suffix_bytes(base, b) == n - pos - 1


def test_bytes_randomised():
    rng = random.Random(99)
    for _ in range(5000):
        shared = bytes(rng.choice(b"ab\x00\xff") for _ in range(rng.choice([0, 1, 5, 40, 300, 700])))
        a = shared + bytes(rng.choice(b"ab\x00\xff") for _ in range(rng.randint(0, 20)))
        b = shared + bytes(rng.choice(b"ab\x00\xff") for _ in range(rng.randint(0, 20)))
        assert fp.find_shared_prefix_bytes(a, b) == ref_prefix(a, b)
        a = bytes(rng.choice(b"ab\x00\xff") for _ in range(rng.randint(0, 20))) + shared
        b = bytes(rng.choice(b"ab\x00\xff") for _ in range(rng.randint(0, 20))) + shared
        assert fp.find_shared_suffix_bytes(a, b) == ref_suffix(a, b)


def test_bytes_basic_and_errors():
    assert fp.find_shared_prefix_bytes(b"", b"") == 0
    assert fp.find_shared_prefix_bytes(b"abc", b"abd") == 2
    assert fp.find_shared_prefix_bytes(b"abc", b"abcd") == 3
    assert fp.find_shared_suffix_bytes(b"xabc", b"yabc") == 3
    assert fp.find_shared_suffix_bytes(b"abc", b"xabc") == 3
    assert fp.find_shared_suffix_bytes(b"", b"abc") == 0

    class B(bytes):
        pass

    assert fp.find_shared_prefix_bytes(B(b"hello"), b"help") == 3
    for bad in (None, "abc", 1, bytearray(b"a"), memoryview(b"a")):
        with pytest.raises(TypeError):
            fp.find_shared_prefix_bytes(bad, b"a")
        with pytest.raises(TypeError):
            fp.find_shared_suffix_bytes(b"a", bad)
    # the str functions still reject bytes, and vice versa
    with pytest.raises(TypeError):
        fp.find_shared_prefix(b"a", b"a")
    with pytest.raises(TypeError):
        fp.find_shared_prefix_bytes("a", "a")


# ---------------------------------------------------------------- commonprefix

def test_commonprefix_basic():
    cases = [
        [],
        [""],
        ["abc"],
        ["abc", "abd"],
        ["/usr/lib", "/usr/local/lib"],
        ["Python is great!", "Python is not bad", "Python helps"],
        ["abc", "abc", "abc"],
        ["abc", "", "abc"],
        ["", "abc"],
        ["abc", "xyz"],
        ["a" * 1000 + "x", "a" * 1000 + "y", "a" * 999],
        ["é" * 300 + "a", "é" * 300 + "€", "é" * 299],
    ]
    for m in cases:
        assert fp.commonprefix(m) == ref_commonprefix(m), m
        assert type(fp.commonprefix(m)) is type(ref_commonprefix(m))


def test_commonprefix_bytes():
    for m in ([b"abc", b"abd"], [b""], [b"x" * 600 + b"1", b"x" * 600 + b"2"], [b"abc", b"xyz"]):
        got = fp.commonprefix(m)
        assert got == ref_commonprefix(m)
        assert type(got) is bytes


def test_commonprefix_pathlike_and_sequences():
    m = [pathlib.PurePosixPath("/usr/lib"), pathlib.PurePosixPath("/usr/local")]
    assert fp.commonprefix(m) == ref_commonprefix(m) == "/usr/l"
    m = [("usr", "lib", "a"), ("usr", "lib", "b"), ("usr", "lib")]
    assert fp.commonprefix(m) == ref_commonprefix(m)
    m = [["usr", "lib", "a"], ["usr", "local"]]
    assert fp.commonprefix(m) == ref_commonprefix(m)
    assert fp.commonprefix(("abc", "abd")) == "ab"


def test_commonprefix_str_subclass():
    class S(str):
        pass

    m = [S("hello"), "help", S("helium")]
    assert fp.commonprefix(m) == ref_commonprefix(m) == "hel"


def test_commonprefix_randomised_lists():
    rng = random.Random(7)
    for _ in range(2000):
        alpha = rng.choice(list(ALPHABETS.values()))
        shared = "".join(rng.choice(alpha) for _ in range(rng.choice([0, 3, 40, 300, 600])))
        m = [shared + "".join(rng.choice(alpha) for _ in range(rng.randint(0, 6)))
             for _ in range(rng.randint(1, 8))]
        assert fp.commonprefix(m) == ref_commonprefix(m)


def test_commonprefix_errors_match_stdlib():
    for bad in ([b"a", "a"], ["a", b"a"], [1, 2], ["a", 1], ["a", None]):
        with pytest.raises(TypeError):
            ref_commonprefix(bad)
        with pytest.raises(TypeError):
            fp.commonprefix(bad)
    # a bad item must be rejected even when the prefix is already empty
    with pytest.raises(TypeError):
        fp.commonprefix(["a", "b", 1])


def test_no_deprecation_warning():
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert fp.commonprefix(["abc", "abd"]) == "ab"

