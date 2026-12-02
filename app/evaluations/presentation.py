"""Deterministic fixture checks, separate from semantic and visual qualification.

Only use the supplied synthetic cases. Exact record matching is intentional for
these small fixtures; it is not a general-purpose judge of AI paraphrases.
"""

import json
import unicodedata
from collections import Counter
from io import BytesIO

from pptx import Presentation
from pydantic import ValidationError

from app.builders.pptx import build
from app.evaluations.presentation_cases import CASES, Case
from app.services.text_to_pptx.schema import source_plan_schema


def normalized(text):
    # The current native renderer inserts LRM around protected dates/contacts.
    # Preserve all other characters, including Arabic diacritics and punctuation.
    text = text.replace("\u200e", "").replace("\v", "\n")
    return " ".join(unicodedata.normalize("NFC", text).split())


def plan_facts(deck):
    prose = Counter()
    rows = Counter()
    all_text = []
    for slide in deck.slides:
        prose.update(normalized(value) for value in (slide.title, *slide.bullets))
        all_text.extend((slide.title, *slide.bullets))
        if slide.table is not None:
            headers = tuple(map(normalized, slide.table.columns))
            all_text.extend(slide.table.columns)
            for row in slide.table.rows:
                rows[(headers, tuple(map(normalized, row)))] += 1
                all_text.extend(row)
    return prose, rows, all_text


def evaluate_plan(case: Case, candidate: dict):
    schema = source_plan_schema(case.source, len(case.slides))
    result = {
        "case": case.name,
        "schema_passed": False,
        "automated_passed": False,
        "semantic_review": "NOT_RUN",
        "visual_review": "NOT_RUN",
    }
    try:
        plan = schema.model_validate(candidate)
    except ValidationError:
        return result
    result["schema_passed"] = True
    if plan.deck is None or plan.missing_information or plan.ambiguous:
        return result

    expected = schema.model_validate(case.reference()).deck
    wanted, wanted_rows, _ = plan_facts(expected)
    actual, actual_rows, text = plan_facts(plan.deck)
    # Count each reference fact exactly once, not merely its numeric tokens.
    result["missing_or_duplicate_facts"] = sum(
        actual[item] != count for item, count in wanted.items()
    )
    result["missing_or_duplicate_rows"] = sum(
        actual_rows[item] != count for item, count in wanted_rows.items()
    )
    result["unexpected_facts"] = sum((actual - wanted).values())
    result["unexpected_rows"] = sum((actual_rows - wanted_rows).values())
    result["forbidden_content"] = any(
        marker.casefold() in "\n".join(text).casefold() for marker in case.forbidden
    )
    result["automated_passed"] = not any(
        result[key]
        for key in (
            "missing_or_duplicate_facts",
            "missing_or_duplicate_rows",
            "unexpected_facts",
            "unexpected_rows",
            "forbidden_content",
        )
    )
    return result


def inspect_native(deck, data: bytes):
    """Verify editable paragraphs and table associations against the validated plan."""
    presentation = Presentation(BytesIO(data))
    if len(presentation.slides) != len(deck.slides):
        return False
    for source, slide in zip(deck.slides, presentation.slides, strict=True):
        texts = Counter()
        tables = []
        for shape in slide.shapes:
            if shape.has_table:
                tables.append(shape.table)
            elif shape.has_text_frame and shape.name != "Slide number":
                texts.update(
                    normalized(paragraph.text)
                    for paragraph in shape.text_frame.paragraphs
                    if paragraph.text.strip()
                )
        if texts != Counter(map(normalized, (source.title, *source.bullets))):
            return False
        if source.table is None:
            if tables:
                return False
            continue
        if len(tables) != 1:
            return False
        table = tables[0]
        headers = [normalized(cell.text) for cell in table.rows[0].cells]
        expected_headers = list(map(normalized, source.table.columns))
        if Counter(headers) != Counter(expected_headers):
            return False
        order = [headers.index(header) for header in expected_headers]
        rows = [
            tuple(normalized(row.cells[index].text) for index in order)
            for row in list(table.rows)[1:]
        ]
        if rows != [tuple(map(normalized, row)) for row in source.table.rows]:
            return False
    return True


def baseline():
    results = []
    for case in CASES:
        candidate = case.reference()
        report = evaluate_plan(case, candidate)
        deck = source_plan_schema(case.source, len(case.slides)).model_validate(candidate).deck
        report["native_passed"] = inspect_native(deck, build(deck))
        results.append(report)
    return {
        "dataset": "presentation-v1",
        "provider": "NOT_RUN",
        "pdf_visual_review": "NOT_RUN",
        "device_review": "NOT_RUN",
        "passed": all(row["automated_passed"] and row["native_passed"] for row in results),
        "cases": results,
    }


def main():
    report = baseline()
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
