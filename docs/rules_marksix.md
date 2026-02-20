# Hong Kong Mark Six Rule Notes (Paraphrased)

This document summarizes official Mark Six mechanics in paraphrased form for implementation purposes.

## Number Selection Basics

- Standard line selection uses 6 distinct numbers.
- Number pool range is `1` to `49`.

## Entry Types

- **Single Entry**
  - Choose exactly 6 distinct numbers.

- **Multiple Entry**
  - Choose 7 or more distinct numbers.
  - System expands the selected set into all unique 6-number combinations.
  - Total generated lines is combinatorial: `C(n, 6)` where `n` is count of selected numbers.

- **Banker Entry**
  - Choose 1 to 5 numbers as bankers.
  - Choose additional numbers as legs.
  - Each generated line must include all bankers; remaining slots are filled from leg numbers.
  - Total generated lines: `C(leg_count, 6 - banker_count)`.

- **Random / Quick Pick**
  - Computer-generated selections are available through supported channels.

## Stake and Partial Unit

- Unit stake per Mark Six entry is HKD `10`.
- For Multiple and Banker entries, partial unit stake HKD `5` is available.
- If partial unit is used, any prize payout is proportional to stake fraction relative to full unit.

## Consecutive Draws

- Same-number entries can be submitted for multiple consecutive draws.
- Package options include 5, 10, 20, and 30 draws on certain channels.
- Interactive channels may support a user-selected range (commonly 5 to 30 draws).
- Standing-instruction style repeated entries are supported for betting account users, with account balance requirements.

## Implementation Constraints in This Project

- Ticket validation will enforce number uniqueness and range boundaries.
- Ticket expansion math must match combinatorial line counts.
- Total ticket cost formula:
  - `total_cost = generated_lines * stake_per_line * consecutive_draws`
- Allowed stake values in toolkit:
  - `10` for all entry types
  - `5` additionally for Multiple and Banker

## Source References

- Types of Entry: HKJC Betting Info Mark Six page.
- Multiple / Banker Entry Chance Table: HKJC Betting Info Mark Six page.
- Multiple Consecutive Draws: HKJC Betting Info Mark Six page.
