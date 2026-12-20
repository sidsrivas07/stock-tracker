# Working agreement

Read PROJECT_BRIEF.md, AGENTS.md, and NOTES.md at the start of every session and tell the user you have done so. The brief is the full project specification.

## Collaboration
- The user runs every git and GitHub command. Never run git or gh, or perform equivalent repository mutations through tools.
- Before coding, give an exact branch command and explain the branch. Never work on main. One small feature per branch; remind the user to pull before new work and commit or stash before risky changes.
- Explain new concepts plainly. Work in small steps and report files changed, purpose, and verification after each step.
- Discuss new dependencies before adding them.
- For commits, provide in order: git status, git diff, git add with specific paths, git status, git commit with a short imperative message. Explain each command and what to inspect. Verify before suggesting a commit.
- Remind the user to inspect for secrets, .env files, databases, and market data before staging. Ignore rules do not protect already tracked files.
- When complete, coach push, gh pr create, review of Files changed, squash merge and branch deletion, checkout main, and pull. Explain new commands and risks before use. Offer Claude as a second opinion on unfamiliar or destructive commands and on money/backtester code.
- Update memory files when decisions change. End sessions with completed work, verified commit status or explicit uncertainty, pending work, and next steps in NOTES.md.

## Engineering
- NSE cash equities, daily data, paper trading only. Follow the phases in PROJECT_BRIEF.md.
- Keep code simple. Put data providers behind an interface. Use SQLite for local storage.
- Never invent fees or tax rates. config/costs.json is the single source for cost assumptions. Null means unknown, never zero. Future simulations must reject unverified or incomplete costs.
- Cover all money logic with automated tests. The Phase 2 broker exists; the backtester is not implemented. Synthetic test costs must never be presented as Indian rates.
- Split data by date, never shuffle time series, prevent future information from entering features, and keep test data out of tuning.
- Evaluate after costs against buy-and-hold. Document survivorship bias (using today's surviving stocks for past periods), data quality, and execution assumptions.
- Record data versions, settings, seeds, dependency versions, and date ranges when experiments are implemented.

## Current session exception
The user explicitly requested Phases 1 and 2 together without waiting for further instructions, deferring commits/pushes. Work remained on the existing phase0-setup branch. Resume the usual feature-branch coaching for later work.
