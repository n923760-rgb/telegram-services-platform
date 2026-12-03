"""Native training materials from explicitly supplied instructional content."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Field, StringConstraints, model_validator

from app.builders.business_documents import Detail, Line
from app.builders.schema import Deck, Slide, StrictModel
from app.builders.word_schema import WordDesign, WordDocument, WordSection

Short = Annotated[Line, StringConstraints(max_length=150)]


class Lesson(StrictModel):
    title: Short
    points: list[Short] = Field(min_length=1, max_length=4)
    exercise: Detail | None = None
    trainer_note: Detail | None = None


class Question(StrictModel):
    prompt: Detail
    answer: Detail


class TrainingInput(StrictModel):
    language: Literal["ar", "en"]
    title: Short
    audience: Line
    objectives: list[Short] = Field(min_length=1, max_length=4)
    lessons: list[Lesson] = Field(min_length=1, max_length=12)
    assessment: list[Question] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def bounded(self):
        if len(self.model_dump_json()) > 24000:
            raise ValueError("training source too large")
        return self


@dataclass(frozen=True)
class TrainingKit:
    trainer: WordDocument
    learner: WordDocument
    deck: Deck


def build(data: TrainingInput) -> TrainingKit:
    """Keep supplied answer keys and trainer notes out of learner-facing materials."""
    data = TrainingInput.model_validate(data.model_dump())
    ar = data.language == "ar"
    align = "right" if ar else "left"
    audience = ("الفئة المستهدفة: " if ar else "Audience: ") + data.audience
    objectives = "الأهداف" if ar else "Objectives"
    exercise = "تمرين: " if ar else "Exercise: "
    note = "ملاحظة المدرب: " if ar else "Trainer note: "
    learner = [
        WordSection(paragraphs=[audience], alignment=align),
        WordSection(heading=objectives, bullets=data.objectives, alignment=align),
    ]
    trainer = [section.model_copy(deep=True) for section in learner]
    slides = [
        Slide(title=data.title, bullets=["حقيبة تدريبية" if ar else "Training materials"]),
        Slide(title=objectives, bullets=data.objectives),
    ]
    for lesson in data.lessons:
        base = WordSection(
            heading=lesson.title,
            bullets=lesson.points,
            paragraphs=[exercise + lesson.exercise] if lesson.exercise else [],
            alignment=align,
        )
        learner.append(base)
        trainer_section = base.model_copy(deep=True)
        if lesson.trainer_note:
            trainer_section.paragraphs.append(note + lesson.trainer_note)
        trainer.append(trainer_section)
        slides.append(Slide(title=lesson.title, bullets=lesson.points))
    if data.assessment:
        heading = "التقييم" if ar else "Assessment"
        prompts = [f"{index}. {item.prompt}" for index, item in enumerate(data.assessment, 1)]
        learner.append(WordSection(heading=heading, paragraphs=prompts, alignment=align))
        trainer.append(WordSection(heading=heading, paragraphs=prompts, alignment=align))
        trainer.append(
            WordSection(
                heading="مفتاح الإجابات" if ar else "Answer key",
                paragraphs=[
                    f"{index}. {item.answer}" for index, item in enumerate(data.assessment, 1)
                ],
                alignment=align,
            )
        )
    return TrainingKit(
        trainer=WordDocument(
            title=("دليل المدرب - " if ar else "Trainer guide - ") + data.title,
            design=WordDesign(theme="modern"),
            alignment=align,
            sections=trainer,
        ),
        learner=WordDocument(
            title=("دليل المتدرب - " if ar else "Learner guide - ") + data.title,
            design=WordDesign(theme="modern"),
            alignment=align,
            sections=learner,
        ),
        deck=Deck(slides=slides),
    )
