"""Native XLSX delivery integrity checks; no external provider or database."""

from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from openpyxl import load_workbook

from app.builders.excel_source import build, inspect_source_workbook
from app.providers.storage import LocalStorage, OwnedStorage
from app.services.base import ServiceError
from app.services.text_to_office.excel_source import source_excel_schema
from app.services.text_to_office.schema import Inputs
from app.services.text_to_office.service import TextToOffice
from tests.excel_source_fixtures import inputs, plan


@pytest.fixture(autouse=True)
def database():
    yield


def planned(language="ar"):
    values = Inputs.parse(inputs(language))
    approved = source_excel_schema(values).model_validate(plan(language))
    return (
        approved.table,
        values.lines(),
        [e.source_id for e in approved.evidence],
        [e.quotes for e in approved.evidence],
    )


@pytest.mark.parametrize("language", ["ar", "en"])
def test_verified_source_workbook(language):
    args = planned(language)
    assert inspect_source_workbook(build(*args), *args)


@pytest.mark.parametrize(
    "sheet,cell,value",
    [
        ("Data", "A4", "123"),
        ("Data", "C4", 125.05),
        ("Data", "D5", 0),
        ("Data", "F5", 0),
        ("Data", "G4", "L002"),
        ("Data", "B4", "=1+1"),
        ("Source", "C4", "Changed source"),
        ("Data", "H4", "Unexpected"),
    ],
)
def test_rejects_mutated_native_cell(sheet, cell, value):
    args = planned()
    book = load_workbook(BytesIO(build(*args)))
    book[sheet][cell] = value
    output = BytesIO()
    book.save(output)
    assert not inspect_source_workbook(output.getvalue(), *args)


def test_rejects_lost_decimal_display_precision():
    args = planned()
    book = load_workbook(BytesIO(build(*args)))
    book["Data"]["C4"].number_format = "#,##0"
    output = BytesIO()
    book.save(output)
    assert not inspect_source_workbook(output.getvalue(), *args)


@pytest.mark.parametrize("corrupt", [True, False])
async def test_service_rejects_wrong_native_file_before_storage(tmp_path, monkeypatch, corrupt):
    args = planned()
    book = load_workbook(BytesIO(build(*args)))
    book["Data"]["G4"] = "L003"
    output = BytesIO()
    book.save(output)
    monkeypatch.setattr(
        "app.services.text_to_office.service.source_workbook",
        lambda *args: b"invalid xlsx" if corrupt else output.getvalue(),
    )
    store = OwnedStorage(LocalStorage(tmp_path), 1)
    ai = SimpleNamespace(
        extract=AsyncMock(
            return_value=source_excel_schema(Inputs.parse(inputs())).model_validate(plan())
        )
    )
    service = TextToOffice()
    service.runtime = SimpleNamespace(storage=store, ai=ai)
    with pytest.raises(ServiceError, match="provider_invalid"):
        await service.run(inputs())
    ai.extract.assert_awaited_once()
    assert store.storage.usage(1)[1] == 0


def test_long_formula_like_text_is_preserved_as_literal():
    from app.builders.schema import Table

    line = "=SUM(1,2) " + "W" * 600
    table = Table(title="Literal", columns=["Text"], rows=[[line]])
    args = (table, [line], [1], [[line]])
    assert inspect_source_workbook(build(*args), *args)


def test_rejects_unexpected_hyperlink_and_missing_native_filter():
    args = planned()
    book = load_workbook(BytesIO(build(*args)))
    book["Data"]["A4"].hyperlink = "https://example.invalid/"
    output = BytesIO()
    book.save(output)
    assert not inspect_source_workbook(output.getvalue(), *args)

    book = load_workbook(BytesIO(build(*args)))
    del book["Data"].tables["Records"]
    output = BytesIO()
    book.save(output)
    assert not inspect_source_workbook(output.getvalue(), *args)


@pytest.mark.parametrize(
    "change", ["hidden_sheet", "hidden_row", "hidden_column", "filter", "source_title"]
)
def test_rejects_inaccessible_source_records(change):
    args = planned()
    book = load_workbook(BytesIO(build(*args)))
    source = book["Source"]
    if change == "hidden_sheet":
        source.sheet_state = "hidden"
    elif change == "hidden_row":
        source.row_dimensions[4].hidden = True
    elif change == "hidden_column":
        source.column_dimensions["D"].hidden = True
    elif change == "filter":
        source.tables["SourceLines"].autoFilter.add_filter_column(0, ["L999"])
    else:
        source["A1"] = "Unexpected title"
    output = BytesIO()
    book.save(output)
    assert not inspect_source_workbook(output.getvalue(), *args)
