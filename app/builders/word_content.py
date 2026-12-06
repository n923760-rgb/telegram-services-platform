"""Literal readback for builder-owned native Word documents.

This checks ordered text and table associations, not correctness of an AI
plan against an original prompt or actual rendered PDF fidelity.
"""

from io import BytesIO

from docx import Document
from docx.oxml.ns import qn
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.builders.quality import validate
from app.builders.word_schema import WordDocument


def _expected_blocks(plan, include_title):
    blocks = []

    # Native Word serializes each carriage return as a line break.
    def paragraph(text):
        if text.strip():
            blocks.append(("paragraph", text.replace("\r", "\n")))

    if include_title:
        paragraph(plan.title)
    for section in plan.sections:
        for text in (
            section.title,
            section.subtitle,
            section.heading,
            *section.paragraphs,
            *section.bullets,
            *(block.text for block in section.blocks),
        ):
            paragraph(text)
        for table in section.tables:
            paragraph(table.caption)
            blocks.append(
                (
                    "table",
                    tuple(
                        tuple(cell.replace("\r", "\n") for cell in row)
                        for row in (table.columns, *table.rows)
                    ),
                )
            )
    return blocks


def inspect_word_content(
    plan: WordDocument, data: bytes, *, include_title: bool = True, format_dates: bool = False
) -> dict:
    """Compare exact ordered nonblank blocks; return positions, never source text."""
    plan = WordDocument.model_validate(plan.model_dump())
    expected = _expected_blocks(plan, include_title)
    # Only the known builder's optional LRM insertion may be ignored. Do not
    # erase source-provided marks, other controls, diacritics or whitespace.
    if format_dates and "\u200e" in plan.model_dump_json():
        raise ValueError("ambiguous source direction marks")

    def text(value):
        return value.replace("\u200e", "") if format_dates else value

    document = Document(BytesIO(validate(data, "docx")))
    actual = []
    issues = []
    for element in document.element.body:
        if element.tag == qn("w:p"):
            value = text(Paragraph(element, document).text)
            if value.strip():
                actual.append(("paragraph", value))
        elif element.tag == qn("w:tbl"):
            table = Table(element, document)
            if len(table.rows) > 101 or len(table.columns) > 6:
                raise ValueError("diagnostic table limit")
            if any(cell.tables for row in table.rows for cell in row.cells):
                issues.append({"code": "unsupported_nested_table"})
            actual.append(
                ("table", tuple(tuple(text(cell.text) for cell in row.cells) for row in table.rows))
            )
        elif element.tag != qn("w:sectPr"):
            issues.append({"code": "unsupported_body_element"})
    if len(expected) != len(actual):
        issues.append({"code": "block_count"})
    for index, (wanted, found) in enumerate(zip(expected, actual, strict=False), 1):
        if wanted != found:
            code = "table_content" if wanted[0] == found[0] == "table" else "ordered_content"
            issues.append({"block": index, "code": code})
    return {
        "passed": bool(expected) and not issues,
        "expected_blocks": len(expected),
        "actual_blocks": len(actual),
        "issues": issues,
        "semantic_review": "NOT_RUN",
        "rendered_review": "NOT_RUN",
    }


def inspect_literal_word_paragraphs(data: bytes, paragraphs: list[str]) -> bool:
    """Read exact native paragraph sequence, including whitespace-only chunks."""
    document = Document(BytesIO(validate(data, "docx")))
    actual = []
    for element in document.element.body:
        if element.tag == qn("w:p"):
            actual.append(Paragraph(element, document).text)
        elif element.tag != qn("w:sectPr"):
            return False
    # python-docx emits native line breaks for both CR and LF characters.
    return actual == [text.replace("\r", "\n") for text in paragraphs]
