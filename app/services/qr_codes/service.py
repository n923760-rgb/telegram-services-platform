import asyncio
from decimal import Decimal

from app.builders.qr_codes import build, build_png_download
from app.core.i18n import tr, translations
from app.services.base import BaseService, InputField, InputSchema, Result
from app.services.qr_codes.schema import Inputs


class QrCodes(BaseService):
    slug = "qr_codes"
    version = "3"
    category = "professional"
    menu_order = 40
    name_ar = tr("qr_name")
    name_en = tr("qr_name", "en")
    description_ar = tr("qr_description")
    description_en = tr("qr_description", "en")
    price_sar = Decimal("3.00")
    requires_ai = False
    enabled_by_default = False
    worker_requirements = ("pdf_font",)
    input_schema = InputSchema(
        fields=[
            InputField(
                name="language",
                prompt_key="qr_language",
                choices=["ar", "en"],
                choice_keys=["arabic", "english"],
            ),
            InputField(
                name="format",
                prompt_key="qr_format",
                required=False,
                choices=["pdf", "png"],
                choice_keys=["qr_format_pdf", "qr_format_png"],
                skip_key="skip_field",
            ),
            InputField(name="entries", prompt_key="qr_entries", max_length=10000),
        ]
    )

    @classmethod
    def needs_ai(cls, inputs):
        Inputs.parse(inputs)
        return False

    async def run(self, inputs):
        values = Inputs.parse(inputs)
        if values.format == "png":
            filename, content, mime = await asyncio.to_thread(build_png_download, values)
            preview_key = "qr_png_preview" if mime == "image/png" else "qr_zip_preview"
        else:
            filename, mime = "qr-codes.pdf", "application/pdf"
            content = await asyncio.to_thread(build, values)
            preview_key = "qr_preview"
        artifact = self.runtime.storage.save(filename, content, mime)
        return Result(
            preview=tr(preview_key, values.language),
            preview_localizations=translations(preview_key),
            artifacts=[artifact],
        )


SERVICE = QrCodes
