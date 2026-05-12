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
