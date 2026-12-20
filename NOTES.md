# Session notes

## Completed implementation: Phases 0, 1, and 2
- Project root is this repository. Avoid recording machine-specific absolute paths in tracked notes.
- The user requested Phases 1 and 2 together. Work was carried out on the existing `phase0-setup` branch.
- Commit `dbd2d10` (`Build price data and paper broker`) is pushed to GitHub.
- Pull request #1, `Build price data and paper broker`, is open from `phase0-setup` to `main`. GitHub reports it is mergeable. It has not been merged. The public repository default branch is `main`.
- The user runs all Git and GitHub commands. Current notes update needs committing and pushing by the user to update the open pull request.
- Python 3.12 virtual environment contains pandas, NumPy, yfinance, matplotlib, and pytest. Direct pins and full environment snapshot are saved.
- Phase 1 includes the provider interface, Yahoo adapter, strict daily-bar validation, SQLite latest prices and immutable ingest snapshots, charts, current Nifty 50 membership snapshots, batch CLI, and download reports. Invalid raw responses and diagnostics are kept under ignored `data/rejected/`.
- Phase 2 includes decimal INR wallet accounting, whole-share long-only market fills, configurable itemized fees/caps/slippage, cost basis, realized and unrealized P&L, atomic SQLite persistence, idempotent order IDs, rejected-order logging, a broker interface and CLI, and an offline synthetic demo.
- Cost config uses unknown placeholders and explicit per-side rules. The broker CLI rejects unverified assumptions. No Indian fee or tax values were invented.
- `.gitignore` ignores only the root `data/` directory so `src/data/` remains trackable.

## Verification
- Latest full local test run before this notes cleanup passed 62 tests in 9.11 seconds on Python 3.12. One pytest cache warning appeared because the sandbox blocked writing `.pytest_cache`.
- Setup check passed. `pip check` found no broken requirements.
- Synthetic demo arithmetic ended at INR 10095.90 from INR 10000. It is not a strategy result.
- RELIANCE download, reload, and chart passed for 21 rows. The chart was visually inspected.
- Current official Nifty membership fetch returned 50 symbols.
- Maximum-history download accepted 34 symbols and rejected 16 histories for invalid provider price/range data. The ignored local database had 174887 rows across 34 symbols, from 1996-01-01 through 2026-12-18. The rejected responses were kept for inspection.
- Rejected symbols were ADANIENT, CIPLA, DRREDDY, EICHERMOT, HDFCBANK, HINDALCO, HINDUNILVR, INFY, ITC, M&M, ONGC, SBIN, SUNPHARMA, TATACONSUM, TITAN, and TMPV, all with `.NS` suffix.

## Limits and next steps
1. This notes cleanup must be reviewed, committed, and pushed by the user. Then confirm it appears in the open PR.
2. Resolve rejected Yahoo histories with a documented quality policy or another source before researching all 50 stocks. A complete clean 50-stock dataset is not available.
3. Verify real cost rules and effective dates before regular paper-broker use.
4. Before Phase 3, define corporate-action handling, historical index membership, a dividend-aware benchmark, and next-session execution. Current broker does not handle corporate actions, settlement, partial fills, leverage, or shorting.
5. Phase 3 backtester and baseline strategies have not started.

At the next session, read PROJECT_BRIEF.md, AGENTS.md, and NOTES.md. Record verification outcomes, actual commit and PR status, decisions, and the next task here before stopping.
