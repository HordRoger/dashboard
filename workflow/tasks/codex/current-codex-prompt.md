# Codex Implementation Prompt

## Task ID

TASK-002 (implements feature-level T001 from ACTIVE-TASKS.md)

## Objective

Define the CI/CD pipeline for trading-bot. Create a GitHub Actions workflow that runs the
existing quality gates (pytest, ruff, mypy) and builds a Docker image as the primary
CI artifact, per D009.

No automatic deployment. No registry push. No live-trading enablement. No fixes to the
pre-existing ruff/mypy debt (it is tracked separately).

## Acceptance Criteria

- `.github/workflows/ci.yml` exists and is valid YAML.
- CI triggers on `push` to `main` and on `pull_request` targeting `main`.
- CI runs on `ubuntu-latest` with Python 3.12.
- CI installs dependencies from `requirements.txt` and `requirements-dev.txt`.
- CI runs `pytest` (respecting `pytest.ini`: `testpaths=tests`, `asyncio_mode=strict`).
- CI runs `ruff check .` (respecting `ruff.toml`).
- CI runs `mypy bot/`.
- CI builds the Docker image from the project `Dockerfile` (push: false) and reports success.
- `Dockerfile` exists, builds locally without error, uses `python:3.12-slim`, copies
  `bot/`, `scripts/`, `main.py`, and `config.yaml`, installs runtime dependencies only
  (no `requirements-dev.txt`), runs as a non-root user, and has a deterministic `CMD`.
- `.dockerignore` excludes `.git/`, `.venv/`, Python/pytest/ruff/mypy caches, `.env*`,
  `*.db`, `*.log`, `portfolio_state.json`, `tests/`, `docs/`, `workflow/`, `.claude/`,
  editor folders, and `*.md`.
- The pipeline does not push to any registry.
- The pipeline does not deploy and does not enable live trading.
- The pipeline does not modify trading logic, risk parameters, strategies, secrets, or
  the live-trading readiness policy (D011).
- Known pre-existing ruff (26) and mypy (17) errors are reported as a follow-up task in the
  Codex output — not fixed in this task.

## Source Feature

T001 (ACTIVE-TASKS.md) — feature.md CONSTRAINTS, NON_FUNCTIONAL_REQUIREMENTS, D009, D011 Gate 4.

## Source File

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\feature.md`

## Architecture Context

- Python 3.12 project; async-first.
- Quality tooling already configured:
  - `pytest.ini`: `testpaths=tests`, `asyncio_mode=strict`, `cache_dir=.pytest_cache_local`,
    `addopts=--basetemp=.pytest_tmp`.
  - `ruff.toml`: `target-version=py312`, `line-length=100`, `select=[E,F,W,I]`.
  - `mypy` installed via `requirements-dev.txt`; checks `bot/`.
- Local quality-gate runner exists: `scripts/validate.py` (TASK-001). CI may invoke each
  tool directly OR call `scripts/validate.py`. Prefer separate steps for parallelism
  and clearer failure attribution in CI logs.
- Bot package: `bot/` (config, core, data, exchanges, indicators, notifications,
  persistence, risk, strategies). No `bot/__main__.py` is present; the actual runtime
  entrypoint is `main.py` at the project root.
- Runtime configuration:
  - `config.yaml` (committed, placeholders only — no secrets).
  - `.env` (gitignored, holds Binance keys, Telegram token, etc.).
- Existing scripts: `scripts/backtest.py`, `scripts/backtest_run.py`, `scripts/optimize_ma.py`,
  `scripts/download_history.py`, `scripts/validate.py`.

Deployment target (D009): Docker / Docker Compose on Ubuntu VPS. The Dockerfile produced by
this task must be compatible with that target, but the deployment runbook itself (T002) and
the registry push pipeline are out of scope here.

## Existing Project Context

- No `.github/` directory exists yet.
- No `Dockerfile` exists yet.
- No `.dockerignore` exists yet.
- `.gitignore` already excludes `.env`, `*.db`, `*.log`, `portfolio_state.json`, `.venv/`,
  caches, and `.claude/settings.local.json`. Mirror the spirit of `.gitignore` in
  `.dockerignore` (but `.dockerignore` is a separate file with its own syntax).
- Known pre-existing local quality-gate failures (do NOT fix here — report as follow-up):
  - `ruff check .`: 26 errors (E501 line-too-long, F811 redefinition, I001 unsorted imports,
    E402 module-level imports not at top), mostly in `scripts/`.
  - `mypy bot/`: 17 errors (import-untyped for pandas/ccxt/yaml; assignment/attr-defined/
    no-redef issues in `trade_logger.py`).
- The Windows `.pytest_tmp` lockup issue documented in done.md is a local-only artifact and
  does not affect Ubuntu CI runners.

## Code Project Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\`

## Workflow Root

`C:\Users\paolo\WORKSPACCIO\10_PROJECTS\trading-bot\workflow\tasks\`

## Files Likely Involved

- `.github/workflows/ci.yml` — new file
- `Dockerfile` — new file
- `.dockerignore` — new file

## Implementation Guidance

### `.github/workflows/ci.yml`

Use this skeleton. Use stable action versions (`actions/checkout@v4`, `actions/setup-python@v5`,
`docker/setup-buildx-action@v3`, `docker/build-push-action@v6`).

```yaml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt -r requirements-dev.txt
      - name: Run pytest
        run: python -m pytest

  lint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - name: Install ruff
        run: pip install -r requirements-dev.txt
      - name: Run ruff
        run: ruff check .

  type-check:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - name: Install dependencies
        run: |
          python -m pip install --upgrade pip
          pip install -r requirements.txt -r requirements-dev.txt
      - name: Run mypy
        run: mypy bot/

  docker-build:
    runs-on: ubuntu-latest
    needs: [test, lint, type-check]
    steps:
      - uses: actions/checkout@v4
      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3
      - name: Build image
        uses: docker/build-push-action@v6
        with:
          context: .
          push: false
          load: true
          tags: trading-bot:ci-${{ github.sha }}
```

Decisions embedded in this design:
- Parallel quality jobs for fast feedback and clear failure attribution.
- `docker-build` depends on all three quality jobs (`needs:`); a failing quality gate
  prevents image build.
- `push: false`, `load: true` — build only, no registry push, image loaded into the runner's
  local Docker so a future job could smoke-test it if needed.
- Image tag uses `github.sha` for traceability — no `latest` tag in CI.

### `Dockerfile`

```Dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install runtime dependencies first to maximise layer cache reuse.
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application sources (.dockerignore excludes the rest).
COPY bot ./bot
COPY scripts ./scripts
COPY main.py ./main.py
COPY config.yaml ./config.yaml

# Run as non-root.
RUN useradd --create-home --uid 1000 trader && chown -R trader:trader /app
USER trader

CMD ["python", "main.py"]
```

Notes:
- `python:3.12-slim` is the canonical small base for Python 3.12.
- `requirements-dev.txt` is intentionally NOT installed in the runtime image (CI uses it,
  the deployed bot does not need pytest/ruff/mypy).
- `config.yaml` is committed (placeholders only — no secrets). `.env` and credentials are
  injected at deploy time and are excluded by `.dockerignore` and by `.gitignore`.
- Entry point is `main.py`. If you find that `main.py` is not the correct entry, stop and
  report it instead of guessing.
- Do not add a HEALTHCHECK, ENTRYPOINT wrapper, or supervisor — keep the image minimal.

### `.dockerignore`

```
# Git
.git
.gitattributes
.gitignore

# Python caches and bytecode
__pycache__/
*.py[cod]
*$py.class
.mypy_cache/
.ruff_cache/
.pytest_cache/
.pytest_cache*/
.pytest_tmp/
.pytest_tmp*/
pytest_cache*/
pytest_tmp*/

# Virtual environments
.venv/
venv/
ENV/

# Secrets and local config
.env
.env.*
!.env.example

# Local databases and runtime state
*.db
*.sqlite
*.sqlite3
*.log
app.stderr.log
app.stdout.log
portfolio_state.json
/data/

# Tests and documentation (not needed at runtime)
tests/
docs/
workflow/
*.md

# Editor / IDE
.vscode/
.idea/
.DS_Store
Thumbs.db

# Claude/Codex local artifacts
.claude/
CLAUDE.local.md

# CI metadata (already deployed via the runner, not needed in the image)
.github/
```

## Constraints

- Work only on this task.
- Implement only inside Code Project Root.
- Do not modify `workflow/tasks/`, `workflow/memory/`, `feature.md`, `pending.md`,
  `active.md`, `review-gate.md`, `done.md`, or any project memory file.
- Do not modify `bot/`, `tests/`, `pytest.ini`, `ruff.toml`, `requirements.txt`,
  `requirements-dev.txt`, `config.yaml`, or `main.py`.
- Do not modify `.gitignore` (its current contents are already sufficient).
- Do not touch `.env` or any secret.
- Do not add registry credentials or any secret to CI.
- Do not push the image to any registry.
- Do not enable live trading. Do not modify the D011 readiness policy.
- Do not perform broad refactors.
- Do not delete files.
- Do not change public APIs.
- Do not fix the pre-existing 26 ruff + 17 mypy errors. Report them as a follow-up task.
- Do not commit. Do not push to git.
- Report every changed file.
- Report every command executed.

## Required Checks

1. After creating the three files, validate the workflow YAML and Dockerfile locally if
   tools are available:
   - `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` (always available).
   - `docker build -t trading-bot:ci-local .` if Docker is available on the runner machine.
   - If Docker is not available, state so explicitly — do NOT silently skip.
2. Run `python scripts/validate.py` to ensure no regression to the local quality gates
   from this task. Pre-existing ruff/mypy failures will persist — that is expected and
   acceptable (they were present before TASK-002 started).
3. If a check cannot be run, explain why. Do not suppress failures.

## Final Output Required

Return compact output to `workflow/tasks/codex/codex-output.md`:

- summary
- files changed
- commands run
- test results (per gate)
- risks
- follow-up tasks (must include: "fix pre-existing 26 ruff + 17 mypy errors before
  declaring CI green"; may include: "future T002 task — registry push + deployment runbook")
