import asyncio
from decimal import Decimal

from pydantic import ValidationError

from app.builders.schema import Document, Section
from app.builders.word import build
from app.builders.word_content import inspect_literal_word_paragraphs
from app.core.i18n import tr
from app.files.validation import image
from app.providers.documents.base import DocumentError
from app.services.base import (
    BaseService,
    InputField,
    InputSchema,
    Result,
    ServiceError,
    TextFollowup,
)
from app.services.image_to_text.prompt import EXTRACT
from app.services.image_to_text.schema import Extracted, Inputs


class ImageToText(BaseService):
    version = "7"
    slug = "image_to_text"
    optional_worker_requirements = ("native_ocr",)
    menu_order = 10
    category = "images"
    name_ar = tr("ocr_name")
    name_en = tr("ocr_name", "en")
    description_ar = tr("ocr_description")
    description_en = tr("ocr_description", "en")
    price_sar = Decimal("3.00")
    enabled_by_default = False
    requires_ai = True
    text_followups = (
        TextFollowup(service="text_translation", field="text", label_key="translate_result"),
    )
    input_schema = InputSchema(
        fields=[
            InputField(
                name="images",
                kind="image",
                prompt_key="ocr_images",
                multiple=True,
                max_items=5,
                preserve_image=True,
            ),
        ]
    )

    async def run(self, inputs):
        values = Inputs.model_validate(inputs)
        images = [self.runtime.storage.read(key) for key in values.images]
        extracted = None
        documents = getattr(self.runtime, "documents", None)
        if documents is not None and sum(map(len, images)) <= 20 * 1024 * 1024:
            try:
                recognized = await documents.recognize(images, "mixed")
                if recognized.confidence >= 0.90 and recognized.text.strip():
                    extracted = Extracted(
                        readable=True, confidence=recognized.confidence, text=recognized.text
                    )
            except ValidationError:
                raise ServiceError("ocr_unclear") from None
            except DocumentError as error:
                # Invalid files, resource/security failures and other errors do not
                # authorize an outbound fallback. Both engines share one order/price.
                if error.key not in {"ocr_unclear", "local_ocr_unavailable"}:
                    raise ServiceError(error.key, transient=error.transient) from None
        if self.runtime.ai is not None:
            # Strip metadata and validate before any outbound call; the adapter expects JPEG.
            review_images = [
                await asyncio.to_thread(
                    image, data, 10 * 1024 * 1024, max_side=2048, single_frame=True
                )
                for data in images
            ]
        if extracted is not None and self.runtime.ai is not None:
            extracted = await self.runtime.ai.review_candidate(
                extracted, "", EXTRACT, images=review_images
            )
        if extracted is None:
            if self.runtime.ai is None:
                raise ServiceError("provider_config")
            extracted = await self.runtime.ai.extract(Extracted, "", EXTRACT, images=review_images)
        try:
            # Recheck reviewed/native/injected results before either export.
            extracted = Extracted.model_validate(extracted.model_dump())
        except (ValidationError, AttributeError):
            raise ServiceError("ocr_unclear") from None
        if not extracted.readable or extracted.confidence < 0.7 or not extracted.text.strip():
            raise ServiceError("ocr_unclear")
        text = extracted.text.strip()
        artifacts = []
        if len(text) > 3500:
            paragraphs = []
            remaining = text
            while remaining:
                end = min(len(remaining), 12000)
                if end < len(remaining):
                    boundary = max(remaining.rfind(" ", 0, end), remaining.rfind("\n", 0, end))
                    if boundary > 0:
                        end = boundary + 1
                paragraphs.append(remaining[:end])
                # Chunking limits Word paragraphs, not source whitespace. Keep
                # the delimiter and any indentation/blank lines in the next chunk.
                remaining = remaining[end:]
            document = Document(
                title=tr("ocr_document_title"),
                sections=[Section(paragraphs=[paragraph]) for paragraph in paragraphs],
            )
            # Finish rendering before saving either output. A failed render must
            # not leave a text export that no Result references for delivery.
            content = build(document)
            try:
                if not inspect_literal_word_paragraphs(content, [document.title, *paragraphs]):
                    raise ValueError("native transcription mismatch")
            except Exception:
                raise ServiceError("provider_invalid") from None
            artifact = self.runtime.storage.save("result.txt", text.encode("utf-8"), "text/plain")
            try:
                editable = self.runtime.storage.save(
                    "result.docx",
                    content,
                    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                )
            except BaseException:
                try:
                    self.runtime.storage.delete(artifact.key)
                except Exception:
                    pass  # Existing TTL handles deletion failure; retain the original error.
                raise
            artifacts.extend([artifact, editable])
        else:
            # The downloadable UTF-8 original is available even for a short result.
            artifacts.append(
                self.runtime.storage.save("result.txt", text.encode("utf-8"), "text/plain")
            )
        return Result(text=text, artifacts=artifacts)


SERVICE = ImageToText
