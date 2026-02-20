from __future__ import annotations

import math
from collections import Counter

# Ensemble weights: frequency, omission, trend, recency (must sum to 1.0)
WEIGHT_FREQUENCY = 0.35
WEIGHT_OMISSION = 0.25
WEIGHT_TREND = 0.20
WEIGHT_RECENCY = 0.20


def _normalize_draws(draws: list[list[int]]) -> list[list[int]]:
    norm = []
    for d in draws:
        uniq = sorted(set(int(x) for x in d if 1 <= int(x) <= 49))
        if len(uniq) == 6:
            norm.append(uniq)
    return norm


def _frequency_scores(draws: list[list[int]]) -> dict[int, float]:
    c = Counter()
    for d in draws:
        c.update(d)
    return {n: float(c.get(n, 0)) for n in range(1, 50)}


def _omission_scores(draws: list[list[int]]) -> dict[int, float]:
    if not draws:
        return {n: 0.0 for n in range(1, 50)}
    last_seen = {n: None for n in range(1, 50)}
    for idx, draw in enumerate(draws):
        for n in draw:
            last_seen[n] = idx
    current_idx = len(draws) - 1
    scores = {}
    for n in range(1, 50):
        seen = last_seen[n]
        omission = (current_idx - seen) if seen is not None else len(draws)
        scores[n] = float(omission)
    return scores


def _trend_scores(draws: list[list[int]], short_window: int = 10, long_window: int = 50) -> dict[int, float]:
    if not draws:
        return {n: 0.0 for n in range(1, 50)}
    short = draws[-min(short_window, len(draws)):]
    long = draws[-min(long_window, len(draws)):]
    short_f = _frequency_scores(short)
    long_f = _frequency_scores(long)
    return {n: short_f[n] - long_f[n] for n in range(1, 50)}


def _recency_scores(draws: list[list[int]], decay: float = 0.05) -> dict[int, float]:
    """Score each number by exponentially weighted recency (recent draws count more)."""
    if not draws:
        return {n: 0.0 for n in range(1, 50)}
    total = len(draws)
    scores = {n: 0.0 for n in range(1, 50)}
    for i, draw in enumerate(draws):
        w = math.exp(-decay * (total - 1 - i))
        for n in draw:
            if 1 <= n <= 49:
                scores[n] += w
    return scores


def _balanced_pick(score: dict[int, float], top_k: int = 20) -> list[int]:
    ranked = sorted(score.items(), key=lambda x: (-x[1], x[0]))[:top_k]
    candidates = [n for n, _ in ranked]
    odds = [n for n in candidates if n % 2 == 1]
    evens = [n for n in candidates if n % 2 == 0]
    lows = [n for n in candidates if n <= 24]
    highs = [n for n in candidates if n >= 25]

    pick = set()
    for n in odds[:3]:
        pick.add(n)
    for n in evens[:3]:
        pick.add(n)
    if len(pick) < 6:
        for n in lows[:3]:
            pick.add(n)
            if len(pick) >= 6:
                break
    if len(pick) < 6:
        for n in highs[:3]:
            pick.add(n)
            if len(pick) >= 6:
                break
    if len(pick) < 6:
        for n in candidates:
            pick.add(n)
            if len(pick) >= 6:
                break
    # Guarantee 6 numbers: fill from remaining scored numbers by rank
    if len(pick) < 6:
        all_ranked = sorted(score.items(), key=lambda x: (-x[1], x[0]))
        for n, _ in all_ranked:
            pick.add(n)
            if len(pick) >= 6:
                break
    return sorted(list(pick))[:6]


def _draw_sum_stats(draws: list[list[int]]) -> tuple[float, float]:
    """Return (mean, std) of draw sums. Historical mean ≈ 149, std ≈ 28."""
    if not draws:
        return 149.0, 28.0
    sums = [sum(d) for d in draws if len(d) == 6]
    if not sums:
        return 149.0, 28.0
    n = len(sums)
    mean = sum(sums) / n
    variance = sum((s - mean) ** 2 for s in sums) / n
    std = math.sqrt(variance) if variance > 0 else 28.0
    return mean, std


def _apply_sum_range(
    pick: list[int], sum_lo: float, sum_hi: float, score: dict[int, float]
) -> list[int]:
    """Adjust pick so its sum is within [sum_lo, sum_hi] by swapping with next-best by score if needed."""
    current = sorted(pick)[:6]
    total = sum(current)
    if sum_lo <= total <= sum_hi:
        return current
    candidates = sorted(score.items(), key=lambda x: (-x[1], x[0]))
    in_pick = set(current)
    for _ in range(49):
        if sum_lo <= sum(current) <= sum_hi:
            break
        need_lower = sum(current) > sum_hi
        for n, _ in candidates:
            if n in in_pick:
                continue
            for i, old in enumerate(current):
                new_list = current[:i] + [n] + current[i + 1 :]
                new_sum = sum(new_list)
                if need_lower and new_sum < sum(current) and new_sum >= sum_lo:
                    current = new_list
                    in_pick.discard(old)
                    in_pick.add(n)
                    break
                if not need_lower and new_sum > sum(current) and new_sum <= sum_hi:
                    current = new_list
                    in_pick.discard(old)
                    in_pick.add(n)
                    break
            else:
                continue
            break
        else:
            break
    return sorted(current)[:6]


# Decades (zones) for balance: 1-10, 11-20, 21-30, 31-40, 41-49
ZONES = [(1, 10), (11, 20), (21, 30), (31, 40), (41, 49)]


def _zone(n: int) -> int:
    for i, (lo, hi) in enumerate(ZONES):
        if lo <= n <= hi:
            return i
    return -1


def _apply_zone_balance(pick: list[int], score: dict[int, float]) -> list[int]:
    """Ensure at least one number from each of the 5 decades (1-10, 11-20, 21-30, 31-40, 41-49)."""
    current = sorted(pick)[:6]
    in_pick = set(current)
    zones_covered = {_zone(n) for n in current if _zone(n) >= 0}
    missing_zones = [i for i in range(5) if i not in zones_covered]
    if not missing_zones:
        return current
    # For each missing zone, replace the lowest-scored number in an over-represented zone with best in missing zone
    candidates_by_zone = {i: [] for i in range(5)}
    for n in range(1, 50):
        z = _zone(n)
        if z >= 0:
            candidates_by_zone[z].append((n, score.get(n, 0.0)))
    for z in range(5):
        candidates_by_zone[z].sort(key=lambda x: (-x[1], x[0]))
    for mz in missing_zones:
        repl_candidates = candidates_by_zone[mz]
        if not repl_candidates:
            continue
        best_in_zone = repl_candidates[0][0]
        # Replace the number in current that has the lowest score among those in zones we have >1 from
        zone_counts = {}
        for n in current:
            z = _zone(n)
            if z >= 0:
                zone_counts[z] = zone_counts.get(z, 0) + 1
        to_remove = None
        for n in current:
            z = _zone(n)
            if z >= 0 and zone_counts.get(z, 0) >= 1 and z != mz:
                if to_remove is None or score.get(n, 0) < score.get(to_remove, 0):
                    to_remove = n
        if to_remove is not None and best_in_zone not in in_pick:
            current = [x for x in current if x != to_remove] + [best_in_zone]
            in_pick.discard(to_remove)
            in_pick.add(best_in_zone)
            zones_covered.add(mz)
    return sorted(current)[:6]


def _weighted_score(
    freq: dict[int, float],
    omission: dict[int, float],
    trend: dict[int, float],
    recency: dict[int, float] | None = None,
) -> dict[int, float]:
    max_freq = max(freq.values()) if freq else 1.0
    max_omission = max(omission.values()) if omission else 1.0
    max_trend_abs = max(abs(v) for v in trend.values()) if trend else 1.0
    max_recency = max(recency.values()) if recency else 1.0
    if max_freq == 0:
        max_freq = 1.0
    if max_omission == 0:
        max_omission = 1.0
    if max_trend_abs == 0:
        max_trend_abs = 1.0
    if max_recency == 0:
        max_recency = 1.0

    result = {}
    for n in range(1, 50):
        freq_n = freq.get(n, 0.0) / max_freq
        omi_n = omission.get(n, 0.0) / max_omission
        trd_n = (trend.get(n, 0.0) / max_trend_abs + 1) / 2
        rec_n = (recency.get(n, 0.0) / max_recency) if recency else 0.0
        result[n] = (
            WEIGHT_FREQUENCY * freq_n
            + WEIGHT_OMISSION * omi_n
            + WEIGHT_TREND * trd_n
            + WEIGHT_RECENCY * rec_n
        )
    return result


def _extra_frequency_scores(extra_frequency: dict[str, int]) -> dict[int, float]:
    """Convert extra_frequency (str -> count) to scores for 1-49. Used as weak advisory signal."""
    if not extra_frequency:
        return {n: 0.0 for n in range(1, 50)}
    max_count = max((int(c) for k, c in extra_frequency.items() if str(k).isdigit() and 1 <= int(k) <= 49), default=1)
    return {
        n: float(extra_frequency.get(str(n), 0)) / max_count
        for n in range(1, 50)
    }


def generate_algorithm_recommendations(
    draws: list[list[int]],
    extra_frequency: dict[str, int] | None = None,
) -> dict:
    norm = _normalize_draws(draws)
    freq = _frequency_scores(norm)
    omission = _omission_scores(norm)
    trend = _trend_scores(norm)
    recency = _recency_scores(norm)

    hot_nums = _balanced_pick(freq, top_k=18)
    cold_nums = _balanced_pick(omission, top_k=22)
    trend_nums = _balanced_pick(trend, top_k=18)

    mid_freq_score = {n: -abs(freq[n] - (sum(freq.values()) / 49 if freq else 0)) for n in range(1, 50)}
    balanced_nums = _balanced_pick(mid_freq_score, top_k=22)

    ensemble_score = _weighted_score(freq, omission, trend, recency)
    # Weak advisory: add small bonus for numbers that appear often as extra number
    if extra_frequency:
        extra_scores = _extra_frequency_scores(extra_frequency)
        advisory_weight = 0.05
        for n in range(1, 50):
            ensemble_score[n] = ensemble_score[n] * (1 - advisory_weight) + extra_scores[n] * advisory_weight
    ensemble_nums = _balanced_pick(ensemble_score, top_k=18)

    vote = Counter()
    for group in [hot_nums, cold_nums, trend_nums, balanced_nums, ensemble_nums]:
        vote.update(group)
    final = sorted([n for n, _ in sorted(vote.items(), key=lambda x: (-x[1], x[0]))[:6]])
    sum_mean, sum_std = _draw_sum_stats(norm)
    sum_lo, sum_hi = sum_mean - sum_std, sum_mean + sum_std
    final = _apply_sum_range(final, sum_lo, sum_hi, ensemble_score)
    final = _apply_zone_balance(final, ensemble_score)

    return {
        "draw_count_used": len(norm),
        "recommendations": [
            {
                "algorithm_id": "hot_frequency",
                "name": "熱號追隨",
                "numbers": hot_nums,
                "reason": "按近期高頻號碼排序，再做奇偶與大小平衡。",
            },
            {
                "algorithm_id": "omission_reversion",
                "name": "遺漏回補",
                "numbers": cold_nums,
                "reason": "優先長期未開號碼，並限制組合分佈避免過度集中。",
            },
            {
                "algorithm_id": "trend_momentum",
                "name": "趨勢動量",
                "numbers": trend_nums,
                "reason": "比較短中期頻率差，挑選近期轉強號碼。",
            },
            {
                "algorithm_id": "balanced_profile",
                "name": "均衡組合",
                "numbers": balanced_nums,
                "reason": "選擇中頻號碼，維持奇偶與高低區間平衡。",
            },
            {
                "algorithm_id": "ensemble_weighted",
                "name": "加權綜合",
                "numbers": ensemble_nums,
                "reason": "融合熱度、遺漏、趨勢三類分數的加權結果。",
            },
        ],
        "final_consensus": {
            "numbers": final,
            "reason": "綜合五種算法投票次數最高的 6 個號碼。",
        },
    }
