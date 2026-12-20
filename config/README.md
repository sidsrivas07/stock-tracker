# Configuration guide

settings.json controls data storage and default symbols. An empty symbols list requires `--symbols` or `--nifty50`. NSE symbols end in `.NS`. The initial cash balance is supplied explicitly when creating a paper account; it is not an investment recommendation.

costs.json is the single source of real fee assumptions. It is intentionally unverified and cannot start a broker account. Do not merely flip `verified` to true: fill every rule from verified sources first. This file contains no numerical Indian brokerage or tax assumptions.

## Cost rule schema

- `currency`: INR.
- `verified`: true only after review; `verified_on`: ISO date; `sources`: source URLs or document references.
- `effective_from` / `effective_until`: inclusive ISO dates when these assumptions apply. Execution dates use Asia/Kolkata.
- `rounding`: currently only ROUND_HALF_UP to INR 0.01 per fee component is supported. Confirm that this convention matches the intended model.
- `slippage_bps`: a nonnegative decimal string under 10000. A basis point is 1/100 of one percent. Slippage worsens the supplied reference price on buys and sells. This is a modelling assumption to document, not an official fee.
- `rules.BUY` / `rules.SELL`: ordered lists of rules. Each has a unique `name`, `basis`, decimal-string `value`, and optional decimal-string `cap`.
- `basis=turnover`: multiply price × quantity by the value (a rate fraction, not a percentage number).
- `basis=flat`: value is an INR charge per executed order.
- `basis=fees`: multiply the sum of earlier named `components` by the value. This can represent a tax on selected fee components.
- The cap limits a component before rounding. Zero must be an explicitly verified zero. Remove inapplicable components only after checking their applicability.

The template deliberately leaves bases and values unknown. Include all applicable buy/sell charges. Income tax on an investor's overall gains is not automatically calculated by this order-fee model. Charges that depend on daily aggregation, settlement, or broker-specific rules beyond these bases require extending the model and tests first; do not approximate them silently.

The demo/test configurations are artificial arithmetic examples, kept outside real config. Production CLI loading rejects synthetic costs. Existing accounts reject reopening with changed starting cash or cost rules, to keep their ledger assumptions stable. Use a separate database for a separate experiment.
