# Session notes

## Completed implementation: Phases 0, 1, and 2
- Root: /Users/sid_sri04/Documents/Projects/Stock_Predic.
- Read PROJECT_BRIEF.md, AGENTS.md, and prior NOTES.md before work.
- User requested both phases without further pauses and deferred commits/pushes. Existing branch observed: phase0-setup. No git/gh commands or repository mutations were performed by the assistant. User must verify commit status; changes from this session remain uncommitted by the assistant.
- Existing Python 3.12 virtual environment now has pandas, NumPy, yfinance, matplotlib, and pytest from the agreed stack. Direct pins and complete environment snapshot are saved.
- Phase 1: provider interface, Yahoo adapter, strict daily-bar validation, SQLite latest prices plus immutable ingest snapshots, saved charts, current Nifty 50 membership snapshots, batch CLI and download reports. Invalid raw responses and diagnostics are kept separately under ignored data/rejected/.
- Phase 2: decimal INR wallet, whole-share long-only market fills, configurable itemized fees/caps/slippage, cost basis, realized/unrealized P&L, SQLite atomic persistence, idempotent order IDs, rejected-order logging, broker interface, CLI, and offline synthetic demo.
- Cost config uses null placeholders with explicit per-side rules. Real broker CLI correctly refuses unverified assumptions. No Indian fee/tax rates were invented.
- Fixed .gitignore to ignore only root /data/, keeping src/data visible for staging.

## Verification
- Final test run: 62 passed in 9.11 seconds on Python 3.12.
- Offline tests cover validation, provider options, storage/versioning, chart output, universe schema, money rounding, buy/sell accounting, partial-sale remainder, loss, fee caps/tax bases, overspending/overselling, malformed inputs, timestamps, missing marks, restart, duplicate IDs/concurrent submissions, and transaction rollback.
- Setup checker passes on the project environment. pip check reports no broken requirements.
- Synthetic demo returns final cash INR 10095.90 from INR 10000 after its artificial round trip; this is an arithmetic example, not a strategy result.
- Real short-window RELIANCE download/reload/chart passed (21 rows).
- Official current membership fetch returned 50 symbols.
- Full maximum-history run accepted 34 symbols and rejected 16 histories with invalid provider prices/ranges. Database currently has 34 symbols and 174887 rows, from 1996-01-01 through 2026-12-18. No invalid rows were silently altered or discarded into a tradable dataset.
- Rejected symbols: ADANIENT, CIPLA, DRREDDY, EICHERMOT, HDFCBANK, HINDALCO, HINDUNILVR, INFY, ITC, M&M, ONGC, SBIN, SUNPHARMA, TATACONSUM, TITAN, TMPV (all .NS).
- Inspected the RELIANCE chart visually; axis labels, dates and both price series render correctly.

## Limits and next steps
1. Review the tests/demo and money implementation; Claude can provide a second opinion. User will handle commits/pushes later.
2. Resolve rejected provider histories with a documented data-quality policy or alternate source before using all 50 stocks in research. Raw responses/errors are preserved for inspection. A full clean 50-stock dataset is NOT ready.
3. Verify cost rules and date applicability. Production-style paper runs remain blocked until this is done; synthetic demo remains available.
4. Before Phase 3, define corporate-action handling, historical membership, dividend-aware benchmark, and next-session execution. Current broker does not handle corporate actions, settlement, partial fills, leverage, or shorting.
5. Phase 3 (not started): backtester and baseline strategies. Resume one-feature-per-branch coaching for future work.

Read these memory files at the next session. Update notes with user decisions, verification outcomes, and actual commit status before stopping.
