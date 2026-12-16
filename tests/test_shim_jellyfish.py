import importlib.util
import random
import time
from pathlib import Path


def _load_shim_jellyfish():
    spec = importlib.util.spec_from_file_location(
        "shim_jellyfish", Path("shims/jellyfish/jellyfish/__init__.py")
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ref_dp_levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def test_levenshtein_unicode_cjk_emoji_empty_and_over_64_chars():
    jf = _load_shim_jellyfish()
    cases = [
        ("", ""),
        ("", "abc"),
        ("abc", ""),
        ("悲しみがとまらない", "悲しみがとまらない"),
        ("悲しみがとまらない", "悲しみが止まらない"),
        ("🎵 16 BEAT (1985)", "🎶 16(Sixteen)BEAT"),
        ("a" * 80 + "xyz", "a" * 80 + "x_z"),
        ("山下達郎 - " + "LOVE SPACE " * 10, "山下達郎 - " + "LOVE SPACY " * 10),
    ]
    for s1, s2 in cases:
        assert jf.levenshtein_distance(s1, s2) == _ref_dp_levenshtein(s1, s2)


def test_levenshtein_random_parity_200_pairs():
    jf = _load_shim_jellyfish()
    rng = random.Random(123)
    alphabet = "abcde0123 杏里悲し🎵"
    for _ in range(200):
        s1 = "".join(rng.choices(alphabet, k=rng.randint(0, 75)))
        s2 = "".join(rng.choices(alphabet, k=rng.randint(0, 75)))
        assert jf.levenshtein_distance(s1, s2) == _ref_dp_levenshtein(s1, s2)


def test_jaro_and_16245_comparison_benchmark():
    jf = _load_shim_jellyfish()
    assert jf.jaro_similarity("anri", "anri") == 1.0
    assert jf.jaro_winkler_similarity("anri", "anri") == 1.0
    assert 0.8 < jf.jaro_winkler_similarity("martha", "marhta") < 1.0
    a_list = [f"track title variant {i:02d}" for i in range(57)]
    b_list = [f"track title {j:02d}" for j in range(57)]
    t0 = time.perf_counter()
    for _ in range(5):
        for s1 in a_list:
            for s2 in b_list:
                jf.levenshtein_distance(s1, s2)
    assert (time.perf_counter() - t0) < 1.5
