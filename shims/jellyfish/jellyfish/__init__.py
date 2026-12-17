"""Minimal pure-Python ``jellyfish`` shim (original implementation).

Exposes ``levenshtein_distance`` (Myers bit-parallel algorithm over
Unicode characters, using Python arbitrary-precision ints), plus the
standard Jaro and Jaro-Winkler similarities. Stdlib only; no compiled
extensions.
"""

__version__ = "1.99.0"

__all__ = [
    "__version__",
    "jaro_similarity",
    "jaro_winkler_similarity",
    "levenshtein_distance",
]


def levenshtein_distance(s1: str, s2: str) -> int:
    if s1 == s2:
        return 0
    m, n = len(s1), len(s2)
    if m == 0:
        return n
    if n == 0:
        return m
    if m < n:
        s1, s2 = s2, s1
        m, n = n, m
    peq: dict[str, int] = {}
    for i, ch in enumerate(s1):
        peq[ch] = peq.get(ch, 0) | (1 << i)
    mask = (1 << m) - 1
    high_bit = 1 << (m - 1)
    pv = mask
    mv = 0
    score = m
    for ch in s2:
        eq = peq.get(ch, 0)
        xv = eq | mv
        xh = (((eq & pv) + pv) ^ pv) | eq
        ph = mv | (~(xh | pv) & mask)
        mh = pv & xh
        if ph & high_bit:
            score += 1
        elif mh & high_bit:
            score -= 1
        ph = ((ph << 1) | 1) & mask
        mh = (mh << 1) & mask
        pv = mh | (~(xv | ph) & mask)
        mv = ph & xv
    return score


def jaro_similarity(s1: str, s2: str) -> float:
    if s1 == s2:
        return 1.0
    len1, len2 = len(s1), len(s2)
    if len1 == 0 or len2 == 0:
        return 0.0
    match_distance = max(max(len1, len2) // 2 - 1, 0)
    s1_matches = [False] * len1
    s2_matches = [False] * len2
    matches = 0
    for i, ch1 in enumerate(s1):
        start = max(0, i - match_distance)
        end = min(i + match_distance + 1, len2)
        for j in range(start, end):
            if not s2_matches[j] and s2[j] == ch1:
                s1_matches[i] = True
                s2_matches[j] = True
                matches += 1
                break
    if matches == 0:
        return 0.0
    transpositions = 0
    k = 0
    for i in range(len1):
        if s1_matches[i]:
            while not s2_matches[k]:
                k += 1
            if s1[i] != s2[k]:
                transpositions += 1
            k += 1
    transpositions //= 2
    return (
        matches / len1 + matches / len2 + (matches - transpositions) / matches
    ) / 3


def jaro_winkler_similarity(
    s1: str, s2: str, long_tolerance: bool = False
) -> float:
    jaro = jaro_similarity(s1, s2)
    if jaro > 0.7:
        prefix_length = 0
        for ch1, ch2 in zip(s1, s2, strict=False):
            if ch1 != ch2:
                break
            prefix_length += 1
            if not long_tolerance and prefix_length == 4:
                break
        jaro += 0.1 * prefix_length * (1.0 - jaro)
        jaro = min(jaro, 1.0)
    return jaro
