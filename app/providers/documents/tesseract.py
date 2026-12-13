import asyncio
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import ImageOps

from app.files.validation import image_pixels
from app.providers.documents.base import DocumentError, DocumentProcessor, Language, Recognition
from app.providers.documents.execution import run_child, slot
from app.providers.documents.tsv import MAX_OUTPUT, MAX_TEXT, parse

LANGUAGES = {"ar": "ara", "en": "eng", "mixed": "ara+eng"}


class TesseractDocuments(DocumentProcessor):
    """One native subprocess per worker at a time; all request files are temporary."""

    def __init__(self, *, tessdata_dir: Path | None = None):
        self.tessdata_dir = tessdata_dir

    async def recognize(self, images: list[bytes], language: Language) -> Recognition:
        if language not in LANGUAGES or not 1 <= len(images) <= 5:
            raise DocumentError("input_invalid")
        if sum(map(len, images)) > 20 * 1024 * 1024:
            raise DocumentError("input_invalid")
        semaphore = slot()
        try:
            await asyncio.wait_for(semaphore.acquire(), timeout=5)
        except TimeoutError:
            raise DocumentError("local_ocr_busy", transient=True) from None
        try:
            results = []
            for data in images:
                # Reuse intake limits/EXIF correction; decoding does not block the event loop.
                normalized = await asyncio.to_thread(self._prepare, data)
                results.append(await self._recognize(normalized, LANGUAGES[language]))
                if sum(len(result.text) for result in results) + 2 * (len(results) - 1) > MAX_TEXT:
                    raise DocumentError("local_ocr_limit")
            return Recognition(
                "\n\n".join(result.text for result in results),
                min(result.confidence for result in results),
            )
        finally:
            semaphore.release()

    @staticmethod
    def _prepare(data):
        picture = image_pixels(data, 10 * 1024 * 1024, max_side=2048, single_frame=True)
        width, height = picture.size
        margin = min(12, (2048 - max(width, height)) // 2)
        if margin:
            # Dark ink touching the edge of otherwise light paper can be clipped
            # by page segmentation. Pad the local copy without rescaling glyphs.
            edges = [
                (0, 0, width, 1),
                (0, height - 1, width, height),
                (0, 0, 1, height),
                (width - 1, 0, width, height),
            ]
            if any(
                dark < 160 and light >= 240
                for dark, light in (picture.crop(edge).convert("L").getextrema() for edge in edges)
            ):
                picture = ImageOps.expand(picture, border=margin, fill="white")
        output = BytesIO()
        picture.save(output, "PNG")
        return output.getvalue()

    async def _recognize(self, data, language):
        if os.name != "posix" or not Path("/usr/bin/tesseract").is_file():
            raise DocumentError("local_ocr_unavailable")
        with TemporaryDirectory(prefix="document-ocr-") as directory:
            source, target = Path(directory) / "input.png", Path(directory) / "output"
            source.write_bytes(data)
            args = [str(source), str(target), language]
            if self.tessdata_dir is not None:
                args.append(str(self.tessdata_dir))
            await run_child(
                "app.providers.documents.runner",
                args,
                timeout=25,
                unavailable_key="local_ocr_unavailable",
                timeout_key="local_ocr_timeout",
            )
            output = target.with_suffix(".tsv")
            if not output.is_file() or output.stat().st_size > MAX_OUTPUT:
                raise DocumentError("local_ocr_limit")
            return parse(output.read_bytes())
