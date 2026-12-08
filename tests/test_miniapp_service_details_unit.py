"""Server-owned bilingual catalog and safe intake preparation metadata."""

import pytest

from app.core.i18n import CATALOGS
from app.core.models import Service
from app.miniapp.api import input_overview, visible_services
from app.services.base import BaseService, InputField, InputSchema
from app.services.registry import registry


@pytest.fixture(autouse=True)
def database():
    yield


def test_registered_descriptions_use_existing_english_catalog():
    for plugin in registry.types.values():
        keys = [
            key
            for key, value in CATALOGS["ar"].items()
            if key.endswith("_description") and value == plugin.description_ar
        ]
        assert keys, plugin.slug
        assert plugin.description_en in [CATALOGS["en"][key] for key in keys], plugin.slug
        assert plugin.description_en != plugin.description_ar, plugin.slug


def row_for(plugin, description=None):
    return Service(
        slug=plugin.slug,
        name_ar=plugin.name_ar,
        name_en=plugin.name_en,
        description_ar=plugin.description_ar if description is None else description,
        price_halala=300,
        price_stars=9,
    )


@pytest.mark.parametrize("stars,price", [(False, "3.00"), (True, 9)])
def test_projection_localizes_registered_description_and_preserves_persisted_price(stars, price):
    plugin = registry.types["images_to_pdf"]
    row = row_for(plugin)
    [item] = visible_services([row], user_id=11, stars=stars, ai_available=True)
    assert item["description_ar"] == plugin.description_ar
    assert item["description_en"] == plugin.description_en
    assert item["price"] == price
    assert item["input_types"] == [
        {"kind": "image", "max_items": 5},
        {"kind": "text", "max_items": 1},
        {"kind": "options", "max_items": 1},
    ]
    row.description_ar = "وصف مختلف محفوظ"
    [item] = visible_services([row], user_id=11, stars=stars, ai_available=True)
    assert item["description_ar"] == item["description_en"] == row.description_ar


def test_schema_projection_only_contains_possible_kinds_and_maximums():
    class FuturePlugin(BaseService):
        input_schema = InputSchema(
            fields=[
                InputField(name="mode", prompt_key="mode", choices=["one"], choice_keys=["one"]),
                InputField(name="optional_text", prompt_key="private_prompt", required=False),
                InputField(
                    name="legacy_file",
                    kind="file",
                    required=False,
                    legacy_only=True,
                    prompt_key="legacy_prompt",
                ),
                InputField(name="first_image", kind="image", prompt_key="first_image"),
                InputField(
                    name="more_images",
                    kind="image",
                    prompt_key="more_images",
                    multiple=True,
                    max_items=3,
                    when={"mode": ["one"]},
                ),
                InputField(name="audio", kind="audio", prompt_key="audio"),
            ]
        )

    assert input_overview(FuturePlugin) == [
        {"kind": "options", "max_items": 1},
        {"kind": "text", "max_items": 1},
        {"kind": "image", "max_items": 3},
        {"kind": "audio", "max_items": 1},
    ]
    assert FuturePlugin.description_en is None


def test_every_registered_profile_is_bounded_and_safe():
    for plugin in registry.types.values():
        profile = input_overview(plugin)
        assert profile
        assert len(profile) == len({item["kind"] for item in profile}) <= 5
        for item in profile:
            assert set(item) == {"kind", "max_items"}
            assert item["kind"] in {"text", "options", "image", "audio", "file"}
            assert 1 <= item["max_items"] <= 5
