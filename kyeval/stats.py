"""Uncertainty of pass rates and of the difference between two models."""

import math
import random
from collections import defaultdict


def wilson(rate: float, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval for a rate over n independent items."""
    if not n:
        return 0.0, 1.0
    d = 1 + z * z / n
    mid = (rate + z * z / (2 * n)) / d
    half = z * math.sqrt(rate * (1 - rate) / n + z * z / (4 * n * n)) / d
    return max(0.0, mid - half), min(1.0, mid + half)


def paired_difference(
    a: dict[str, float], b: dict[str, float], groups: dict[str, str], level: float = 0.95, draws: int = 10_000, seed: int = 1
) -> tuple[float, float, float]:
    """Mean of b minus a over the same cases, with a bootstrap interval.

    a and b map case id to score. Whole groups are resampled, so near copies count once.
    """
    if set(a) != set(b) or not a:
        raise ValueError("both runs must have the same cases")
    clusters = defaultdict(list)
    for case_id in sorted(a):
        clusters[groups.get(case_id, case_id)].append(b[case_id] - a[case_id])
    parts = [(sum(v), len(v)) for v in clusters.values()]
    rng = random.Random(seed)
    means = []
    for _ in range(draws):
        pick = rng.choices(parts, k=len(parts))
        means.append(sum(s for s, _ in pick) / sum(n for _, n in pick))
    means.sort()
    tail = (1 - level) / 2
    low, high = means[int(tail * draws)], means[min(draws - 1, int((1 - tail) * draws))]
    return sum(s for s, _ in parts) / len(a), low, high
