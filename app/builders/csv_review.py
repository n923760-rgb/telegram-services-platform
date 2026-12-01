"""Source-preserving text tables and static row-level review; no customer formulas."""

from copy import copy
from io import BytesIO

from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference

from app.builders import excel
from app.builders.csv_similarity import review as similarity_review
from app.builders.quality import validate
from app.builders.schema import Table
from app.core.i18n import tr


def _sheet(title, columns, rows, *, literal=False):
    book = load_workbook(BytesIO(excel.build(Table(title=title, columns=columns, rows=rows))))
    sheet = book.active
    if literal:
        # Explicit text cell types preserve the exact string, without apostrophe prefixes.
        # Empty CSV fields display as blank cells. Never ask Excel to execute source text.
        for index, values in enumerate([columns, *rows], 3):
            for column, value in enumerate(values, 1):
                cell = sheet.cell(index, column, value)
                cell.data_type = "s"
                cell.number_format = "@"
        for index, column in enumerate(columns):
            sheet.tables["Records"].tableColumns[index].name = column
    for dimension in sheet.column_dimensions.values():
        dimension.width = max(14, dimension.width)
    excel.configure_print(sheet)
    return book


def _plot_column_coverage(sheet, language, last_row):
    chart = BarChart()
    chart.type = "bar"
    chart.grouping = "stacked"
    chart.overlap = 100
    chart.title = tr("csv_columns_chart", language)
    chart.x_axis.title = tr("csv_columns_number", language)
    chart.y_axis.title = tr("csv_columns_chart_cells", language)
    chart.y_axis.scaling.min = 0
    chart.x_axis.scaling.orientation = "maxMin"
    chart.y_axis.crosses = "max"
    chart.width = 24
    chart.height = max(10, 4 + 0.7 * (last_row - 3))
    chart.add_data(
        Reference(sheet, min_col=4, max_col=5, min_row=3, max_row=last_row),
        titles_from_data=True,
    )
    chart.set_categories(Reference(sheet, min_col=1, min_row=4, max_row=last_row))
    for series, color in zip(chart.series, ("176B55", "C87735"), strict=True):
        series.graphicalProperties.solidFill = color
    sheet.add_chart(chart, "I3")


def build(headers, rows, *, trim, language, similarity=False):
    # Called with validated parsed CSV. Original record order and count never change.
    columns = [header.strip() for header in headers]
    clean = [[value.strip(" \t") if trim else value for value in row] for row in rows]
    audit = []
    seen = {}
    counts = {"rows": len(rows), "blanks": 0, "duplicates": 0, "changes": 0}
    for index, (source, current) in enumerate(zip(rows, clean, strict=True), 1):
        blanks = [str(i) for i, value in enumerate(current, 1) if value == ""]
        changes = [
            str(i)
            for i, (old, new) in enumerate(zip(source, current, strict=True), 1)
            if old != new
        ]
        key = tuple(current)
        duplicate = seen.get(key)
        seen.setdefault(key, index)
        counts["blanks"] += len(blanks)
        counts["duplicates"] += duplicate is not None
        counts["changes"] += len(changes)
        audit.append([index, ", ".join(blanks), duplicate, ", ".join(changes)])
    record_heading = tr("csv_review_source_record", language)
    candidate = record_heading
    suffix = 2
    while candidate.casefold() in {column.casefold() for column in columns}:
        candidate = f"{record_heading} ({suffix})"
        suffix += 1
    # A stable generated reference stays attached when the customer sorts a table.
    data_columns = [*columns, candidate]
    data_rows = [[*row, str(index)] for index, row in enumerate(clean, 1)]
    source_rows = [[*row, str(index)] for index, row in enumerate(rows, 1)]
    book = _sheet(tr("csv_review_data", language), data_columns, data_rows, literal=True)
    book.active.title = "Data"
    source = _sheet(
        tr("csv_review_source", language), [*headers, candidate], source_rows, literal=True
    )
    report = _sheet(
        tr("csv_review_audit", language),
        [
            tr(key, language)
            for key in (
                "csv_review_record",
                "csv_review_blank_columns",
                "csv_review_duplicate_of",
                "csv_review_changed_columns",
            )
        ],
        audit,
    )
    profile_rows = []
    for column, (original, normalized) in enumerate(zip(headers, columns, strict=True)):
        values = [row[column] for row in clean]
        nonempty = [value for value in values if value != ""]
        profile_rows.append(
            [
                column + 1,
                original,
                normalized,
                len(nonempty),
                len(values) - len(nonempty),
                len(set(nonempty)),
                sum(
                    before[column] != after[column]
                    for before, after in zip(rows, clean, strict=True)
                ),
            ]
        )
    profile = _sheet(
        tr("csv_columns_title", language),
        [
            tr(key, language)
            for key in (
                "csv_columns_number",
                "csv_columns_original",
                "csv_columns_normalized",
                "csv_columns_filled",
                "csv_columns_blank",
                "csv_columns_distinct",
                "csv_columns_changes",
            )
        ],
        profile_rows,
    )
    # Customer-owned headings remain exact literal text; computed counts stay native integers.
    for index, row in enumerate(profile_rows, 4):
        for column in (2, 3):
            cell = profile.active.cell(index, column, row[column - 1])
            cell.data_type, cell.number_format = "s", "@"
    donors = [(source, "Source"), (report, "Review"), (profile, "Columns")]
    if similarity:
        candidates = similarity_review(clean)
        counts.update(
            similar_pairs=candidates.total,
            shown_pairs=len(candidates.pairs),
            omitted_pairs=candidates.total - len(candidates.pairs),
        )
        similar = _sheet(
            tr("csv_similarity_title", language),
            [
                tr(key, language)
                for key in (
                    "csv_similarity_first",
                    "csv_similarity_second",
                    "csv_similarity_score",
                    "csv_similarity_columns",
                )
            ],
            [
                [pair.first, pair.second, pair.score, ", ".join(map(str, pair.columns))]
                for pair in candidates.pairs
            ]
            or [[None, None, None, None]],
        )
        donors.append((similar, "Similarities"))
    for donor, name in donors:
        sheet = book.create_sheet(name)
        original = donor.active
        for row in original:
            for cell in row:
                target = sheet.cell(cell.row, cell.column, cell.value)
                target.data_type = cell.data_type
                for attribute in ("font", "fill", "border", "alignment", "protection"):
                    setattr(target, attribute, copy(getattr(cell, attribute)))
                target.number_format = cell.number_format
        for key, dimension in original.row_dimensions.items():
            sheet.row_dimensions[key] = copy(dimension)
        for key, dimension in original.column_dimensions.items():
            sheet.column_dimensions[key] = copy(dimension)
        for attribute in (
            "sheet_properties",
            "sheet_format",
            "page_setup",
            "page_margins",
            "print_options",
            "oddFooter",
        ):
            setattr(sheet, attribute, copy(getattr(original, attribute)))
        sheet.sheet_view.rightToLeft = original.sheet_view.rightToLeft
        sheet.sheet_view.showGridLines = False
        sheet.freeze_panes = "A4"
        sheet.print_area = original.print_area
        sheet.print_title_rows = original.print_title_rows
        for merged in original.merged_cells:
            sheet.merge_cells(str(merged))
        table = original.tables["Records"]
        table.name = table.displayName = name + "Records"
        sheet.add_table(table)
        donor.close()
    review = book["Review"]
    rules = tr(
        "csv_review_rules",
        language,
        mode=tr("csv_review_trim" if trim else "csv_review_preserve", language),
    )
    review["A2"] = tr("csv_review_summary", language, **counts) + "\n" + rules
    review["A2"].alignment = copy(review["A1"].alignment)
    review.merge_cells("A2:D2")
    review.row_dimensions[2].height = 120
    profile = book["Columns"]
    profile["A2"] = tr("csv_columns_rules", language)
    profile["A2"].alignment = copy(profile["A1"].alignment)
    profile.merge_cells("A2:G2")
    profile.row_dimensions[2].height = 90
    _plot_column_coverage(profile, language, profile.max_row)
    if similarity:
        sheet = book["Similarities"]
        sheet["A2"] = tr("csv_similarity_summary", language, **counts)
        sheet["A2"].alignment = copy(sheet["A1"].alignment)
        sheet.merge_cells("A2:D2")
        sheet.row_dimensions[2].height = 195
    # Header normalization is explicit and independently visible in Source/Data.
    book["Data"]["A2"] = tr(
        "csv_review_mode_trim" if trim else "csv_review_mode_preserve", language
    )
    book["Data"].merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(data_columns))
    book["Data"]["A2"].alignment = copy(book["Data"]["A1"].alignment)
    book["Data"].row_dimensions[2].height = 75
    for name in ("Review", "Columns", *(["Similarities"] if similarity else [])):
        excel.configure_review_print(book[name])
    content = BytesIO()
    book.save(content)
    book.close()
    return validate(content.getvalue(), "xlsx"), counts
