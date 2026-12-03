"""Pure checks for the diagnostic; a real export is an explicit operator run."""

from io import BytesIO

import pytest
from reportlab.pdfgen import canvas

from app.ops.pdf_text_probe import FIXTURES, evaluate, pdfium_text


@pytest.fixture(autouse=True)
def database():
    yield


@pytest.mark.parametrize("records", FIXTURES.values())
def test_exact_records_and_wrapping_pass(records):
    assert evaluate(records, "\n".join(records))["passed"]
    wrapped = "\n".join(record.replace(" ", "\n") for record in records)
    assert evaluate(records, wrapped)["passed"]


def test_missing_arabic_word_is_not_hidden_by_matching_numbers():
    records = FIXTURES["arabic_mixed"]
    output = "\n".join(records).replace("غير معتمد", "معتمد")
    result = evaluate(records, output)
    assert not result["passed"]
    assert result["missing_record_indices"] == [2]


def test_duplicate_record_and_reordered_records_fail():
    records = FIXTURES["english_control"]
    duplicate = evaluate(records, "\n".join((*records, records[0])))
    assert duplicate["duplicate_record_indices"] == [1]
    assert not duplicate["passed"]
    reordered = evaluate(records, "\n".join(reversed(records)))
    assert not reordered["ordered"]
    assert not reordered["passed"]


def test_changed_diacritic_or_mixed_direction_token_fails():
    records = FIXTURES["arabic_mixed"]
    original = "\n".join(records)
    for output in (
        original.replace("يُعتمد", "يعتمد"),
        original.replace("[4]", "]4["),
        original.replace("2026-11-30", "30-11-2026"),
        original.replace("125.50 SAR", "SAR 125.50"),
    ):
        assert not evaluate(records, output)["passed"]


def test_pdfium_reads_real_english_control_in_page_order():
    records = FIXTURES["english_control"]
    output = BytesIO()
    document = canvas.Canvas(output)
    for record in records:
        document.drawString(30, 750, record)
        document.showPage()
    document.save()
    extracted = pdfium_text(output.getvalue(), expected_pages=len(records))
    assert evaluate(records, extracted)["passed"]
    with pytest.raises(ValueError, match="page count mismatch"):
        pdfium_text(output.getvalue(), expected_pages=1)


@pytest.mark.parametrize("pages", [0, 7, True])
def test_pdfium_rejects_invalid_page_budget(pages):
    with pytest.raises(ValueError, match="page limit"):
        pdfium_text(b"not a PDF", expected_pages=pages)


def test_pdfium_rejects_empty_payload():
    with pytest.raises(ValueError, match="PDF size"):
        pdfium_text(b"", expected_pages=1)
