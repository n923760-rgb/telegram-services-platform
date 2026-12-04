"""Shared guarded text extraction for PDF-to-Word conversion paths."""

from dataclasses import dataclass

from app.files.pdf_content import has_image_content
from app.files.pdf_forms import has_form_declaration, has_widget
from app.files.pdf_layers import has_layer_declaration
from app.files.pdf_text import extract_page_text
from app.services.base import ServiceError


@dataclass(frozen=True)
class PdfSource:
    page_count: int
    pages: tuple[tuple[int, str], ...]

    @property
    def prompt_text(self) -> str:
        return "\n\n".join(f"[Page {index}]\n{text}" for index, text in self.pages)

    @property
    def source_text(self) -> str:
        return "\n\n".join(text for _, text in self.pages)


def extract_source(reader) -> PdfSource:
    """Retain existing guards, extraction budget and nonempty page ordering."""
    if reader.is_encrypted or not 1 <= len(reader.pages) <= 200:
        raise ValueError("invalid PDF")
    if has_form_declaration(reader):
        raise ServiceError("pdf_word_form")
    if has_layer_declaration(reader):
        raise ServiceError("pdf_word_layers")
    pages = []
    text_length = 0
    for index, page in enumerate(reader.pages, 1):
        if has_widget(page):
            raise ServiceError("pdf_word_form")
        if has_image_content(page, reader, reject_marked_arabic=True):
            raise ServiceError("pdf_image_content")
        page_text = extract_page_text(page, limit=50000 - text_length)
        if not page_text:
            # Preserve the existing distinction between empty and unreadable pages.
            if page.get_contents() is not None:
                raise ServiceError("pdf_text_unreadable")
            continue
        part = f"[Page {index}]\n{page_text}"
        text_length += len(part) + (2 if pages else 0)
        if text_length > 50000:
            raise ServiceError("pdf_text_too_long")
        pages.append((index, page_text))
    if not pages:
        raise ServiceError("pdf_text_unreadable")
    return PdfSource(len(reader.pages), tuple(pages))
