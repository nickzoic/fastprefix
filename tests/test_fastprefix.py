import difflib
import os
import pathlib
import random
import threading
import warnings

import sys

import pytest

import fastprefix as fp
from fastprefix._fastprefix import _find_lcs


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


# ----------------------------------------------------- longest common substring

METHODS = ["auto", "dp", "sam"]


def ref_lcs(a, b):
    """difflib's answer: longest, then earliest in a, then earliest in b."""
    m = difflib.SequenceMatcher(None, a, b, autojunk=False).find_longest_match(
        0, len(a), 0, len(b))
    return (m.a, m.b, m.size)


def check_lcs(a, b, methods=METHODS):
    expected = ref_lcs(a, b)
    for m in methods:
        assert _find_lcs(a, b, m) == expected, (m, a, b)
    return expected


def test_lcs_basic():
    assert fp.find_longest_common_substring("xxabcdyy", "zabcdw") == (2, 1, 4)
    assert fp.find_longest_common_substring("", "") == (0, 0, 0)
    assert fp.find_longest_common_substring("abc", "") == (0, 0, 0)
    assert fp.find_longest_common_substring("abc", "xyz") == (0, 0, 0)
    assert fp.find_longest_common_substring("abc", "abc") == (0, 0, 3)
    assert fp.find_longest_common_substring("a", "a") == (0, 0, 1)
    assert fp.find_longest_common_substring("xabcx", "abc") == (1, 0, 3)
    assert fp.find_longest_common_substring("abc", "xabcx") == (0, 1, 3)
    # ties: earliest in s1, then earliest in s2
    assert fp.find_longest_common_substring("abXcd", "cdYab") == (0, 3, 2)
    assert fp.find_longest_common_substring("cdYab", "abXcd") == (0, 3, 2)
    assert fp.find_longest_common_substring("abab", "abab"[::-1] + "ab") == ref_lcs("abab", "baba" + "ab")


def test_lcs_returns_a_real_common_substring():
    a, b = "the quick brown fox", "a quick brown dog"
    i, j, n = fp.find_longest_common_substring(a, b)
    assert a[i:i + n] == b[j:j + n] == " quick brown "
    assert fp.longest_common_substring(a, b) == " quick brown "
    assert fp.longest_common_substring(b"xxabcdyy", b"zabcdw") == b"abcd"
    assert fp.longest_common_substring("abc", "xyz") == ""
    assert fp.longest_common_substring(b"abc", b"xyz") == b""


@pytest.mark.parametrize("alpha", ["ab", "abc", "abcdefgh", "abcdefghijklmnopqrstuvwxyz"])
def test_lcs_random_small_all_methods(alpha):
    rng = random.Random(len(alpha) * 1000 + 17)
    for _ in range(1500):
        a = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 70)))
        b = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 70)))
        check_lcs(a, b)


def test_lcs_mixed_storage_widths():
    rng = random.Random(5)
    alphabets = list(ALPHABETS.values())
    for _ in range(1500):
        ka, kb = rng.choice(alphabets), rng.choice(alphabets)
        shared = "".join(rng.choice("ab") for _ in range(rng.randint(0, 6)))
        a = "".join(rng.choice(ka) for _ in range(rng.randint(0, 30))) + shared \
            + "".join(rng.choice(ka) for _ in range(rng.randint(0, 30)))
        b = "".join(rng.choice(kb) for _ in range(rng.randint(0, 30))) + shared \
            + "".join(rng.choice(kb) for _ in range(rng.randint(0, 30)))
        check_lcs(a, b)
    # characters that only match across widths must not be confused
    assert fp.find_longest_common_substring("é€", "é") == (0, 0, 1)
    assert fp.find_longest_common_substring("Ā", "ÿ") == (0, 0, 0)
    assert fp.find_longest_common_substring("a😀b", "😀") == (1, 0, 1)
    assert fp.find_longest_common_substring("\U00010000", "\u0000") == (0, 0, 0)


def test_lcs_bytes_all_methods():
    rng = random.Random(77)
    for _ in range(1500):
        al = rng.choice([b"ab", b"abc\x00\xff", bytes(range(256))])
        a = bytes(rng.choice(al) for _ in range(rng.randint(0, 60)))
        b = bytes(rng.choice(al) for _ in range(rng.randint(0, 60)))
        expected = ref_lcs(a, b)
        for m in METHODS:
            assert _find_lcs(a, b, m) == expected
        assert fp.find_longest_common_substring_bytes(a, b) == expected


def test_lcs_repetitive_and_degenerate_inputs():
    for a, b in [
        ("a" * 500, "a" * 300),
        ("a" * 300, "a" * 500),
        ("a" * 500, "a" * 250 + "b" + "a" * 249),
        ("ab" * 400, "ba" * 400),
        ("abc" * 200, "cab" * 150),
        ("x" * 400, "y" * 400),
        ("a" * 400 + "b", "b" + "a" * 400),
    ]:
        check_lcs(a, b, ["auto", "sam"])


@pytest.mark.parametrize("alpha", ["ab", "abcd", "abcdefghijklmnopqrstuvwxyz"])
def test_lcs_sam_matches_dp_at_larger_sizes(alpha):
    rng = random.Random(len(alpha))
    for n, m in [(300, 1500), (1500, 300), (1200, 1200), (2000, 50), (50, 2000)]:
        a = "".join(rng.choice(alpha) for _ in range(n))
        b = "".join(rng.choice(alpha) for _ in range(m))
        assert _find_lcs(a, b, "sam") == _find_lcs(a, b, "dp")


def test_lcs_matches_difflib_on_texty_input():
    rng = random.Random(11)
    words = ["".join(rng.choice("abcdefghij") for _ in range(rng.randint(2, 7))) for _ in range(60)]
    a = " ".join(rng.choice(words) for _ in range(150))
    b = " ".join(rng.choice(words) for _ in range(150))
    check_lcs(a, b)
    # a mutated copy has a long answer
    chars = list(a)
    for _ in range(10):
        chars[rng.randrange(len(chars))] = "#"
    check_lcs(a, "".join(chars))


def test_lcs_large_planted_substring():
    rng = random.Random(3)
    block = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(3000))
    a = "".join(rng.choice("0123456789") for _ in range(25_000)) + block + "".join(
        rng.choice("0123456789") for _ in range(25_000))
    b = "".join(rng.choice("0123456789") for _ in range(10_000)) + block + "".join(
        rng.choice("0123456789") for _ in range(40_000))
    assert fp.find_longest_common_substring(a, b) == (25_000, 10_000, 3000)
    assert fp.find_longest_common_substring(b, a) == (10_000, 25_000, 3000)
    # and the same with a 4-byte-per-char twist on one side
    assert fp.find_longest_common_substring("😀" + a, b) == (25_001, 10_000, 3000)
    assert fp.find_longest_common_substring_bytes(a.encode(), b.encode()) == (25_000, 10_000, 3000)


def test_lcs_whole_string_shortcuts():
    s = "".join(random.Random(0).choice("abc") for _ in range(5000))
    assert fp.find_longest_common_substring(s, s) == (0, 0, 5000)
    assert fp.find_longest_common_substring("zz" + s, s) == (2, 0, 5000)
    assert fp.find_longest_common_substring(s, "zz" + s + "zz") == (0, 2, 5000)


def test_lcs_threads_release_gil_safely():
    rng = random.Random(8)
    pairs = [("".join(rng.choice("abcd") for _ in range(6000)),
              "".join(rng.choice("abcd") for _ in range(6000))) for _ in range(6)]
    expected = [fp.find_longest_common_substring(a, b) for a, b in pairs]
    results = [None] * len(pairs)

    def work(k):
        results[k] = fp.find_longest_common_substring(*pairs[k])

    threads = [threading.Thread(target=work, args=(k,)) for k in range(len(pairs))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == expected


def test_lcs_type_errors():
    for bad in (None, b"abc", 1, ["a"]):
        with pytest.raises(TypeError):
            fp.find_longest_common_substring(bad, "a")
        with pytest.raises(TypeError):
            fp.find_longest_common_substring("a", bad)
    for bad in (None, "abc", 1, bytearray(b"a")):
        with pytest.raises(TypeError):
            fp.find_longest_common_substring_bytes(bad, b"a")
    with pytest.raises(TypeError):
        fp.longest_common_substring("a", b"a")
    with pytest.raises(TypeError):
        fp.longest_common_substring(1, 2)


# ------------------------------------------------------------ one against many

def _rand_str(rng, alpha, n):
    return "".join(rng.choice(alpha) for _ in range(n))


@pytest.mark.parametrize("kind", ALPHABETS)
def test_prefix_suffix_many_match_single_calls(kind):
    rng = random.Random(21)
    alpha = ALPHABETS[kind]
    for _ in range(200):
        shared = _rand_str(rng, alpha, rng.choice([0, 3, 40, 300, 700]))
        s = shared + _rand_str(rng, alpha, rng.randint(0, 5))
        others = [shared + _rand_str(rng, alpha, rng.randint(0, 5))
                  for _ in range(rng.randint(0, 6))]
        assert fp.find_shared_prefix_many(s, others) == [
            fp.find_shared_prefix(s, t) for t in others]
        s = _rand_str(rng, alpha, rng.randint(0, 5)) + shared
        others = [_rand_str(rng, alpha, rng.randint(0, 5)) + shared
                  for _ in range(rng.randint(0, 6))]
        assert fp.find_shared_suffix_many(s, others) == [
            fp.find_shared_suffix(s, t) for t in others]


def test_prefix_suffix_many_mixed_widths_bytes_and_iterables():
    others = ["abc", "ab€", "ab😀", "", "xyz"]
    assert fp.find_shared_prefix_many("abé", others) == [2, 2, 2, 0, 0]
    assert fp.find_shared_suffix_many("é", ["é", "€é", "😀", ""]) == [1, 1, 0, 0]
    assert fp.find_shared_prefix_many(b"hello", [b"help", b"he", b"", b"hello!"]) == [3, 2, 0, 5]
    assert fp.find_shared_suffix_many(b"walking", [b"talking", b"ing", b"x"]) == [6, 3, 0]
    assert fp.find_shared_prefix_many("abc", iter(["abd", "abc"])) == [2, 3]
    assert fp.find_shared_prefix_many("abc", []) == []
    assert fp.find_shared_prefix_many("abc", ("abx",)) == [2]


def test_prefix_suffix_many_type_errors():
    for fn in (fp.find_shared_prefix_many, fp.find_shared_suffix_many):
        with pytest.raises(TypeError):
            fn(1, ["a"])
        with pytest.raises(TypeError):
            fn("a", [b"a"])
        with pytest.raises(TypeError):
            fn(b"a", ["a"])
        with pytest.raises(TypeError):
            fn("a", ["a", None])


@pytest.mark.parametrize("alpha", ["ab", "abc", "abcdefghijklmnopqrstuvwxyz"])
def test_index_matches_one_shot_and_difflib(alpha):
    rng = random.Random(len(alpha) * 31)
    for _ in range(300):
        ref = _rand_str(rng, alpha, rng.randint(0, 80))
        ix = fp.CommonSubstringIndex(ref)
        for _ in range(8):
            other = _rand_str(rng, alpha, rng.randint(0, 80))
            got = ix.find(other)
            assert got == fp.find_longest_common_substring(ref, other)
            assert got == ref_lcs(ref, other)


def test_index_mixed_widths_and_bytes():
    rng = random.Random(404)
    alphabets = list(ALPHABETS.values())
    for _ in range(600):
        ka, kb = rng.choice(alphabets), rng.choice(alphabets)
        shared = _rand_str(rng, "ab", rng.randint(0, 6))
        ref = _rand_str(rng, ka, rng.randint(0, 25)) + shared + _rand_str(rng, ka, rng.randint(0, 25))
        other = _rand_str(rng, kb, rng.randint(0, 25)) + shared + _rand_str(rng, kb, rng.randint(0, 25))
        assert fp.CommonSubstringIndex(ref).find(other) == ref_lcs(ref, other)
    for _ in range(600):
        al = rng.choice([b"ab", b"abc\x00\xff", bytes(range(256))])
        ref = bytes(rng.choice(al) for _ in range(rng.randint(0, 50)))
        other = bytes(rng.choice(al) for _ in range(rng.randint(0, 50)))
        assert fp.CommonSubstringIndex(ref).find(other) == ref_lcs(ref, other)


def test_index_basics():
    ix = fp.CommonSubstringIndex("the quick brown fox")
    assert ix.reference == "the quick brown fox"
    assert ix.find("a quick brown dog") == (3, 1, 13)
    assert ix.find("") == (0, 0, 0)
    assert ix.find("zzz") == (0, 0, 0)
    assert ix.find("the quick brown fox") == (0, 0, 19)
    assert ix.find("xx the quick brown fox xx") == (0, 3, 19)
    assert ix.find_many(["fox", "the", "quick brown", "nope", "ZZZ"]) == [
        (16, 0, 3), (0, 0, 3), (4, 0, 11), (2, 3, 1), (0, 0, 0)]
    assert ix.find_many(iter(["fox"])) == [(16, 0, 3)]
    assert ix.find_many([]) == []
    assert "str" in repr(ix) and "19" in repr(ix)
    empty = fp.CommonSubstringIndex("")
    assert empty.find("abc") == (0, 0, 0) and empty.find("") == (0, 0, 0)
    bx = fp.CommonSubstringIndex(b"xxabcdyy")
    assert bx.find(b"zabcdw") == (2, 1, 4)
    # the index keeps working after many uses
    for _ in range(1000):
        assert ix.find("brown") == (10, 0, 5)


def test_index_type_errors():
    for bad in (None, 1, ["a"], bytearray(b"a")):
        with pytest.raises(TypeError):
            fp.CommonSubstringIndex(bad)
    with pytest.raises(TypeError):
        fp.CommonSubstringIndex("abc").find(b"abc")
    with pytest.raises(TypeError):
        fp.CommonSubstringIndex(b"abc").find("abc")
    with pytest.raises(TypeError):
        fp.CommonSubstringIndex("abc").find(None)
    with pytest.raises(TypeError):
        fp.CommonSubstringIndex("abc").find_many(["ok", 3])


def test_index_large_planted_and_whole_reference_match():
    rng = random.Random(9)
    doc = _rand_str(rng, "abcdefghijklmnopqrstuvwxyz", 50_000)
    ix = fp.CommonSubstringIndex(doc)
    for _ in range(50):
        i = rng.randrange(len(doc) - 100)
        q = "#" * rng.randint(0, 5) + doc[i:i + 60] + "#" * rng.randint(0, 5)
        start_ref, start_q, n = ix.find(q)
        assert n >= 60
        assert doc[start_ref:start_ref + n] == q[start_q:start_q + n]
        assert (start_ref, start_q, n) == fp.find_longest_common_substring(doc, q)
    assert ix.find(doc) == (0, 0, 50_000)
    assert ix.find("zz" + doc + "zz") == (0, 2, 50_000)


def test_index_shared_between_threads():
    rng = random.Random(12)
    ref = _rand_str(rng, "abcd", 20_000)
    ix = fp.CommonSubstringIndex(ref)
    queries = [_rand_str(rng, "abcd", 6000) for _ in range(8)]
    expected = [ix.find(q) for q in queries]
    results = [None] * len(queries)

    def work(k):
        results[k] = [ix.find(queries[k]) for _ in range(5)]

    threads = [threading.Thread(target=work, args=(k,)) for k in range(len(queries))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert results == [[e] * 5 for e in expected]


@pytest.mark.skipif(sys.platform != "linux", reason="uses Linux ru_maxrss units")
def test_index_does_not_leak():
    resource = pytest.importorskip("resource")
    ref = "".join(random.Random(1).choice("abcdefgh") for _ in range(20_000))
    fp.CommonSubstringIndex(ref).find("abc")  # warm up allocator
    before = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # KiB
    for _ in range(300):
        ix = fp.CommonSubstringIndex(ref)
        ix.find("abcabc")
        del ix
    grown_mib = (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss - before) / 1024
    # one index is ~3-4 MiB; leaking all 300 would be ~1 GiB
    assert grown_mib < 100, grown_mib
