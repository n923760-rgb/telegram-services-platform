"""Operator-only synthetic report visual probe, without AI or customer inputs."""

import asyncio
import json
from io import BytesIO

from docx import Document as OpenWord
from reportlab.lib.pagesizes import A4

from app.builders.pdf import build as build_pdf
from app.builders.schema import Document
from app.builders.word_schema import WordDocument
from app.evaluations.document_visual import inspect_document_pages
from app.evaluations.word_content_fidelity import inspect_word_content
from app.providers.documents.libreoffice import LibreOfficeDocuments


async def probe(*, renderer=None) -> dict:
    source = {
        "title": "تقرير الطلبات",
        "sections": [
            {
                "heading": "متابعة التسليم",
                "paragraphs": [
                    "الطلب 00123 بتاريخ 2026-10-09 وقيمته 125.50 ريال",
                    "Invoice 00123 Total 125.50 SAR",
                ],
            }
        ],
    }
    renderer = renderer if renderer is not None else LibreOfficeDocuments()
    plan = WordDocument.model_validate(source)
    paired = await renderer.word_pdf(plan)
    section = OpenWord(BytesIO(paired.docx)).sections[0]
    reports = {}
    for kind, pdf, ratio in (
        ("native_pdf", build_pdf(Document.model_validate(source)), A4[0] / A4[1]),
        ("word_pdf", paired.pdf, section.page_width / section.page_height),
    ):
        reports[kind] = await inspect_document_pages(
            pdf,
            expected_pages=1,
            expected_ratio=ratio,
            exclude_footer=True,
        )
    return {
        "passed": all(report["passed"] for report in reports.values()),
        "documents": reports,
        "word_content": inspect_word_content(plan, paired.docx, format_dates=True),
        "human_review": "NOT_RUN",
        "text_layer_review": "NOT_RUN",
        "table_review": "NOT_RUN",
        "device_review": "NOT_RUN",
    }


def main() -> int:
    report = asyncio.run(probe())
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
