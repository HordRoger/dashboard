# Project Memory Index

## CLAUDE_LOAD_HINT

Load this file before reading project memory.

## CORE_FILES

- PROJECT-STATE.md
  Current project state summary.

- ACTIVE-TASKS.md
  Active, blocked, pending, and completed tasks.

- DECISIONS.md
  Accepted project decisions.

- SESSION-LOG.md
  Compact timeline of important sessions.

- PROJECT-LEXICON.md
  Project-specific terms and canonical names.

## SOURCE_OF_TRUTH

- Project specification: ../../feature.md
- Current state: PROJECT-STATE.md
- Task state: ACTIVE-TASKS.md
- Decisions: DECISIONS.md

## RETRIEVAL_RULES

1. Read this file first.
2. Read PROJECT-STATE.md.
3. Read ACTIVE-TASKS.md.
4. Read DECISIONS.md only if architecture or prior decision matters.
5. Read SESSION-LOG.md only for timeline questions.
6. Do not load all files by default.

## DO_NOT

- Do not treat SESSION-LOG.md as source of truth.
- Do not duplicate feature.md into memory files.
- Do not create verbose diary entries.
