"""Record live-readiness evidence: paper start date and operator approval."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Record live-readiness evidence (paper start date and operator approval)"
    )
    parser.add_argument(
        "--approve",
        action="store_true",
        help="Set operator_approval to true",
    )
    parser.add_argument(
        "--notes",
        type=str,
        default="",
        help="Optional operator notes",
    )
    args = parser.parse_args()

    readiness_file = PROJECT_ROOT / "live_readiness.json"

    # Load existing data or start fresh
    data: dict = {}
    if readiness_file.exists():
        try:
            with readiness_file.open() as f:
                data = json.load(f)
        except (json.JSONDecodeError, OSError) as e:
            print(f"Warning: could not read {readiness_file}: {e}", file=sys.stderr)

    # Set paper_start_date once on first run
    if "paper_start_date" not in data:
        data["paper_start_date"] = date.today().isoformat()
        print(f"Recorded paper_start_date: {data['paper_start_date']}")
    else:
        print(f"paper_start_date already set: {data['paper_start_date']}")

    # Update operator_approval if --approve flag is provided
    if args.approve:
        data["operator_approval"] = True
        print("Set operator_approval: true")
    else:
        if "operator_approval" not in data:
            data["operator_approval"] = False
        print(f"operator_approval: {data['operator_approval']}")

    # Update operator_notes if provided
    if args.notes:
        data["operator_notes"] = args.notes
        print(f"Updated operator_notes: {args.notes}")
    elif "operator_notes" not in data and not args.notes:
        # Keep existing notes or leave unset
        pass

    # Always update last_updated
    data["last_updated"] = datetime.now(timezone.utc).isoformat()

    # Write back
    try:
        with readiness_file.open("w") as f:
            json.dump(data, f, indent=2)
        print(f"Wrote {readiness_file}")
        return 0
    except OSError as e:
        print(f"Error: could not write {readiness_file}: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
