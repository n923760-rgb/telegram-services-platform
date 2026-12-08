import re
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from app.services.completion import Completion


class InputField(BaseModel):
    name: str
    kind: Literal["text", "image", "file", "audio", "form"] = "text"  # text/image/file/audio/form
    prompt_key: str
    required: bool = True
    legacy_only: bool = False
    skip_key: str = "skip_field"
    single_line: bool = False
    preserve_image: bool = False
    choices: list[str] = []
    choice_keys: list[str] = []
    max_length: int = Field(default=12000, ge=1, le=12000)
    multiple: bool = False
    max_items: int = Field(default=5, ge=1, le=5)
    when: dict[str, list[str | None]] = {}
    fields: list["InputField"] = []

    @model_validator(mode="after")
    def valid(self):
        if self.legacy_only and (self.required or self.kind == "form"):
            raise ValueError("legacy-only fields must be optional leaf fields")
        if self.preserve_image and self.kind != "image":
            raise ValueError("image preservation requires an image field")
        if not re.fullmatch(r"[a-z][a-z0-9_]{0,40}", self.name):
            raise ValueError("invalid field name")
        if len(set(self.choices)) != len(self.choices):
            raise ValueError("duplicate choices")
        if self.multiple and self.kind not in {"image", "file", "audio"}:
            raise ValueError("multiple is only supported for uploads")
        if len(self.choices) != len(self.choice_keys):
            raise ValueError("choices require i18n keys")
        if self.kind == "form" and not self.fields:
            raise ValueError("form requires nested fields")
        return self


class InputSchema(BaseModel):
    fields: list[InputField]

    def conversation(self, *, include_legacy=False):
        result = []

        def flatten(fields, prefix="", inherited_when=None, required=True):
            for field in fields:
                if field.legacy_only and not include_legacy:
                    continue
                name = prefix + field.name
                if field.kind == "form":
                    flatten(
                        field.fields,
                        name + ".",
                        {**(inherited_when or {}), **field.when},
                        required and field.required,
                    )
                else:
                    result.append(
                        field.model_copy(
                            update={
                                "name": name,
                                "when": {**(inherited_when or {}), **field.when},
                                "required": required and field.required,
                            }
                        )
                    )

        flatten(self.fields)
        return result

    @model_validator(mode="after")
    def valid_schema(self):
        fields = self.conversation(include_legacy=True)
        names = [field.name for field in fields]
        if not fields or len(names) != len(set(names)):
            raise ValueError("empty or duplicate fields")
        for index, field in enumerate(fields):
            if any(key not in names[:index] for key in field.when):
                raise ValueError("conditions must reference preceding fields")
        visible = set()
        for field in self.conversation():
            if set(field.when) - visible:
                raise ValueError("visible fields cannot depend on legacy-only choices")
            visible.add(field.name)
        if not visible:
            raise ValueError("input schema requires a visible field")
        return self

    def validate_inputs(self, inputs):
        if not isinstance(inputs, dict) or any(not isinstance(key, str) for key in inputs):
            raise ServiceError("input_invalid")

        def known_fields(fields, values):
            if not isinstance(values, dict) or set(values) - {field.name for field in fields}:
                raise ServiceError("input_invalid")
            for field in fields:
                if field.kind == "form" and field.name in values:
                    known_fields(field.fields, values[field.name])

        if any(key.startswith("__") for key in inputs):
            raise ServiceError("invalid_request")
        known_fields(self.fields, inputs)
        for field in self.conversation(include_legacy=True):
            value = get_input(inputs, field.name)
            if not active_field(field, inputs):
                if value is not None:
                    raise ServiceError("invalid_request")
                continue
            if value is None:
                if field.required:
                    raise ServiceError("input_invalid")
                continue
            values = value if field.multiple else [value]
            if field.multiple and (
                not isinstance(values, list) or not 1 <= len(values) <= field.max_items
            ):
                raise ServiceError("input_invalid")
            for item in values:
                if not isinstance(item, str) or not item.strip() or len(item) > field.max_length:
                    raise ServiceError("input_invalid")
                if field.choices and item not in field.choices:
                    raise ServiceError("input_invalid")
                if field.single_line and any(c in item for c in "\r\n\u2028\u2029"):
                    raise ServiceError("input_single_line")


def get_input(inputs, name):
    value = inputs
    for part in name.split("."):
        value = value.get(part) if isinstance(value, dict) else None
    return value


def set_input(inputs, name, value):
    cursor = inputs
    parts = name.split(".")
    for part in parts[:-1]:
        cursor = cursor.setdefault(part, {})
    cursor[parts[-1]] = value


def active_field(field, inputs):
    return all(get_input(inputs, name) in values for name, values in field.when.items())


class Artifact(BaseModel):
    key: str
    filename: str
    mime: str


class Result(BaseModel):
    text: str = ""
    artifacts: list[Artifact] = []
    preview_artifacts: list[Artifact] = []
    prepared_delivery: bool = False
    preview: str = ""
    preview_localizations: dict[Literal["ar", "en"], str] = {}
    review_details: str = ""
    review_details_localizations: dict[Literal["ar", "en"], str] = {}
    needs_confirmation: bool = False
    continuation: dict = {}
    cost_sar: Decimal = Decimal("0")
    completion: Completion | None = None

    @model_validator(mode="after")
    def valid_result(self):
        if not self.text and not self.artifacts and not self.needs_confirmation:
            raise ValueError("empty result")
        if self.needs_confirmation and not self.continuation:
            raise ValueError("missing continuation")
        if len(self.preview_artifacts) > 1 or any(
            image.mime != "image/png" for image in self.preview_artifacts
        ):
            raise ValueError("invalid visual preview")
        if self.prepared_delivery and (
            not self.needs_confirmation or not self.artifacts or not self.preview_artifacts
        ):
            raise ValueError("invalid prepared delivery")
        if (
            len(self.text) > 50000
            or len(self.preview) > 3000
            or any(len(value) > 3000 for value in self.preview_localizations.values())
            or len(self.review_details) > 50000
            or any(len(value) > 50000 for value in self.review_details_localizations.values())
        ):
            raise ValueError("oversized result")
        return self


class ServiceError(Exception):
    def __init__(self, key="service_failed", transient=False):
        self.key, self.transient = key, transient
        super().__init__(key)


class TextFollowup(BaseModel):
    """Trusted plugin declaration; source is always the retained result text."""

    service: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$")
    field: str = Field(pattern=r"^[a-z][a-z0-9_]{0,40}$")
    label_key: str = Field(pattern=r"^[a-z][a-z0-9_]{0,60}$")


WORKER_REQUIREMENTS = frozenset(
    {
        "office_export",
        "presentation_export",
        "pdf_tables",
        "document_images",
        "image_pdf",
        "pdf_previews",
        "native_ocr",
        "pdf_font",
    }
)


class BaseService:
    # Optional server-owned terms; adapters must bind the reviewed quote at submit.
    purchase_contract: dict | None = None
    worker_requirements: tuple[str, ...] = ()
    optional_worker_requirements: tuple[str, ...] = ()
    version = "1"
    category = "other"
    menu_order = 100
    admin_only = False
    slug: str
    name_ar: str
    name_en: str
    description_ar: str
    description_en: str | None = None  # Optional localized presentation, not persisted.
    price_sar: Decimal
    input_schema: InputSchema
    enabled_by_default = True
    requires_ai = False
    optional_ai = False  # Presentation only; needs_ai(inputs) remains authoritative.
    ai_intake_choices: dict[str, tuple[str, ...]] = {}  # Read-only UI hints, not admission.
    runtime: Any = None
    text_followups: tuple[TextFollowup, ...] = ()
    # Retain historical execution, but never sell a second implementation of one result.
    replaced_by: str | None = None

    @classmethod
    def validate_followup_text(cls, name: str, text: str) -> None:
        # Only the first, unconditional, free-text field can be prefilled. Intake then
        # continues normally; no choices, uploads or purchase confirmation are skipped.
        field = cls.input_schema.conversation()[0]
        if (
            field.name != name
            or field.kind != "text"
            or field.choices
            or field.when
            or not text.strip()
            or len(text) > field.max_length
            or (field.single_line and any(c in text for c in "\r\n\u2028\u2029"))
        ):
            raise ServiceError("input_invalid")

    @classmethod
    def needs_ai(cls, inputs: dict) -> bool:
        """Pure admission/runtime decision; mixed plugins override for validated inputs.

        requires_ai remains the unconditional provider gate for administrator enablement.
        """
        return cls.requires_ai

    async def run(self, inputs: dict) -> Result:
        raise NotImplementedError


def ai_policy(plugin):
    """Describe the declared capability without inventing inputs or running a plugin."""
    if getattr(plugin, "requires_ai", False) is True:
        return "required"
    return "conditional" if getattr(plugin, "optional_ai", False) is True else "none"


def validate_ai_intake_choices(plugin):
    """Choice hints only; validated needs_ai(inputs) still owns actual admission."""
    mapping = plugin.ai_intake_choices
    if type(mapping) is not dict or (mapping and not plugin.optional_ai):
        raise ValueError("invalid AI intake choices")
    fields = {field.name: field for field in plugin.input_schema.conversation(include_legacy=True)}
    for name, values in mapping.items():
        if (
            name not in fields
            or type(values) is not tuple
            or not values
            or any(type(value) is not str for value in values)
            or len(set(values)) != len(values)
            or not set(values).issubset(fields[name].choices)
        ):
            raise ValueError("invalid AI intake choices")
