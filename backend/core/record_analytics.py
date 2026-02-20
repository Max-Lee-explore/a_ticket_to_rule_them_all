from collections import Counter
from statistics import mean


def _parse_ratio(value: str) -> tuple[int, int] | None:
    if not value or "/" not in value:
        return None
    parts = [p.strip() for p in value.split("/")]
    if len(parts) != 2:
        return None
    if not parts[0].isdigit() or not parts[1].isdigit():
        return None
    return int(parts[0]), int(parts[1])


def _parse_optional_int(value: str) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def analyze_records(records: list[dict]) -> dict:
    if not records:
        return {
            "record_count": 0,
            "extra_frequency": {},
            "from_last_number_frequency": {},
            "low_high_distribution": {},
            "odd_even_distribution": {},
            "zone_bucket_totals": {},
            "zone_bucket_averages": {},
            "sum_stats": {},
            "average_stats": {},
            "consistency": {},
        }

    extra_counter = Counter()
    from_last_counter = Counter()
    low_high_counter = Counter()
    odd_even_counter = Counter()

    zone_keys = ["range_1_10", "range_11_20", "range_21_30", "range_31_40", "range_41_50"]
    zone_totals = {k: 0 for k in zone_keys}
    zone_valid_rows = 0

    sums = []
    avgs = []
    consistent_zone_rows = 0
    consistent_low_high_rows = 0
    consistent_odd_even_rows = 0

    for r in records:
        extra = r.get("extra")
        if isinstance(extra, int) and 1 <= extra <= 49:
            extra_counter[str(extra)] += 1

        from_last = r.get("from_last", "")
        if isinstance(from_last, str) and from_last:
            for part in from_last.replace(" ", "").split(","):
                if part.isdigit():
                    n = int(part)
                    if 1 <= n <= 49:
                        from_last_counter[str(n)] += 1

        low_high = r.get("low_high", "")
        if isinstance(low_high, str) and low_high:
            low_high_counter[low_high] += 1

        odd_even = r.get("odd_even", "")
        if isinstance(odd_even, str) and odd_even:
            odd_even_counter[odd_even] += 1

        row_zone_total = 0
        zone_row_valid = True
        for key in zone_keys:
            val = _parse_optional_int(r.get(key, ""))
            if val is None:
                zone_row_valid = False
                continue
            zone_totals[key] += val
            row_zone_total += val
        if zone_row_valid:
            zone_valid_rows += 1
            if row_zone_total == 6:
                consistent_zone_rows += 1

        s = r.get("sum")
        if isinstance(s, int):
            sums.append(s)
        a = r.get("average")
        if isinstance(a, int):
            avgs.append(a)

        winning_numbers = r.get("winning_numbers", [])
        if isinstance(winning_numbers, list) and len(winning_numbers) == 6:
            low_count = sum(1 for n in winning_numbers if 1 <= n <= 24)
            high_count = 6 - low_count
            ratio = _parse_ratio(low_high if isinstance(low_high, str) else "")
            if ratio and ratio == (low_count, high_count):
                consistent_low_high_rows += 1

            odd_count = sum(1 for n in winning_numbers if n % 2 == 1)
            even_count = 6 - odd_count
            ratio2 = _parse_ratio(odd_even if isinstance(odd_even, str) else "")
            if ratio2 and ratio2 == (odd_count, even_count):
                consistent_odd_even_rows += 1

    record_count = len(records)
    zone_averages = {
        k: round(v / zone_valid_rows, 6) if zone_valid_rows else 0.0 for k, v in zone_totals.items()
    }

    return {
        "record_count": record_count,
        "extra_frequency": dict(extra_counter),
        "from_last_number_frequency": dict(from_last_counter),
        "low_high_distribution": dict(low_high_counter),
        "odd_even_distribution": dict(odd_even_counter),
        "zone_bucket_totals": zone_totals,
        "zone_bucket_averages": zone_averages,
        "sum_stats": {
            "min": min(sums) if sums else None,
            "max": max(sums) if sums else None,
            "mean": round(mean(sums), 6) if sums else None,
            "count": len(sums),
        },
        "average_stats": {
            "min": min(avgs) if avgs else None,
            "max": max(avgs) if avgs else None,
            "mean": round(mean(avgs), 6) if avgs else None,
            "count": len(avgs),
        },
        "consistency": {
            "zone_sum_is_6_rows": consistent_zone_rows,
            "zone_valid_rows": zone_valid_rows,
            "low_high_matches_winning_rows": consistent_low_high_rows,
            "odd_even_matches_winning_rows": consistent_odd_even_rows,
        },
    }
