# Codex Task: TASK-010 — Align documented environment variable contract

## Context

trading-bot uses pydantic-settings which reads nested environment variable names like `EXCHANGE__API_KEY`. However, documentation and `.env.example` may still reference friendlier aliases like `BINANCE_API_KEY`. This task audits the runtime contract and aligns the documentation to match actual behavior.

## Objective

Audit the environment variable contract by inspecting `bot/config/settings.py` for the authoritative field names and their `validation_alias` / `env` settings. Then update `.env.example`, `docs/setup.md`, and any other documentation files to document the correct env var names without runtime code changes.

## Acceptance Criteria

1. `python scripts/validate.py` exits 0 (documentation-only changes; all tests must pass).
2. pytest passes with no regressions (current baseline: 105 tests).
3. `.env.example` documents the authoritative env var names as used by the runtime.
4. `.env.example` includes a comment explaining the `EXCHANGE__` (nested) prefix convention.
5. `docs/setup.md` is updated to reference the correct env var names.
6. `README.md` is checked for stale env var references and corrected if found.
7. `docs/architecture.md` is checked for stale env var references and corrected if found.
8. No source code in `bot/` is modified unless a comment or docstring contains a stale env var name (documentation fixes only).
9. No runtime behavior is changed.
10. `ruff check .` reports 0 errors.
11. `mypy bot/` reports 0 errors.

## Implementation Guide

### Step 1: Audit the runtime contract

- Read `bot/config/settings.py` carefully.
- Identify all pydantic Field definitions and their `validation_alias` / `env` settings.
- Note the exact environment variable names the runtime expects (e.g., `EXCHANGE__API_KEY` vs `BINANCE_API_KEY`).
- Create a mapping: field_name -> authoritative_env_var_name.

### Step 2: Update `.env.example`

- Read the current `.env.example`.
- Replace all env var names with the authoritative ones from Step 1.
- Add a comment block explaining the `EXCHANGE__` (nested) prefix convention and why it is used.
- Ensure the file is valid and readable by a human operator.

### Step 3: Update `docs/setup.md`

- Read the current `docs/setup.md`.
- Find the section(s) that describe environment variables.
- Update all env var names to match the authoritative contract.
- Ensure consistency with the `.env.example` changes.

### Step 4: Check other docs

- Search `README.md` for references to env var names (e.g., `BINANCE_API_KEY`).
- Search `docs/architecture.md` for references to env var names.
- Correct any stale references found.

### Step 5: Check source code docstrings

- Use grep to find any comment or docstring in `bot/` that mentions env var names.
- If found and stale, update the docstring (documentation-only, no logic change).
- Do NOT change source code logic, only documentation.

### Step 6: Verify

- Run `python scripts/validate.py` — must exit 0.
- Run `pytest` — must pass with no regressions.
- Check `git status --short` — only documentation files should be modified.

## Constraints

- Do not modify `feature.md`, `CLAUDE.md`, `.github/`, `Dockerfile`, `.dockerignore`, `requirements*.txt`, `mypy.ini`, `pytest.ini`, `ruff.toml`, `.gitignore`, or `config.yaml`.
- Do not change runtime behavior.
- Do not commit. Do not push.
- Documentation fixes only.

## Files to Modify

- `.env.example` — align with authoritative env var names and add convention explanation
- `docs/setup.md` — update env var table or instructions
- `README.md` — correct stale env var references if present
- `docs/architecture.md` — correct stale env var references if present
- Source code docstrings in `bot/` — correct only if they mention env var names (docs-only, no logic change)

## Output

Report every changed file and every command executed. Include:
- File paths of modified files
- A brief description of each change
- Command(s) run to verify (validate.py, pytest, ruff check, mypy check)
- Test results before/after (should be 105/105 PASS, 0 ruff, 0 mypy)

Working directory: C:\Users\paolo\WORKSPACCIO\PROJECTS\trading-bot
