"""Internal text-only PDF-to-Word pilot, with no AI or storage access.

The guarded PDF extractor is not a proof of original visual or text fidelity.
Reflow extracted text, never claim to reconstruct layout, tables or scanned pages.
"""

from io import BytesIO

from docx import Document as OpenWord
from pydantic import ValidationError
from pypdf import PdfReader

from app.builders import word
from app.builders.word_schema import WordDocument, WordSection
from app.services.base import ServiceError
from app.services.pdf_to_word.source import extract_source


def convert_literal(data: bytes) -> bytes:
    if not isinstance(data, bytes) or not 0 < len(data) <= 10 * 1024 * 1024:
        raise ServiceError("file_invalid")
    try:
        source = extract_source(PdfReader(BytesIO(data), strict=True))
    except ServiceError:
        raise
    except Exception:
        raise ServiceError("file_invalid") from None

    paragraphs = [text for _, text in source.pages]
    if len(paragraphs) > 100 or any(len(text) > 12000 for text in paragraphs):
        raise ServiceError("pdf_text_too_long")
    try:
        plan = WordDocument(
            title="Extracted PDF text",
            sections=[WordSection(paragraphs=paragraphs)],
        )
        content = word.build(plan, include_title=False)
    except (ValidationError, ValueError):
        raise ServiceError("pdf_text_unreadable") from None
    # Compare literal serialized body text, not just numeric tokens. No generated
    # title or synthetic source page markers may enter the editable body.
    try:
        restored = OpenWord(BytesIO(content))
    except Exception:
        raise ServiceError("pdf_text_unreadable") from None
    if restored.tables or [p.text for p in restored.paragraphs] != paragraphs:
        raise ServiceError("pdf_text_unreadable")
    return content
