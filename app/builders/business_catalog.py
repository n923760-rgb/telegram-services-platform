"""Native business reports, company profiles and price lists from explicit source data."""

from typing import Literal

from pydantic import Field

from app.builders.business_documents import DateText, Detail, Line, Money
from app.builders.schema import StrictModel
from app.builders.word_schema import WordDesign, WordDocument, WordSection, WordTable


class Identity(StrictModel):
    language: Literal["ar", "en"]
    title: Line
    organization: Line
    reference: Line | None = None
    issued_on: DateText | None = None


class ReportSection(StrictModel):
    heading: Line
    paragraphs: list[Detail] = Field(min_length=1, max_length=10)


class ProfessionalReport(Identity):
    sections: list[ReportSection] = Field(min_length=1, max_length=12)
    recommendations: list[Detail] = Field(default_factory=list, max_length=10)


class CompanyProfile(Identity):
    overview: Detail
    offerings: list[Detail] = Field(min_length=1, max_length=20)
    credentials: list[Detail] = Field(default_factory=list, max_length=10)
    contacts: list[Line] = Field(default_factory=list, max_length=8)


class PriceItem(StrictModel):
    name: Line
    price_sar: Money
    description: Line | None = None


class PriceGroup(StrictModel):
    name: Line
    items: list[PriceItem] = Field(min_length=1, max_length=12)


class PriceList(Identity):
    groups: list[PriceGroup] = Field(min_length=1, max_length=8)
    notes: list[Detail] = Field(default_factory=list, max_length=8)


def _identity(data: Identity) -> WordSection:
    ar = data.language == "ar"
    labels = (
        ("المنشأة", "المرجع", "تاريخ الإصدار")
        if ar
        else ("Organization", "Reference", "Issue date")
    )
    return WordSection(
        paragraphs=[
            f"{label}: {value}"
            for label, value in zip(
                labels, (data.organization, data.reference, data.issued_on), strict=True
            )
            if value is not None
        ]
    )


def _document(data: Identity, sections: list[WordSection]) -> WordDocument:
    return WordDocument(
        title=data.title,
        design=WordDesign(theme="modern"),
        sections=[_identity(data), *sections],
    )


def report_document(data: ProfessionalReport) -> WordDocument:
    data = ProfessionalReport.model_validate(data.model_dump())
    sections = [
        WordSection(heading=item.heading, paragraphs=item.paragraphs) for item in data.sections
    ]
    if data.recommendations:
        sections.append(
            WordSection(
                heading="التوصيات" if data.language == "ar" else "Recommendations",
                bullets=data.recommendations,
            )
        )
    return _document(data, sections)


def company_document(data: CompanyProfile) -> WordDocument:
    data = CompanyProfile.model_validate(data.model_dump())
    ar = data.language == "ar"
    sections = [
        WordSection(heading="نبذة" if ar else "Overview", paragraphs=[data.overview]),
        WordSection(heading="المنتجات والخدمات" if ar else "Offerings", bullets=data.offerings),
    ]
    for heading, values in (
        ("المؤهلات والاعتمادات" if ar else "Credentials", data.credentials),
        ("التواصل" if ar else "Contact", data.contacts),
    ):
        if values:
            sections.append(WordSection(heading=heading, bullets=values))
    return _document(data, sections)


def price_list_document(data: PriceList) -> WordDocument:
    data = PriceList.model_validate(data.model_dump())
    ar = data.language == "ar"
    columns = (
        ["المنتج", "الوصف", "السعر (SAR)"] if ar else ["Item", "Description", "Price (SAR)"]
    )
    sections = [
        WordSection(
            heading=group.name,
            tables=[
                WordTable(
                    columns=columns,
                    rows=[
                        [item.name, item.description or "", item.price_sar] for item in group.items
                    ],
                )
            ],
        )
        for group in data.groups
    ]
    if data.notes:
        sections.append(WordSection(heading="ملاحظات" if ar else "Notes", bullets=data.notes))
    return _document(data, sections)
