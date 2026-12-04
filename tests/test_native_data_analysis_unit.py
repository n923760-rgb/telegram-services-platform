"""Native analysis must preserve records and never infer numeric source semantics."""

from io import BytesIO
from zipfile import ZipFile

import pytest
from openpyxl import load_workbook

from app.builders.data_analysis import Group, build, summarize
from app.services.csv_review.schema import Inputs


@pytest.fixture(autouse=True)
def database():
    yield


def records(language):
    parsed = Inputs.parse(
        {
            "language": language,
            "delimiter": "comma",
            "whitespace": "preserve",
            "text": "Group,Amount,ID,Note\nA,125.50,00123,=1+1\nB,0.10,00017,x\n"
            "A,-0.125,00123,y\nB,0.20,00018,z",
        }
    )
    return parsed.records()


@pytest.mark.parametrize("language", ["ar", "en"])
def test_native_analysis_retains_source_and_exact_group_associations(language):
    headers, rows = records(language)
    snapshot = [row[:] for row in rows]
    content, groups = build(
        headers, rows, category_column="Group", value_column="Amount", language=language
    )
    assert groups == (Group("A", 2, 125375), Group("B", 2, 300))
    book = load_workbook(BytesIO(content))
    assert book.sheetnames == ["Data", "Source", "Review", "Columns", "Analysis"]
    assert book["Source"]["C4"].value == "00123"
    assert book["Source"]["D4"].value == "=1+1"
    assert book["Source"]["D4"].data_type == "s"
    assert book["Source"]["B6"].value == "-0.125"
    sheet = book["Analysis"]
    assert [cell.value for cell in sheet[4]] == ["A", 2, 125.375]
    assert [cell.value for cell in sheet[5]] == ["B", 2, 0.3]
    assert sheet["B6"].value == 4 and sheet["C6"].value == 125.675
    assert sheet["C4"].number_format == "#,##0.000"
    assert sheet.sheet_view.rightToLeft == (language == "ar")
    assert len(sheet._charts) == 1
    series = sheet._charts[0].series[0]
    assert series.val.numRef.f == "'Analysis'!$C$4:$C$5"
    assert series.cat.strRef.f == "'Analysis'!$A$4:$A$5"
    assert not any(
        cell.data_type == "f" or cell.hyperlink for tab in book for row in tab for cell in row
    )
    assert rows == snapshot
    with ZipFile(BytesIO(content)) as package:
        assert not any("externallinks" in name.lower() for name in package.namelist())


@pytest.mark.parametrize(
    "value",
    ["", "00123", "1,000", "1e3", "12%", "1.0001", "NaN", "١٢", " 12", "100000000"],
)
def test_invalid_numeric_values_reject_entire_analysis(value):
    with pytest.raises(ValueError):
        summarize(
            ["Group", "Amount"], [["A", value]], category_column="Group", value_column="Amount"
        )


@pytest.mark.parametrize("label", ["", " A", "=1+1", "A\u202e", "A\nB", "x" * 41])
def test_invalid_group_labels_fail_closed(label):
    with pytest.raises(ValueError):
        summarize(
            ["Group", "Amount"], [[label, "1"]], category_column="Group", value_column="Amount"
        )


@pytest.mark.parametrize("category,value", [("Group", "Group"), ("Unknown", "Amount")])
def test_selection_must_reference_distinct_exact_columns(category, value):
    with pytest.raises(ValueError):
        summarize(["Group", "Amount"], [["A", "1"]], category_column=category, value_column=value)


def test_groups_keep_leading_zero_labels_and_negative_totals():
    result = summarize(
        ["ID", "Value"],
        [["00123", "-0.10"], ["00017", "0"], ["00123", "-0.20"]],
        category_column="ID",
        value_column="Value",
    )
    assert result == (Group("00123", 2, -300), Group("00017", 1, 0))


def test_group_limit_does_not_silently_drop_records():
    with pytest.raises(ValueError, match="at most twelve groups"):
        summarize(
            ["Group", "Amount"],
            [[str(index), "1"] for index in range(13)],
            category_column="Group",
            value_column="Amount",
        )
