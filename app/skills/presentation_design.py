"""Bounded presentation design pilot for trusted callers, without provider calls."""

from dataclasses import dataclass
from types import MappingProxyType
from typing import ClassVar

from app.builders.pptx import build
from app.builders.pptx_charts import build_chart_preview, source_records
from app.builders.pptx_content import inspect_pptx_content
from app.builders.pptx_layout import plan_slide
from app.builders.schema import Deck
from app.design.themes import DEFAULT_THEME

PURPOSE_THEMES = MappingProxyType(
    {"general": DEFAULT_THEME, "business": "executive", "editorial": "editorial"}
)


@dataclass(frozen=True)
class ChartIntent:
    slide_index: int
    category_column: str
    value_column: str


@dataclass(frozen=True)
class DesignResult:
    theme: str
    layouts: tuple[str, ...]
    presentation: bytes
    chart_preview: bytes | None


@dataclass(frozen=True)
class PresentationDesignSkill:
    """Compose reviewed builders; do not infer intent from untrusted source text."""

    skill_id: ClassVar[str] = "presentation.design"
    version: ClassVar[str] = "1"
    operations: ClassVar[tuple[str, ...]] = ("pptx.build", "pptx.chart_preview")

    def run(
        self,
        deck: Deck,
        *,
        purpose: str = "general",
        chart: ChartIntent | None = None,
    ) -> DesignResult:
        if not isinstance(deck, Deck):
            raise ValueError("expected typed deck")
        if not isinstance(purpose, str) or purpose not in PURPOSE_THEMES:
            raise ValueError("unknown design purpose")
        deck = Deck.model_validate(deck.model_dump())
        theme = PURPOSE_THEMES[purpose]
        table = None
        if chart is not None:
            if (
                not isinstance(chart, ChartIntent)
                or type(chart.slide_index) is not int
                or not 0 <= chart.slide_index < len(deck.slides)
                or not isinstance(chart.category_column, str)
                or not isinstance(chart.value_column, str)
            ):
                raise ValueError("invalid chart intent")
            table = deck.slides[chart.slide_index].table
            if table is None:
                raise ValueError("chart requires a source table")
            source_records(
                table, category_column=chart.category_column, value_column=chart.value_column
            )
        layouts = tuple(
            plan_slide(slide, cover_candidate=index == 0 and len(deck.slides) > 1).kind
            for index, slide in enumerate(deck.slides)
        )
        presentation = build(deck, theme=theme)
        if not inspect_pptx_content(deck, presentation):
            raise ValueError("native presentation mismatch")
        preview = None
        if chart is not None and table is not None:
            # Keep all original slides and columns. The chart is an independent
            # preview, not a replacement table or an unrequested delivered slide.
            preview = build_chart_preview(
                table,
                category_column=chart.category_column,
                value_column=chart.value_column,
                theme=theme,
            )
        return DesignResult(theme, layouts, presentation, preview)
