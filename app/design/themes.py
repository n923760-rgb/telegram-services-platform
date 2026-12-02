"""Closed, immutable color palettes; no model-supplied colors or executable styles."""

from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class Theme:
    accent: str
    dark: str
    muted: str
    paper: str
    cover: str
    cover_text: str
    cover_muted: str
    card_dark: str
    card_paper: str
    card_accent: str
    table_stripe: str
    table_border: str


DEFAULT_THEME = "evergreen"
THEMES = MappingProxyType(
    {
        "evergreen": Theme(
            accent="176B55",
            dark="22363D",
            muted="58686D",
            paper="F7FAF8",
            cover="142D36",
            cover_text="FFFFFF",
            cover_muted="D6E5E0",
            card_dark="204650",
            card_paper="FFFFFF",
            card_accent="45BA96",
            table_stripe="F0F6F3",
            table_border="DFE8E4",
        ),
        "executive": Theme(
            accent="22558A",
            dark="22364A",
            muted="526174",
            paper="F5F8FC",
            cover="15263E",
            cover_text="FFFFFF",
            cover_muted="DCE6F5",
            card_dark="28466B",
            card_paper="FFFFFF",
            card_accent="76B8EB",
            table_stripe="EDF3FA",
            table_border="D9E4F0",
        ),
        "editorial": Theme(
            accent="77365D",
            dark="342B34",
            muted="665866",
            paper="FBF8FA",
            cover="382437",
            cover_text="FFFFFF",
            cover_muted="EDE0EA",
            card_dark="573B55",
            card_paper="FFFFFF",
            card_accent="D79ABB",
            table_stripe="F6EDF3",
            table_border="E8DCE6",
        ),
    }
)


def get_theme(name: str) -> Theme:
    if not isinstance(name, str) or name not in THEMES:
        raise ValueError("unknown design theme")
    return THEMES[name]


def luminance(hex_color: str) -> float:
    values = [int(hex_color[index : index + 2], 16) / 255 for index in (0, 2, 4)]
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in values]
    return sum(w * v for w, v in zip((0.2126, 0.7152, 0.0722), linear, strict=True))


def text_contrast(theme: Theme) -> dict[str, float]:
    """Measure the actual text/background pairs used by the PPTX builder."""
    pairs = {
        "cover_title": (theme.cover_text, theme.cover),
        "cover_body": (theme.cover_muted, theme.cover),
        "body": (theme.dark, theme.paper),
        "title": (theme.accent, theme.paper),
        "footer": (theme.muted, theme.paper),
        "table_header": (theme.cover_text, theme.accent),
        "dark_card": (theme.cover_text, theme.card_dark),
        "light_card": (theme.dark, theme.card_paper),
        "table_stripe": (theme.dark, theme.table_stripe),
    }
    ratios = {}
    for name, (foreground, background) in pairs.items():
        low, high = sorted((luminance(foreground), luminance(background)))
        ratios[name] = (high + 0.05) / (low + 0.05)
    return ratios
