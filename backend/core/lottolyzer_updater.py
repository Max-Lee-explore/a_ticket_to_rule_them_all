from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib import request


BASE_URL = "https://en.lottolyzer.com/history/hong-kong/mark-six"


def _get_html(url: str) -> str:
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


def _clean_cell(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = unescape(text).replace("\xa0", " ").strip()
    return re.sub(r"\s+", " ", text)


def _parse_rows(html: str) -> list[dict]:
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", html, flags=re.S | re.I):
        cells_html = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.S | re.I)
        if not cells_html:
            continue
        cells = [_clean_cell(c) for c in cells_html]
        draw_id = cells[0] if cells else ""
        if not re.match(r"^\d{2}/\d{3}$", draw_id):
            continue

        winning = []
        if len(cells) > 2:
            for part in re.split(r"[, ]+", cells[2]):
                if part.isdigit():
                    n = int(part)
                    if 1 <= n <= 49:
                        winning.append(n)

        rows.append(
            {
                "draw": draw_id,
                "date": cells[1] if len(cells) > 1 else "",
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
        )
    return rows


def _draw_key(draw_id: str) -> tuple[int, int]:
    try:
        year, seq = draw_id.split("/")
        return int(year), int(seq)
    except Exception:
        return 0, 0


def auto_update_latest_lottolyzer(pages: int = 3) -> dict:
    root = Path(__file__).resolve().parents[2]
    history_path = root / "data" / "history" / "lottolyzer_mark_six_history.json"
    if history_path.exists():
        current = json.loads(history_path.read_text(encoding="utf-8"))
    else:
        current = {"source": BASE_URL, "records": []}

    existing_records = current.get("records", [])
    merged = {r.get("draw"): r for r in existing_records if r.get("draw")}

    fetched_rows = []
    for page in range(1, pages + 1):
        url = f"{BASE_URL}/page/{page}/per-page/50/summary-view"
        html = _get_html(url)
        rows = _parse_rows(html)
        fetched_rows.extend(rows)

    for row in fetched_rows:
        merged[row["draw"]] = row

    records = list(merged.values())
    records.sort(key=lambda r: _draw_key(r.get("draw", "")), reverse=True)  # newest first (index 0 = latest)

    updated_payload = {
        "source": BASE_URL,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "page_size": 50,
        "pages_fetched": current.get("pages_fetched", 0),
        "record_count": len(records),
        "records": records,
        "auto_update_pages": pages,
    }
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(updated_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "status": "ok",
        "updated_from_remote": True,
        "history_file": str(history_path),
        "fetched_pages": pages,
        "fetched_rows": len(fetched_rows),
        "total_records": len(records),
        "latest_draw": records[0]["draw"] if records else None,
    }
