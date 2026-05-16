# Active Work Queue

## TASK-ID: TASK-010

State: REVIEW_PASSED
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

