"""Vector QR sheets with four-module quiet zones and literal UTF-8 payloads."""

from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageOps
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, black
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.builders.interactive_card import visual, wrapped
from app.builders.pdf import _register_fonts
from app.builders.quality import validate
from app.core.i18n import tr

PAGE_WIDTH, PAGE_HEIGHT = A4
QR_SIZE = 150
QUIET_ZONE = 4
CENTERS = (PAGE_WIDTH / 4, PAGE_WIDTH * 3 / 4)
TOPS = (PAGE_HEIGHT - 80, PAGE_HEIGHT - 325, PAGE_HEIGHT - 570)


def build(values):
    _register_fonts()
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4)
    pdf.setTitle(tr("qr_name", values.language))
    rows = values.rows()
    single = len(rows) == 1
    size = 240 if single else QR_SIZE
    for start in range(0, len(rows), 6):
        pdf.setFillColor(HexColor("#0f172a"))
        pdf.setFont("DejaVu-Bold", 18)
        pdf.drawCentredString(
            PAGE_WIDTH / 2, PAGE_HEIGHT - 36, visual(tr("qr_name", values.language))
        )
        for offset, (label, payload) in enumerate(rows[start : start + 6]):
            center, top = CENTERS[offset % 2], TOPS[offset // 2]
            if single:
                center, top = PAGE_WIDTH / 2, (PAGE_HEIGHT + size) / 2 + 24
            widget = QrCodeWidget(
                payload, barLevel="M", barBorder=QUIET_ZONE, barWidth=size, barHeight=size
            )
            # Widget uses the same ReportLab canvas through a vector drawing.
            drawing = Drawing(size, size)
            drawing.add(widget)
            renderPDF.draw(drawing, pdf, center - size / 2, top - size)
            pdf.setFillColor(black)
            font_size = 14 if single else 10
            pdf.setFont("DejaVu", font_size)
            lines = wrapped(
                label if single else f"{start + offset + 1}. {label}",
                "DejaVu",
                font_size,
                300 if single else 220,
            )
            if len(lines) > 2:
                raise ValueError("QR label exceeds layout")
            for index, line in enumerate(lines):
                pdf.drawCentredString(
                    center, top - size - 22 - index * (font_size + 4), visual(line)
                )
        pdf.setFont("DejaVu", 8)
        pdf.drawCentredString(PAGE_WIDTH / 2, 24, f"{start // 6 + 1} / {(len(rows) + 5) // 6}")
        pdf.showPage()
    pdf.save()
    return validate(output.getvalue(), "pdf")


def _png(payload):
    code = QrCodeWidget(payload, barLevel="M", barBorder=QUIET_ZONE).qr
    code.make()
    side = code.getModuleCount()
    modules = Image.frombytes(
        "L", (side, side), bytes(0 if dark else 255 for row in code.modules for dark in row)
    )
    bordered = ImageOps.expand(modules, border=QUIET_ZONE, fill=255)
    pixels = bordered.width * 8
    output = BytesIO()
    bordered.resize((pixels, pixels), Image.Resampling.NEAREST).save(output, "PNG")
    return output.getvalue()


def build_png_download(values):
    rows = values.rows()
    if len(rows) == 1:
        return "qr-code.png", _png(rows[0][1]), "image/png"
    output = BytesIO()
    with ZipFile(output, mode="w", compression=ZIP_DEFLATED) as archive:
        for index, (_, payload) in enumerate(rows, 1):
            archive.writestr(f"qr-{index:02d}.png", _png(payload))
    return "qr-codes.zip", output.getvalue(), "application/zip"
