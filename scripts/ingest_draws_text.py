#!/usr/bin/env python3
"""
Convert line-based Mark Six draw text into JSON and derived metrics.

Input format (one draw per line):
1,2,3,4,5,6
7,8,9,10,11,12
"""

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.core.analytics import (
    compute_frequency,
    compute_odd_even_distribution,
    compute_omission,
    compute_sum_distribution,
    parse_draws_text,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest draw text and emit JSON artifacts.")
    parser.add_argument("--input", required=True, help="Path to draw text file")
    parser.add_argument(
        "--history-output",
        default="data/history/draws.json",
        help="Output JSON path for parsed draws",
    )
    parser.add_argument(
        "--derived-output",
        default="data/derived/summary.json",
        help="Output JSON path for derived metrics",
    )
    args = parser.parse_args()

    input_path = Path(args.input)
    text = input_path.read_text(encoding="utf-8")
    parsed = parse_draws_text(text)
    draws = parsed["draws"]

    history_output = Path(args.history_output)
    history_output.parent.mkdir(parents=True, exist_ok=True)
    history_output.write_text(json.dumps({"draws": draws}, indent=2), encoding="utf-8")

    derived = {
        "frequency": compute_frequency(draws),
        "omission": compute_omission(draws),
        "odd_even": compute_odd_even_distribution(draws),
        "sum_distribution": compute_sum_distribution(draws),
    }
    derived_output = Path(args.derived_output)
    derived_output.parent.mkdir(parents=True, exist_ok=True)
    derived_output.write_text(json.dumps(derived, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "input": str(input_path),
                "parsed_count": parsed["parsed_count"],
                "skipped_count": parsed["skipped_count"],
                "history_output": str(history_output),
                "derived_output": str(derived_output),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
