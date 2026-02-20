from backend.core.combinatorics import banker_entry_lines, multiple_entry_lines
from backend.core.rules import PARTIAL_STAKE, UNIT_STAKE


def build_full_chance_table() -> dict:
    multiple_rows = []
    for selection_count in range(7, 50):
        line_count = multiple_entry_lines(selection_count)
        multiple_rows.append(
            {
                "selection_count": selection_count,
                "line_count": line_count,
                "unit_cost": line_count * UNIT_STAKE,
                "partial_cost": line_count * PARTIAL_STAKE,
            }
        )

    banker_rows = {}
    for banker_count in range(1, 6):
        rows = []
        min_leg = 6 - banker_count
        max_leg = 49 - banker_count
        for leg_count in range(min_leg, max_leg + 1):
            line_count = banker_entry_lines(banker_count, leg_count)
            rows.append(
                {
                    "banker_count": banker_count,
                    "leg_count": leg_count,
                    "line_count": line_count,
                    "unit_cost": line_count * UNIT_STAKE,
                    "partial_cost": line_count * PARTIAL_STAKE,
                }
            )
        banker_rows[str(banker_count)] = rows

    return {
        "multiple": multiple_rows,
        "banker": banker_rows,
        "unit_stake": UNIT_STAKE,
        "partial_stake": PARTIAL_STAKE,
    }


def calculate_chance_table_row(
    entry_type: str,
    selection_count: int | None = None,
    banker_count: int | None = None,
    leg_count: int | None = None,
) -> dict:
    if entry_type == "single":
        return {"line_count": 1, "unit_cost": UNIT_STAKE, "partial_cost": None}

    if entry_type == "multiple":
        if selection_count is None or selection_count < 7 or selection_count > 49:
            raise ValueError("selection_count must be between 7 and 49 for multiple.")
        line_count = multiple_entry_lines(selection_count)
        return {
            "line_count": line_count,
            "unit_cost": line_count * UNIT_STAKE,
            "partial_cost": line_count * PARTIAL_STAKE,
        }

    if entry_type == "banker":
        if banker_count is None or leg_count is None:
            raise ValueError("banker_count and leg_count are required for banker.")
        if banker_count < 1 or banker_count > 5:
            raise ValueError("banker_count must be 1 to 5.")
        min_leg = 6 - banker_count
        max_leg = 49 - banker_count
        if leg_count < min_leg or leg_count > max_leg:
            raise ValueError(
                f"leg_count must be between {min_leg} and {max_leg} for {banker_count} bankers."
            )
        line_count = banker_entry_lines(banker_count, leg_count)
        return {
            "line_count": line_count,
            "unit_cost": line_count * UNIT_STAKE,
            "partial_cost": line_count * PARTIAL_STAKE,
        }

    raise ValueError("Unsupported entry type.")
