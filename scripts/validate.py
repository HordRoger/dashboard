"""Local validation script - runs all project quality gates."""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).parent.parent
PYTHON = sys.executable

GATES: list[tuple[str, list[str]]] = [
    ("pytest", [PYTHON, "-m", "pytest"]),
    ("ruff", [PYTHON, "-m", "ruff", "check", "."]),
    ("mypy", [PYTHON, "-m", "mypy", "bot/"]),
]


def main() -> int:
    failed: list[str] = []

    for name, cmd in GATES:
        print(f"\n{'=' * 60}", flush=True)
        print(f"GATE: {name}", flush=True)
        print("=" * 60, flush=True)

        result = subprocess.run(cmd, cwd=PROJECT_ROOT)
        if result.returncode != 0:
            failed.append(name)

    print(f"\n{'=' * 60}", flush=True)
    if failed:
        print(f"FAIL  gates failed: {', '.join(failed)}")
        return 1

    print("PASS  all gates passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
