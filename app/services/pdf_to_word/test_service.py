from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from docx import Document
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas

from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.pdf_to_word.literal import convert_literal
from app.services.pdf_to_word.schema import WordPlan
from app.services.pdf_to_word.service import PdfToWord
from app.services.pdf_to_word.source import extract_source
from app.services.registry import Registry

SOURCE = "Invoice 12345 customer Example. Total SAR 250.00. Date 2026-10-07."


def pdf_bytes(text=SOURCE, *, encrypted=False, drawn_page=False, marked_text=None):
    output = BytesIO()
    document = canvas.Canvas(output, pageCompression=0)
    if marked_text is not None:
        value = marked_text.encode("utf-16-be").hex()
        document.addLiteral(f"/Span << /ActualText <FEFF{value}> >> BDC")
    if text:
        document.drawString(30, 750, text)
    if marked_text is not None:
        document.addLiteral("EMC")
    document.showPage()
    if drawn_page:
        document.rect(30, 30, 100, 100, fill=1)
        document.showPage()
    document.save()
    if encrypted:
        writer = PdfWriter()
        writer.append(PdfReader(BytesIO(output.getvalue())))
        writer.encrypt("test-password")
        output = BytesIO()
        writer.write(output)
    return output.getvalue()


def configured_service(tmp_path, data):
    store = OwnedStorage(LocalStorage(tmp_path), 1)
    artifact = store.save("source.pdf", data, "application/pdf")
    ai = SimpleNamespace(extract=AsyncMock())
    ai.extract.return_value = WordPlan.model_validate(
        {"document": {"title": "Invoice", "sections": [{"paragraphs": [SOURCE]}]}}
    )
    service = PdfToWord()
    service.runtime = SimpleNamespace(storage=store, ai=ai)
    return service, artifact, store, ai


def test_plugin_is_discovered_and_disabled_by_default():
    assert Registry().discover().types["pdf_to_word"] is PdfToWord
    assert PdfToWord.enabled_by_default is False


async def test_pdf_to_word_builds_editable_docx_from_real_pdf(tmp_path):
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes())
    result = await service.run({"pdf": artifact.key})
    assert result.artifacts[0].filename == "result.docx"
    document = Document(BytesIO(store.read(result.artifacts[0].key)))
    assert SOURCE in [paragraph.text for paragraph in document.paragraphs]
    assert "[Page 1]" in ai.extract.await_args.args[1]
    assert SOURCE in ai.extract.await_args.args[1]
    ai.extract.assert_awaited_once()
    assert "\n" in result.preview and "\\n" not in result.preview


@pytest.mark.parametrize(
    ("data", "key"),
    [
        (b"not a pdf", "file_invalid"),
        (pdf_bytes(encrypted=True), "file_invalid"),
        (pdf_bytes(text=""), "pdf_text_unreadable"),
        (pdf_bytes(text="", drawn_page=True), "pdf_text_unreadable"),
        (pdf_bytes(drawn_page=True), "pdf_text_unreadable"),
        (pdf_bytes(marked_text="يُ"), "pdf_text_marked_arabic"),
    ],
    ids=["malformed", "encrypted", "blank", "drawn", "mixed", "marked-arabic"],
)
async def test_unusable_pdf_rejected_before_ai_and_without_output(tmp_path, data, key):
    service, artifact, store, ai = configured_service(tmp_path, data)
    with pytest.raises(ServiceError, match=key):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_not_awaited()
    assert store.storage.usage(1)[1] == 1


async def test_non_arabic_replacement_text_does_not_trigger_diacritic_guard(tmp_path):
    service, artifact, _, ai = configured_service(tmp_path, pdf_bytes(marked_text=SOURCE))
    result = await service.run({"pdf": artifact.key})
    assert result.artifacts[0].filename == "result.docx"
    ai.extract.assert_awaited_once()


async def test_foreign_owner_file_is_rejected_before_ai(tmp_path):
    service, artifact, _, ai = configured_service(tmp_path, pdf_bytes())
    service.runtime.storage = OwnedStorage(service.runtime.storage.storage, 2)
    with pytest.raises(ServiceError, match="not_allowed"):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_not_awaited()


async def test_extract_limit_stops_before_later_pages_or_ai(tmp_path, monkeypatch):
    service, artifact, _, ai = configured_service(tmp_path, pdf_bytes())
    later = Mock(return_value=SOURCE)
    monkeypatch.setattr(
        "app.services.pdf_to_word.service.PdfReader",
        lambda *args, **kwargs: SimpleNamespace(
            is_encrypted=False,
            trailer={"/Root": {}},
            pages=[
                SimpleNamespace(
                    extract_text=lambda **kwargs: kwargs["visitor_text"](
                        "x" * 50001, None, None, None, None
                    ),
                    get_contents=lambda: None,
                    get=lambda *args: None,
                ),
                SimpleNamespace(extract_text=later, get_contents=lambda: None),
            ],
        ),
    )
    with pytest.raises(ServiceError, match="pdf_text_too_long"):
        await service.run({"pdf": artifact.key})
    later.assert_not_called()
    ai.extract.assert_not_awaited()


async def test_missing_information_does_not_write_output(tmp_path):
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes())
    ai.extract.return_value = WordPlan(missing_information=True)
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"pdf": artifact.key})
    assert store.storage.usage(1)[1] == 1


async def test_injected_plan_must_preserve_source_before_saving(tmp_path):
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes())
    ai.extract.return_value = WordPlan.model_validate(
        {
            "document": {
                "title": "Invoice",
                "sections": [{"paragraphs": [SOURCE.replace("12345", "54321")]}],
            }
        }
    )
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run({"pdf": artifact.key})
    assert store.storage.usage(1)[1] == 1


async def test_synthetic_page_number_not_counted_as_source_fact(tmp_path):
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes("Invoice 00123"))
    ai.extract.return_value = WordPlan.model_validate(
        {"document": {"title": "Invoice", "sections": [{"paragraphs": ["Invoice 00123"]}]}}
    )
    result = await service.run({"pdf": artifact.key})
    assert store.read(result.artifacts[0].key)
    assert "[Page 1]" in ai.extract.await_args.args[1]


async def test_page_count_limit_rejects_before_ai(tmp_path):
    writer = PdfWriter()
    for _ in range(201):
        writer.add_blank_page(width=300, height=300)
    output = BytesIO()
    writer.write(output)
    service, artifact, _, ai = configured_service(tmp_path, output.getvalue())
    with pytest.raises(ServiceError, match="file_invalid"):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_not_awaited()


def test_literal_pdf_word_keeps_all_extracted_text_without_ai():
    data = pdf_bytes("Order 00123 amount 125.50. Not approved until 2026-12-05.")
    expected = extract_source(PdfReader(BytesIO(data), strict=True))
    output = Document(BytesIO(convert_literal(data)))
    assert [p.text for p in output.paragraphs] == [text for _, text in expected.pages]
    assert output.paragraphs[0].text == "Order 00123 amount 125.50. Not approved until 2026-12-05."
    assert not output.tables


def test_literal_pdf_word_preserves_order_repeated_records_and_source_page_numbers():
    writer = PdfWriter()
    for value in ("Order 00123", "Order 00017", "Order 00123"):
        writer.append(PdfReader(BytesIO(pdf_bytes(value))))
        if value == "Order 00017":
            writer.add_blank_page(width=300, height=300)
    stream = BytesIO()
    writer.write(stream)
    source = extract_source(PdfReader(BytesIO(stream.getvalue()), strict=True))
    assert source.page_count == 4
    assert source.prompt_text == (
        "[Page 1]\nOrder 00123\n\n[Page 2]\nOrder 00017\n\n[Page 4]\nOrder 00123"
    )
    assert source.source_text == "Order 00123\n\nOrder 00017\n\nOrder 00123"
    output = Document(BytesIO(convert_literal(stream.getvalue())))
    assert [p.text for p in output.paragraphs] == ["Order 00123", "Order 00017", "Order 00123"]


@pytest.mark.parametrize(
    ("data", "key"),
    [
        (b"invalid", "file_invalid"),
        (pdf_bytes(encrypted=True), "file_invalid"),
        (pdf_bytes(text=""), "pdf_text_unreadable"),
        (pdf_bytes(drawn_page=True), "pdf_text_unreadable"),
        (pdf_bytes(marked_text="يُ"), "pdf_text_marked_arabic"),
    ],
)
def test_literal_pdf_word_preserves_shared_guards(data, key):
    with pytest.raises(ServiceError, match=key):
        convert_literal(data)


def test_literal_pdf_word_refuses_changed_serialized_body(monkeypatch):
    wrong = Document()
    wrong.add_paragraph("Order 123")
    output = BytesIO()
    wrong.save(output)
    monkeypatch.setattr(
        "app.services.pdf_to_word.literal.word.build", lambda *args, **kwargs: output.getvalue()
    )
    with pytest.raises(ServiceError, match="pdf_text_unreadable"):
        convert_literal(pdf_bytes("Order 00123"))


def test_literal_pdf_word_refuses_oversized_extracted_paragraph():
    with pytest.raises(ServiceError, match="pdf_text_too_long"):
        convert_literal(pdf_bytes("x" * 12001))


def test_literal_pdf_word_refuses_corrupt_serialized_package(monkeypatch):
    monkeypatch.setattr(
        "app.services.pdf_to_word.literal.word.build", lambda *args, **kwargs: b"invalid docx"
    )
    with pytest.raises(ServiceError, match="pdf_text_unreadable"):
        convert_literal(pdf_bytes("Order 00123"))


async def test_ai_pdf_word_rejects_corrupt_output_before_storage(tmp_path, monkeypatch):
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes())
    monkeypatch.setattr(
        "app.services.pdf_to_word.service.word.build", lambda *args, **kwargs: b"invalid docx"
    )
    with pytest.raises(ServiceError, match="pdf_text_unreadable"):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_awaited_once()
    assert store.storage.usage(1)[1] == 1


@pytest.mark.parametrize("mutation", ["missing", "negation", "extra"])
async def test_ai_pdf_word_rejects_changed_native_paragraph(tmp_path, monkeypatch, mutation):
    from app.builders import word

    source = "Order 00123 is not approved."
    service, artifact, store, ai = configured_service(tmp_path, pdf_bytes(source))
    ai.extract.return_value = WordPlan.model_validate(
        {"document": {"title": "Order", "sections": [{"paragraphs": [source]}]}}
    )
    build = word.build

    def changed(*args, **kwargs):
        document = Document(BytesIO(build(*args, **kwargs)))
        paragraph = document.paragraphs[-1]
        if mutation == "missing":
            paragraph._p.getparent().remove(paragraph._p)
        elif mutation == "negation":
            paragraph.text = source.replace("not approved", "approved")
        else:
            document.add_paragraph("Invented information")
        output = BytesIO()
        document.save(output)
        return output.getvalue()

    monkeypatch.setattr(word, "build", changed)
    with pytest.raises(ServiceError, match="pdf_text_unreadable"):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_awaited_once()
    assert store.storage.usage(1)[1] == 1


async def test_ai_pdf_word_rejects_swapped_native_table_cells(tmp_path, monkeypatch):
    from app.builders import word
    from app.ops.acceptance_cases import source_pdf

    service, artifact, store, ai = configured_service(tmp_path, source_pdf())
    ai.extract.return_value = WordPlan.model_validate(
        {
            "document": {
                "title": "ID Amount Note",
                "sections": [
                    {
                        "tables": [
                            {
                                "columns": ["ID", "Amount", "Note"],
                                "rows": [["00123", "125.50", "Example"], ["00017", "0", "Pending"]],
                            }
                        ]
                    }
                ],
            }
        }
    )
    build = word.build

    def changed(*args, **kwargs):
        document = Document(BytesIO(build(*args, **kwargs)))
        first, second = document.tables[0].cell(1, 1), document.tables[0].cell(2, 1)
        first.text, second.text = second.text, first.text
        output = BytesIO()
        document.save(output)
        return output.getvalue()

    monkeypatch.setattr(word, "build", changed)
    with pytest.raises(ServiceError, match="pdf_text_unreadable"):
        await service.run({"pdf": artifact.key})
    ai.extract.assert_awaited_once()
    assert store.storage.usage(1)[1] == 1
