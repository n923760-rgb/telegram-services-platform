# Customer service workflows

`app/workflows` is a presentation-only layer over registered service plugins. It
groups the 19 customer-visible plugins into two main sections — Digital services (8 categories) and a currently empty Digital products section ready for future product categories and can apply a
server-owned leading preset to a choice. It never creates orders, reserves
funds, changes prices, changes service slugs or bypasses `InputSchema`
validation.

## The two main sections

| Outcome slug | Customer label | Choices / services | Preset |
|---|---|---|---|
| `professional_document` | Professional document | `word` → `text_to_office`; `pdf` → `text_to_pdf`; `pptx` → `text_to_pptx`; `word_pdf` → `text_to_word_pdf` | `word`: `target=word`; `word_pdf`: `output_format=both` |
| `business_documents` | Quotes, invoices & proposals | `quotation` → `business_documents`; `proposal` → `business_documents`; `invoice` → `business_documents` | `kind=quotation` / `proposal` / `invoice` |
| `cv` | CV | `cv_pdf` → `cv_formatting`; `cv_text` → `cv_formatting`; `cv_new` → `cv_formatting` | `mode=edit_pdf` / `edit_text` / `create` |
| `meeting_minutes` | Meeting minutes | `minutes` → `meeting_minutes` | — |
| `data_to_excel` | Data to Excel | `csv` → `csv_review`; `pdf_tables` → `pdf_tables_excel` | — |
| `text_studio` | Text studio | `edit` → `text_editing`; `summary` → `text_summary`; `translate` → `text_translation` | — |
| `file_tools` | PDF & image tools | `pdf_tools`, `pdf_to_word`, `images_to_pdf`, `ocr`, `enhance` | — |
| `business_card` | Business card & QR | `card` → `interactive_card`; `qr` → `qr_codes` | — |
| `products` section | Digital products (empty) | No product categories yet; add `Workflow(..., section="products")` entries when products are ready. | — |

Internal/admin/replaced plugins (`echo`, `local_ocr`, `hosted_profile`) are
not customer-visible. Registry discovery calls
`validate_workflows` so a new customer-visible plugin must be assigned to an
outcome.

## Presets and draft open

The Mini App opens intake with `{action:"open", slug, workflow, choice}`.
`app/miniapp/drafts.py` verifies the choice belongs to the exact service slug,
copies the server-owned preset into the draft inputs and starts at the first
field after the validated leading preset prefix. Unknown or mismatched context
returns `400`. The preset is never accepted from request input.

## Useful commands

```bash
# Print the portfolio (read-only, no DB/network)
python -m app.workflows
python -m app.workflows --json
python -m app.workflows --lang en

# Focused backend tests (requires disposable *_test DB)
pytest -q tests/test_workflows_unit.py tests/test_workflows_cli_unit.py \
  tests/test_miniapp_drafts_unit.py

# Browser contract (Playwright + Chromium)
node scripts/check-miniapp-ui.cjs
```

The Mini App renders workflow outcomes when the overview includes `workflows`
and keeps the legacy category grid as a fallback for old/synthetic payloads.

## Adding a new section later

1. Add the service plugin under `app/services/<slug>/service.py` with `slug`,
   `version`, `name_ar/name_en`, `description_ar/description_en`, category,
   price, worker requirements and `input_schema`.
2. Add Arabic and English label keys to `app/i18n/ar.json` and `app/i18n/en.json`
   (workflow name, description, and each choice label; optional choice descriptions).
3. Add a `Workflow(...)` definition to `WORKFLOWS` in `app/workflows/__init__.py`
   with a unique `slug`, `menu_order`, `section="services"` (default) or
   `section="products"` for the Digital products main section, and one or more
   `WorkflowChoice` entries pointing at existing service slugs. Optional presets
   must be a validated leading schema prefix (for example `(("target", "word"),)`).
4. Restart/redeploy. `validate_workflows()` runs during registry discovery and
   refuses ungrouped customer services, duplicate choice keys, missing labels or
   invalid presets. The section then appears automatically in the Mini App home,
   `/admin` → App sections, and `python -m app.workflows`.
   No database migration or price change is required for a presentation-only group.


## Main-section switcher

The Mini App home has a top segmented switcher between **الخدمات الرقمية** and **المنتجات الرقمية**. Switching updates the hero copy and replaces the content below (services grid or the empty Digital products card); no page reload.
