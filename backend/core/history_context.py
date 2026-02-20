import json
from pathlib import Path

from backend.core.analytics import (
    compute_frequency,
    compute_omission,
    compute_odd_even_distribution,
    compute_sum_distribution,
)
from backend.core.record_analytics import analyze_records


def _apply_draw_limit(records: list[dict], draw_limit: int | None) -> list[dict]:
    if draw_limit is None or draw_limit <= 0:
        return records
    return records[:draw_limit]


def build_lottolyzer_context(payload: dict, draw_limit: int | None = None) -> dict:
    # Payload records are newest-first (index 0 = most recent). We keep that order everywhere.
    all_records = payload.get("records", [])
    records = _apply_draw_limit(all_records, draw_limit)
    def _valid_draw(wn: list) -> list[int] | None:
        if not wn:
            return None
        valid = sorted(set(int(x) for x in wn if isinstance(x, (int, float)) and 1 <= int(x) <= 49))
        return valid if len(valid) == 6 else None

    draws = []
    valid_records = []
    for r in records:
        d = _valid_draw(r.get("winning_numbers", []) or [])
        if d is not None:
            draws.append(d)
            valid_records.append(r)

    freq = compute_frequency(draws) if draws else {}
    top_frequency = sorted(freq.items(), key=lambda x: x[1], reverse=True)[:10]
    dates = [r.get("date") for r in valid_records if isinstance(r.get("date"), str) and r.get("date")]
    date_range = {"earliest": min(dates) if dates else None, "latest": max(dates) if dates else None}

    return {
        "source": payload.get("source"),
        "pages_fetched": payload.get("pages_fetched"),
        "applied_draw_limit": draw_limit,
        "available_record_count": len(all_records),
        "record_count": len(draws),
        "recent_draws": draws,  # index 0 = newest draw
        "recent_records": [  # index 0 = newest, same order as recent_draws
            {
                "draw": r.get("draw"),
                "date": r.get("date"),
                "winning_numbers": r.get("winning_numbers", []),
                "extra": r.get("extra"),
            }
            for r in valid_records
        ],
        "date_range": date_range,
        "top_frequency": top_frequency,
        "omission_top10": compute_omission(draws, top_n=10).get("recommended", []) if draws else [],
        "odd_even_distribution": compute_odd_even_distribution(draws) if draws else [],
        "sum_distribution": compute_sum_distribution(draws) if draws else {"distribution": []},
        "record_level_summary": analyze_records(valid_records),
    }


def _history_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    return root / "data" / "history" / "lottolyzer_mark_six_history.json"


def load_default_lottolyzer_context(draw_limit: int | None = None) -> dict:
    history_path = _history_path()
    if not history_path.exists():
        raise FileNotFoundError(f"History file not found: {history_path}")
    payload = json.loads(history_path.read_text(encoding="utf-8"))
    return build_lottolyzer_context(payload, draw_limit=draw_limit)
