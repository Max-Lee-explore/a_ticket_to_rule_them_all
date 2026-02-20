from collections import Counter
from math import comb
from statistics import mean
from typing import Iterable


def compute_frequency(
    draws: Iterable[Iterable[int]], min_number: int = 1, max_number: int = 49
) -> dict[str, int]:
    counter = Counter({str(n): 0 for n in range(min_number, max_number + 1)})
    for draw in draws:
        for n in draw:
            if min_number <= n <= max_number:
                counter[str(n)] += 1
    return dict(counter)


def compute_omission(
    draws: list[list[int]], min_number: int = 1, max_number: int = 49, top_n: int = 6
) -> dict:
    if not draws:
        return {"omission_table": [], "recommended": []}

    last_seen = {n: None for n in range(min_number, max_number + 1)}
    for idx, draw in enumerate(draws):
        for n in draw:
            if min_number <= n <= max_number:
                last_seen[n] = idx

    newest_idx = len(draws) - 1
    rows = []
    for n in range(min_number, max_number + 1):
        seen = last_seen[n]
        omission = (newest_idx - seen) if seen is not None else len(draws)
        rows.append({"number": n, "omission_count": omission})

    rows.sort(key=lambda x: (-x["omission_count"], x["number"]))
    return {"omission_table": rows, "recommended": [r["number"] for r in rows[:top_n]]}


def compute_odd_even_distribution(draws: list[list[int]]) -> list[dict]:
    if not draws:
        return []

    total = len(draws)
    buckets = {k: 0 for k in range(0, 7)}

    for draw in draws:
        odd = sum(1 for n in draw if n % 2 == 1)
        if 0 <= odd <= 6:
            buckets[odd] += 1

    denom = comb(49, 6)
    distribution = []
    for odd in range(0, 7):
        even = 6 - odd
        theoretical = (comb(24, odd) * comb(25, even)) / denom
        observed = buckets[odd]
        distribution.append(
            {
                "odd_count": odd,
                "even_count": even,
                "observed_count": observed,
                "observed_pct": round(observed / total, 6),
                "theoretical_pct": round(theoretical, 6),
            }
        )
    return distribution


def compute_sum_distribution(draws: list[list[int]], bin_size: int = 20) -> dict:
    if not draws:
        return {"distribution": [], "mean": 0.0, "min_sum": 0, "max_sum": 0}

    sums = [sum(draw) for draw in draws]
    min_sum = min(sums)
    max_sum = max(sums)

    start = (min_sum // bin_size) * bin_size
    end = ((max_sum + bin_size - 1) // bin_size) * bin_size

    bins = []
    left = start
    while left <= end:
        right = left + bin_size - 1
        count = sum(1 for s in sums if left <= s <= right)
        bins.append(
            {
                "range": f"{left}-{right}",
                "count": count,
                "pct": round(count / len(sums), 6),
            }
        )
        left += bin_size

    return {
        "distribution": bins,
        "mean": round(mean(sums), 4),
        "min_sum": min_sum,
        "max_sum": max_sum,
    }


def compute_hit_baseline(pick_size: int = 6) -> dict:
    denom = comb(49, pick_size)
    rows = []
    for k in range(0, pick_size + 1):
        prob = (comb(6, k) * comb(43, pick_size - k)) / denom
        rows.append({"hits": k, "expected_pct": round(prob, 8)})
    expected_hits = pick_size * (6 / 49)
    return {"expected_distribution": rows, "expected_hits": round(expected_hits, 8)}


def parse_draws_text(text: str) -> dict:
    lines = [line.strip() for line in text.splitlines()]
    draws = []
    skipped = 0
    for line in lines:
        if not line:
            continue
        parts = [p.strip() for p in line.replace("|", ",").split(",") if p.strip()]
        try:
            numbers = [int(p) for p in parts]
        except ValueError:
            skipped += 1
            continue

        unique_sorted = sorted(set(numbers))
        if len(unique_sorted) != 6 or any(n < 1 or n > 49 for n in unique_sorted):
            skipped += 1
            continue
        draws.append(unique_sorted)

    return {
        "draws": draws,
        "line_count": len([line for line in lines if line]),
        "parsed_count": len(draws),
        "skipped_count": skipped,
    }


def compute_pair_matrix(draws: list[list[int]], min_number: int = 1, max_number: int = 49) -> dict[tuple[int, int], int]:
    """Count how often each pair (i, j) with i < j appears together in a draw. Returns dict mapping (i, j) -> count."""
    pair_counts: dict[tuple[int, int], int] = {}
    for draw in draws:
        valid = sorted(set(n for n in draw if min_number <= n <= max_number))
        for i, a in enumerate(valid):
            for b in valid[i + 1 :]:
                key = (a, b)
                pair_counts[key] = pair_counts.get(key, 0) + 1
    return pair_counts


def compute_streaks(
    draws: list[list[int]],
    min_number: int = 1,
    max_number: int = 49,
    hot_threshold: int = 3,
    cold_threshold: int = 20,
) -> dict:
    """
    Hot: appeared in at least hot_threshold consecutive draws (from the end).
    Cold: absent for at least cold_threshold consecutive draws (from the end).
    """
    if not draws:
        return {"hot": [], "cold": [], "hot_streaks": {}, "cold_streaks": {}}
    hot_streaks = {}
    cold_streaks = {}
    for n in range(min_number, max_number + 1):
        run = 0
        for draw in reversed(draws):
            if n in draw:
                run += 1
            else:
                break
        hot_streaks[n] = run
        run = 0
        for draw in reversed(draws):
            if n not in draw:
                run += 1
            else:
                break
        cold_streaks[n] = run
    hot = [n for n in range(min_number, max_number + 1) if hot_streaks[n] >= hot_threshold]
    cold = [n for n in range(min_number, max_number + 1) if cold_streaks[n] >= cold_threshold]
    return {
        "hot": sorted(hot),
        "cold": sorted(cold),
        "hot_streaks": hot_streaks,
        "cold_streaks": cold_streaks,
    }


def compute_extra_frequency(records: list[dict]) -> dict[str, int]:
    """Count frequency of extra number (1-49) across records. Returns dict mapping str(n) -> count."""
    counter = Counter()
    for r in records:
        extra = r.get("extra")
        if isinstance(extra, int) and 1 <= extra <= 49:
            counter[str(extra)] += 1
    return dict(counter)
