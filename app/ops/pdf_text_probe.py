"""Operator-only synthetic PDF text-layer probe for issue #207.

Run with python -m app.ops.pdf_text_probe inside the qualified document worker.
No customer inputs, network, database, AI, or persistent output files.
"""

import asyncio
import json
import unicodedata
from io import BytesIO

FIXTURES = {
    "english_control": (
        "Report 00017 was approved after review.",
        "Amount 125.50 SAR is not approved until 2026-12-05.",
        "Owner Sami [4] has deadline 2026-11-30.",
        "Record 00123 and email 00123@e.invalid.",
    ),
    "arabic_mixed": (
        "يُعتمد التقرير رقم 00017 بعد المراجعة.",
        "المبلغ 125.50 SAR غير معتمد حتى 2026-12-05.",
        "المسؤول سامي [4] والموعد 2026-11-30.",
        "رقم المعاملة 00123 والبريد 00123@e.invalid.",
    ),
}


def normalize(text: str) -> str:
    """Allow canonical Unicode equivalence and wrapping, not content changes."""
    return " ".join(unicodedata.normalize("NFC", text).split())


def evaluate(expected: tuple[str, ...], extracted: str) -> dict:
    """Check this fixture's whole records, not just the presence of numbers."""
    text = normalize(extracted)
    records = [normalize(record) for record in expected]
    counts = [text.count(record) for record in records]
    exact_once = all(count == 1 for count in counts)
    positions = [text.find(record) for record in records]
    ordered = exact_once and positions == sorted(positions)
    return {
        "expected_records": len(records),
        "missing_record_indices": [i for i, count in enumerate(counts, 1) if count == 0],
        "duplicate_record_indices": [i for i, count in enumerate(counts, 1) if count > 1],
        "ordered": ordered,
        "passed": exact_once and ordered,
    }


def pdfium_text(pdf: bytes, *, expected_pages: int) -> str:
    """Read bounded builder-owned diagnostic PDFs with the existing PDFium dependency."""
    import pypdfium2 as pdfium

    if not isinstance(pdf, bytes) or not 0 < len(pdf) <= 10 * 1024 * 1024:
        raise ValueError("diagnostic PDF size")
    if type(expected_pages) is not int or not 1 <= expected_pages <= 6:
        raise ValueError("diagnostic page limit")
    parts = []
    length = 0
    with pdfium.PdfDocument(pdf) as document:
        if len(document) != expected_pages:
            raise ValueError("diagnostic page count mismatch")
        for index in range(expected_pages):
            page = document[index]
            try:
                textpage = page.get_textpage()
                try:
                    if textpage.count_chars() > 50000 - length:
                        raise ValueError("diagnostic text limit")
                    text = textpage.get_text_bounded()
                finally:
                    textpage.close()
            finally:
                page.close()
            length += len(text) + bool(parts)
            if length > 50000:
                raise ValueError("diagnostic text limit")
            parts.append(text)
    return "\n".join(parts)


async def probe() -> dict:
    # Import the real runtime paths only when executing the diagnostic.
    from pypdf import PdfReader

    from app.builders.word_schema import WordDocument, WordSection
    from app.files.pdf_text import extract_page_text
    from app.providers.documents.libreoffice import LibreOfficeDocuments

    renderer = LibreOfficeDocuments()
    results = {}
    for name, records in FIXTURES.items():
        document = WordDocument(
            title="Synthetic PDF diagnostic",
            sections=[WordSection(paragraphs=list(records))],
        )
        rendered = await renderer.word_pdf(document, include_title=False)
        reader = PdfReader(BytesIO(rendered.pdf), strict=True)
        raw = "\n".join(page.extract_text() for page in reader.pages)
        native = "\n".join(extract_page_text(page, limit=50000) for page in reader.pages)
        alternate = pdfium_text(rendered.pdf, expected_pages=len(reader.pages))
        results[name] = {
            "pages": len(reader.pages),
            "pypdf": evaluate(records, raw),
            "platform_extractor": evaluate(records, native),
            "pdfium": evaluate(records, alternate),
        }
    passed = all(
        result[method]["passed"]
        for result in results.values()
        for method in ("pypdf", "platform_extractor", "pdfium")
    )
    return {"passed": passed, "fixtures": results}


def main() -> int:
    result = asyncio.run(probe())
    print(json.dumps(result, ensure_ascii=True, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
