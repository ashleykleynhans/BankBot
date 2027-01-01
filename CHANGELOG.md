# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.7.5] - 2027-01-01

### Changed

- Bumped Python and frontend dependencies to their latest versions within the
  3-day cooldown window
- Workflow lockfile verification now runs before all other CI jobs

## [0.7.4] - 2026-12-28

### Fixed

- Analytics now scopes monthly Investec statements to transaction dates and
  excludes internal transfers and savings from spending and income totals

## [0.7.3] - 2026-12-28

### Changed

- Migrated frontend components to Svelte 5 runes and event attributes,
  removing all deprecation warnings from the frontend build

## [0.7.2] - 2026-12-28

### Changed

- Bumped Python and frontend dependencies to their latest versions within the
  3-day cooldown window

## [0.7.1] - 2026-12-23

### Changed

- Added GitHub Actions workflow dependency lockfile verification and pinned
  workflow actions to their latest versions
- Bumped Python and frontend dependencies to their latest versions within the
  3-day cooldown window

## [0.7.0] - 2026-12-21

### Changed

- Sidebar footer now shows the configured LLM model name instead of a
  hardcoded LM Studio label
- Recurring payments table now includes a legend explaining the up and down
  arrows
- Forecast page now defaults to all accounts with an account selector, so the
  committed monthly totals match the recurring payments table
- Bumped Python and frontend dependencies to their latest versions within the
  3-day cooldown window

### Fixed

- Projected daily balances now decrease between income events: salary payments
  with month-specific descriptions are detected as monthly recurring income,
  internal transfers are excluded from consolidated daily burn while single
  account forecasts include regular transfers, and salary-day card repayments
  are excluded from the daily spending average
- Forecast balance selection now respects Investec `postedOrder` for same-day
  transactions instead of database insertion order, so current balances reflect
  the latest running balance
- Monthly recurring payments now stay anchored to their usual day of month
  instead of drifting earlier with fixed day intervals, so projected lows fall
  after debit orders rather than before them
- Recurring payments that have not been paid within the configured window
  (`forecast.recurring_active_window_days`, default 90 days) are now treated
  as inactive and hidden from the recurring payments list
- Recurring payment amounts now use the three most recent payments instead of
  full history, so recent price changes and drops are reflected in forecasts
- Recurring transactions with the same description but different categories
  are no longer merged together

## [0.6.3] - 2026-12-21

### Changed

- Bumped Python and frontend dependencies to their latest versions within the
  3-day cooldown window

## [0.6.2] - 2026-12-18

### Changed

- Added a 3-day dependency cooldown across uv, npm, pnpm, and pip to reduce
  supply chain risk, with CI enforcing the same window
- Re-locked Python and frontend dependencies to versions that are at least
  3 days old

## [0.6.1] - 2026-12-18

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.6.0] - 2026-12-17

### Changed

- Default local model switched to `mlx-community/Qwen3.5-9B-4bit` (~6GB),
  replacing `GLM-4.7-Flash-4bit` for 16GB Macs, with docs and examples updated

### Fixed

- Short unrelated chat questions no longer reuse or display transactions from
  the previous query, and attached transactions are cleared when the assistant
  reports that no payments matched

## [0.5.3] - 2026-12-15

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.5.2] - 2026-12-14

### Fixed

- Recurring payment detection now normalizes bank description variants,
  tolerates occasional missing statement months, and separates credits from
  debits, so active payments such as AON, Capital Legacy, Cartrack, CPS
  Security, Dog Parlour, and Garden Service appear correctly
- Forecast tab shows all active recurring payments and hides stopped ones

## [0.5.1] - 2026-12-14

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.5.0] - 2026-12-14

### Added

- Month selector on the Dashboard, defaulting to the newest month with
  transactions, with the stats cards and spending-by-category chart scoped to
  the selected month

## [0.4.4] - 2026-12-10

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.4.3] - 2026-11-16

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.4.2] - 2026-11-11

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.4.1] - 2026-10-29

### Fixed

- Classify `C SMITH` credits as deposits instead of salary, covering prefixed
  variants such as `CAPITEC C SMITH`

## [0.4.0] - 2026-10-22

### Added

- `scripts/seed_dummy_db.py` to generate an anonymised demo database from an
  existing one, with jittered amounts and per-category caps (salary R20,000,
  transfers/deposits R500)

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.3.0] - 2026-10-08

### Added

- `bankbot reclassify` command to re-apply classification rules to existing
  transactions in place, with `--llm` to re-run the LLM on rule misses and
  `--dry-run` to preview changes without writing

## [0.2.0] - 2026-09-26

### Added

- Transaction search by amount in the web UI, API, and CLI (e.g. `3,341`
  matches R3,341.00, tolerating currency symbols, signs, and thousands
  separators)
- Cashflow forecasting: recurring payment detection from transaction history
  (weekly, fortnightly, and monthly cadences with confidence scoring,
  staleness detection for stopped subscriptions, and a 12-month recency
  window so long-dead payments never appear in forecasts)
- Daily balance projection over a configurable horizon, combining committed
  recurring flows with an average daily non-recurring burn rate
- Cashflow risk alerts: critical warnings when the projected balance drops
  below zero, optional safety-buffer warnings, and upcoming debits for the
  next seven days
- Affordability checks: simulate a purchase today or on a future date and get
  a yes/no verdict with the resulting lowest balance, headroom, and debits
  scheduled before the purchase
- Account-scoped forecasting across multi-account databases, defaulting to the
  most recently active account, with `--account all` consolidation
- New CLI commands: `forecast`, `recurring`, and `afford`
- New REST endpoints: `/api/v1/forecast/recurring`, `/api/v1/forecast/balance`,
  and `/api/v1/forecast/afford`
- Deterministic chat answers for "can I afford", recurring payment, and
  forecast questions (date arithmetic bypasses the LLM)
- Forecast page in the web frontend with a projected-balance chart, risk
  alerts, a recurring payments table, and a "Can I Afford It?" simulator

### Changed

- Bumped Python and frontend dependencies to their latest versions

## [0.1.0] - 2026-08-18

### Added

- FNB and Investec PDF statement parsing, including OCR for scanned FNB statements
- Investec Programmable Banking API integration: OAuth2 client, account listing,
  transaction fetching with per-transaction deduplication, and a `fetch-investec`
  CLI command
- Local LLM transaction classification into configurable categories with
  rule-based overrides
- Natural language chat interface (CLI and web) with conversation history,
  follow-up queries, brand-typo tolerance and correction, and budget-aware answers
- Svelte web frontend: chat, dashboard, analytics charts, budget management,
  and paginated transactions
- REST and WebSocket API with interactive docs
- Budget tracking: set, update, and remove budgets via chat or the web UI, plus
  budget import/export
- File watcher that auto-imports new statements
- MLX (Apple Silicon) and OpenAI-compatible (LM Studio, Ollama) LLM backends,
  selectable per environment
- Docker packaging: backend image, nginx-served frontend, docker compose stack,
  and multi-arch (amd64/arm64) publishing to GHCR
- Deterministic responses for price-change and budget queries (no LLM required)
- CSV transaction export and OCR debugging tool

### Fixed

- Phantom transactions from FNB bank charges columns
- Statement parsing issues, including dates without spaces and OCR artifacts
- Chat history handling on errors and cancelled requests
- Brand-typo detection leaking misspellings into answers and history
- Budget context hallucinations and incorrect math in responses
- Role alternation and follow-up detection in multi-turn chat
- Missing tables now return a clear import instruction instead of a raw error
- LLM connection failures surface the configured endpoint for diagnosis

### Security

- API hardened against cross-origin access and SQL injection
- Statements, data, and local config excluded from the Docker image
- WebSocket origin allowlist, configurable via `BANKBOT_ALLOWED_ORIGINS`
