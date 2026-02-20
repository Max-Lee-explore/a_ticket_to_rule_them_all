from itertools import combinations
from typing import List

from backend.core.combinatorics import banker_entry_lines, multiple_entry_lines

MIN_NUMBER = 1
MAX_NUMBER = 49
LINE_SIZE = 6
UNIT_STAKE = 10
PARTIAL_STAKE = 5
MAX_PREVIEW_LINES = 20


class RulesError(ValueError):
    """Raised when ticket input violates rule constraints."""


def normalize_numbers(numbers: List[int]) -> List[int]:
    unique_sorted = sorted(set(numbers))
    if len(unique_sorted) != len(numbers):
        raise RulesError("Numbers must be unique.")
    if any(n < MIN_NUMBER or n > MAX_NUMBER for n in unique_sorted):
        raise RulesError(f"Numbers must be between {MIN_NUMBER} and {MAX_NUMBER}.")
    return unique_sorted


def validate_stake(entry_type: str, stake_per_line: int) -> None:
    if stake_per_line == UNIT_STAKE:
        return
    if stake_per_line == PARTIAL_STAKE and entry_type in {"multiple", "banker"}:
        return
    raise RulesError("Invalid stake for entry type.")


def calculate_single(
    numbers: List[int], stake_per_line: int, consecutive_draws: int
) -> dict:
    normalized = normalize_numbers(numbers)
    if len(normalized) != LINE_SIZE:
        raise RulesError("Single entry requires exactly 6 numbers.")
    validate_stake("single", stake_per_line)
    if consecutive_draws < 1:
        raise RulesError("Consecutive draws must be >= 1.")

    lines = 1
    return {
        "entry_type": "single",
        "line_count": lines,
        "stake_per_line": stake_per_line,
        "consecutive_draws": consecutive_draws,
        "cost_per_draw": lines * stake_per_line,
        "total_cost": lines * stake_per_line * consecutive_draws,
        "preview_lines": [normalized],
    }


def calculate_multiple(
    numbers: List[int], stake_per_line: int, consecutive_draws: int
) -> dict:
    normalized = normalize_numbers(numbers)
    if len(normalized) < 7:
        raise RulesError("Multiple entry requires at least 7 numbers.")
    validate_stake("multiple", stake_per_line)
    if consecutive_draws < 1:
        raise RulesError("Consecutive draws must be >= 1.")

    lines = multiple_entry_lines(len(normalized))
    preview = [list(c) for c in combinations(normalized, LINE_SIZE)][:MAX_PREVIEW_LINES]

    return {
        "entry_type": "multiple",
        "line_count": lines,
        "stake_per_line": stake_per_line,
        "consecutive_draws": consecutive_draws,
        "cost_per_draw": lines * stake_per_line,
        "total_cost": lines * stake_per_line * consecutive_draws,
        "preview_lines": preview,
    }


def calculate_banker(
    bankers: List[int], legs: List[int], stake_per_line: int, consecutive_draws: int
) -> dict:
    norm_bankers = normalize_numbers(bankers)
    norm_legs = normalize_numbers(legs)

    if not 1 <= len(norm_bankers) <= 5:
        raise RulesError("Banker entry requires 1 to 5 bankers.")
    if set(norm_bankers) & set(norm_legs):
        raise RulesError("Bankers and legs cannot overlap.")
    if len(norm_legs) < (LINE_SIZE - len(norm_bankers)):
        raise RulesError("Not enough leg numbers to complete each line.")

    validate_stake("banker", stake_per_line)
    if consecutive_draws < 1:
        raise RulesError("Consecutive draws must be >= 1.")

    lines = banker_entry_lines(len(norm_bankers), len(norm_legs))
    leg_take = LINE_SIZE - len(norm_bankers)
    preview = [
        list(norm_bankers) + list(c)
        for c in combinations(norm_legs, leg_take)
    ][:MAX_PREVIEW_LINES]

    return {
        "entry_type": "banker",
        "line_count": lines,
        "stake_per_line": stake_per_line,
        "consecutive_draws": consecutive_draws,
        "cost_per_draw": lines * stake_per_line,
        "total_cost": lines * stake_per_line * consecutive_draws,
        "preview_lines": [sorted(line) for line in preview],
    }
