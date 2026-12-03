"""Native training kit regression tests for source fidelity and role separation."""

from io import BytesIO

import pytest
from docx import Document
from pptx import Presentation
from pydantic import ValidationError

from app.builders import pptx, word
from app.skills.training_kit import TrainingInput, build


@pytest.fixture(autouse=True)
def database():
    yield


def source(language="en", **updates):
    return TrainingInput.model_validate(
        {
            "language": language,
            "title": "Document workflow 00123",
            "audience": "New team members",
            "objectives": ["Recognize source records"],
            "lessons": [
                {
                    "title": "Source fidelity",
                    "points": ["Keep record 00017.", "Do not approve payment."],
                    "exercise": "Compare both records.",
                    "trainer_note": "PRIVATE TRAINER NOTE",
                },
                {
                    "title": "Review",
                    "points": ["Check the original date."],
                },
            ],
            "assessment": [{"prompt": "Which source record?", "answer": "PRIVATE ANSWER KEY"}],
            **updates,
        }
    )


def native_text(plan):
    doc = Document(BytesIO(word.build(plan, professional_template=True)))
    return "\n".join(p.text.replace("\u200e", "") for p in doc.paragraphs)


@pytest.mark.parametrize("language", ["ar", "en"])
def test_training_kit_preserves_content_and_keeps_role_fields_separate(language):
    values = source(language)
    snapshot = values.model_dump()
    kit = build(values)
    trainer = native_text(kit.trainer)
    learner = native_text(kit.learner)
    presentation = Presentation(BytesIO(pptx.build(kit.deck)))
    deck = "\n".join(
        shape.text.replace("\u200e", "")
        for slide in presentation.slides
        for shape in slide.shapes
        if shape.has_text_frame
    )
    assert len(presentation.slides) == 4
    for text in (trainer, learner, deck):
        assert "00123" in text
        assert "Keep record 00017." in text
        assert "Do not approve payment." in text
        assert text.index("Source fidelity") < text.index("Review")
    for text in (trainer, learner):
        assert "Compare both records." in text
        assert "Which source record?" in text
    assert "PRIVATE TRAINER NOTE" in trainer
    assert "PRIVATE ANSWER KEY" in trainer
    for text in (learner, deck):
        assert "PRIVATE TRAINER NOTE" not in text
        assert "PRIVATE ANSWER KEY" not in text
    assert values.model_dump() == snapshot


@pytest.mark.parametrize(
    "changes",
    [
        {"objectives": []},
        {"lessons": []},
        {"lessons": [{"title": "Lesson", "points": []}]},
        {"lessons": [{"title": "Lesson", "points": ["x" * 151]}]},
        {"lessons": [{"title": "x" * 151, "points": ["Point"]}]},
        {"assessment": [{"prompt": "Question"}]},
        {"assessment": [{"prompt": "Question", "answer": ""}]},
        {"audience": "Team\u202e"},
        {"language": "bilingual"},
    ],
)
def test_invalid_training_input_is_rejected(changes):
    with pytest.raises(ValidationError):
        source(**changes)


def test_optional_assessment_is_not_invented():
    kit = build(source(assessment=[]))
    headings = [section.heading for section in kit.trainer.sections]
    assert "Assessment" not in headings
    assert "Answer key" not in headings
    assert "PRIVATE ANSWER KEY" not in native_text(kit.learner)


def test_mutated_lesson_is_revalidated_before_build():
    values = source()
    values.lessons[0].points.clear()
    with pytest.raises(ValidationError):
        build(values)
