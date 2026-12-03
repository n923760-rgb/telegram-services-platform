"""Native PDF/OCR/image regression checks without live AI or a database."""

from unittest.mock import patch

import pytest

from app.builders import document_image, pdf
from app.builders.schema import Document, Section
from app.providers.documents.base import DocumentError
from app.providers.documents.tsv import parse
from tests.document_image_fixtures import shaded
from tests.ocr_fixtures import printed


@pytest.fixture(autouse=True)
def database():
    yield


def test_pdf_wrap_uses_actual_frame_width_for_all_text_roles():
    source = Document(
        title="Report 00123",
        sections=[
            Section(
                heading="Delivery",
                paragraphs=["Amount 125.50 SAR"],
                bullets=["No approval before 2026-12-05"],
            )
        ],
    )
    with patch.object(pdf, "_wrap", wraps=pdf._wrap) as wrap:
        result = pdf.build(source)
    assert result.startswith(b"%PDF-")
    assert wrap.call_count == 4
    assert all(call.args[3] == pdf.A4[0] - 96 for call in wrap.call_args_list)


def tsv(lines):
    header = "level\tpage_num\tblock_num\tpar_num\tline_num\tconf\ttext\n"
    return (header + "".join(f"5\t1\t1\t1\t{line}\t99\t{word}\n" for line, word in lines)).encode()


def test_ocr_rejects_reappearing_line_without_reordering_content():
    with pytest.raises(DocumentError, match="ocr_unclear"):
        parse(tsv([(1, "00123"), (2, "125.50"), (1, "Duplicate fragment")]))


def test_ocr_keeps_contiguous_words_and_distinct_lines():
    result = parse(tsv([(1, "Invoice"), (1, "00123"), (2, "125.50")]))
    assert result.text == "Invoice 00123\n125.50"


@pytest.mark.parametrize("source", [printed, shaded])
def test_both_enhancement_candidates_match_single_build_and_decode_once(source):
    data = source()
    contrast = document_image.build(data, "contrast")
    sharpen = document_image.build(data, "sharpen")
    with patch.object(document_image, "image_pixels", wraps=document_image.image_pixels) as decode:
        result = document_image.build_candidates(data)
    assert decode.call_count == 1
    assert result == (*contrast, *sharpen[2:])
