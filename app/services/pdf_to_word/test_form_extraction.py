"""Keep text from printable Form XObjects once per rendered placement."""

from io import BytesIO

import pytest
from pypdf import PdfReader
from reportlab.pdfgen.canvas import Canvas

from app.files.pdf_text import extract_page_text
from app.services.base import ServiceError


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize("copies", [1, 2])
def test_form_text_keeps_real_repetitions_and_uses_final_length(nested, copies):
    source = BytesIO()
    pdf = Canvas(source)
    pdf.beginForm("records")
    pdf.drawString(60, 700, "Record 00123")
    pdf.drawString(60, 680, "Amount 125.50")
    pdf.drawString(60, 660, "Record 00123")
    pdf.endForm()
    if nested:
        pdf.beginForm("report")
        pdf.drawString(60, 730, "Reference 00017")
        pdf.doForm("records")
        pdf.endForm()
    pdf.drawString(60, 760, "Opening")
    for index in range(copies):
        pdf.saveState()
        pdf.translate(0, -80 * index)
        pdf.doForm("report" if nested else "records")
        pdf.restoreState()
    pdf.drawString(60, 540, "Closing")
    pdf.save()

    page = PdfReader(BytesIO(source.getvalue()), strict=True).pages[0]
    section = (
        "Reference 00017\n" if nested else ""
    ) + "Record 00123\nAmount 125.50\nRecord 00123\n"
    expected = "Opening\n" + section * copies + "Closing\n"
    assert extract_page_text(page, limit=len(expected)) == expected.strip()
    assert extract_page_text(page, limit=len(expected.strip())) == expected.strip()
    with pytest.raises(ServiceError, match="pdf_text_too_long"):
        extract_page_text(page, limit=len(expected.strip()) - 1)
    with pytest.raises(ServiceError, match="pdf_text_too_long"):
        extract_page_text(page, limit=15)
