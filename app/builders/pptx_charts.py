"""Native chart preview from explicitly selected columns of a typed source table.

This is an internal builder pilot, not automatic chart inference or a service.
"""

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from io import BytesIO

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.util import Inches, Pt

from app.builders.quality import validate
from app.builders.schema import SlideTable
from app.design.themes import DEFAULT_THEME, get_theme

PLAIN_NUMBER = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.[0-9]{1,3})?")


@dataclass(frozen=True)
class ChartRecords:
    series: str
    categories: tuple[str, ...]
    values: tuple[Decimal, ...]
    number_format: str


def _safe_label(value):
    # The native chart embeds a spreadsheet. Disallow formula-like, hyperlink
    # and hidden-control labels rather than change their source spelling.
    return (
        0 < len(value) <= 36
        and value == value.strip()
        and not value.startswith(("=", "+", "-", "@"))
        and not any(unicodedata.category(char).startswith("C") for char in value)
        and ":" not in value
        and "@" not in value
        and not value.lower().startswith("www.")
    )


def source_records(table: SlideTable, *, category_column: str, value_column: str) -> ChartRecords:
    table = SlideTable.model_validate(table.model_dump())
    if (
        category_column == value_column
        or category_column not in table.columns
        or value_column not in table.columns
        or not _safe_label(category_column)
        or not _safe_label(value_column)
        or len(table.rows) < 2
    ):
        raise ValueError("unsupported chart columns")
    category_index = table.columns.index(category_column)
    value_index = table.columns.index(value_column)
    categories = tuple(row[category_index] for row in table.rows)
    raw_values = tuple(row[value_index] for row in table.rows)
    if (
        not all(map(_safe_label, categories))
        or len(set(categories)) != len(categories)
        or not all(PLAIN_NUMBER.fullmatch(value) for value in raw_values)
    ):
        raise ValueError("unsupported chart records")
    places = {len(value.partition(".")[2]) for value in raw_values}
    if len(places) != 1:
        raise ValueError("mixed chart precision")
    decimals = tuple(map(Decimal, raw_values))
    if not any(decimals) or any(Decimal(str(float(value))) != value for value in decimals):
        raise ValueError("unsupported chart values")
    precision = places.pop()
    number_format = "0" if not precision else "0." + "0" * precision
    return ChartRecords(value_column, categories, decimals, number_format)


def build_chart_preview(
    table: SlideTable, *, category_column: str, value_column: str, theme: str = DEFAULT_THEME
) -> bytes:
    """Render a standalone, editable chart for internal qualification."""
    records = source_records(table, category_column=category_column, value_column=value_column)
    palette = get_theme(theme)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor.from_string(palette.paper)
    data = CategoryChartData()
    data.categories = records.categories
    data.add_series(
        records.series, tuple(map(float, records.values)), number_format=records.number_format
    )
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.BAR_CLUSTERED,
        Inches(0.85),
        Inches(0.65),
        Inches(11.6),
        Inches(6.0),
        data,
    ).chart
    chart.has_title = True
    chart.chart_title.text_frame.text = records.series
    chart.has_legend = False
    chart.category_axis.reverse_order = True
    chart.value_axis.minimum_scale = 0
    chart.value_axis.tick_labels.number_format = records.number_format
    chart.value_axis.tick_labels.number_format_is_linked = False
    chart.plots[0].has_data_labels = True
    labels = chart.plots[0].data_labels
    labels.position = XL_LABEL_POSITION.OUTSIDE_END
    labels.number_format = records.number_format
    labels.number_format_is_linked = False
    for font in (\n        chart.category_axis.tick_labels.font,\n        chart.value_axis.tick_labels.font,\n        labels.font,\n    ):
        font.name = "DejaVu Sans"
        font.size = Pt(16)
        font.color.rgb = RGBColor.from_string(palette.dark)
    fill = chart.series[0].format.fill
    fill.solid()
    fill.fore_color.rgb = RGBColor.from_string(palette.accent)
    output = BytesIO()
    prs.save(output)
    return validate(output.getvalue(), "pptx")
