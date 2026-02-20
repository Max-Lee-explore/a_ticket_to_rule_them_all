from collections import Counter
from dataclasses import dataclass
from typing import Iterable


@dataclass
class BacktestPoint:
    index: int
    predicted: list[int]
    actual: list[int]
    red_hits: int


def _sorted_unique_draw(draw: Iterable[int]) -> list[int]:
    return sorted(set(int(n) for n in draw))


def _pick_frequency(history: list[list[int]], top_n: int = 6) -> list[int]:
    counter = Counter()
    for d in history:
        counter.update(d)
    return sorted([n for n, _ in counter.most_common(top_n)])


def _pick_omission(history: list[list[int]], top_n: int = 6, max_number: int = 49) -> list[int]:
    last_seen = {n: None for n in range(1, max_number + 1)}
    for idx, draw in enumerate(history):
        for n in draw:
            last_seen[n] = idx

    current_idx = len(history) - 1
    omission_scores = []
    for n in range(1, max_number + 1):
        seen_idx = last_seen[n]
        omission = (current_idx - seen_idx) if seen_idx is not None else len(history) + 1
        omission_scores.append((n, omission))

    omission_scores.sort(key=lambda x: (-x[1], x[0]))
    return sorted([n for n, _ in omission_scores[:top_n]])


def backtest(
    draws: list[list[int]],
    strategy: str,
    lookback_window: int = 30,
) -> dict:
    """
    Backtest strategy on draws. Expects draws ordered newest-first (index 0 = most recent).
    Each round: use the lookback_window draws that are OLDER than draw i as history,
    predict draw i (the "next" draw in chronological past). No look-ahead.
    """
    normalized_draws = [_sorted_unique_draw(d) for d in draws]
    if len(normalized_draws) <= lookback_window:
        return {"points": [], "avg_red_hits": 0.0, "rounds": 0}

    points: list[BacktestPoint] = []
    # Data is newest-first: index 0 = most recent. To predict draw i we use draws[i+1 : i+1+lookback] (older) as history.
    for i in range(0, len(normalized_draws) - lookback_window):
        history = normalized_draws[i + 1 : i + 1 + lookback_window]
        actual = normalized_draws[i]

        if strategy == "frequency":
            predicted = _pick_frequency(history)
        elif strategy == "omission":
            predicted = _pick_omission(history)
        else:
            raise ValueError("Unsupported strategy.")

        hits = len(set(predicted) & set(actual))
        points.append(
            BacktestPoint(index=i, predicted=predicted, actual=actual, red_hits=hits)
        )

    avg_hits = sum(p.red_hits for p in points) / len(points) if points else 0.0
    return {
        "points": [p.__dict__ for p in points],
        "avg_red_hits": round(avg_hits, 4),
        "rounds": len(points),
    }
