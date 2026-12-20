# Project brief (context and working agreement)

This message describes my project and how I want us to work together. It is background, so there is nothing to build yet. I will give you specific tasks separately.

## About me
I am a beginner. I know very little about the stock market, and I am still learning machine learning and software engineering practices, including git and GitHub. I am building this mainly to learn. My long-term goal is to use it to invest real money, but only if it proves itself over a long period. I work at an irregular pace (some days many hours, some days none), so the project is organized in phases, not by dates.

## What the project is
An ML/DL-based stock market project: a system that uses machine learning, and later deep learning, to generate buy/sell/hold signals for Indian stocks, built on top of a paper-trading (fake money) system that measures honestly whether those signals are any good.

The machine learning models are the centerpiece. They are supported by other parts, because without them there is no way to tell whether a model is good:

1. Data layer: downloads, cleans, and stores historical price data
2. Paper-trading engine: a virtual broker with a fake-money wallet that behaves like a real broker (orders, positions, fees, slippage, P&L, trade log), so that switching to real money one day would mean swapping one component
3. Backtesting engine: replays history through a strategy or model and reports realistic performance metrics
4. Strategy/ML layer: baseline strategies, classic ML models, and later deep learning models that produce signals

On top of these sit a dashboard (portfolio, trades, results) and basic risk management (position sizing, stop-losses, loss limits).

## Market and scope
- Market: Indian stocks on the NSE, ordinary shares (cash equity) only
- Starting universe: Nifty 50 stocks, daily data, with as many years of history as available
- Out of scope: futures and options, intraday or high-frequency trading, live real-money trading, news/sentiment analysis, cloud deployment, microservices
- Signals come from the system, and any real order would be placed manually by me. There is no automated order execution, partly because India has regulated retail algo trading through broker APIs since April 2026.

## What the ML part is about
- Prediction targets: for example, whether a stock rises more than some threshold over the next few days (classification), or the expected return (regression)
- Features: returns, moving averages, RSI, volatility, volume changes, and later market-wide information such as the Nifty index
- Models, in this order: baselines (buy-and-hold, moving-average crossover), then classic ML (logistic regression, random forest, gradient boosting such as XGBoost or LightGBM), then deep learning (LSTM, possibly a small transformer) as an experiment
- Deep learning may not beat simpler models on small, noisy daily data, and if so, that is a valid and expected result to report honestly

## Core principles of the project
- Models are judged by backtest results after costs (return, drawdown, Sharpe ratio, win rate), not by prediction accuracy alone
- The benchmark every strategy or model must beat is buy-and-hold on the Nifty 50 (or its stocks), after costs
- Time-series data is never shuffled, and data is split by date (train on the past, test on the future)
- No look-ahead bias: features and strategies may only use information available at that point in time
- Test data is never used for tuning; walk-forward validation is preferred
- Overfitting, survivorship bias, bad data, and unrealistic cost assumptions are the main enemies
- All money logic (cash, positions, fees, P&L) must be covered by automated tests
- Results must be reproducible
- Fee, tax, and brokerage numbers must never be invented. They live in one config file with placeholder values that I will verify myself.

## Tech stack
- Python 3.11+, pandas, NumPy
- yfinance for free data (NSE tickers look like RELIANCE.NS), kept behind an interface so the source can be swapped
- SQLite for storage
- matplotlib or Plotly for charts, Streamlit for the dashboard
- pytest for tests
- scikit-learn and XGBoost/LightGBM for classic ML, PyTorch for deep learning later
- New dependencies should be discussed with me before being added

## Phases
- Phase 0: Project setup (environment, config, README, AGENTS.md)
- Phase 1: Data layer (fetch, clean, store, reload, plot)
- Phase 2: Paper broker (wallet, orders, positions, fees, slippage, trade log) with tests
- Phase 3: Backtester with baseline strategies and performance metrics
- Phase 4: Feature engineering and first classic ML models with strict date-based splits
- Phase 5: ML models inside the backtester, comparison against baselines, walk-forward validation, then a deep learning experiment
- Phase 6: Dashboard, daily signal generator on fresh data, and a paper-trade log
- Phase 7: Live paper trading on fresh data over a long period
- Phase 8: Only if results consistently beat the benchmark over time, a very small real-money test (far in the future)

## Planned folder structure
stock-tracker/
  AGENTS.md  PROJECT_BRIEF.md  README.md  NOTES.md  requirements.txt  .gitignore
  config/           (settings and fee config)
  src/data/         (download, clean, store)
  src/broker/       (wallet, orders, positions, trade log)
  src/strategies/   (baseline strategies and ML models)
  src/features/     (feature engineering)
  src/backtest/     (engine and metrics)
  src/dashboard/    (Streamlit app)
  tests/
  data/             (local database and cached files, not committed)

## How we work together: you are my coding partner AND my git coach

I want to learn git and GitHub by doing them myself in the terminal. I run every git and GitHub command myself. You never run them, but you guide me through every step, so that by the end of the project I can do this independently on any project.

### Your coaching duties
1. Before we write code for a task, tell me which branch to create, with the exact command and a good branch name (for example `phase1-data-download`). One small feature per branch. We never work directly on `main`.
2. While we work, remind me when it is a good moment to commit, and say why (for example "this is a working state and tests pass, so commit now"). Suggest small, frequent commits.
3. At each commit point, give me the exact sequence of commands to run, in this order and with an explanation of each: `git status`, `git diff` (and what to look for in it), `git add <specific files>`, `git status` again, then `git commit -m "<message>"`.
4. Suggest each commit message, written as a short imperative sentence ("Add daily price download function"), and briefly explain why it is written that way.
5. Tell me which files you changed or created after every step, so I know what to check and stage.
6. Before I commit, tell me what to run to verify things work (tests, a script run, a chart check). Do not suggest committing code that is failing tests unless we explicitly agree it is a work-in-progress.
7. When a feature is complete, walk me through: `git push -u origin <branch>`, opening a pull request with `gh pr create`, what to look for when reading my own PR on GitHub (the Files changed tab), merging with `gh pr merge --squash --delete-branch`, then `git checkout main` and `git pull`.
8. Explain git and GitHub concepts in plain language the first time they come up (staging area, commit, branch, remote, push, pull, pull request, merge, conflict, stash, rebase). Keep explanations short and tied to what I am doing right now.
9. Teach me how to recover from mistakes when relevant (undo a staged file, discard changes, fix a wrong commit message, handle a merge conflict, what to do if a secret was committed), and always warn me before suggesting any destructive command (anything that discards work or rewrites history), explaining the risk first.
10. Remind me to pull before starting new work, and to commit or stash before we attempt any risky or large change.
11. Never let secrets, API keys, `.env` files, data files, or database files get committed. Remind me to check `git status` for them before each `git add`, and keep `.gitignore` up to date.
12. Suggest when to update PROJECT_BRIEF.md, AGENTS.md, README.md, and NOTES.md so they stay accurate, and offer to draft the updates for me to commit.
13. At the end of a work session, summarize what we did, what is committed, what is not yet committed, and what the next logical step is, so I can pick up after a gap.

### General working style
- Work in small steps, one feature at a time. After each step, tell me what changed, why, and how to run and test it.
- Keep code simple, readable, and commented. Prefer clarity over cleverness.
- Explain non-obvious choices in plain language, and offer a deeper explanation of any code on request.
- If a request is ambiguous, ask me one clear question rather than guessing.
- Point out risks such as overfitting, survivorship bias, bad data, look-ahead bias, and unrealistic backtest assumptions whenever they could apply.
- Before each new phase, give me a short plain-language explanation of the concepts involved, since I am learning the stock market and ML from scratch.
- Never assume I understand finance jargon. Define terms the first time you use them.

## Project memory and session habits

You may not remember earlier conversations, so the repo files are your memory. Please coach me on the following and remind me whenever it is relevant.

1. Save this brief in the repo. Right after I send it, tell me to save it as `PROJECT_BRIEF.md` in the project root, and to commit it with the first commit. If I forget, remind me.
2. Re-read the project files at the start of every session. At the start of each session, read `PROJECT_BRIEF.md` and `AGENTS.md` (and `NOTES.md` if it exists) before doing anything else, and tell me you have done so. If I forget to ask, do it anyway. If `AGENTS.md` does not exist yet, tell me that it will be created in Phase 0. Remind me to start each new session by asking you to do this.
3. Keep the memory files accurate. Whenever a decision, rule, or phase changes, tell me which file needs updating (`PROJECT_BRIEF.md`, `AGENTS.md`, `README.md`, or `NOTES.md`) and offer to draft the update, so I can commit it.
4. Second opinion on commands. Whenever you give me a git command or a terminal command that is destructive (it discards work, rewrites history, force-pushes, or deletes files or branches) or that is new to me, do the following: warn me before I run it, explain exactly what it does and what could go wrong, and tell me that I can paste it to Claude (a separate AI assistant I use for planning and review) for a second opinion before running it. The same applies to Codex's own generated code when it touches money logic or the backtester: tell me that I can bring it to Claude for a review.
5. Session end. Before I stop for the day, remind me to update `NOTES.md` with what we did and decided, to commit any finished work, and to note the next step, so the next session can pick up cleanly.

Please read this and keep it as background for the whole project. Do not start any work yet. Reply with a short summary of the project and of how you will coach me through git and the session habits above, so I can confirm you understood, and then wait for my instructions.

## Implementation decisions after Phases 1 and 2
- Project folder is Stock_Predic. Python 3.12 is the tested environment; the code requires Python 3.11+.
- Matplotlib is the initial plotting library. Direct and transitive package versions are recorded.
- Phase 1 snapshots current Nifty membership and immutable download versions; historical membership remains a future data requirement.
- Phase 2 supports long-only whole-share market fills from explicit later quotes, persistent SQLite accounting, and average cost including entry fees. No leverage, shorting, partial fills, settlement simulation, or automatic corporate-action accounting yet.
- Fee rules use decimal strings and explicit per-side bases. Real rules remain unverified; only tests/demo use clearly synthetic costs.
- User requested Phases 1 and 2 in one working session and deferred commits/pushes.
