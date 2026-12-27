"""Project integrity checker catches broken references and migration drift."""

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location(
    "check_project", ROOT / "scripts" / "check_project.py"
)
check_project = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_project)


def test_current_project_passes_integrity_checks():
    result = check_project.check(ROOT)
    assert result["errors"] == []
    assert result["ok"] is True
    assert result["python_files"] > 500


def test_checker_detects_missing_doc_link_and_bad_migration(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "a.md").write_text("[missing](missing.md)")
    (tmp_path / "migrations" / "versions").mkdir(parents=True)
    (tmp_path / "migrations" / "versions" / "m.py").write_text(
        'revision = "0001"\ndown_revision = None\n'
    )
    errors = check_project.check_links(tmp_path)
    assert errors == ["missing doc link: docs/a.md -> missing.md"]
    migration_errors, heads = check_project.migration_graph(tmp_path)
    assert migration_errors == [] and heads == ["0001"]
    (tmp_path / "migrations" / "versions" / "bad.py").write_text(
        'revision = "0001"\ndown_revision = None\n'
    )
    migration_errors, _ = check_project.migration_graph(tmp_path)
    assert any("duplicate migration revision" in item for item in migration_errors)
