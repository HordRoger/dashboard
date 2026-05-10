# Project Memory Index

## CLAUDE_LOAD_HINT

Load this file before reading project memory.

## CORE_FILES

- PROJECT-STATE.md
  Current project state, phase, stack, architecture, blockers.

- ACTIVE-TASKS.md
  Active, blocked, pending, and completed tasks.

- DECISIONS.md
  Accepted architectural and methodological decisions (D001–D008).

- SESSION-LOG.md
  Compact timeline of important sessions.

- PROJECT-LEXICON.md
  Project-specific terms, canonical names, and aliases.

## SOURCE_OF_TRUTH

- Project specification: ../../feature.md
- Architecture: ../../docs/architecture.md
- Setup guide: ../../docs/setup.md
- Current state: PROJECT-STATE.md
- Task state: ACTIVE-TASKS.md
- Decisions: DECISIONS.md

## RETRIEVAL_RULES

1. Read this file first.
2. Read PROJECT-STATE.md.
3. Read ACTIVE-TASKS.md.
4. Read DECISIONS.md only if an architectural or prior decision is relevant.
5. Read SESSION-LOG.md only for timeline questions.
6. Read docs/architecture.md for system structure questions.
7. Read docs/setup.md for install, config, or run command questions.
8. Do not load all files by default.

## DO_NOT

- Do not treat SESSION-LOG.md as source of truth.
- Do not duplicate feature.md content into memory files.
- Do not create verbose diary entries.
- Do not claim live trading is safe — see feature.md F002 and docs/setup.md for risk notes.

## HUMAN_NAVIGATION

- [[feature.md|Project Specification]]
- [[docs/architecture.md|Architecture]]
- [[docs/setup.md|Setup Guide]]
- [[workflow/memory/PROJECT-STATE.md|Project State]]
- [[workflow/memory/ACTIVE-TASKS.md|Active Tasks]]
- [[workflow/memory/DECISIONS.md|Decisions]]
- [[workflow/memory/PROJECT-LEXICON.md|Project Lexicon]]
- [[workflow/memory/SESSION-LOG.md|Session Log]]
