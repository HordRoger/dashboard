"""Generate workflow-state.json from markdown gate files for the GitHub Pages dashboard."""

import json
import re
from datetime import datetime, timezone
from pathlib import Path


WORKFLOW_ROOT = Path(__file__).parent.parent / "workflow" / "tasks"
OUT_FILE = Path(__file__).parent.parent / "docs" / "workflow-dashboard" / "workflow-state.json"

PHASE_MAP = {
    ("EMPTY", "OPEN"): "IDLE",
    ("CLAIMED", "OPEN"): "PREFLIGHT",
    ("CLAIMED", "LOCKED_BY_CODEX"): "CODEX_RUNNING",
    ("CODEX_DONE", "LOCKED_BY_REVIEW"): "REVIEW",
    ("REVIEW_PASSED", "REVIEW_PASSED"): "COMMIT_GATE",
    ("REVIEW_FAILED", "REVIEW_FAILED"): "CORRECTION",
    ("CODEX_FAILED", "CODEX_FAILED"): "FAILED",
}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return "UNKNOWN"


def _parse_pending(text: str) -> tuple[dict[str, dict], list[dict], int, int]:
    """Return (tasks_by_id, pending_list, completed_count, total_pending)."""
    tasks_by_id: dict[str, dict] = {}
    pending_list: list[dict] = []
    completed_count = 0

    if not text or text == "UNKNOWN":
        return tasks_by_id, pending_list, completed_count, 0

    blocks = re.split(r"^## TASK-ID: ", text, flags=re.MULTILINE)
    for block in blocks[1:]:
        lines = block.splitlines()
        task_id = lines[0].strip()
        fields: dict[str, str] = {}
        for line in lines[1:]:
            m = re.match(r"^(State|Priority|Type|Owner|Started At|Completed At): (.+)", line)
            if m:
                fields[m.group(1)] = m.group(2).strip()

        obj_match = re.search(
            r"### Objective\s*\n\n(.*?)(?=^###|\Z)", block, re.DOTALL | re.MULTILINE
        )
        objective = ""
        if obj_match:
            objective = obj_match.group(1).strip().split("\n")[0][:120]

        state = fields.get("State", "UNKNOWN")
        entry = {
            "id": task_id,
            "state": state,
            "priority": fields.get("Priority", ""),
            "type": fields.get("Type", ""),
            "objective": objective,
            "started_at": fields.get("Started At", ""),
        }
        tasks_by_id[task_id] = entry

        if state == "PENDING":
            pending_list.append(entry)
        elif state == "COMPLETED":
            completed_count += 1

    return tasks_by_id, pending_list, completed_count, len(pending_list)


def _parse_done(text: str) -> list[dict]:
    """Return completed task list, newest first, deduplicated by task ID."""
    if not text or text == "UNKNOWN":
        return []

    results: list[dict] = []
    seen: set[str] = set()

    pattern = re.compile(
        r"^## (TASK-\d+) — (REVIEW_PASSED|REVIEW_FAILED) — (\d{4}-\d{2}-\d{2})",
        re.MULTILINE,
    )
    matches = list(pattern.finditer(text))

    for i, m in enumerate(matches):
        task_id = m.group(1)
        if task_id in seen:
            continue
        seen.add(task_id)

        review_result = m.group(2)
        completed_at = m.group(3)
        block_start = m.end()
        block_end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        block = text[block_start:block_end]

        source_feature = ""
        sf_m = re.search(r"^Source Feature: (.+)", block, re.MULTILINE)
        if sf_m:
            source_feature = sf_m.group(1).strip()

        checklist_passed = None
        checklist_total = None
        cl_m = re.search(r"(\d+)/(\d+) checklist items", block)
        if cl_m:
            checklist_passed = int(cl_m.group(1))
            checklist_total = int(cl_m.group(2))

        entry: dict = {
            "id": task_id,
            "review_result": review_result,
            "completed_at": completed_at,
            "source_feature": source_feature,
        }
        if checklist_passed is not None:
            entry["checklist_passed"] = checklist_passed
            entry["checklist_total"] = checklist_total

        results.append(entry)

    return results


def _derive_active_task(active_val: str, tasks_by_id: dict[str, dict]) -> dict | None:
    if active_val in ("EMPTY", "UNKNOWN", ""):
        return None
    task = tasks_by_id.get(active_val)
    if task:
        return {
            "id": task["id"],
            "objective": task["objective"],
            "type": task["type"],
            "priority": task["priority"],
            "state": task["state"],
            "started_at": task["started_at"],
        }
    return {"id": active_val, "state": "UNKNOWN"}


def build_state(root: Path) -> dict:
    tasks_dir = root / "workflow" / "tasks"

    active_val = _read(tasks_dir / "active.md")
    review_val = _read(tasks_dir / "review-gate.md")
    pending_text = _read(tasks_dir / "pending.md")
    done_text = _read(tasks_dir / "done.md")

    phase = PHASE_MAP.get((active_val, review_val), "UNKNOWN")

    tasks_by_id, pending_list, completed_count, pending_count = _parse_pending(pending_text)
    completed_tasks = _parse_done(done_text)

    passed = sum(1 for t in completed_tasks if t["review_result"] == "REVIEW_PASSED")
    total_reviewed = len(completed_tasks)
    pass_rate = round(passed / total_reviewed * 100, 1) if total_reviewed else 0.0

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "workflow_phase": phase,
        "gate": {
            "active": active_val,
            "review": review_val,
        },
        "active_task": _derive_active_task(active_val, tasks_by_id),
        "stats": {
            "total_completed": completed_count,
            "total_pending": pending_count,
            "pass_rate_pct": pass_rate,
        },
        "pending_tasks": pending_list,
        "completed_tasks": completed_tasks,
    }


def main() -> None:
    root = Path(__file__).parent.parent
    state = build_state(root)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(state, indent=2), encoding="utf-8")
    print(f"Written: {OUT_FILE}")
    print(f"  phase={state['workflow_phase']}  completed={state['stats']['total_completed']}  pending={state['stats']['total_pending']}")


if __name__ == "__main__":
    main()
