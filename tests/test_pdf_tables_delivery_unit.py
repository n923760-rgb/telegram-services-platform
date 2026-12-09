"""Reject structurally valid but changed PDF-table workbooks before delivery."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from openpyxl import load_workbook
from openpyxl.worksheet.table import TableFormula

from app.builders import pdf_tables
from app.builders.quality import validate
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.pdf_tables_excel.schema import (
    Prepared,
    direct_labels,
    labels_schema,
    source_labels,
)
from app.services.pdf_tables_excel.service import PdfTablesExcel
from app.services.pdf_tables_excel.test_service import LABELS, extraction, inputs


@pytest.fixture(autouse=True)
def database():
    yield


def corrupt(content, fault):
    book = load_workbook(BytesIO(content))
    data = book["Data1"]
    if fault == "data":
        data["B5"] = "125.05"
    elif fault == "type":
        data["A5"] = 123
    elif fault == "source":
        book["Source1"]["B5"] = "125.05"
    elif fault == "reference":
        data["D5"] = "T1:R3"
    elif fault == "missing_sheet":
        book.remove(book["Source1"])
    elif fault == "review":
        book["Review"]["C4"] = "3"
    elif fault == "formula":
        data["C5"] = "=1+1"  # Identical visible source string, but now executable.
    elif fault == "hyperlink":
        data["C5"].hyperlink = "https://example.invalid/"
    elif fault == "table":
        data.tables["Data1Records"].ref = "A3:D6"
    elif fault == "filter":
        data.tables["Data1Records"].autoFilter.ref = "A3:D6"
    elif fault == "table_formula":
        data.tables["Data1Records"].tableColumns[2].calculatedColumnFormula = TableFormula(
            attr_text="1+1"
        )
    elif fault == "format":
        data["A5"].number_format = "General"
    elif fault == "note":
        data["A2"] = "Verified transcription."
    elif fault == "hidden":
        book["Source1"].sheet_state = "hidden"
    elif fault == "extra":
        data["E5"] = "unexpected"
    elif fault == "empty":
        data["A7"] = "0"
    buffer = BytesIO()
    book.save(buffer)
    book.close()
    return validate(buffer.getvalue(), "xlsx")


@pytest.mark.parametrize(
    "fault",
    [
        "data",
        "type",
        "source",
        "reference",
        "missing_sheet",
        "review",
        "formula",
        "hyperlink",
        "table",
        "filter",
        "table_formula",
        "format",
        "note",
        "hidden",
        "extra",
        "empty",
    ],
)
def test_pdf_table_builder_rejects_readable_but_wrong_output(monkeypatch, fault):
    def mutation(content, kind):
        assert kind == "xlsx"
        return corrupt(validate(content, kind), fault)

    monkeypatch.setattr(pdf_tables, "validate", mutation)
    source = extraction()
    with pytest.raises(ValueError, match="generated PDF table workbook"):
        pdf_tables.build(source, direct_labels(source, "en"), language="en", enhanced=False)


@pytest.mark.parametrize("language", ["ar", "en"])
@pytest.mark.parametrize("mode", ["direct", "source", "labels"])
def test_exact_source_values_and_literal_empty_formula_cells_still_pass(language, mode):
    source = extraction()
    if mode == "source":
        labels = source_labels(source, language)
    elif mode == "labels":
        labels = labels_schema(source).model_validate(LABELS)
    else:
        labels = direct_labels(source, language)
    result = pdf_tables.build(
        source,
        labels,
        language=language,
        enhanced=mode == "labels",
        source_headers=mode == "source",
    )
    book = load_workbook(BytesIO(result))
    try:
        sheet = book["Source1"]
        assert sheet["A5"].value == "00123" and sheet["B5"].value == "125.50"
        assert sheet["C5"].value == "=1+1" and sheet["C5"].data_type == "s"
        assert sheet["A7"].value is None and sheet["A7"].number_format == "@"
        assert source == extraction()
    finally:
        book.close()


async def test_confirmed_service_rejects_corrupt_workbook_without_storage_or_ai(
    monkeypatch, tmp_path
):
    source = extraction()
    labels = direct_labels(source, "en")
    prepared = Prepared(extraction=source, labels=labels)
    storage = OwnedStorage(LocalStorage(tmp_path), 1)
    file = storage.save("source.pdf", b"synthetic", "application/pdf")
    ai = SimpleNamespace(extract=AsyncMock())
    tables = SimpleNamespace(extract=AsyncMock())
    service = PdfTablesExcel()
    service.runtime = SimpleNamespace(storage=storage, ai=ai, tables=tables)
    monkeypatch.setattr(pdf_tables, "validate", lambda content, kind: corrupt(content, "source"))
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run(inputs(pdf=file.key, __continuation=prepared.model_dump()))
    ai.extract.assert_not_awaited()
    tables.extract.assert_not_awaited()
    assert storage.storage.usage(1)[1] == 1
