#!/usr/bin/env python3
"""
Build derived analytics JSON from fetched Lottolyzer Mark Six history.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.analytics import (  # noqa: E402
    compute_frequency,
    compute_hit_baseline,
    compute_odd_even_distribution,
    compute_omission,
    compute_sum_distribution,
)
from backend.core.record_analytics import analyze_records  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Build related analytics from history JSON.")
    parser.add_argument(
        "--input",
        default="data/history/lottolyzer_mark_six_history.json",
        help="Fetched history JSON",
    )
    parser.add_argument(
        "--output",
        default="data/derived/lottolyzer_related_data.json",
        help="Derived analytics JSON",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    records = payload.get("records", [])
    draws = [r.get("winning_numbers", []) for r in records if len(r.get("winning_numbers", [])) == 6]

    derived = {
        "source_file": str(input_path),
        "draw_count": len(draws),
        "record_level_summary": analyze_records(records),
        "frequency": compute_frequency(draws),
        "omission": compute_omission(draws),
        "odd_even_distribution": compute_odd_even_distribution(draws),
        "sum_distribution": compute_sum_distribution(draws),
        "hit_baseline": compute_hit_baseline(6),
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(derived, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "input": str(input_path),
                "output": str(output_path),
                "draw_count": derived["draw_count"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
