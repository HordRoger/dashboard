# Codex Output — TASK-002

## Summary
Implemented the trading-bot CI/CD pipeline per TASK-002: created `.github/workflows/ci.yml`
(parallel test/lint/type-check jobs feeding a `docker-build` gate), `Dockerfile`
(python:3.12-slim, runtime deps only, non-root `trader` user, `CMD python main.py`), and
`.dockerignore` (excludes git, caches, secrets, runtime state, tests, docs, workflow,
.claude, *.md, .github). Files match the prompt skeletons verbatim. Local sanity checks:
YAML parses OK, pytest passes (94/94), ruff and mypy show the documented pre-existing
26+17 errors (no new failures), Docker is not installed on this Windows machine so the
local `docker build` could not be exercised.

## Files Changed
- `.github/workflows/ci.yml` — created — 4-job CI pipeline (test, lint, type-check in
  parallel; docker-build gated on `needs: [test, lint, type-check]`, `push: false`,
  `load: true`, tag `trading-bot:ci-${{ github.sha }}`).
- `Dockerfile` — created — `python:3.12-slim`, installs only `requirements.txt`, copies
  `bot/`, `scripts/`, `main.py`, `config.yaml`, creates non-root `trader` user (uid 1000),
  `CMD ["python", "main.py"]`.
- `.dockerignore` — created — excludes `.git`, `__pycache__`, `.mypy_cache`, `.ruff_cache`,
  `.pytest_cache*`, `.pytest_tmp*`, `.venv`/`venv`/`ENV`, `.env*` (allowing `.env.example`),
  `*.db`/`*.sqlite*`/`*.log`, `app.std{out,err}.log`, `portfolio_state.json`, `/data/`,
  `tests/`, `docs/`, `workflow/`, `*.md`, editor dirs, `.claude/`, `.github/`.

## Commands Run
- `mkdir -p .github/workflows` — 0 — directory created.
- `python -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"` — 1 — system
  Python has no PyYAML; re-ran via `.venv/Scripts/python.exe`.
- `./.venv/Scripts/python.exe -c "import yaml; yaml.safe_load(...); print('YAML OK')"` —
  0 — printed `YAML OK`.
- `docker --version` (bash) — 127 — `docker: command not found`.
- `docker --version` (PowerShell) — non-zero — `Termine 'docker' non riconosciuto`
  (Italian: command not recognized). Docker Desktop / Docker CLI is not installed locally.
- `git status --short` — 0 — pre-existing modifications by orchestrator on workflow/* plus
  three new untracked items: `.dockerignore`, `.github/`, `Dockerfile` (no other paths
  touched).
- `./.venv/Scripts/python.exe scripts/validate.py` — 1 — pytest 94/94 PASS; ruff FAIL 26
  (pre-existing); mypy FAIL 17 (pre-existing). Exit 1 is the expected baseline state per
  `workflow/tasks/done.md`.

## Test Results
GATE: pytest — PASS — 94 passed in 3.17s (asyncio strict mode, configfile pytest.ini,
testpaths=tests). One unrelated pandas_ta `Pandas4Warning` is a known upstream warning,
not an error.

GATE: ruff — FAIL — 26 errors. Identical to the pre-existing baseline documented in the
prompt (E501 line-too-long, F811 redefinition of `log_order`, I001 unsorted imports, E402
module-level imports after `sys.path.insert`). Affected paths: `bot/core/portfolio.py`,
`bot/persistence/trade_logger.py`, `bot/strategies/ensemble.py`, `main.py`,
`scripts/backtest.py`, `scripts/backtest_run.py`, `scripts/download_history.py`,
`scripts/optimize_ma.py`. No new errors introduced. None of the affected files were
modified by this task.

GATE: mypy — FAIL — 17 errors in 12 files. Identical to the pre-existing baseline
(`import-untyped` for pandas/ccxt/yaml; `assignment`/`attr-defined`/`no-redef` in
`bot/persistence/trade_logger.py`). No new errors introduced.

GATE: yaml-validate — PASS — `yaml.safe_load(open('.github/workflows/ci.yml'))` returned
a valid dict; output `YAML OK`.

GATE: docker-build — UNAVAILABLE — `docker` is not installed on the local Windows machine
(bash exit 127, PowerShell command-not-found). Could not exercise `docker build -t
trading-bot:ci-local .`. The Dockerfile is syntactically standard and uses the same
instructions as the prompt's canonical skeleton; CI runners on `ubuntu-latest` will build
it via `docker/build-push-action@v6`.

## Risks
- Dockerfile was not built locally because Docker is unavailable. The first GitHub Actions
  run on `main` (or a PR) will be the first real build. The Dockerfile is small and matches
  the prompt's exact skeleton, so this risk is low, but a follow-up smoke build in CI
  should be observed before relying on the image.
- Pre-existing ruff (26) and mypy (17) errors will cause `lint` and `type-check` jobs in
  the new CI workflow to FAIL on the very first run, which in turn blocks `docker-build`
  via `needs:`. This is by design (CI must reflect repository reality), but the project
  cannot claim "CI green" until the debt is cleared.
- `actions/setup-python@v5` with `cache: pip` requires `requirements*.txt` to exist at the
  repo root (they do). If those filenames change, cache config must be updated.
- `docker/build-push-action@v6` resolves the build context from the repo root; the
  `.dockerignore` excludes `tests/`, `docs/`, `workflow/`, `.git/`, `.venv/`, `.env*`,
  `*.db`, etc., so the build context stays small and free of secrets.
- Image is not pushed to any registry (per scope). A future task must add registry
  credentials via OIDC or a scoped PAT (not as a long-lived `DOCKER_PASSWORD` secret) when
  push is enabled.

## Follow-up Tasks
- Fix pre-existing 26 ruff + 17 mypy errors before declaring CI green. Suggested split:
  ruff auto-fix the I001 imports and E501 long-line items in `scripts/`, then address the
  `trade_logger.py` `log_order` redefinition (F811 / `no-redef`) and the Path-typed
  `db_path` (`assignment` / `attr-defined`) by hand. For mypy `import-untyped` errors on
  pandas/yaml, add `pandas-stubs` and `types-PyYAML` to `requirements-dev.txt` and add a
  targeted `[mypy-ccxt.*]` `ignore_missing_imports` section (ccxt has no published stubs).
- T002 (deployment runbook): add `docs/deploy.md` covering VPS bootstrap, Docker Compose
  service, env-var injection (.env mounted read-only), live-mode opt-in checklist (D011
  gates), start/stop/update/rollback/logs/emergency shutdown procedures.
- Future CI extension: registry push pipeline (separate workflow, manual
  `workflow_dispatch` trigger only, OIDC auth, image scanning, SBOM) — out of scope for
  TASK-002.
- Consider adding a `concurrency:` block to `ci.yml` so superseded pushes on the same ref
  are auto-cancelled; not required by acceptance criteria.
- Consider a lightweight smoke job after `docker-build` that runs `docker run --rm
  trading-bot:ci-${{ github.sha }} python -c "import bot; print('import OK')"` to catch
  packaging regressions; not required by acceptance criteria.

## Compliance Confirmation
- Modified only the three permitted files: YES — created `.github/workflows/ci.yml`,
  `Dockerfile`, `.dockerignore`. No other file was created, edited, or deleted by this
  task. The `M` entries in `git status` on `workflow/memory/ACTIVE-TASKS.md`,
  `workflow/tasks/active.md`, `workflow/tasks/codex/current-codex-prompt.md`,
  `workflow/tasks/pending.md`, `workflow/tasks/review-gate.md` were already present at
  task start (orchestrator setup) and were not touched by Codex Runner.
- Did not modify workflow/, bot/, tests/, scripts/, config files, secrets, or memory: YES.
- Did not commit or push: YES — no `git add`, `git commit`, or `git push` was run.

## Classification
CODEX_DONE — three permitted files created and verified; YAML parses; pytest still 94/94;
ruff and mypy unchanged from documented pre-existing baseline (26 + 17); Docker build could
not be exercised because Docker is not installed locally (reported, not silently skipped);
no out-of-scope file was touched; no commit or push performed.
