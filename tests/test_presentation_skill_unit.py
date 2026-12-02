"""Test the pilot's source binding, gateway boundary and confirmation behavior."""

from unittest.mock import AsyncMock

import pytest

from app.services.base import ServiceError
from app.services.protected_values import ProtectedValues
from app.services.text_editing.schema import CONTACT_TOKEN
from app.services.text_to_pptx.prompt import DECK, REFERENCE_CONTEXT, SLIDE_COUNT
from app.services.text_to_pptx.restrictions import restriction_instruction
from app.services.text_to_pptx.schema import DeckPlan, Inputs
from app.skills.registry import PRESENTATION_PLANNING, SKILLS


@pytest.fixture(autouse=True)
def database():
    yield


SOURCE = "The approved report contains record 00017 and remains confidential."


def values():
    return Inputs(text=SOURCE, slide_count=1)


def response():
    return DeckPlan(deck={"slides": [{"title": "Approved report", "bullets": [SOURCE]}]})


def test_registry_is_explicit_and_read_only():
    assert tuple(SKILLS) == ("presentation.plan", "presentation.design")
    assert SKILLS["presentation.plan"] is PRESENTATION_PLANNING
    assert PRESENTATION_PLANNING.version == "1"
    assert PRESENTATION_PLANNING.operations == ("ai.extract",)
    with pytest.raises(TypeError):
        SKILLS["external"] = PRESENTATION_PLANNING


async def test_gateway_request_matches_existing_planning_contract():
    ai = AsyncMock()
    ai.extract.return_value = response()
    result = await PRESENTATION_PLANNING.run(values(), ai=ai)
    ai.extract.assert_awaited_once()
    schema, request, prompt = ai.extract.await_args.args
    protected = ProtectedValues(SOURCE, CONTACT_TOKEN)
    expected = DECK + protected.instruction() + restriction_instruction(SOURCE)
    expected += "\nKeep the source prose in English. Do not translate it."
    expected += "\n" + REFERENCE_CONTEXT + "\n\n" + SLIDE_COUNT.format(count=1)
    assert request == protected.request()
    assert prompt == expected
    assert result.model_dump() == response().model_dump()
    assert schema.model_validate(result.model_dump()).model_dump() == result.model_dump()


async def test_confirmation_revalidates_without_gateway():
    ai = AsyncMock()
    result = await PRESENTATION_PLANNING.run(
        values(), ai=ai, resume=True, continuation=response().model_dump(mode="json")
    )
    assert result.model_dump() == response().model_dump()
    ai.extract.assert_not_awaited()


@pytest.mark.parametrize("resume", [False, True])
async def test_invented_numeric_value_rejected_in_both_paths(resume):
    ai = AsyncMock()
    forged = response().model_dump(mode="json")
    forged["deck"]["slides"][0]["bullets"] = ["The record is 00999."]
    ai.extract.return_value = DeckPlan.model_validate(forged)
    with pytest.raises(ServiceError) as error:
        await PRESENTATION_PLANNING.run(values(), ai=ai, resume=resume, continuation=forged)
    assert error.value.key == "provider_invalid"
    assert ai.extract.await_count == (0 if resume else 1)


async def test_null_confirmation_is_not_a_new_generation():
    ai = AsyncMock()
    with pytest.raises(ServiceError) as error:
        await PRESENTATION_PLANNING.run(values(), ai=ai, resume=True)
    assert error.value.key == "provider_invalid"
    ai.extract.assert_not_awaited()
