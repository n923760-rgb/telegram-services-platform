from io import BytesIO

import pytest
from docx import Document
from openpyxl import Workbook
from openpyxl.worksheet.table import Table
from pptx import Presentation
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from app.ops.acceptance_cases import Case, cases, source_cv_pdf, source_pdf
from app.ops.service_acceptance import ASSETS, inspect_output
from app.services.base import ServiceError
from app.services.cv_formatting.import_cv import pdf_lines


@pytest.fixture(autouse=True)
def database():
    yield


def pdf_bytes(count, rotation=0):
    writer = PdfWriter()
    source = PdfReader(BytesIO(source_pdf())).pages[0]
    for _ in range(count):
        writer.add_page(source).rotation = rotation
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


@pytest.mark.parametrize("extension", ["docx", "pdf"])
@pytest.mark.parametrize(
    "replacement",
    [None, "", "17 additional 17", "117", "017"],
    ids=["exact", "quantity-missing", "quantity-duplicated", "quantity-changed", "zero-added"],
)
def test_imported_cv_pair_distinguishes_quantity_from_credential(extension, replacement):
    case = next(case for case in cases(ASSETS) if case.name == "cv_edit_pdf")
    # Use the real selectable PDF fixture. The import path intentionally drops
    # section headings before classification, so restore the expected Word headings.
    lines = ["Work experience", "Certifications and licenses", *pdf_lines(source_cv_pdf())]
    if replacement is not None:
        lines = [line.replace("17 inventory", f"{replacement} inventory") for line in lines]
    output = BytesIO()
    if extension == "docx":
        doc = Document()
        for line in lines:
            doc.add_paragraph(line)
        doc.save(output)
    else:
        pdf = Canvas(output)
        for index, line in enumerate(lines):
            pdf.drawString(60, 750 - 22 * index, line)
        pdf.save()

    filename = f"cv.{extension}"
    if replacement is None:
        assert (
            inspect_output(filename, output.getvalue(), case)["document_numeric_counts_checked"]
            == 4
        )
    else:
        with pytest.raises(ServiceError, match="acceptance_document_numeric_count"):
            inspect_output(filename, output.getvalue(), case)


def test_direct_card_acceptance_checks_clickable_destination():
    from app.builders.interactive_card import build
    from app.services.interactive_card.schema import Inputs

    case = next(case for case in cases(ASSETS) if case.name == "business_card")
    data = build(Inputs.parse(case.inputs))
    assert inspect_output("business-card.pdf", data, case)["exact_link_targets"] == 1
    writer = PdfWriter(clone_from=BytesIO(data))
    del writer.pages[0]["/Annots"]
    missing = BytesIO()
    writer.write(missing)
    wrong = build(
        Inputs.parse(case.inputs | {"links": "Website | https://example.invalid/changed"})
    )
    for invalid in (missing.getvalue(), wrong):
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("business-card.pdf", invalid, case)


def test_qr_sheet_acceptance_decodes_the_rendered_pdf():
    from app.builders.qr_codes import build
    from app.services.qr_codes.schema import Inputs

    case = next(case for case in cases(ASSETS) if case.name == "qr_sheet")
    data = build(Inputs.parse(case.inputs))
    assert inspect_output("qr-codes.pdf", data, case)["exact_qr_payloads"] == 1
    wrong = build(Inputs.parse(case.inputs | {"entries": "Item 00123|https://example.invalid/"}))
    for invalid in (wrong, source_pdf()):
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("qr-codes.pdf", invalid, case)


@pytest.mark.parametrize("count", [1, 2, 3])
def test_exact_pdf_page_contract_rejects_extra_as_well_as_missing_pages(count):
    case = Case("exact", "pdf_tools", {}, exact_pdf_pages=2)
    if count == 2:
        assert inspect_output("result.pdf", pdf_bytes(count), case)["pages"] == 2
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("result.pdf", pdf_bytes(count), case)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_rotation_contract_checks_native_flags_without_rewriting_text(rotation):
    case = Case("rotation", "pdf_tools", {}, ("00123",), pdf_rotations=(90,))
    if rotation == 90:
        assert inspect_output("result.pdf", pdf_bytes(1, rotation), case)["rotations"] == [90]
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("result.pdf", pdf_bytes(1, rotation), case)


def test_rotation_tuple_checks_every_page_and_length():
    case = Case("rotation", "pdf_tools", {}, pdf_rotations=(90, 0))
    with pytest.raises(ServiceError, match="acceptance_output_invalid"):
        inspect_output("result.pdf", pdf_bytes(2, 90), case)
    with pytest.raises(ServiceError, match="acceptance_output_invalid"):
        inspect_output("result.pdf", pdf_bytes(1, 90), case)


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_selected_slide_count_is_an_exact_output_contract(count):
    deck = Presentation()
    for _ in range(count):
        deck.slides.add_slide(deck.slide_layouts[0]).shapes.title.text = "Synthetic"
    output = BytesIO()
    deck.save(output)
    case = Case("deck", "text_to_pptx", {}, pptx_slides=3)
    if count == 3:
        assert inspect_output("result.pptx", output.getvalue(), case)["slides"] == 3
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("result.pptx", output.getvalue(), case)


@pytest.mark.parametrize("present", [True, False])
def test_powerpoint_acceptance_requires_source_values_including_native_table_cells(present):
    from pptx.util import Inches

    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    table = slide.shapes.add_table(1, 2, Inches(1), Inches(1), Inches(6), Inches(1)).table
    table.cell(0, 0).text = "00123" if present else "123"
    table.cell(0, 1).text = "125.50"
    output = BytesIO()
    deck.save(output)
    case = Case("pptx", "text_to_pptx", {}, ("00123", "125.50"), pptx_slides=1)
    if present:
        assert inspect_output("result.pptx", output.getvalue(), case)["slides"] == 1
    else:
        with pytest.raises(ServiceError, match="acceptance_source_token_missing"):
            inspect_output("result.pptx", output.getvalue(), case)


@pytest.mark.parametrize("missing", [None, "Data", "Source", "Review", "Columns"])
def test_required_workbook_sheets_reject_missing_but_allow_optional_sheets(missing):
    required = ("Data", "Source", "Review", "Columns")
    book = Workbook()
    book.remove(book.active)
    for name in (*required, "Optional"):
        if name != missing:
            book.create_sheet(name)["A1"] = "Synthetic"
    output = BytesIO()
    book.save(output)
    case = Case("csv", "csv_review", {}, required_sheets=required)
    if missing is None:
        assert inspect_output("review.xlsx", output.getvalue(), case)["sheets"] == [
            *required,
            "Optional",
        ]
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("review.xlsx", output.getvalue(), case)


@pytest.mark.parametrize("mutation", [None, "no_table", "reordered", "text_date", "blank_as_zero"])
def test_smart_excel_acceptance_checks_exact_native_records(mutation):
    case = next(case for case in cases(ASSETS) if case.name == "excel_smart")
    book = Workbook()
    book.active.title = "Data"
    book.create_sheet("Source")
    data = book["Data"]
    data["A1"] = "سجل الطلبات"
    for column, label in enumerate(
        ("المعرف", "العميل", "المبلغ", "التاريخ", "البريد", "المصدر"), 1
    ):
        data.cell(3, column, label)
    for record in case.xlsx_data_rows:
        data.append(record)
    if mutation != "no_table":
        data.add_table(Table(displayName="Records", ref="A3:F6"))
    if mutation == "reordered":
        data["A4"].value, data["A5"].value = data["A5"].value, data["A4"].value
    if mutation == "text_date":
        data["D4"] = "2026-11-18"
    if mutation == "blank_as_zero":
        data["C6"] = 0
    output = BytesIO()
    book.save(output)
    if mutation is None:
        assert (
            inspect_output("result.xlsx", output.getvalue(), case)["editable_records_checked"] == 3
        )
    else:
        with pytest.raises(ServiceError, match="acceptance_workbook_records"):
            inspect_output("result.xlsx", output.getvalue(), case)


def test_legacy_minimum_pdf_contract_is_retained_for_variable_layouts():
    case = Case("cv", "cv_formatting", {}, pdf_pages=2)
    assert inspect_output("cv.pdf", pdf_bytes(3), case)["pages"] == 3


def test_plan_covers_document_contracts_alongside_smart_card_cases():
    plan = {case.name: case for case in cases(ASSETS)}
    assert len(plan) == 35
    assert plan["pptx"].inputs["slide_count"] == "7" and plan["pptx"].pptx_slides == 7
    assert plan["pptx"].tokens == (
        "00123",
        "125.50",
        "00017",
        "2026-11-20",
        "2026-11-18",
        "40",
        "12",
        "28",
        "demo@example.invalid",
        "لم تعتمد اللجنة حجز الأصناف أو السماح بتسليمها",
    )
    assert plan["images_pdf"].inputs["page_order"] == "٢، ١"
    assert plan["images_pdf"].exact_pdf_pages == 2
    assert plan["pdf_rotate"].pdf_rotations == (90,)
    assert plan["pdf_merge"].exact_pdf_pages == 2
    assert "Columns" in plan["csv"].required_sheets
    assert plan["pdf_word"].docx_tables[0][1] == ("00123", "125.50", "Example")
    assert all("title" not in plan["minutes_" + lang].inputs for lang in ("ar", "en"))


@pytest.mark.parametrize("mutation", [None, "bullets", "swapped", "normalized", "duplicate"])
def test_pdf_word_acceptance_requires_exact_editable_cells(mutation):
    case = next(case for case in cases(ASSETS) if case.name == "pdf_word")
    document = Document()
    matrix = case.docx_tables[0]
    if mutation == "bullets":
        for row in matrix:
            document.add_paragraph(" ".join(row), style="List Bullet")
    else:
        table = document.add_table(rows=len(matrix), cols=len(matrix[0]))
        for cells, values in zip(table.rows, matrix, strict=True):
            for cell, value in zip(cells.cells, values, strict=True):
                cell.text = value
        if mutation == "swapped":
            table.cell(1, 0).text, table.cell(2, 0).text = "00017", "00123"
        if mutation == "normalized":
            table.cell(1, 0).text = "123"
        if mutation == "duplicate":
            document.add_table(rows=1, cols=1).cell(0, 0).text = "00123"
    output = BytesIO()
    document.save(output)
    if mutation is None:
        assert inspect_output("result.docx", output.getvalue(), case)["editable_tables"] == 1
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("result.docx", output.getvalue(), case)


def test_companion_pdf_checks_its_own_literal_tokens_and_exact_page_count():
    case = Case(
        "paired",
        "text_to_pptx",
        {},
        tokens=("Full source sentence", "00123"),
        pdf_tokens=("00123",),
        exact_pdf_pages=1,
    )
    assert inspect_output("result.pdf", source_pdf(), case)["pages"] == 1
    with pytest.raises(ServiceError, match="acceptance_output_invalid"):
        inspect_output("result.pdf", pdf_bytes(2), case)
    with pytest.raises(ServiceError, match="acceptance_source_token_missing"):
        inspect_output("result.pdf", source_pdf(second=True), case)


@pytest.mark.parametrize(
    "fault", ["none", "hidden_slide", "hidden_shape", "off_slide", "zero_width"]
)
def test_presentation_acceptance_rejects_invisible_source_tokens(fault):
    from pptx.oxml.ns import qn
    from pptx.util import Inches

    deck = Presentation()
    slide = deck.slides.add_slide(deck.slide_layouts[6])
    shape = slide.shapes.add_textbox(Inches(1), Inches(1), Inches(5), Inches(1))
    shape.text = "Order 00123"
    if fault == "hidden_slide":
        slide._element.set("show", "0")
    elif fault == "hidden_shape":
        next(shape._element.iter(qn("p:cNvPr"))).set("hidden", "1")
    elif fault == "off_slide":
        shape.left = deck.slide_width
    elif fault == "zero_width":
        shape.width = 0
    output = BytesIO()
    deck.save(output)
    case = Case("pptx", "text_to_pptx", {}, ("00123",), pptx_slides=1)
    if fault == "none":
        assert inspect_output("result.pptx", output.getvalue(), case)["slides"] == 1
    else:
        with pytest.raises(ServiceError, match="acceptance_output_invalid"):
            inspect_output("result.pptx", output.getvalue(), case)
