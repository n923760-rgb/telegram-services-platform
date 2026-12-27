"""Workflow portfolio CLI contract (no network, provider or database writes)."""

import json

from app.workflows.__main__ import main, snapshot


def test_snapshot_covers_customer_portfolio_without_internal_plugins():
    data = snapshot()
    assert data["workflow_count"] == 7
    assert data["service_count"] == 18
    assert data["choices_count"] == 20
    slugs = {
        choice["service"]["slug"] for group in data["workflows"] for choice in group["choices"]
    }
    assert "echo" not in slugs and "local_ocr" not in slugs
    cv = next(group for group in data["workflows"] if group["slug"] == "cv")
    assert [choice["key"] for choice in cv["choices"]] == ["cv_pdf", "cv_text", "cv_new"]


def test_json_and_human_output(capsys):
    assert main(["--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["workflow_count"] == 7
    assert main(["--lang", "en"]) == 0
    text = capsys.readouterr().out
    assert "7 outcomes / 18 services / 20 choices" in text
    assert "- cv: " in text
    assert "cv_text: Edit an existing CV from text -> cv_formatting" in text
