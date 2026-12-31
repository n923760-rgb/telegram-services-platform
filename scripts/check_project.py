#!/usr/bin/env python3
"""Read-only project integrity checks for source, i18n, docs and migrations."""

from __future__ import annotations

import argparse
import ast
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REQUIRED = (
    "pyproject.toml",
    "requirements.lock",
    "Dockerfile",
    "docker-compose.yml",
    "alembic.ini",
    "README.md",
    "AGENTS.md",
)
FORBIDDEN_PARTS = {
    ".env",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    "data",
    "backups",
}
LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
REVISION = re.compile(r'^revision\s*=\s*"([^"]+)"', re.MULTILINE)
DOWN = re.compile(r"^down_revision\s*=\s*(.*)$", re.MULTILINE)


def check_sources(root: Path):
    errors, count = [], 0
    for path in root.rglob("*.py"):
        if any(part in {".venv", ".git", "__pycache__"} for part in path.parts):
            continue
        count += 1
        try:
            ast.parse(path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeError) as error:
            errors.append(f"python parse: {path.relative_to(root)}: {error}")
    return errors, count


def check_i18n(root: Path):
    errors, catalogs = [], {}
    for language in ("ar", "en"):
        path = root / "app" / "i18n" / f"{language}.json"
        try:
            catalog = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            errors.append(f"i18n parse: {path.relative_to(root)}: {error}")
            continue
        if not isinstance(catalog, dict):
            errors.append(f"i18n is not an object: {path.relative_to(root)}")
            continue
        empty = [key for key, value in catalog.items() if not str(value).strip()]
        if empty:
            errors.append(f"i18n empty values: {path.relative_to(root)}: {empty[:5]}")
        catalogs[language] = set(catalog)
    if len(catalogs) == 2:
        missing = sorted(catalogs["ar"] ^ catalogs["en"])
        if missing:
            errors.append(f"i18n key mismatch: {missing[:10]}")
    return errors


def migration_graph(root: Path):
    errors, revisions, downs = [], {}, {}
    for path in sorted((root / "migrations" / "versions").glob("*.py")):
        text = path.read_text(encoding="utf-8")
        rev = REVISION.search(text)
        down = DOWN.search(text)
        if not rev or not down:
            errors.append(f"migration missing revision metadata: {path.name}")
            continue
        revision = rev.group(1)
        if revision in revisions:
            errors.append(f"duplicate migration revision: {revision}")
        revisions[revision] = path
        raw = down.group(1).strip()
        try:
            value = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            errors.append(f"migration down_revision not literal: {path.name}")
            continue
        downs[revision] = value
    heads = [rev for rev in revisions if rev not in {v for v in downs.values() if v}]
    for revision, value in downs.items():
        if value and value not in revisions:
            errors.append(f"migration {revision} points to missing {value}")
    if len(heads) != 1:
        errors.append(f"migration graph must have one head, found {sorted(heads)}")
    return errors, sorted(heads)


def check_links(root: Path):
    errors = []
    files = [root / "README.md", root / "README_AR.md", *(root / "docs").glob("*.md")]
    for page in files:
        if not page.is_file():
            continue
        text = page.read_text(encoding="utf-8")
        for target in LINK.findall(text):
            target = target.split("#", 1)[0].strip()
            if not target or target.startswith(("http://", "https://", "mailto:", "tel:")):
                continue
            if not target.endswith(".md"):
                continue
            if not (page.parent / target).resolve().exists():
                errors.append(f"missing doc link: {page.relative_to(root)} -> {target}")
    return errors


def forbidden_tracked(root: Path):
    errors = []
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z"],
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return errors, False
    for raw in result.stdout.split(b"\0"):
        if not raw:
            continue
        path = raw.decode("utf-8", "replace")
        parts = set(Path(path).parts)
        if parts & FORBIDDEN_PARTS or Path(path).name == ".env":
            errors.append(f"forbidden tracked file: {path}")
    return errors, True


def check(root: Path = ROOT):
    errors = []
    for name in REQUIRED:
        if not (root / name).is_file():
            errors.append(f"required file missing: {name}")
    source_errors, count = check_sources(root)
    errors.extend(source_errors)
    errors.extend(check_i18n(root))
    migration_errors, heads = migration_graph(root)
    errors.extend(migration_errors)
    errors.extend(check_links(root))
    tracked_errors, has_git = forbidden_tracked(root)
    errors.extend(tracked_errors)
    return {
        "ok": not errors,
        "python_files": count,
        "migration_head": heads[0] if len(heads) == 1 else heads,
        "git_checked": has_git,
        "errors": errors,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = check(Path(__file__).resolve().parent.parent)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    elif result["ok"]:
        print(
            f"OK: {result['python_files']} Python files parse; i18n/docs/migrations "
            f"clean; migration head {result['migration_head']}"
        )
    else:
        print("\n".join(result["errors"]))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
