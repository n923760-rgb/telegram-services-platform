"""Offline integrity check for acceptance artifacts before human review."""

import argparse
import hashlib
import json
import re
from pathlib import Path


def verify(root):
    root = Path(root)
    report_path = root / "report.json"
    if root.is_symlink() or report_path.is_symlink():
        raise ValueError("unsafe review path")
    report = json.loads(report_path.read_text(encoding="utf-8"))
    seen = set()
    count = 0
    for row in report["cases"]:
        case = row["case"]
        if not re.fullmatch(r"[a-z0-9_]+", case) or case in seen:
            raise ValueError("invalid case")
        seen.add(case)
        directory = root / case
        if directory.is_symlink():
            raise ValueError("unsafe case path")
        names = set()
        for artifact in row.get("artifacts", []):
            name = artifact["name"]
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in {".", ".."} or name in names:
                raise ValueError("invalid artifact name")
            names.add(name)
            path = directory / name
            if path.is_symlink() or not path.is_file():
                raise ValueError("missing or unsafe artifact")
            size = artifact["bytes"]
            if type(size) is not int or size <= 0 or path.stat().st_size != size:
                raise ValueError("artifact size mismatch")
            if artifact.get("size_bytes", size) != size:
                raise ValueError("inconsistent artifact size")
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            if digest != artifact["sha256"]:
                raise ValueError("artifact digest mismatch")
            count += 1
        if row["status"] == "PASS" and not names:
            raise ValueError("passing case has no artifacts")
        if directory.exists() and {item.name for item in directory.iterdir()} != names:
            raise ValueError("unexpected artifact")
    if {item.name for item in root.iterdir()} - (seen | {"report.json"}):
        raise ValueError("unexpected review directory entry")
    if not count:
        raise ValueError("no artifacts to review")
    return {
        "integrity": "PASS",
        "artifacts": count,
        "visual_review": "NOT_PERFORMED",
        "launch_status": "NOT_ASSESSED",
    }


def review_checklist(root):
    """Prepare pending review tasks, never infer approval from integrity."""
    result = verify(root)
    report = json.loads((Path(root) / "report.json").read_text(encoding="utf-8"))
    tasks = []
    for row in report["cases"]:
        if row["status"] != "PASS":
            continue
        tasks.append(
            {
                "case": row["case"],
                "status": "PENDING",
                "artifacts": [
                    {"name": artifact["name"], "sha256": artifact["sha256"]}
                    for artifact in row["artifacts"]
                ],
                "checks": [
                    "Compare delivered content with the original source.",
                    "Inspect readability and layout in the intended customer viewer.",
                    *row.get("manual_review_checks", []),
                ],
            }
        )
    return result | {"review_tasks": tasks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("results", type=Path)
    parser.add_argument("--checklist", action="store_true")
    args = parser.parse_args()
    try:
        result = (review_checklist if args.checklist else verify)(args.results)
    except (OSError, ValueError, KeyError, TypeError):
        print(json.dumps({"integrity": "FAIL", "launch_status": "NOT_ASSESSED"}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
