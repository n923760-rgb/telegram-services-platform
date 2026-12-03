"""Literal application kit preserves the CV and selected evidence without invented claims."""

from io import BytesIO

import pytest
from docx import Document
from pydantic import ValidationError

from app.builders import word
from app.skills.job_application import Application, build


@pytest.fixture(autouse=True)
def database():
    yield


def application(language="en", **updates):
    return Application.model_validate(
        {
            "cv": {
                "language": language,
                "cv_type": "graduate",
                "full_name": "Sam Example",
                "contact": "demo@example.invalid",
                "education": "Business diploma, 2026",
                "skills": "Excel\nDocument preparation",
                "certifications": "Credential 00017",
            },
            "position": "Office assistant",
            "employer": "Example Company",
            "reference": "00123",
            "evidence_ids": ["skills:2", "certifications:1"],
            "requirements": ["Excel reporting", "Project management"],
            **updates,
        }
    )


def text(plan):
    native = Document(BytesIO(word.build(plan, professional_template=True)))
    return "\n".join(p.text.replace("\u200e", "") for p in native.paragraphs)


@pytest.mark.parametrize("language", ["ar", "en"])
def test_native_kit_preserves_source_and_does_not_invent_experience(language):
    values = application(language)
    snapshot = values.model_dump()
    result = build(values)
    resume, letter, interview = (text(plan) for plan in (result.cv, result.letter, result.interview))
    for item in (
        "Sam Example",
        "demo@example.invalid",
        "Business diploma, 2026",
        "Excel",
        "Document preparation",
        "Credential 00017",
    ):
        assert item in resume
    for item in ("Example Company", "Office assistant", "00123", "Document preparation", "00017"):
        assert item in letter
        assert item in interview
    assert "Project management" not in resume and "Project management" not in letter
    assert "Project management" in interview
    assert "demo@example.invalid" not in interview
    assert "demo@example.invalid" not in letter
    assert "Business diploma" not in letter
    assert "Experience" not in [section.heading for section in result.cv.sections]
    assert "الخبرات العملية" not in [section.heading for section in result.cv.sections]
    assert values.model_dump() == snapshot
    assert result.cv.layout == "resume"


@pytest.mark.parametrize(
    "ids",
    [
        [],
        ["contact:1"],
        ["experience:1"],
        ["skills:0"],
        ["skills:1", "skills:1"],
        ["unknown:1"],
    ],
)
def test_evidence_must_select_existing_distinct_career_segments(ids):
    with pytest.raises(ValidationError):
        application(evidence_ids=ids)


def test_optional_motivation_preserved_and_reference_not_invented():
    result = build(application(reference=None, motivation="I would like to learn the workflow."))
    letter = text(result.letter)
    assert "I would like to learn the workflow." in letter
    assert "Reference:" not in letter and "00123" not in letter


def test_mutated_input_is_revalidated():
    values = application()
    values.evidence_ids.append("contact:1")
    with pytest.raises(ValidationError):
        build(values)


def test_bilingual_cv_rejected_without_silent_language_conversion():
    with pytest.raises(ValidationError):
        application("bilingual")


def test_missing_requirements_rejected():
    with pytest.raises(ValidationError):
        application(requirements=[])
