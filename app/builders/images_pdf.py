"""Bounded image pages, with lossless decoded pixels and no source metadata."""

import warnings
from contextlib import closing
from hashlib import sha256
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from app.builders.images_pdf_content import PageEvidence, validate_content
from app.builders.quality import validate

MAX_BYTES = 10 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
MAX_PIXELS = 20_000_000
MARGIN = 28.35  # 10 mm


def build(images: list[bytes], *, orientation: str = "auto") -> bytes:
    if orientation not in {"auto", "portrait", "landscape"} or not 1 <= len(images) <= 5:
        raise ValueError("invalid image PDF request")
    if (
        any(not data or len(data) > MAX_BYTES for data in images)
        or sum(map(len, images)) > MAX_TOTAL_BYTES
    ):
        raise ValueError("image input limit")
    output = BytesIO()
    pdf = canvas.Canvas(output, pagesize=A4, pageCompression=1)
    pdf.setTitle("Images")
    pdf.setAuthor("")
    pixels = 0
    evidence: list[PageEvidence] = []
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            for data in images:
                with closing(Image.open(BytesIO(data))) as original:
                    if (
                        original.format not in {"JPEG", "PNG", "WEBP"}
                        or getattr(original, "n_frames", 1) != 1
                    ):
                        raise ValueError("unsupported image")
                    width, height = original.size
                    pixels += width * height
                    if min(width, height) < 32 or max(width, height) > 10000 or pixels > MAX_PIXELS:
                        raise ValueError("decoded image limit")
                    original.load()
                    with closing(ImageOps.exif_transpose(original)) as picture:
                        with closing(picture.convert("RGBA")) as rgba:
                            rgb = Image.new("RGB", rgba.size, "white")
                            try:
                                with closing(rgba.getchannel("A")) as alpha:
                                    rgb.paste(rgba, mask=alpha)
                            except BaseException:
                                rgb.close()
                                raise
                # Release decoded source and conversion buffers before ReportLab
                # allocates its own RGB bytes under the native child memory cap.
                with closing(rgb):
                    use_landscape = orientation == "landscape" or (
                        orientation == "auto" and rgb.width > rgb.height
                    )
                    page = landscape(A4) if use_landscape else A4
                    pdf.setPageSize(page)
                    ratio = min(
                        (page[0] - 2 * MARGIN) / rgb.width,
                        (page[1] - 2 * MARGIN) / rgb.height,
                    )
                    width, height = rgb.width * ratio, rgb.height * ratio
                    x, y = (page[0] - width) / 2, (page[1] - height) / 2
                    image = ImageReader(rgb)
                    evidence.append(
                        PageEvidence(
                            rgb.size,
                            sha256(rgb.tobytes()).digest(),
                            page,
                            (width, 0, 0, height, x, y),
                        )
                    )
                    pdf.drawImage(image, x, y, width=width, height=height)
                    del image
                    pdf.showPage()
        pdf.save()
        if output.tell() > MAX_BYTES:
            raise ValueError("image PDF output limit")
        return validate_content(validate(output.getvalue(), "pdf"), evidence)
    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ):
        raise ValueError("invalid image") from None
