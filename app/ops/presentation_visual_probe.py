"""Operator-only synthetic presentation probe; no customer data or live AI."""

import asyncio
import json

from app.builders.schema import Deck
from app.evaluations.presentation import inspect_native
from app.evaluations.presentation_chart import inspect_chart_source
from app.evaluations.presentation_design_quality import inspect_design
from app.evaluations.presentation_text_fit import inspect_text_fit
from app.evaluations.presentation_visual import inspect_geometry, inspect_pdf_pages
from app.providers.documents.libreoffice import LibreOfficeDocuments
from app.skills.presentation_design import ChartIntent
from app.skills.registry import PRESENTATION_DESIGN


def fixture() -> Deck:
    return Deck(
        slides=[
            {"title": "تقرير الأعمال", "bullets": ["مراجعة النتائج"]},
            {
                "title": "محاور العمل",
                "bullets": ["الاستقبال", "التحليل", "التنفيذ", "المتابعة", "المراجعة"],
            },
            {
                "title": "الطلبات",
                "table": {
                    "columns": ["المعرف", "المبلغ", "الحالة"],
                    "rows": [["00123", "125.50", "معلق"], ["00017", "28.75", "مكتمل"]],
                },
            },
            {
                "title": "Delivery record",
                "bullets": ["Record 00123", "No approval before 2026-12-05"],
            },
        ]
    )


async def probe(*, renderer=None) -> dict:
    deck = fixture()
    results = {}
    for purpose in ("general", "business", "editorial"):
        result = PRESENTATION_DESIGN.run(
            deck, purpose=purpose, chart=ChartIntent(2, "المعرف", "المبلغ")
        )
        results[purpose] = {
            "geometry": inspect_geometry(result.presentation),
            "estimated_text_fit": inspect_text_fit(result.presentation),
            "native_source_preserved": inspect_native(deck, result.presentation),
            "chart_geometry": inspect_geometry(result.chart_preview),
            "design_quality": inspect_design(result.presentation, theme=result.theme),
            "chart_source": inspect_chart_source(
                deck.slides[2].table,
                result.chart_preview,
                category_column="المعرف",
                value_column="المبلغ",
            ),
        }
    renderer = renderer if renderer is not None else LibreOfficeDocuments()
    exported = await renderer.deck_pdf(deck)
    pdf = await inspect_pdf_pages(exported.pdf, expected_pages=len(deck.slides))
    native_pair = inspect_native(deck, exported.pptx)
    passed = (
        native_pair
        and pdf["passed"]
        and all(
            item["geometry"]["passed"]
            and item["native_source_preserved"]
            and item["chart_geometry"]["passed"]
            for item in results.values()
        )
    )
    return {
        "passed": passed,
        "themes": results,
        "default_pdf": pdf,
        "paired_native_source_preserved": native_pair,
        "estimated_text_fit_passed": all(
            item["estimated_text_fit"]["passed"] for item in results.values()
        ),
        "human_review": "NOT_RUN",
        "pdf_text_layer_review": "NOT_RUN",
        "chart_pdf_review": "NOT_RUN",
        "device_review": "NOT_RUN",
        "provider_review": "NOT_RUN",
    }


def main() -> int:
    result = asyncio.run(probe())
    print(json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
