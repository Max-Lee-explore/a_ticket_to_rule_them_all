# Modeling Assumptions and Guardrails

## Statistical Baselines

- Mark Six red-ball modeling assumes 6 numbers are drawn without replacement from 1..49.
- Expected hit distribution uses hypergeometric probability:
  - `P(k hits) = C(6,k) * C(43, 6-k) / C(49,6)`
- Expected hit count for a 6-number line is:
  - `E[hits] = 6 * (6/49)`

## Strategy Evaluation

- Backtests use rolling historical windows and only past data before each target draw.
- No look-ahead leakage is allowed.
- Current baseline strategies are:
  - `frequency`: most frequent numbers in the lookback window
  - `omission`: longest-missing numbers in the lookback window

## Rule and Cost Fidelity

- Single line: exactly 6 numbers.
- Multiple line count: `C(n,6)` for `n >= 7`.
- Banker line count: `C(legs, 6-bankers)` for bankers in 1..5.
- Cost formula:
  - `line_count * stake_per_line * consecutive_draws`
- Partial stake HKD 5 is accepted only for Multiple/Banker calculations in this project model.

## AI Layer Constraints

- AI output is explanatory, not predictive certainty.
- AI should only comment on computed metrics and strategy trade-offs.
- Deterministic winning claims are disallowed.
