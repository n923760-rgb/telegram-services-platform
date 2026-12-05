"""Synthetic standard-layout Word diagnostics using the shared native readback."""

from app.builders.word_content import inspect_word_content as inspect_native_content
from app.builders.word_schema import WordDocument


def inspect_word_content(
    plan: WordDocument, data: bytes, *, include_title: bool = True, format_dates: bool = False
) -> dict:
    if plan.layout != "standard" or plan.resume_columns:
        raise ValueError("unsupported diagnostic Word layout")
    return inspect_native_content(
        plan, data, include_title=include_title, format_dates=format_dates
    )
