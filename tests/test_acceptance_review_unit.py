import hashlib
import json

import pytest

from app.ops.acceptance_review import review_checklist, verify


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.fixture
def bundle(tmp_path):
    folder = tmp_path / "cv_ar"
    folder.mkdir()
    data = b"example artifact"
    (folder / "cv.pdf").write_bytes(data)
    report = {
        "cases": [
            {
                "case": "cv_ar",
                "status": "PASS",
                "artifacts": [
                    {
                        "name": "cv.pdf",
                        "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(),
                    }
                ],
            }
        ]
    }
    (tmp_path / "report.json").write_text(json.dumps(report))
    return tmp_path


def test_verified_bundle_does_not_claim_visual_approval(bundle):
    assert verify(bundle) == {
        "integrity": "PASS",
        "artifacts": 1,
        "visual_review": "NOT_PERFORMED",
        "launch_status": "NOT_ASSESSED",
    }


@pytest.mark.parametrize("change", ["tamper", "missing", "extra", "symlink", "traversal"])
def test_invalid_bundle_rejected(bundle, change):
    path = bundle / "cv_ar" / "cv.pdf"
    if change == "tamper":
        path.write_bytes(b"Example artifact")
    elif change == "missing":
        path.unlink()
    elif change == "extra":
        path.with_name("extra.pdf").write_bytes(b"extra")
    elif change == "symlink":
        target = bundle / "other.pdf"
        path.rename(target)
        path.symlink_to(target)
    else:
        report_path = bundle / "report.json"
        report = json.loads(report_path.read_text())
        report["cases"][0]["artifacts"][0]["name"] = "../cv.pdf"
        report_path.write_text(json.dumps(report))
    with pytest.raises(ValueError):
        verify(bundle)


def test_unreported_case_directory_rejected(bundle):
    extra = bundle / "unreported"
    extra.mkdir()
    (extra / "result.pdf").write_bytes(b"unreported")
    with pytest.raises(ValueError, match="unexpected review directory entry"):
        verify(bundle)


def test_checklist_binds_pending_review_to_artifact_digest(bundle):
    report_path = bundle / "report.json"
    report = json.loads(report_path.read_text())
    report["cases"][0]["manual_review_checks"] = ["Inspect Arabic text on mobile."]
    report_path.write_text(json.dumps(report))
    result = review_checklist(bundle)
    task = result["review_tasks"][0]
    assert task["status"] == "PENDING"
    assert task["artifacts"][0]["sha256"] == report["cases"][0]["artifacts"][0]["sha256"]
    assert "Inspect Arabic text on mobile." in task["checks"]
    assert result["launch_status"] == "NOT_ASSESSED"


def test_checklist_rejects_changed_artifact(bundle):
    (bundle / "cv_ar" / "cv.pdf").write_bytes(b"Example artifact")
    with pytest.raises(ValueError, match="artifact digest mismatch"):
        review_checklist(bundle)
