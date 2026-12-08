"""Page-level PDF operations; never OCR, rewrite text or rasterize source pages."""

from io import BytesIO

from pypdf import PdfReader, PdfWriter

from app.builders.pdf_page_content import evidence, validate_pages
from app.builders.quality import validate
from app.files.pdf_forms import has_interactive_content
from app.files.pdf_layers import has_layer_declaration
from app.files.pdf_selection import page_selection


class PdfToolError(ValueError):
    def __init__(self, key="file_invalid"):
        self.key = key
        super().__init__(key)


def build(
    files: list[bytes], *, operation: str, pages: str | None = None, rotation: str | None = None
) -> bytes:
    if (
        operation not in {"merge", "extract", "rotate"}
        or not 1 <= len(files) <= 5
        or (operation == "merge" and (len(files) < 2 or pages is not None))
        or (operation in {"extract", "rotate"} and (len(files) != 1 or pages is None))
        or (operation == "rotate" and rotation not in {"90", "180", "270"})
        or (operation != "rotate" and rotation is not None)
    ):
        raise PdfToolError("input_invalid")
    if any(not data or len(data) > 10 * 1024 * 1024 for data in files):
        raise PdfToolError()
    if sum(map(len, files)) > 20 * 1024 * 1024:
        raise PdfToolError("pdf_tools_limit")
    try:
        readers = []
        total = 0
        for data in files:
            if not data.startswith(b"%PDF-"):
                raise PdfToolError()
            reader = PdfReader(BytesIO(data), strict=True)
            if reader.is_encrypted:
                raise PdfToolError()
            count = reader.trailer["/Root"]["/Pages"].get("/Count", 0)
            if not isinstance(count, int) or not 1 <= count <= 200:
                raise PdfToolError("pdf_tools_limit")
            total += len(reader.pages)
            if not 1 <= len(reader.pages) <= 200 or total > 200:
                raise PdfToolError("pdf_tools_limit")
            # Page-copying is not a form/signature editor. Reject rather than
            # silently dropping field values or implying preserved signatures.
            if has_interactive_content(reader):
                raise PdfToolError("pdf_tools_form")
            # add_page does not preserve the catalog's optional-content defaults.
            # Copying a page can expose a layer that the source displays as hidden.
            if has_layer_declaration(reader):
                raise PdfToolError("pdf_tools_layers")
            readers.append(reader)
        writer = PdfWriter()
        expected = []
        if operation == "merge":
            for reader in readers:
                for page in reader.pages:
                    expected.append(evidence(page))
                    writer.add_page(page)
        else:
            try:
                selected = page_selection(pages)
            except ValueError:
                raise PdfToolError("pdf_page_selection") from None
            if max(selected) > len(readers[0].pages):
                raise PdfToolError("pdf_page_selection")
            if operation == "extract":
                for number in selected:
                    page = readers[0].pages[number - 1]
                    expected.append(evidence(page))
                    writer.add_page(page)
            else:
                selected = set(selected)
                for number, page in enumerate(readers[0].pages, 1):
                    expected.append(
                        evidence(page, (page.rotation + int(rotation)) % 360)
                        if number in selected
                        else evidence(page)
                    )
                    copied = writer.add_page(page)
                    if number in selected:
                        copied.rotate(int(rotation))
                        copied.rotation %= 360
        buffer = BytesIO()
        writer.write(buffer)
        return validate_pages(validate(buffer.getvalue(), "pdf"), expected)
    except PdfToolError:
        raise
    except Exception:
        raise PdfToolError() from None
