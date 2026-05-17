# Pending Tasks

## TASK-ID: TASK-001

State: COMPLETED
Priority: MEDIUM
Type: TEST
Owner: UNASSIGNED
Source Feature: NON_FUNCTIONAL_REQUIREMENTS (Maintainability)
Source File: feature.md
Started At: 2026-05-11
Completed At: 2026-05-11

### Objective

Create `scripts/validate.py` - a single command that runs all three local quality gates
in sequence: pytest, ruff check ., and mypy bot/. Each gate is clearly labeled in output.
The script exits non-zero if any gate fails.

This is tooling/maintenance only. No trading logic, strategies, risk parameters,
exchange behavior, or secrets are touched.

### Acceptance Criteria

- `scripts/validate.py` exists and is runnable via `python scripts/validate.py` from the project root.
- Running the script invokes pytest (respecting pytest.ini: testpaths=tests, asyncio_mode=strict).
- Running the script invokes `ruff check .` (respecting ruff.toml).
- Running the script invokes `mypy bot/`.
- Each gate's label and result are printed to stdout.
- Exit code is 0 only when all three gates pass.
- Exit code is non-zero when any gate fails.
- The script uses `sys.executable` so it inherits the active Python interpreter (venv-compatible).
- No modification to any existing file in `bot/`, `tests/`, `scripts/` (if any), config files, or workflow files.

### Constraints

- Create `scripts/validate.py` only - do not modify any existing file.
- Do not modify trading logic, strategies, risk management, or exchange code.
- Do not touch `.env` or any secrets file.
- Do not modify `bot/`, `tests/`, `pytest.ini`, `ruff.toml`, or `requirements.txt`.
- Do not modify workflow files.
- Do not commit.
- Do not push.

### Files Likely Involved

- `scripts/validate.py` - new file to create
- `scripts/__init__.py` - create only if required for the directory

### Lifecycle Log

- Generated from feature.md NON_FUNCTIONAL_REQUIREMENTS at 2026-05-11


## TASK-ID: TASK-002

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T001 (ACTIVE-TASKS.md) — feature.md CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS, D009, D011 Gate 4
Source File: feature.md
Started At: 2026-05-12
Completed At: 2026-05-12

### Objective

Define the CI/CD pipeline for trading-bot. Create a GitHub Actions workflow that runs the
existing quality gates (pytest, ruff, mypy) and produces a Docker image as the primary build
artifact, per D009. No automatic deployment. No live-trading enablement.

This task satisfies D011 Gate 4 (Operations) prerequisite for live-trading readiness only at
the CI level. Deployment runbook (T002) and registry push are explicitly out of scope.

### Acceptance Criteria

- `.github/workflows/ci.yml` exists and is valid YAML.
- CI triggers on `push` to `main` and on `pull_request` targeting `main`.
- CI runs on `ubuntu-latest` with Python 3.12.
- CI installs dependencies from `requirements.txt` and `requirements-dev.txt`.
- CI runs `pytest` (respecting `pytest.ini`: `testpaths=tests`, `asyncio_mode=strict`).
- CI runs `ruff check .` (respecting `ruff.toml`).
- CI runs `mypy bot/`.
- CI builds a Docker image from the project `Dockerfile` (push: false) and reports success.
- `Dockerfile` exists, builds locally without error, uses `python:3.12-slim`, copies
  `bot/`, `scripts/`, `main.py`, and `config.yaml`, installs runtime dependencies only
  (no `requirements-dev.txt`), runs as a non-root user, and has a deterministic `CMD`.
- `.dockerignore` excludes `.git/`, `.venv/`, all Python/pytest/ruff/mypy caches, `.env*`,
  `*.db`, `*.log`, `portfolio_state.json`, `tests/`, `docs/`, `workflow/`, `.claude/`,
  editor folders, and `*.md` (except the ones explicitly required).
- The pipeline does not push the image to any registry.
- The pipeline does not deploy and does not enable live trading.
- The pipeline does not modify trading logic, risk parameters, strategies, secrets, or
  the live-trading readiness policy (D011).
- Known pre-existing ruff and mypy debt (per done.md TASK-001 REVIEW_PASSED notes: 26 ruff
  errors, 17 mypy errors) is documented as a known follow-up and is NOT fixed in this task.

### Constraints

- Implement only inside the Code Project Root.
- Do not modify `workflow/tasks/`, `workflow/memory/`, `feature.md`, `pending.md`,
  `active.md`, `review-gate.md`, `done.md`, or any project memory file.
- Do not modify `bot/`, `tests/`, `pytest.ini`, `ruff.toml`, `requirements.txt`,
  `requirements-dev.txt`, `config.yaml`, or `main.py`.
- Do not touch `.env` or any secret.
- Do not push the Docker image to any registry.
- Do not add registry credentials or secrets to CI.
- Do not enable live trading. Do not modify D011 gates.
- Do not fix the pre-existing ruff/mypy debt — record it as a follow-up task.
- Do not commit. Do not push to git.
- Report every changed file. Report every command executed.

### Files Likely Involved

- `.github/workflows/ci.yml` — new file
- `Dockerfile` — new file
- `.dockerignore` — new file

### Lifecycle Log

- Claimed from ACTIVE-TASKS.md T001 at 2026-05-12 by Claude Code main thread (orchestrator).
- Pending task ID `TASK-002` allocated; previous pending ID `TASK-001` already COMPLETED.
- Transitioned to CODEX_RUNNING at 2026-05-12 by general-purpose agent (Codex Runner phase).
- Codex Runner completed at 2026-05-12. 3 files created (.github/workflows/ci.yml, Dockerfile, .dockerignore). Sanity checks: YAML OK, pytest 94/94, ruff/mypy at pre-existing baseline, docker-build UNAVAILABLE locally. Transitioned to CODEX_DONE. Gate set to LOCKED_BY_REVIEW.
- Review phase started at 2026-05-12 (feature-dev:code-reviewer). State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with 21/21 checklist items at 2026-05-12. State COMPLETED. Gate set to REVIEW_PASSED. Commit deliberately deferred per orchestrator instruction.


## TASK-ID: TASK-003

State: COMPLETED
Priority: HIGH
Type: REFACTOR
Owner: codex
Source Feature: NON_FUNCTIONAL_REQUIREMENTS (Maintainability) - lint/type-check debt blocking CI green (TASK-002 follow-up)
Source File: feature.md / workflow/tasks/done.md TASK-002 review notes
Started At: 2026-05-12
Completed At: 2026-05-12

### Objective

Clear the pre-existing ruff (26) and mypy (17) errors so that `python scripts/validate.py`
exits 0 and the new CI workflow (TASK-002) can reach green on its first run. All fixes
must be conformance-only -- no runtime behavior changes. pytest must remain 94/94 PASS.

### Acceptance Criteria

- `python scripts/validate.py` exits 0 (all three gates green: pytest, ruff, mypy).
- pytest still passes 94/94 (no regressions).
- `ruff check .` reports 0 errors.
- `mypy bot/` reports 0 errors.
- The dead duplicate `log_order` definition in `bot/persistence/trade_logger.py` is removed
  (the second/active definition at line 117 is kept; the first one at line 46 is deleted).
- The `db_path` typing mismatch in `bot/persistence/trade_logger.py` __init__ is resolved
  with a `str | Path` union or equivalent, preserving the existing `:memory:` short-circuit
  behavior exactly.
- I001 unsorted-import errors are fixed with `ruff check . --fix` (auto-fix).
- E402 module-level-imports-not-at-top errors in `scripts/*.py` (which follow `sys.path.insert`)
  are suppressed with a per-line `# noqa: E402` comment -- the path manipulation is the
  legitimate justification.
- E501 line-too-long errors are reformatted (split long error messages onto multiple lines,
  use parentheses for line continuation). No string content may be changed.
- mypy `import-untyped` for pandas and yaml is fixed by adding `pandas-stubs` and
  `types-PyYAML` to `requirements-dev.txt`.
- mypy `import-untyped` for ccxt (and pandas_ta defensively) is suppressed via a new
  `mypy.ini` with targeted `ignore_missing_imports = True` per module.
- No file outside the explicit allowed list is modified.
- No commit. No push.

### Constraints

- **No behavior change.** Every fix must be conformance-only. If a fix would require a
  logic change, error-message change, or runtime behavior change, STOP and report the case
  rather than guessing.
- Do not modify `tests/`, `feature.md`, `CLAUDE.md`, `pytest.ini`, `ruff.toml`,
  `requirements.txt`, `config.yaml`, `.env`, `.env.example`, `.gitignore`, `.gitattributes`,
  `main.py` unless it has ruff/mypy errors (verify via ruff/mypy output first), or any
  file under `workflow/`, `.github/`, `docs/`, `.claude/`.
- Do not modify `.github/workflows/ci.yml`, `Dockerfile`, `.dockerignore` (TASK-002 artifacts).
- Do not introduce new dependencies in `requirements.txt`. Only `requirements-dev.txt` may
  receive new dev-only dependencies (`pandas-stubs`, `types-PyYAML`).
- Do not change the public surface of `TradeLogger`: keep the `db_path` parameter accepting
  `str` (callers pass strings), keep `self.db_path` accessible, keep the `:memory:`
  short-circuit semantics.
- Do not silence ruff/mypy errors with blanket `# noqa` or `# type: ignore` if a proper fix
  is available. Use suppression only where it is the canonical pattern (E402 after
  `sys.path.insert`, mypy `ignore_missing_imports` for untyped third-party libs).
- Do not commit. Do not push to git.
- Report every changed file. Report every command executed.
- Report before/after error counts for ruff and mypy.

### Files Likely Involved

Investigation required (Codex must run `ruff check .` and `mypy bot/` first to get the
exact current list). Expected scope:

Source files (existing; modify):
- `bot/persistence/trade_logger.py` (F811 redefinition, assignment, attr-defined, no-redef)
- `bot/core/portfolio.py` (E501)
- `bot/strategies/ensemble.py` (E501)
- `main.py` (E501 - confirm)
- `scripts/backtest.py` (I001, E402, possibly E501)
- `scripts/backtest_run.py` (I001, E402, possibly E501)
- `scripts/download_history.py` (I001, E402, possibly E501)
- `scripts/optimize_ma.py` (I001, E402, possibly E501)

Config (existing; modify):
- `requirements-dev.txt` -- add `pandas-stubs>=2.2.0`, `types-PyYAML>=6.0.0`

Config (new file):
- `mypy.ini` -- targeted `ignore_missing_imports = True` for `ccxt`, `ccxt.async_support`,
  `pandas_ta` modules. Python target = 3.12.

### Lifecycle Log

- Generated from session-close follow-up note and TASK-002 review at 2026-05-12 by Claude
  Code main thread (orchestrator).
- Pending task ID `TASK-003` allocated; previous TASK-001, TASK-002 already COMPLETED.
- Transitioned to CODEX_RUNNING at 2026-05-12 by general-purpose agent (Codex Runner phase).
- Codex Runner completed at 2026-05-12. 9 files modified + 1 created (mypy.ini). Sanity checks: pytest 94/94, ruff 0, mypy 0, validate.py exit 0. Transitioned to CODEX_DONE. Gate set to LOCKED_BY_REVIEW. Reviewer must judge the config-layer mypy.ini `disable_error_code` suppression of 3 newly-surfaced errors in out-of-scope files.
- Review phase started at 2026-05-12 (feature-dev:code-reviewer). State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with 25/25 checklist items at 2026-05-12. mypy.ini decision explicitly judged ACCEPTABLE on all 5 sub-tests (narrowness, minimality, no hidden TASK-003 errors, allow-list constraint forced this, follow-up is concrete). State COMPLETED. Gate set to REVIEW_PASSED. Commit deliberately deferred per orchestrator instruction. Follow-up: TASK-004 (or later) must properly type-narrow bot/core/backtester.py:37 and bot/strategies/llm_signal.py:240-241 and remove the two disable_error_code entries from mypy.ini.


## TASK-ID: TASK-004

State: COMPLETED
Priority: MEDIUM
Type: REFACTOR
Owner: codex
Source Feature: T004 (ACTIVE-TASKS.md NEXT) - TASK-003 follow-up: properly type-narrow pandas-stubs surfaced sites
Source File: workflow/memory/ACTIVE-TASKS.md / workflow/tasks/done.md TASK-003 REVIEW_PASSED notes
Started At: 2026-05-13
Completed At: 2026-05-13

### Objective

Properly type-narrow the two source sites that pandas-stubs surfaced after TASK-003, then
remove the two temporary per-module `disable_error_code` sections from `mypy.ini`. All
fixes must be conformance-only -- no runtime behavior change. pytest must remain 94/94 PASS.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest 94/94 PASS (no regressions).
- `ruff check .` reports 0 errors.
- `mypy bot/` reports 0 errors WITHOUT the two `disable_error_code` sections in mypy.ini.
- `bot/core/backtester.py:37` is fixed properly (no `disable_error_code`, no `# type: ignore`).
- `bot/strategies/llm_signal.py:240-241` is fixed properly (no `disable_error_code`,
  no `# type: ignore`).
- `mypy.ini` no longer contains `[mypy-bot.core.backtester]` or
  `[mypy-bot.strategies.llm_signal]` sections (and the explanatory comment block above them
  is also removed).
- The remaining `mypy.ini` sections (`[mypy]`, `[mypy-ccxt]`, `[mypy-ccxt.async_support]`,
  `[mypy-pandas_ta]`) are preserved unchanged.
- No file outside the explicit allow-list is modified.

### Constraints

- No behavior change. No error-message change. No public API change.
- Modify only: bot/core/backtester.py, bot/strategies/llm_signal.py, mypy.ini.
- Do not modify tests/, feature.md, CLAUDE.md, pytest.ini, ruff.toml, requirements.txt,
  requirements-dev.txt, config.yaml, .env*, .gitignore, .gitattributes, .github/,
  Dockerfile, .dockerignore, anything under workflow/, docs/, or .claude/.
- Do not use blanket `# type: ignore`. The whole point of T004 is to remove suppression.
  A scoped `typing.cast(...)` is the canonical narrowing tool here.
- Do not commit. Do not push.
- Report every changed file. Report every command run.
- Report before/after error counts for ruff and mypy.

### Files Likely Involved

- bot/core/backtester.py
- bot/strategies/llm_signal.py
- mypy.ini

### Lifecycle Log

- Generated from ACTIVE-TASKS.md T004 NEXT candidate at 2026-05-13 by Claude Code main
  thread (orchestrator), via /start-work skill chained execution.
- Architect + Codex Runner phases chained in one operator turn; pending state written
  directly as CODEX_RUNNING (CLAIMED state was transient and never observed externally).
- Codex Runner completed at 2026-05-13. 3 files modified (bot/core/backtester.py,
  bot/strategies/llm_signal.py, mypy.ini). Sanity checks: pytest 94/94, ruff 0, mypy 0
  WITHOUT suppressions, validate.py exit 0. Transitioned to CODEX_DONE. Gate set to
  LOCKED_BY_REVIEW.
- Review phase started at 2026-05-13 (feature-dev:code-reviewer). State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with 22/22 checklist items at 2026-05-13. No follow-up
  defects. T003's recommended follow-up fully resolved. State COMPLETED. Gate set to
  REVIEW_PASSED, then to OPEN after finalize. Commit deferred per /start-work skill commit
  policy (operator did not explicitly request commit for T004 cycle).


## TASK-ID: TASK-005

State: COMPLETED
Priority: HIGH
Type: DOCS
Owner: codex
Source Feature: T002 (ACTIVE-TASKS.md NEXT) -- feature.md, D009, D011 Gate 4
Source File: workflow/memory/ACTIVE-TASKS.md
Started At: 2026-05-16

### Objective

Create the deployment runbook for trading-bot. Target: docs/deploy.md.
Documents how to deploy and operate the bot on an Ubuntu VPS using Docker Compose,
including env var injection, live mode opt-in procedure, and all operational procedures
required by D011 Gate 4.

### Acceptance Criteria

- `docs/deploy.md` exists and is a well-structured Markdown file.
- Section: **Warning** -- live trading risk note (style matches docs/setup.md Warning block).
- Section: **Prerequisites** -- Ubuntu VPS, Docker Engine, Docker Compose plugin, git,
  Binance API keys (live mode only), network access to Binance public API.
- Section: **Clone and configure** -- git clone command, directory layout, creating .env.
- Section: **Environment variables** -- table or list of required vars (BINANCE_API_KEY,
  BINANCE_API_SECRET, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID) with notes on which are
  required for paper vs live mode.
- Section: **docker-compose.yml** -- provides a complete, copy-paste-ready
  docker-compose.yml example (as a code block) with: build context pointing to `.`,
  env_file: .env, restart: unless-stopped, named volume or bind mounts for trades.db
  and portfolio_state.json, logging driver json-file with max-size/max-file limits.
- Section: **Start** -- `docker compose up -d` command with expected output notes.
- Section: **Stop** -- `docker compose down` command.
- Section: **Update** -- git pull + docker compose build + docker compose up -d.
- Section: **Rollback** -- git checkout <previous-tag-or-commit> + rebuild + restart.
- Section: **Logging** -- docker compose logs -f, filtering by service, log rotation.
- Section: **Emergency shutdown** -- `docker compose down` or `docker kill` for immediate stop,
  noting that in-flight orders are NOT automatically cancelled.
- Section: **Live mode opt-in** -- step-by-step procedure:
  (1) Satisfy all five D011 readiness gates,
  (2) Set BINANCE_API_KEY and BINANCE_API_SECRET in .env,
  (3) Set MODE=live in .env (env var overrides config.yaml),
  (4) Confirm live_trading.testnet: false in config.yaml or set TESTNET=false in .env,
  (5) Record operator approval in project memory (DECISIONS.md or SESSION-LOG.md),
  (6) Restart the container.
  Must include a warning that backtest-only results are never sufficient to enable live trading
  and that this step requires explicit operator approval per D011 Gate 5.
- No BOM. Plain ASCII in prose (use -> not ->, use -- not em-dash).
- Style consistent with docs/setup.md: Warning block at top, ATX headers (##), fenced
  code blocks with language hints, table where tabular data fits naturally.
- No existing file is modified.
- No commit. No push.
- Report: file path and line count.

### Constraints

- Create `docs/deploy.md` only.
- Do not modify `bot/`, `tests/`, `scripts/`, `workflow/`, `feature.md`, `CLAUDE.md`,
  `docs/architecture.md`, `docs/setup.md`, `config.yaml`, `.env`, `.env.example`,
  `.gitignore`, `.github/`, `Dockerfile`, `.dockerignore`, `main.py`,
  `requirements*.txt`, `mypy.ini`, or any other existing file.
- Do not commit. Do not push.
- Do not create any file other than `docs/deploy.md`.

### Files Likely Involved

- `docs/deploy.md` -- new file to create

### Lifecycle Log

- Generated from ACTIVE-TASKS.md T002 NEXT candidate at 2026-05-16 by Claude Code
  main thread (orchestrator), via /start-work skill.
- TASK-005 allocated; previous tasks TASK-001..TASK-004 all COMPLETED.
- Transitioned to CODEX_RUNNING at 2026-05-16.
- Codex Runner completed at 2026-05-16. docs/deploy.md created (147 lines). git status
  confirmed only docs/deploy.md as new untracked. Transitioned to CODEX_DONE.
- Review phase started at 2026-05-16 (claude-code orchestrator). State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with 14/14 checklist items at 2026-05-16. D011 Gate 4
  satisfied. State COMPLETED. Gate set to REVIEW_PASSED. Commit deferred per policy.


## TASK-ID: TASK-006

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T007 -- feature.md F001, F009
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16
Codex Started At: 2026-05-16
Codex Completed At: 2026-05-16
Review Started At: 2026-05-16
Completed At: 2026-05-16

### Objective

Wire `RiskManager` into the paper trading execution path so that paper mode enforces
the same order gates as live mode. Currently `RiskManager` is called before live orders
but skipped in paper mode, meaning paper results do not reflect actual risk limits.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 94 tests).
- `RiskManager.check()` (or equivalent gate) is called in the paper execution path
  before `PaperExchange.place_order()` simulates a fill.
- A new or updated test verifies that an order exceeding a risk limit (e.g.,
  `max_position_pct`) is blocked in paper mode and does NOT result in a fill.
- The live execution path is unchanged.
- No changes to the `RiskManager` public interface or default risk parameters.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`.
- Do not change risk parameter defaults or RiskManager logic itself.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/engine.py` -- where live/paper branching likely occurs
- `bot/exchanges/paper_exchange.py` -- paper order execution
- `bot/risk/risk_manager.py` -- read only; understand the check interface
- `tests/` -- new or updated test for paper risk enforcement

### Lifecycle Log

- Generated from feature.md T007 by architect (IDLE) at 2026-05-16.
- Transitioned to CODEX_RUNNING at 2026-05-16.
- Codex Runner completed at 2026-05-16. main.py modified (RiskManager wired into paper branch), tests/test_paper_risk_enforcement.py created (2 new tests). pytest 96/96, ruff 0, mypy 0. Transitioned to CODEX_DONE. Gate set to LOCKED_BY_REVIEW.
- Review phase started at 2026-05-16. State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with 6/6 checklist items at 2026-05-16. RiskManager gate wired end-to-end in paper path via engine._order_allowed; live path unchanged; test math verified correct. State COMPLETED. Gate set to REVIEW_PASSED.


## TASK-ID: TASK-007

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T008 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16
Codex Started At: 2026-05-16
Codex Completed At: 2026-05-16
Review Started At: 2026-05-16
Completed At: 2026-05-16

### Objective

Add a startup guard that enforces D011 live-readiness gates at runtime. When the bot
starts with `mode: live`, it must check whether minimum readiness conditions are met
and emit a clear warning (or optionally refuse to start) if they are not. Paper and
backtest mode are unaffected.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- At startup with `mode: live`, the engine checks for a readiness gate file or config
  flag and logs a WARNING (at minimum) if the gate is not satisfied.
- The warning message references D011 by name and lists which gates are unmet.
- A new test covers the startup path: live mode with missing readiness gate emits the
  expected warning; paper mode does not.
- Paper and backtest startup paths are unchanged.
- No hard crash on unmet gates unless a `live_readiness_strict: true` config key is set
  (default: false -- warn only).

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not modify the D011 policy document itself.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/engine.py` -- startup sequence
- `bot/config/settings.py` -- possibly add `live_readiness_strict` flag
- `config.yaml` -- add `live_readiness_strict: false` entry if settings.py adds the field
- `tests/` -- new test for startup guard

### Lifecycle Log

- Generated from feature.md T008 by architect (IDLE) at 2026-05-16.
- Transitioned to CODEX_RUNNING at 2026-05-16.
- Codex Runner completed at 2026-05-16. bot/config/settings.py, bot/core/engine.py, config.yaml modified; tests/test_live_readiness_guard.py created (3 new tests). Sanity checks: pytest 99/99, ruff 0, mypy 0. Transitioned to CODEX_DONE. Gate set to LOCKED_BY_REVIEW.
- Review phase started at 2026-05-16. State REVIEW_RUNNING.
- Reviewer returned REVIEW_PASSED with all criteria satisfied at 2026-05-16. D011 startup guard working: live mode with no readiness file logs 5 separate WARNING lines (Gates 1-5 unmet), paper mode no warnings, strict mode raises RuntimeError. Test coverage: test_live_mode_no_readiness_file_emits_warnings, test_paper_mode_no_warnings, test_live_mode_strict_raises. State COMPLETED. Gate set to REVIEW_PASSED.


## TASK-ID: TASK-008

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T009 -- feature.md F004, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16

### Objective

Add `net_annualized_sharpe_ratio` to `ResearchBacktester` output. This metric is the
canonical live-readiness instrument per D010/D011 Gate 1. It must be computed from the
net equity curve (after fees and slippage), annualized using the same timeframe-aware
scaling already used in the standard backtester.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `ResearchBacktester.run()` returns a dict that includes the key
  `net_annualized_sharpe_ratio` (float).
- The value is computed from the net equity path (not gross).
- The annualization factor uses the same timeframe-to-periods scaling as the standard
  `Backtester` (verify in code before replicating).
- `scripts/backtest.py` (or the relevant entry point for research mode) prints
  `net_annualized_sharpe_ratio` in its output report.
- A new or updated test asserts that the field exists and is a float in the result dict.
- Existing output keys (`gross_return_pct`, `net_return_pct`, etc.) are unchanged.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not change existing ResearchBacktester output keys.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/research_backtester.py` -- add net Sharpe computation
- `scripts/backtest.py` -- print new metric in report
- `tests/` -- new or updated test asserting the field exists

### Lifecycle Log

- Generated from feature.md T009 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-009

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T010 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16

### Objective

Add retry logic with exponential backoff to live order placement in `BinanceExchange`.
Currently retry/backoff covers OHLCV fetches (3 attempts, 2s base) but order placement
fails immediately on transient network or exchange errors. The retry pattern must match
the existing OHLCV retry implementation.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `BinanceExchange.place_order()` retries on transient ccxt errors:
  `ccxt.NetworkError`, `ccxt.ExchangeNotAvailable`, `ccxt.RequestTimeout`.
- Max 3 attempts, exponential backoff with 2s base (matches OHLCV retry).
- Permanent errors (`ccxt.InsufficientFunds`, `ccxt.InvalidOrder`,
  `ccxt.AuthenticationError`) are NOT retried -- they propagate immediately.
- Each retry attempt is logged at WARNING level with attempt number and error.
- A new test mocks the ccxt client to raise a transient error on the first call and
  succeed on the second; verifies that the order is placed and no exception is raised.
- A new test verifies that a permanent error propagates without retry.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not modify `PaperExchange` or the OHLCV retry logic (reuse pattern, don't refactor).
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/exchanges/binance_exchange.py` -- add order placement retry
- `tests/` -- new tests for retry and non-retry behavior

### Lifecycle Log

- Generated from feature.md T010 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-010

State: COMPLETED
Priority: HIGH
Type: DOCS
Owner: codex
Source Feature: T011 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16

### Objective

Align the documented environment variable contract with runtime behavior. The runtime
reads nested pydantic-settings names (e.g., `EXCHANGE__API_KEY`) but older docs and
`.env.example` reference friendlier aliases (`BINANCE_API_KEY`). This task audits and
corrects documentation only; no runtime code changes.

### Acceptance Criteria

- `python scripts/validate.py` exits 0 (docs-only change, gates must remain green).
- pytest passes with no regressions.
- `.env.example` documents the authoritative env var names as read by the runtime
  (verify by inspecting `bot/config/settings.py` field definitions and their
  `validation_alias` / `env` settings).
- `docs/setup.md` is updated to match the authoritative names.
- If any other doc file (e.g., `docs/architecture.md`, `README.md`) references
  old-style env var names, those are corrected.
- A comment in `.env.example` explains the `EXCHANGE__` prefix convention.
- No source code in `bot/` is modified unless a comment or docstring contains a
  stale env var name (docstring fixes only, no logic changes).

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements*.txt`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`, `.gitignore`.
- Do not change runtime behavior. Documentation fixes only.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `.env.example` -- update with authoritative names and prefix explanation
- `docs/setup.md` -- update env var table or instructions
- `README.md` -- update if env var names are mentioned
- `bot/config/settings.py` -- read only; source of truth for field/alias names

### Lifecycle Log

- Generated from feature.md T011 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-011

State: COMPLETED
Priority: MEDIUM
Type: TEST
Owner: codex
Source Feature: T012 -- feature.md F013
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-16
Codex Started At: 2026-05-16
Codex Completed At: 2026-05-16
Review Started At: 2026-05-16
Completed At: 2026-05-16

### Objective

Add a dedicated automated test suite for `dashboard_server.py`. The dashboard is
currently operative locally but has no automated test coverage. This task adds smoke
tests that exercise the HTTP endpoints without requiring a live Binance connection.

Note: Docker packaging of the dashboard is deferred to a follow-up; this task covers
tests only.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with the new tests included (previous 94 tests unaffected).
- `tests/test_dashboard.py` (or equivalent) exists.
- At minimum, the following endpoints return HTTP 200 in test mode:
  - GET `/` (dashboard HTML)
  - GET `/api/status`
  - GET `/api/portfolio`
  - GET `/api/config`
- Tests use `httpx` (already a dev dependency via pytest-asyncio ecosystem) or
  `starlette.testclient` / similar; mock or stub any Binance API calls.
- Tests do not require a running Binance connection or real API keys.
- Tests do not start the full TradingEngine loop; they test the HTTP layer only.
- ruff and mypy pass on the new test file.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`,
  `.gitignore`, `mypy.ini`.
- Do not modify `dashboard_server.py` unless a small, non-behavioral change is
  required to make it testable (e.g., extracting app instance). If modification
  is required, document the change and its rationale.
- Add test-only dependencies to `requirements-dev.txt` only if not already present.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `tests/test_dashboard.py` -- new file
- `dashboard_server.py` -- read only (possible minor refactor if required)
- `requirements-dev.txt` -- add `httpx` if not already present

### Lifecycle Log

- Generated from feature.md T012 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-012

State: COMPLETED
Priority: MEDIUM
Type: DOCS
Owner: codex
Source Feature: T013 -- feature.md IMPLEMENTATION_AUDIT, Documentation
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17
Completed At: 2026-05-17

### Objective

Reconcile stale documentation and memory drift. `README.md` is current, but
`docs/setup.md` and `docs/architecture.md` may still describe stale module paths,
outdated stack versions, or removed features. This task audits and aligns those files
with the current codebase state without introducing new content.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `docs/setup.md` accurately describes the current setup procedure, current env var
  names, and current dependency versions (cross-check with `requirements.txt`).
- `docs/architecture.md` accurately describes the current module structure
  (cross-check with `bot/` directory layout and `CLAUDE.md` ARCHITECTURE section).
- Any reference to modules, commands, or configuration keys that no longer exist
  is removed or corrected.
- No new documentation sections are added; scope is corrections only.
- `workflow/memory/PROJECT-STATE.md` and `workflow/memory/ACTIVE-TASKS.md` are
  updated to reflect the current task baseline (TASK-006..TASK-013 now pending).

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `.github/`, `Dockerfile`, `.dockerignore`,
  `requirements*.txt`, `config.yaml`, `.env`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`, or any file under `bot/` or `tests/`.
- Scope is corrections only -- do not expand documentation scope.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `docs/setup.md` -- align with current env vars, commands, versions
- `docs/architecture.md` -- align with current module layout
- `workflow/memory/PROJECT-STATE.md` -- update task baseline
- `workflow/memory/ACTIVE-TASKS.md` -- update with newly generated tasks

### Lifecycle Log

- Generated from feature.md T013 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-013

State: COMPLETED
Priority: MEDIUM
Type: FEATURE
Owner: codex
Source Feature: T014 -- feature.md F002, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-16
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17
Review Completed At: 2026-05-17
Correction Round 1 Started At: 2026-05-17
Correction Round 1 Completed At: 2026-05-17
Review Round 2 Started At: 2026-05-17
Review Round 2 Completed At: 2026-05-17
Correction Round 2 Started At: 2026-05-17

### Objective

Add a lightweight live-readiness evidence capture mechanism. D011 Gate 3 requires
30 consecutive days of paper trading before live mode is eligible. Gate 5 requires
explicit operator sign-off. Neither gate has a concrete, machine-readable tracking
artifact today. This task introduces a `live_readiness.json` evidence file that
records paper-trading start date and operator approval status.

### Objective (detailed)

The file is written/updated by a new CLI command or script. It is gitignored (like
`portfolio_state.json`). The startup guard (TASK-007, Gate 3/5) can read it to
determine whether gates are satisfied.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- `scripts/record_readiness.py` (or `python main.py --record-paper-start` flag)
  creates or updates `live_readiness.json` in the project root with fields:
  - `paper_start_date` (ISO date string, set once)
  - `operator_approval` (bool, default false)
  - `operator_notes` (string, optional)
  - `last_updated` (ISO datetime)
- A second invocation with `--approve` (or equivalent) sets `operator_approval: true`
  and records a note.
- `live_readiness.json` is added to `.gitignore`.
- The startup guard introduced in TASK-007 (if already implemented) or a stub check
  reads `live_readiness.json` and evaluates Gate 3 (paper_start_date + 30 days <=
  today) and Gate 5 (operator_approval == true).
- A new test creates a mock `live_readiness.json` and verifies the gate evaluation
  logic returns the expected pass/fail result.
- ruff and mypy pass on all new files.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `config.yaml`, `.env`,
  `mypy.ini`, `pytest.ini`, `ruff.toml`.
- `live_readiness.json` must be gitignored.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `scripts/record_readiness.py` -- new file (or extend `main.py` with a flag)
- `.gitignore` -- add `live_readiness.json`
- `bot/core/engine.py` -- read `live_readiness.json` in startup guard (if TASK-007 done)
- `tests/` -- new test for gate evaluation logic

### Lifecycle Log

- Generated from feature.md T014 by architect (IDLE) at 2026-05-16.


## TASK-ID: TASK-014

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T015 -- feature.md F003, F004, NON_FUNCTIONAL_REQUIREMENTS (Performance / readiness, D011 Gate 1)
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17
Completed At: 2026-05-17

### Objective

Cable `ResearchBacktester` into the CLI as the canonical backtest tool so that command-line
parameter exploration is cost-aware. Today `scripts/backtest.py`, `scripts/backtest_run.py`,
and `scripts/optimize_ma.py` use the naive `Backtester` (no fees, no slippage), so every
parameter choice and Sharpe estimate produced from the CLI is blind to costs. Wiring
`ResearchBacktester` (which already exposes `net_annualized_sharpe_ratio` per TASK-008)
into the CLI provides the realistic baselining required by D011 Gate 1 without removing the
existing naive `Backtester` (it is preserved for educational / dashboard parity use).

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions (current baseline: 99 tests).
- `scripts/backtest.py` exposes a CLI flag (e.g., `--engine research` / `--engine simple`,
  default `research`) that routes execution through `ResearchBacktester` when the research
  engine is selected, and prints `gross_return_pct`, `net_return_pct`, `total_fees_paid`,
  `total_slippage_cost`, `turnover_ratio`, `max_drawdown_pct`, `annualized_volatility_pct`,
  and `net_annualized_sharpe_ratio` in the output report.
- `scripts/backtest_run.py` (live-OHLCV path) supports the same `--engine` flag with the
  same defaults.
- `scripts/optimize_ma.py` ranks grid-search combinations by `net_annualized_sharpe_ratio`
  produced by `ResearchBacktester` (still allow `--engine simple` as a fallback) and the
  printed ranking column is the net Sharpe (cost-aware) value.
- A new or updated test asserts that invoking `scripts/backtest.py` with `--engine research`
  produces a report dict / output containing the cost-aware metrics listed above.
- A new or updated test asserts that `scripts/optimize_ma.py` with the default engine routes
  through `ResearchBacktester` (assert via mock / call inspection).
- The naive `Backtester` (`bot/core/backtester.py`) remains importable and behaviorally
  unchanged; only the CLI entry points are switched.
- `ruff check .` and `mypy bot/` report 0 errors after changes.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not change `ResearchBacktester`'s public interface or its output keys.
- Do not remove or rename `bot/core/backtester.py`; keep both engines coexisting.
- Do not change default risk parameters or fee / slippage defaults.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `scripts/backtest.py` -- add `--engine` flag, route through `ResearchBacktester`
- `scripts/backtest_run.py` -- add `--engine` flag, route through `ResearchBacktester`
- `scripts/optimize_ma.py` -- rank by net annualized Sharpe via `ResearchBacktester`
- `bot/core/research_backtester.py` -- read only (canonical engine)
- `bot/core/backtester.py` -- read only (legacy engine; preserved unchanged)
- `tests/` -- new or updated tests for CLI engine routing and net-Sharpe ranking

### Lifecycle Log

- Generated from feature.md T015 at 2026-05-17


## TASK-ID: TASK-015

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T016 -- feature.md F003, F004, F012, NON_FUNCTIONAL_REQUIREMENTS (Performance / readiness)
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17

### Objective

Add a walk-forward optimization workflow on top of the cost-aware `ResearchBacktester`.
Static grid search produced top MA combinations with Sharpe 5.36 on 30 in-sample days that
collapsed to -0.43 over a 6-month out-of-sample window, confirming severe overfitting.
Rolling in-sample / out-of-sample optimization is required before any parameter set can be
trusted as robust. The deliverable is a new walk-forward driver (CLI script + reusable
helper) that selects parameters on a rolling in-sample window, scores them on the next
out-of-sample window, advances, and reports out-of-sample-only aggregated metrics.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module (e.g., `bot/core/walk_forward.py`) implements walk-forward orchestration:
  - splits an OHLCV series into successive (in-sample, out-of-sample) windows of
    configurable length and step,
  - for each window, runs a parameter search through `ResearchBacktester` on the in-sample
    slice, picks the best parameter set by `net_annualized_sharpe_ratio`,
  - scores the chosen parameters on the out-of-sample slice through `ResearchBacktester`,
  - aggregates out-of-sample metrics (mean / median net Sharpe, mean / max drawdown,
    fraction of windows with positive net return).
- A new CLI script (e.g., `scripts/walk_forward.py`) exposes the workflow with arguments
  for symbol, timeframe, in-sample length, out-of-sample length, step, parameter grid
  (or a strategy-specific config), and produces a printed report plus a structured
  result dict.
- A new or updated test exercises the splitter with a known fixture and verifies window
  boundaries and aggregate computation; another test runs walk-forward end-to-end with a
  small synthetic OHLCV series and a minimal grid, asserting that the result dict contains
  the expected aggregated fields.
- Walk-forward output report explicitly distinguishes in-sample-best parameters per window
  from the aggregated out-of-sample metrics.
- `ruff check .` and `mypy bot/` report 0 errors after changes.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Walk-forward must use `ResearchBacktester` (cost-aware) for both in-sample selection and
  out-of-sample scoring; do not use the naive `Backtester` for either phase.
- Do not modify `ResearchBacktester`'s public interface or output keys.
- Do not change default risk parameters or strategy defaults.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/walk_forward.py` -- new file: window splitter, selector, aggregator
- `scripts/walk_forward.py` -- new CLI driver
- `bot/core/research_backtester.py` -- read only
- `tests/` -- new tests for splitter, aggregator, and end-to-end walk-forward

### Lifecycle Log

- Generated from feature.md T016 at 2026-05-17


## TASK-ID: TASK-016

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T017 -- feature.md F005, F006, F007, F008, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Add a multi-timeframe trend-filter wrapper that decorates any existing `Strategy` to gate
its signals against a higher-timeframe trend confirmation. Naive single-timeframe signals
on BTC 1h suffer whipsaw in chop and fade against strong trends; gating with a slower
EMA on a higher timeframe should reduce noise without altering the underlying strategy
logic. The wrapper follows the decorator pattern over `bot/strategies/base.py:Strategy`,
preserving the wrapped strategy's signal type and confidence semantics.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module (e.g., `bot/strategies/trend_filter.py`) defines a `TrendFilterStrategy`
  (or equivalent decorator class) that:
  - wraps any `Strategy` instance,
  - accepts a higher-timeframe parameter (e.g., `htf_timeframe: str`, default `"4h"`) and
    an EMA period (e.g., `htf_ema_period: int`, default `50`),
  - computes the higher-timeframe EMA via resampling the input OHLCV (or via a separately
    supplied higher-timeframe series, document the chosen contract),
  - returns the wrapped strategy's signal unchanged when the higher-timeframe trend agrees
    (BUY allowed only if HTF price > HTF EMA, SELL allowed only if HTF price < HTF EMA),
  - returns HOLD (with confidence 0 or the wrapped confidence, whichever is consistent
    with `Signal`) when the higher-timeframe trend disagrees.
- The wrapped strategy's public surface (`Strategy.generate_signal` signature, `Signal`
  dataclass) is unchanged.
- A new test verifies: (a) BUY pass-through when HTF trend is up, (b) BUY downgraded to
  HOLD when HTF trend is down, (c) SELL pass-through when HTF trend is down, (d) SELL
  downgraded to HOLD when HTF trend is up, (e) HOLD pass-through in all conditions.
- `ruff check .` and `mypy bot/` report 0 errors after changes.
- No existing strategy module is modified beyond adding the wrapper export.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not alter the `Strategy` ABC contract or the `Signal` dataclass.
- Do not modify existing strategies' internal logic; the wrapper composes, it does not
  refactor.
- Do not change default config values for existing strategies.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/strategies/trend_filter.py` -- new wrapper module
- `bot/strategies/__init__.py` -- export the new wrapper if it follows current export style
- `bot/strategies/base.py` -- read only (ABC and Signal contract)
- `bot/indicators/technical.py` -- read only (EMA helper)
- `tests/` -- new tests for the five gating cases

### Lifecycle Log

- Generated from feature.md T017 at 2026-05-17


## TASK-ID: TASK-017

State: COMPLETED
Priority: MEDIUM
Type: FEATURE
Owner: codex
Source Feature: T018 -- feature.md F009, NON_FUNCTIONAL_REQUIREMENTS
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17
Codex Started At: 2026-05-17
Codex Completed At: 2026-05-17
Review Started At: 2026-05-17
Completed At: 2026-05-17

### Objective

Add volatility-targeted position sizing so that realized risk is regime-aware rather than
a fixed `order_fraction` (10% default). The engine currently sizes orders without consulting
realized volatility, making risk exposure regime-dependent. The `RiskParams.volatility_target`
field is already anticipated in code but is not consumed. This task wires it: when
`volatility_target` is set, the engine computes a sizing fraction of
`vol_target / realized_vol` (clamped to sensible bounds) and applies it instead of
`order_fraction`. When `volatility_target` is unset or zero, behavior is unchanged.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- The engine computes a position-size fraction of `volatility_target / realized_volatility`
  when `volatility_target` is set (> 0); the fraction is clamped to a documented
  `[min_fraction, max_fraction]` range (e.g., `[0.01, 0.50]`) to prevent pathological
  outputs.
- Realized volatility is computed from recent returns (e.g., annualized standard deviation
  of log returns over a configurable lookback window; default lookback documented in code).
- When `volatility_target` is unset, zero, or missing, the engine falls back to the existing
  `order_fraction` behavior with no observable change.
- The sizing path is consulted by both paper and live execution branches; risk-manager
  gating (TASK-006) is still enforced afterwards.
- A new test exercises high-vol and low-vol regimes against a known synthetic series and
  asserts that the computed sizing fraction is larger in the low-vol regime than in the
  high-vol regime, and that it respects the clamp bounds.
- A second test asserts that with `volatility_target = 0` (or unset), order size matches
  the legacy `order_fraction` behavior exactly.
- `ruff check .` and `mypy bot/` report 0 errors after changes.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not change `RiskManager` public interface or its existing gates; vol-target sizing
  feeds into order size, it does not replace risk gating.
- Do not change `RiskParams.volatility_target` field name, type, or default.
- Do not modify the `Strategy` ABC or any individual strategy module.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/core/engine.py` -- order-sizing path
- `bot/risk/risk_manager.py` -- read only (uses `RiskParams.volatility_target`)
- `bot/core/portfolio.py` -- read only (sizing consumer)
- `tests/` -- new tests for vol-target sizing and legacy fallback

### Lifecycle Log

- Generated from feature.md T018 at 2026-05-17


## TASK-ID: TASK-018

State: COMPLETED
Priority: HIGH
Type: FEATURE
Owner: codex
Source Feature: T019 -- feature.md F005, F006, F008
Source File: feature.md
Created At: 2026-05-17
Claimed At: 2026-05-17

### Objective

Add an ADX-based regime router strategy that selects an appropriate sub-strategy based on
the current market regime. No mechanism exists today to disable strategies incompatible
with the current regime. ADX-based routing (trend strategy when ADX > 25, range strategy
when ADX < 20, HOLD in the transition zone 20 <= ADX <= 25) is a low-cost way to combine
the strengths of momentum and mean-reversion approaches. The router is itself a `Strategy`
and composes existing strategies; it does not modify them.

### Acceptance Criteria

- `python scripts/validate.py` exits 0.
- pytest passes with no regressions.
- A new module (e.g., `bot/strategies/regime_router.py`) defines a `RegimeRouterStrategy`
  that:
  - accepts a trend sub-strategy (default: `MACrossoverStrategy`) and a range sub-strategy
    (default: `MeanReversionStrategy`),
  - computes ADX on the input OHLCV with a configurable period (default 14),
  - emits the trend sub-strategy's signal when ADX > `trend_threshold` (default 25),
  - emits the range sub-strategy's signal when ADX < `range_threshold` (default 20),
  - emits HOLD with confidence 0 when ADX is in `[range_threshold, trend_threshold]`,
  - exposes its thresholds and ADX period via constructor parameters.
- The router conforms to the `Strategy` ABC (same `generate_signal` signature, returns
  `Signal`).
- The ADX implementation is sourced from `bot/indicators/technical.py` if available; if
  ADX is not yet present, add a thin helper there (Wilder smoothing, standard ADX
  formula) and unit-test it.
- A new test verifies: (a) ADX > 25 routes to trend sub-strategy and forwards its signal,
  (b) ADX < 20 routes to range sub-strategy and forwards its signal, (c) 20 <= ADX <= 25
  returns HOLD, (d) router preserves wrapped strategies' confidence values when forwarding.
- `ruff check .` and `mypy bot/` report 0 errors after changes.
- No existing strategy module is modified beyond export hookup.

### Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `docs/`, `workflow/`, `.github/`,
  `Dockerfile`, `.dockerignore`, `requirements.txt`, `requirements-dev.txt`,
  `config.yaml`, `.env`, `.env.example`, `.gitignore`, `mypy.ini`, `pytest.ini`,
  `ruff.toml`.
- Do not alter the `Strategy` ABC contract or the `Signal` dataclass.
- Do not modify existing strategies' internal logic; the router composes, it does not
  refactor.
- Do not change default config values for existing strategies.
- Do not commit. Do not push.
- Report every changed file and every command executed.

### Files Likely Involved

- `bot/strategies/regime_router.py` -- new router strategy
- `bot/strategies/__init__.py` -- export the new strategy if it follows current export style
- `bot/strategies/base.py` -- read only (ABC and Signal contract)
- `bot/indicators/technical.py` -- read only or thin ADX helper addition
- `bot/strategies/ma_crossover.py` -- read only (default trend sub-strategy)
- `bot/strategies/mean_reversion.py` -- read only (default range sub-strategy)
- `tests/` -- new tests for routing, threshold boundaries, and ADX helper if added

### Lifecycle Log

- Generated from feature.md T019 at 2026-05-17
