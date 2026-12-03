"""Professional documents preserve supplied facts and never infer business claims."""

from io import BytesIO

import pytest
from docx import Document
from pydantic import ValidationError

from app.builders import word
from app.builders.business_catalog import (
    CompanyProfile,
    PriceList,
    ProfessionalReport,
    company_document,
    price_list_document,
    report_document,
)


@pytest.fixture(autouse=True)
def database():
    yield


def identity(language):
    return {
        "language": language,
        "title": "Business 00123",
        "organization": "A & B Trading",
        "reference": "00017",
        "issued_on": "2026-12-03",
    }


def paragraphs(plan):
    native = Document(BytesIO(word.build(plan, professional_template=True)))
    return [p.text for p in native.paragraphs if p.text]


@pytest.mark.parametrize("language", ["ar", "en"])
def test_report_preserves_section_sequence_and_negative_findings(language):
    source = ProfessionalReport(
        **identity(language),
        sections=[
            {"heading": "النتائج", "paragraphs": ["لم تعتمد الدفعة 125.50 SAR."]},
            {"heading": "Evidence", "paragraphs": ["Record 00017 remains pending."]},
        ],
        recommendations=["إعادة مراجعة المستندات"],
    )
    snapshot = source.model_dump()
    body = paragraphs(report_document(source))
    for value in (
        "لم تعتمد الدفعة 125.50 SAR.",
        "Record 00017 remains pending.",
        "إعادة مراجعة المستندات",
    ):
        assert body.count(value) == 1
    assert body.index("لم تعتمد الدفعة 125.50 SAR.") < body.index(
        "Record 00017 remains pending."
    )
    assert source.model_dump() == snapshot


@pytest.mark.parametrize("language", ["ar", "en"])
def test_company_profile_does_not_invent_credentials_or_contacts(language):
    source = CompanyProfile(
        **identity(language),
        overview="خدمات تجهيز المستندات",
        offerings=["Word", "Excel"],
    )
    plan = company_document(source)
    body = paragraphs(plan)
    assert "خدمات تجهيز المستندات" in body
    assert body.index("Word") < body.index("Excel")
    assert not any(
        value in body for value in ("Credentials", "Contact", "المؤهلات والاعتمادات", "التواصل")
    )


@pytest.mark.parametrize("language", ["ar", "en"])
def test_price_lists_keep_native_group_order_prices_and_blank_descriptions(language):
    source = PriceList(
        **identity(language),
        groups=[
            {
                "name": "Drinks",
                "items": [
                    {"name": "00123", "price_sar": "12.50", "description": "250 ml"},
                    {"name": "Tea", "price_sar": "0.00"},
                ],
            },
            {"name": "Food", "items": [{"name": "Sandwich", "price_sar": "15.00"}]},
        ],
        notes=["Prices are supplied by the merchant."],
    )
    snapshot = source.model_dump()
    native = Document(BytesIO(word.build(price_list_document(source), professional_template=True)))
    assert len(native.tables) == 2
    assert [[cell.text for cell in row.cells] for row in native.tables[0].rows[1:]] == [
        ["00123", "250 ml", "12.50"],
        ["Tea", "", "0.00"],
    ]
    assert [cell.text for cell in native.tables[1].rows[1].cells] == ["Sandwich", "", "15.00"]
    assert "Prices are supplied by the merchant." in [p.text for p in native.paragraphs]
    assert source.model_dump() == snapshot


@pytest.mark.parametrize("price", ["-1.00", "12.5", "12.500", "01.00", "١٢.٥٠", 12.50])
def test_price_list_rejects_ambiguous_or_noncanonical_prices(price):
    with pytest.raises(ValidationError):
        PriceList(
            **identity("en"),
            groups=[{"name": "Food", "items": [{"name": "Item", "price_sar": price}]}],
        )


def test_report_revalidates_mutated_source():
    source = ProfessionalReport(
        **identity("en"),
        sections=[{"heading": "Results", "paragraphs": ["Pending."]}],
    )
    source.sections[0].paragraphs.clear()
    with pytest.raises(ValidationError):
        report_document(source)


def test_company_rejects_control_characters_in_contacts():
    with pytest.raises(ValidationError):
        CompanyProfile(
            **identity("en"),
            overview="Overview",
            offerings=["Service"],
            contacts=["contact\u202e"],
        )


def test_price_list_rejects_empty_groups():
    with pytest.raises(ValidationError):
        PriceList(**identity("en"), groups=[])
