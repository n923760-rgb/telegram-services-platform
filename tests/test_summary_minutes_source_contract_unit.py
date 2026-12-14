import pytest
from pydantic import ValidationError

from app.services.meeting_minutes.schema import Inputs as MinutesInputs
from app.services.meeting_minutes.schema import classification_schema, document
from app.services.text_summary.schema import Inputs as SummaryInputs
from app.services.text_summary.schema import render, summary_schema


@pytest.mark.parametrize(
    ("language", "lines", "point"),
    [
        (
            "en",
            ["Order 00123 remains pending.", "Payment is 125.50 SAR."],
            "Order 00123 is pending.",
        ),
        ("ar", ["الطلب 00123 معلق.", "المبلغ 125.50 SAR."], "الطلب 00123 معلق."),
    ],
)
def test_summary_preserves_cited_identifier_and_original(language, lines, point):
    values = SummaryInputs(text="\n".join(lines), language=language, length="short")
    schema = summary_schema(values)
    plan = schema.model_validate({"points": [{"text": point, "source_ids": [1]}]})
    summary, report = render(values, plan)
    assert point in summary
    assert values.text in report
    with pytest.raises(ValidationError):
        schema.model_validate({"points": [{"text": point, "source_ids": [2]}]})


@pytest.mark.parametrize(
    ("language", "notes", "assignee", "deadline"),
    [
        ("en", "Discussed the proposal\nSara must submit by 2026-12-20", "Sara", "2026-12-20"),
        ("ar", "نوقش المقترح\nعلى سارة التسليم قبل 2026-12-20", "سارة", "2026-12-20"),
    ],
)
def test_minutes_preserve_notes_and_explicit_task_metadata(language, notes, assignee, deadline):
    values = MinutesInputs(notes=notes, language=language)
    schema = classification_schema(values.lines())
    assignments = [
        {"note_id": 1, "category": "discussion"},
        {"note_id": 2, "category": "action", "assignee": assignee, "deadline": deadline},
    ]
    plan = schema.model_validate({"assignments": assignments})
    result = document(values, plan)
    assert result.sections[0].paragraphs == [f"[1] {values.lines()[0]}"]
    assert result.sections[1].paragraphs == [f"[2] {values.lines()[1]}"]
    assert result.sections[1].tables[0].rows == [["[2]", assignee, deadline]]
    with pytest.raises(ValidationError):
        schema.model_validate({"assignments": assignments[:1]})
    with pytest.raises(ValidationError):
        schema.model_validate(
            {"assignments": [assignments[0], assignments[1] | {"deadline": "2026-12-21"}]}
        )
