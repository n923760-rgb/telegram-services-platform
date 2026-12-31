"""Business document plans use exact supplied facts and integer halala arithmetic."""

from io import BytesIO

import pytest
from docx import Document
from pydantic import ValidationError

from app.builders import word
from app.builders.business_documents import (
    Invoice,
    Proposal,
    Quotation,
    invoice_document,
    proposal_document,
    quotation_document,
)


@pytest.fixture(autouse=True)
def database():
    yield


def quote(language="ar", **updates):
    return Quotation.model_validate(
        {
            "language": language,
            "reference": "00017",
            "supplier": "A & B <Trading>",
            "customer": "عميل تجريبي",
            "issued_on": "2026-12-03",
            "valid_until": "2026-12-10",
            "items": [
                {"description": "خدمة تجهيز", "quantity": 3, "unit_price_sar": "125.50"},
                {"description": "Service B", "quantity": 7, "unit_price_sar": "0.10"},
                {"description": "Free item", "quantity": 1, "unit_price_sar": "0.00"},
            ],
            "terms": ["لا يشمل العرض التركيب."],
            **updates,
        }
    )


@pytest.mark.parametrize("language", ["ar", "en"])
def test_quotation_native_document_preserves_records_and_exact_totals(language):
    source = quote(language)
    snapshot = source.model_dump()
    plan = quotation_document(source)
    native = Document(BytesIO(word.build(plan, professional_template=True)))
    assert len(native.tables) == 1
    assert [[cell.text for cell in row.cells] for row in native.tables[0].rows[1:]] == [
        ["خدمة تجهيز", "3", "125.50", "376.50"],
        ["Service B", "7", "0.10", "0.70"],
        ["Free item", "1", "0.00", "0.00"],
    ]
    body = "\n".join(p.text for p in native.paragraphs)
    assert all(
        value in body
        for value in (
            "377.20",
            "00017",
            "A & B <Trading>",
            "عميل تجريبي",
            "2026-12-03",
            "2026-12-10",
            "لا يشمل العرض التركيب.",
        )
    )
    assert ("ليس فاتورة ضريبية" if language == "ar" else "not a tax invoice") in body
    assert source.model_dump() == snapshot


@pytest.mark.parametrize("quantity", [0, -1, True, 1.5, "2", 10001])
def test_quotation_rejects_invalid_quantity(quantity):
    with pytest.raises(ValidationError):
        quote(items=[{"description": "Item", "quantity": quantity, "unit_price_sar": "1.00"}])


@pytest.mark.parametrize("price", ["-1.00", "1", "1.001", "01.00", "1e2", 1.0, "10000000.00"])
def test_quotation_rejects_noncanonical_or_inexact_price(price):
    with pytest.raises(ValidationError):
        quote(items=[{"description": "Item", "quantity": 1, "unit_price_sar": price}])


@pytest.mark.parametrize(
    "updates",
    [
        {"valid_until": "2026-12-02"},
        {"issued_on": "2026-02-30"},
        {"reference": "00\n017"},
        {"customer": "Customer\u202e"},
        {"items": []},
        {"tax_rate": "15"},
    ],
)
def test_quotation_rejects_invalid_or_unsupported_inputs(updates):
    with pytest.raises(ValidationError):
        quote(**updates)


def test_mutated_quote_is_revalidated_before_planning():
    source = quote()
    source.items[0].quantity = -1
    with pytest.raises(ValidationError):
        quotation_document(source)


def test_quotation_omits_unsupplied_validity_and_terms():
    plan = quotation_document(quote("en", valid_until=None, terms=[]))
    body = "\n".join(p for section in plan.sections for p in section.paragraphs)
    assert "Valid until" not in body
    assert "Terms" not in [section.heading for section in plan.sections]


@pytest.mark.parametrize("language", ["ar", "en"])
def test_proposal_uses_only_supplied_commitments(language):
    source = Proposal(
        language=language,
        reference="00017",
        supplier="Supplier",
        customer="Customer",
        issued_on="2026-12-03",
        subject="مشروع تطوير",
        objective="تحسين إجراءات العمل",
        deliverables=["تقرير المتطلبات", "ملف قابل للتعديل"],
        exclusions=["لا يشمل التشغيل"],
    )
    snapshot = source.model_dump()
    plan = proposal_document(source)
    native = Document(BytesIO(word.build(plan, professional_template=True)))
    paragraphs = [p.text for p in native.paragraphs if p.text]
    for value in (
        "مشروع تطوير",
        "تحسين إجراءات العمل",
        "تقرير المتطلبات",
        "ملف قابل للتعديل",
        "لا يشمل التشغيل",
    ):
        assert paragraphs.count(value) == 1
    assert paragraphs.index("تقرير المتطلبات") < paragraphs.index("ملف قابل للتعديل")
    assert not any(
        heading in paragraphs for heading in ("Schedule", "Terms", "الجدول الزمني", "الشروط")
    )
    assert source.model_dump() == snapshot


def invoice(**updates):
    return Invoice.model_validate(
        {
            "language": "ar",
            "reference": "00017",
            "supplier": "مقدم العرض",
            "customer": "عميل تجريبي",
            "issued_on": "2026-12-03",
            "due_on": "2026-12-17",
            "items": [
                {"description": "خدمة تجهيز", "quantity": 3, "unit_price_sar": "125.50"},
                {"description": "Review", "quantity": 7, "unit_price_sar": "0.10"},
            ],
            **updates,
        }
    )


@pytest.mark.parametrize("language", ["ar", "en"])
def test_invoice_native_document_is_explicitly_non_tax_and_totals_exactly(language):
    plan = invoice_document(invoice(language=language))
    native = Document(BytesIO(word.build(plan, professional_template=True)))
    body = "\n".join(p.text for p in native.paragraphs)
    assert "377.20" in body and "00017" in body
    assert "غير ضريبية" in body if language == "ar" else "Non-tax invoice" in body
    assert native.tables[0].cell(1, 3).text == "376.50"
    assert "2026-12-17" in body


@pytest.mark.parametrize(
    "updates", [{"due_on": "2026-12-02"}, {"due_on": "2026-02-30"}, {"tax_rate": "15"}]
)
def test_invoice_rejects_invalid_due_date_or_unsupported_tax(updates):
    with pytest.raises(ValidationError):
        invoice(**updates)
