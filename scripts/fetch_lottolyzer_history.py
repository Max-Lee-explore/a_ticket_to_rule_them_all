#!/usr/bin/env python3
"""
Fetch Mark Six history from Lottolyzer summary pages and save normalized JSON.
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib import request

BASE_URL = "https://en.lottolyzer.com/history/hong-kong/mark-six"


def get_html(url: str) -> str:
    req = request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
            )
        },
    )
    with request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", "ignore")


def parse_total_pages(html: str) -> int:
    matches = re.findall(r"\b\d+\s*/\s*(\d+)\s*<", html)
    if not matches:
        return 1
    return max(int(m) for m in matches)


def _clean_cell(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text).replace("\xa0", " ").strip()
    return re.sub(r"\s+", " ", text)


def parse_draw_rows(html: str) -> list[dict]:
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I):
        cells_html = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S | re.I)
        if not cells_html:
            continue
        cells = [_clean_cell(cell) for cell in cells_html]
        draw_id = cells[0] if cells else ""
        if not re.match(r"^\d{2}/\d{3}$", draw_id):
            continue
        if len(cells) < 5:
            continue

        winning = []
        if len(cells) > 2:
            for part in re.split(r"[, ]+", cells[2]):
                if part.isdigit():
                    n = int(part)
                    if 1 <= n <= 49:
                        winning.append(n)

        record = {
            "draw": draw_id,
            "date": cells[1],
            "winning_numbers": winning[:6],
            "extra": int(cells[3]) if len(cells) > 3 and cells[3].isdigit() else None,
            "from_last": cells[4] if len(cells) > 4 else "",
            "sum": int(cells[5]) if len(cells) > 5 and cells[5].isdigit() else None,
            "average": int(cells[6]) if len(cells) > 6 and cells[6].isdigit() else None,
            "low_high": cells[7] if len(cells) > 7 else "",
            "odd_even": cells[8] if len(cells) > 8 else "",
            "range_1_10": cells[9] if len(cells) > 9 else "",
            "range_11_20": cells[10] if len(cells) > 10 else "",
            "range_21_30": cells[11] if len(cells) > 11 else "",
            "range_31_40": cells[12] if len(cells) > 12 else "",
            "range_41_50": cells[13] if len(cells) > 13 else "",
        }
        rows.append(record)
    return rows


def fetch_all(per_page: int = 50, max_pages: int | None = None, sleep_sec: float = 0.2) -> dict:
    first_url = f"{BASE_URL}/page/1/per-page/{per_page}/summary-view"
    first_html = get_html(first_url)
    total_pages = parse_total_pages(first_html)
    if max_pages is not None:
        total_pages = min(total_pages, max_pages)

    all_rows: list[dict] = []
    for page in range(1, total_pages + 1):
        url = f"{BASE_URL}/page/{page}/per-page/{per_page}/summary-view"
        html = first_html if page == 1 else get_html(url)
        rows = parse_draw_rows(html)
        all_rows.extend(rows)
        time.sleep(sleep_sec)

    # de-duplicate by draw id while preserving first occurrence order
    unique = {}
    for row in all_rows:
        if row["draw"] not in unique:
            unique[row["draw"]] = row

    records = list(unique.values())
    return {
        "source": "https://en.lottolyzer.com/history/hong-kong/mark-six",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "page_size": per_page,
        "pages_fetched": total_pages,
        "record_count": len(records),
        "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch Lottolyzer Mark Six history.")
    parser.add_argument("--per-page", type=int, default=50)
    parser.add_argument("--max-pages", type=int, default=None)
    parser.add_argument("--sleep-sec", type=float, default=0.2)
    parser.add_argument(
        "--output",
        default="data/history/lottolyzer_mark_six_history.json",
        help="Output JSON path",
    )
    args = parser.parse_args()

    payload = fetch_all(
        per_page=args.per_page,
        max_pages=args.max_pages,
        sleep_sec=args.sleep_sec,
    )

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(
        json.dumps(
            {
                "output": str(output_path),
                "pages_fetched": payload["pages_fetched"],
                "record_count": payload["record_count"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
