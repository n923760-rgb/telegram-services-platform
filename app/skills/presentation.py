"""Source-bound presentation planning through the existing job-scoped AI gateway."""

from dataclasses import dataclass
from typing import ClassVar

from pydantic import ValidationError

from app.services.base import ServiceError
from app.services.protected_values import ProtectedValues
from app.services.text_editing.schema import CONTACT_TOKEN
from app.services.text_to_pptx.prompt import DECK, REFERENCE_CONTEXT, SLIDE_COUNT
from app.services.text_to_pptx.restrictions import restriction_instruction
from app.services.text_to_pptx.schema import DeckPlan, Inputs, source_language, source_plan_schema


@dataclass(frozen=True)
class PresentationPlanningSkill:
    """The pilot skill preserves the existing V9 planning and confirmation contract."""

    skill_id: ClassVar[str] = "presentation.plan"
    version: ClassVar[str] = "1"
    operations: ClassVar[tuple[str, ...]] = ("ai.extract",)

    async def run(
        self, values: Inputs, *, ai, resume: bool = False, continuation=None
    ) -> DeckPlan:
        protected = ProtectedValues(values.text, CONTACT_TOKEN)
        schema = source_plan_schema(values.text, values.slide_count, protected=protected)
        if resume:
            try:
                return schema.model_validate(continuation)
            except ValidationError:
                raise ServiceError("provider_invalid") from None

        if ai is None:
            raise ServiceError("provider_config")
        prompt = DECK + protected.instruction() + restriction_instruction(values.text)
        language = source_language(values.text)
        if language:
            prompt += f"\nKeep the source prose in {language}. Do not translate it."
        if protected.values:
            prompt += "\n" + REFERENCE_CONTEXT
        if values.slide_count is not None:
            prompt += "\n\n" + SLIDE_COUNT.format(count=values.slide_count)

        # One gateway invocation. Generation/review/repair and budget accounting
        # remain inside the existing AI implementation.
        plan = await ai.extract(schema, protected.request(), prompt)
        try:
            return schema.model_validate(plan.model_dump(mode="json"))
        except (ValidationError, ValueError):
            raise ServiceError("provider_invalid") from None
