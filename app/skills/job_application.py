"""Literal job application kit using validated CV inputs and native document plans."""

from dataclasses import dataclass

from pydantic import Field, model_validator

from app.builders.business_documents import Detail, Line
from app.builders.schema import StrictModel
from app.builders.word_schema import WordDesign, WordDocument, WordSection
from app.core.i18n import tr
from app.services.cv_formatting.schema import Inputs

CAREER_FIELDS = frozenset(
    {"experience", "education", "skills", "projects", "certifications", "research", "publications"}
)


class Application(StrictModel):
    cv: Inputs
    position: Line
    employer: Line
    reference: Line | None = None
    motivation: Detail | None = None
    evidence_ids: list[Line] = Field(min_length=1, max_length=8)
    requirements: list[Detail] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def evidence(self):
        if self.cv.language not in ("ar", "en"):
            raise ValueError("application kit requires one document language")
        source = self.cv.segments()
        if len(set(self.evidence_ids)) != len(self.evidence_ids) or any(
            key not in source or source[key]["field"] not in CAREER_FIELDS
            for key in self.evidence_ids
        ):
            raise ValueError("select distinct career evidence")
        return self


@dataclass(frozen=True)
class ApplicationKit:
    cv: WordDocument
    letter: WordDocument
    interview: WordDocument


def build(data: Application) -> ApplicationKit:
    """Format supplied facts; no translation, generated qualifications or match score."""
    data = Application.model_validate(data.model_dump())
    cv = data.cv
    ar = cv.language == "ar"
    align = "right" if ar else "left"
    source = cv.segments()
    sections = [
        WordSection(
            alignment=align,
            subtitle=cv.headline or "",
            paragraphs=[item["text"] for item in source.values() if item["field"] == "contact"],
        )
    ]
    for name in cv.ordered_names():
        lines = [item["text"] for item in source.values() if item["field"] == name]
        if lines:
            sections.append(
                WordSection(
                    alignment=align,
                    heading=tr("cv_" + name + "_heading", cv.language),
                    paragraphs=lines,
                )
            )
    resume = WordDocument(
        title=cv.full_name,
        layout="resume",
        design=WordDesign(theme="modern"),
        alignment=align,
        sections=sections,
    )
    labels = ("الجهة", "الوظيفة", "المرجع") if ar else ("Employer", "Position", "Reference")
    identity = [
        f"{label}: {value}"
        for label, value in zip(
            labels, (data.employer, data.position, data.reference), strict=True
        )
        if value is not None
    ]
    evidence = [source[key]["text"] for key in data.evidence_ids]
    letter_sections = [
        WordSection(alignment=align, paragraphs=identity),
        WordSection(
            alignment=align,
            paragraphs=[
                "أتقدم بطلب النظر في ترشحي للوظيفة المذكورة."
                if ar
                else "I would like to apply for the position listed above."
            ],
        ),
        WordSection(
            alignment=align,
            heading="خبرات ومؤهلات مختارة" if ar else "Selected qualifications",
            bullets=evidence,
        ),
    ]
    if data.motivation:
        letter_sections.append(WordSection(alignment=align, paragraphs=[data.motivation]))
    letter_sections.append(
        WordSection(
            alignment=align,
            paragraphs=[
                "شكرًا للنظر في طلبي." if ar else "Thank you for considering my application.",
                cv.full_name,
            ],
        )
    )
    letter = WordDocument(
        title="خطاب تقديم" if ar else "Cover letter",
        design=WordDesign(theme="modern"),
        alignment=align,
        sections=letter_sections,
    )
    interview = WordDocument(
        title="الاستعداد للمقابلة" if ar else "Interview preparation",
        design=WordDesign(theme="modern"),
        alignment=align,
        sections=[
            WordSection(alignment=align, paragraphs=identity),
            WordSection(
                alignment=align,
                heading="المتطلبات المذكورة" if ar else "Supplied requirements",
                bullets=data.requirements,
            ),
            WordSection(
                alignment=align,
                heading="أمثلة من السيرة الذاتية" if ar else "Selected CV evidence",
                bullets=evidence,
            ),
            WordSection(
                alignment=align,
                heading="أسئلة للتحضير" if ar else "Preparation questions",
                bullets=[
                    "كيف توضح خبرتك الفعلية المتعلقة بهذا المتطلب؟ " + requirement
                    if ar
                    else "How would you describe your actual experience with this requirement? "
                    + requirement
                    for requirement in data.requirements
                ],
            ),
            WordSection(
                alignment=align,
                paragraphs=[
                    "هذه أسئلة للتحضير وليست إجابات جاهزة أو تقييمًا للأهلية. "
                    "اذكر ما تعرفه بصدق ووضح أي متطلب لا تستوفيه."
                    if ar
                    else "These are preparation prompts, not answers or an eligibility assessment. "
                    "Describe your experience accurately and acknowledge unmet requirements."
                ],
            ),
        ],
    )
    return ApplicationKit(resume, letter, interview)
