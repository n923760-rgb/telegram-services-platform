"""Deterministic business-document plans; no invented commitments or tax calculations."""

import unicodedata
from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, Field, StrictInt, StringConstraints, model_validator

from app.builders.schema import StrictModel
from app.builders.word_schema import WordDesign, WordDocument, WordSection, WordTable


def _single_line(value: str) -> str:
    if any(unicodedata.category(char)[0] == "C" or char in "\u2028\u2029" for char in value):
        raise ValueError("business document text must be printable single-line content")
    return value


def _iso_date(value: str) -> str:
    if date.fromisoformat(value).isoformat() != value:
        raise ValueError("use a complete Gregorian ISO date")
    return value


Line = Annotated[str, StringConstraints(min_length=1, max_length=200), AfterValidator(_single_line)]
Detail = Annotated[
    str, StringConstraints(min_length=1, max_length=1000), AfterValidator(_single_line)
]
DateText = Annotated[
    str, StringConstraints(min_length=10, max_length=10), AfterValidator(_iso_date)
]
Money = Annotated[str, StringConstraints(pattern=r"^(0|[1-9][0-9]{0,6})\.[0-9]{2}$")]


class BusinessDocument(StrictModel):
    language: Literal["ar", "en"]
    reference: Line
    supplier: Line
    customer: Line
    issued_on: DateText
    terms: list[Detail] = Field(default_factory=list, max_length=10)


class QuotationItem(StrictModel):
    description: Line
    quantity: StrictInt = Field(ge=1, le=10000)
    unit_price_sar: Money

    def amount_halalas(self) -> int:
        whole, fraction = self.unit_price_sar.split(".")
        return self.quantity * (100 * int(whole) + int(fraction))


class Quotation(BusinessDocument):
    valid_until: DateText | None = None
    items: list[QuotationItem] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def validity(self):
        if self.valid_until is not None and self.valid_until < self.issued_on:
            raise ValueError("validity cannot precede issue date")
        return self


class Invoice(BusinessDocument):
    due_on: DateText | None = None
    items: list[QuotationItem] = Field(min_length=1, max_length=30)

    @model_validator(mode="after")
    def due_date(self):
        if self.due_on is not None and self.due_on < self.issued_on:
            raise ValueError("due date cannot precede issue date")
        return self


class Proposal(BusinessDocument):
    subject: Line
    objective: Detail
    deliverables: list[Detail] = Field(min_length=1, max_length=20)
    exclusions: list[Detail] = Field(default_factory=list, max_length=10)
    schedule: list[Detail] = Field(default_factory=list, max_length=10)


def _money(halalas: int) -> str:
    whole, fraction = divmod(halalas, 100)
    return f"{whole}.{fraction:02d}"


def _parties(data: BusinessDocument) -> WordSection:
    labels = (
        ("بيانات المستند", "المرجع", "مقدم العرض", "العميل", "تاريخ الإصدار")
        if data.language == "ar"
        else ("Document details", "Reference", "Supplier", "Customer", "Issue date")
    )
    return WordSection(
        heading=labels[0],
        paragraphs=[
            f"{label}: {value}"
            for label, value in zip(
                labels[1:],
                (data.reference, data.supplier, data.customer, data.issued_on),
                strict=True,
            )
        ],
    )


def quotation_document(data: Quotation) -> WordDocument:
    """Compute only the subtotal of supplied items, in integer halalas."""
    data = Quotation.model_validate(data.model_dump())
    ar = data.language == "ar"
    details = _parties(data)
    if data.valid_until is not None:
        label = "صالح حتى" if ar else "Valid until"
        details.paragraphs.append(f"{label}: {data.valid_until}")
    rows = [
        [
            item.description,
            str(item.quantity),
            item.unit_price_sar,
            _money(item.amount_halalas()),
        ]
        for item in data.items
    ]
    columns = (
        ["البند", "الكمية", "سعر الوحدة (SAR)", "المبلغ (SAR)"]
        if ar
        else ["Item", "Quantity", "Unit price (SAR)", "Amount (SAR)"]
    )
    subtotal = _money(sum(item.amount_halalas() for item in data.items))
    label = "مجموع البنود المدرجة (SAR)" if ar else "Listed-item subtotal (SAR)"
    disclaimer = (
        "عرض سعر وليس فاتورة ضريبية. لم تُحتسب أي ضرائب أو رسوم إضافية."
        if ar
        else "Quotation, not a tax invoice. No additional taxes or fees have been calculated."
    )
    sections = [
        details,
        WordSection(
            heading="البنود" if ar else "Items",
            tables=[WordTable(columns=columns, rows=rows)],
        ),
        WordSection(heading="المجموع" if ar else "Subtotal", paragraphs=[f"{label}: {subtotal}"]),
    ]
    if data.terms:
        sections.append(WordSection(heading="الشروط" if ar else "Terms", bullets=data.terms))
    sections.append(WordSection(paragraphs=[disclaimer]))
    return WordDocument(
        title="عرض سعر" if ar else "Quotation",
        design=WordDesign(theme="modern"),
        sections=sections,
    )


def proposal_document(data: Proposal) -> WordDocument:
    """Render only supplied scope, exclusions, schedule and terms."""
    data = Proposal.model_validate(data.model_dump())
    ar = data.language == "ar"
    sections = [
        _parties(data),
        WordSection(heading="الموضوع" if ar else "Subject", paragraphs=[data.subject]),
        WordSection(heading="الهدف" if ar else "Objective", paragraphs=[data.objective]),
        WordSection(heading="المخرجات" if ar else "Deliverables", bullets=data.deliverables),
    ]
    for heading, values in (
        ("الاستثناءات" if ar else "Exclusions", data.exclusions),
        ("الجدول الزمني" if ar else "Schedule", data.schedule),
        ("الشروط" if ar else "Terms", data.terms),
    ):
        if values:
            sections.append(WordSection(heading=heading, bullets=values))
    return WordDocument(
        title="مقترح تجاري" if ar else "Business proposal",
        design=WordDesign(theme="modern"),
        sections=sections,
    )


def invoice_document(data: Invoice) -> WordDocument:
    """Non-tax invoice summary using supplied items and integer halalas."""
    data = Invoice.model_validate(data.model_dump())
    ar = data.language == "ar"
    details = _parties(data)
    if data.due_on is not None:
        label = "تاريخ الاستحقاق" if ar else "Due date"
        details.paragraphs.append(f"{label}: {data.due_on}")
    rows = [
        [
            item.description,
            str(item.quantity),
            item.unit_price_sar,
            _money(item.amount_halalas()),
        ]
        for item in data.items
    ]
    columns = (
        ["البند", "الكمية", "سعر الوحدة (SAR)", "المبلغ (SAR)"]
        if ar
        else ["Item", "Quantity", "Unit price (SAR)", "Amount (SAR)"]
    )
    total = _money(sum(item.amount_halalas() for item in data.items))
    label = "المجموع (SAR)" if ar else "Total (SAR)"
    disclaimer = (
        "فاتورة غير ضريبية. لم تُحتسب أي ضرائب أو رسوم إضافية."
        if ar
        else "Non-tax invoice. No additional taxes or fees have been calculated."
    )
    sections = [
        details,
        WordSection(
            heading="البنود" if ar else "Items",
            tables=[WordTable(columns=columns, rows=rows)],
        ),
        WordSection(heading="المجموع" if ar else "Total", paragraphs=[f"{label}: {total}"]),
    ]
    if data.terms:
        sections.append(WordSection(heading="الشروط" if ar else "Terms", bullets=data.terms))
    sections.append(WordSection(paragraphs=[disclaimer]))
    return WordDocument(
        title="فاتورة غير ضريبية" if ar else "Non-tax invoice",
        design=WordDesign(theme="modern"),
        sections=sections,
    )
