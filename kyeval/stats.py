"""Uncertainty of rates, means, differences and rater agreement."""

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


def bootstrap(clusters: list, statistic, level: float = 0.95, draws: int = 10_000, seed: int = 1) -> tuple[float, float]:
    """Percentile interval of statistic(list of clusters). Draws where it is undefined (None) are skipped."""
    rng = random.Random(seed)
    values = sorted(v for v in (statistic(rng.choices(clusters, k=len(clusters))) for _ in range(draws)) if v is not None)
    if not values:
        return math.nan, math.nan
    tail = (1 - level) / 2
    return values[int(tail * len(values))], values[min(len(values) - 1, int((1 - tail) * len(values)))]


def mean_interval(values: dict[str, float], groups: dict[str, str], level: float = 0.95) -> tuple[float, float, float]:
    """Mean over cases with an interval that resamples whole groups, so near copies count once."""
    clusters = defaultdict(list)
    for case_id in sorted(values):
        clusters[groups.get(case_id, case_id)].append(values[case_id])
    parts = [(sum(v), len(v)) for v in clusters.values()]

    def mean(chosen: list) -> float:
        return sum(s for s, _ in chosen) / sum(n for _, n in chosen)

    return mean(parts), *bootstrap(parts, mean, level)


def paired_difference(
    a: dict[str, float], b: dict[str, float], groups: dict[str, str], level: float = 0.95
) -> tuple[float, float, float]:
    """Mean of b minus a over the same cases, with an interval."""
    if set(a) != set(b) or not a:
        raise ValueError("both runs must have the same cases")
    return mean_interval({k: b[k] - a[k] for k in a}, groups, level)


def weighted_kappa(pairs: list[tuple[int, int]]) -> float | None:
    """Cohen's kappa with quadratic weights. None when both raters used one single value."""
    n = len(pairs)
    seen = sum((x - y) ** 2 for x, y in pairs) / n
    chance = sum((x - y) ** 2 for x, _ in pairs for _, y in pairs) / n**2
    return None if chance == 0 else 1 - seen / chance
