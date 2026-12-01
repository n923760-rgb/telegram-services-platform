from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.builders.schema import Deck
from app.builders.word_schema import WordDocument


@dataclass(frozen=True)
class WordFiles:
    docx: bytes
    pdf: bytes


class DocumentRenderer(ABC):
    @abstractmethod
    async def word_pdf(self, document: WordDocument, *, include_title: bool = True) -> WordFiles:
        """Render typed source data to Word/PDF. Never accept uploaded Office bytes."""


@dataclass(frozen=True)
class DeckFiles:
    pptx: bytes
    pdf: bytes


class PresentationRenderer(ABC):
    @abstractmethod
    async def deck_pdf(self, deck: Deck) -> DeckFiles:
        """Render a typed builder-owned deck once; never accept uploaded bytes."""
