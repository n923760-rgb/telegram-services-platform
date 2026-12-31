## OpenCode Go request headers + safe HTTP error reason — 2026-12-30

- FIX: OpenCode Go requests now send `x-opencode-session` (per-request UUID) and an identifying `User-Agent`, addressing the relay's HTTP 400 MissingSessionID requirement. Provider HTTP failures retain only a short, pattern-validated error code/type/param (never messages/content) for smoke diagnostics; `ai_smoke` reports `provider_call_failed status=... reason=...`.
- VALIDATION: 50 AI smoke/provider/OpenCode tests passed (including session header and safe error-code tests); Ruff/project integrity passed.
- LIMIT: No live key/request was available in the agent environment; user must rerun `ai_smoke -c`. Visual/image support still depends on the provider/model (DeepSeek V4.1 Flash catalog lists text input).

## Short aliases for AI smoke CLI — 2026-12-30

- CHANGE: Added `-c/--confirm-live`, `-i/--image`, `-j/--json` aliases to `app.ops.ai_smoke` so mobile keyboards that replace ASCII `--` with an em dash still work; documented image example with short flags and added a CLI test.
- VALIDATION: `test_ai_smoke_unit.py` + Ruff + project integrity passed.
- LIMIT: No live provider call was made; AI configuration/key/rates remain operator inputs.

## Add non-tax invoice to business document workflow — 2026-12-30

- CHANGE: Extended `business_documents` v2 with `kind=invoice`: optional `due_on` (cannot precede issue date), exact integer-halala totals, Word/PDF pair and explicit "non-tax invoice / no taxes or fees calculated" disclaimer; no tax-rate field. Added the `invoice` workflow choice with preset `kind=invoice`, AR/EN labels/descriptions, Mini App icon style and acceptance case `business_invoice` (38 cases total). Reordered required items before optional validity/due date fields.
- VALIDATION: 228 workflow/business-document/AI-policy/acceptance tests passed including native full acceptance flow; Chromium full suite PASS (8 outcomes / 19 services / 23 choices, AR/EN, 320/390/768); project integrity, Ruff and JS checks passed.
- LIMIT: Service remains disabled by default until admin enables `business_documents`; invoice is explicitly non-tax and must not be presented as a VAT tax invoice. Live Telegram/provider acceptance not performed.

## Full branch review and guard hardening — 2026-12-30

- REVIEW: Audited the full 50-file branch diff, provider/config changes, workflow validation and presets, Mini App stitching/API/drafts, acceptance fixtures, bot/admin additions and new CLIs. No secret or token output paths found; CSP and auth unchanged.
- FIX: `ai_smoke` now wraps conservative budget-bound failures as `provider_budget_check_failed` and reports unreadable `--image` files without a traceback. `bot_preflight` now warns on `miniapp_url_without_intake`. Synced `.env.example` comment and removed a stray blank line in `docs/MINI_APP.md`.
- VALIDATION: 188 AI/provider/config/CLI policy tests passed; 241 workflow/portfolio/business-document/acceptance tests passed; 24 bot/workflow/catalog tests passed; 95 Mini App entry/details/admin/activation tests passed; 10 smoke/preflight tests passed; Chromium full suite PASS (8 outcomes / 19 services / 22 choices, AR/EN, 320/390/768); project integrity and Ruff passed. Bandit: no Medium/High findings in reviewed runtime files (Low B101 asserts only in the colocated test helper). Redis-backed draft flow tests remain NOT_RUN locally because Redis is absent.
- FOLLOW-UP: `styles.css` retains layered historical palette blocks overridden by the final business palette; browser contracts pass, but a dedicated CSS consolidation should be reviewed visually before deployment. Server/Telegram live acceptance remains pending.

## Business quotes and proposals go public — 2026-12-27

- CHANGE: Exposed the existing native `business_documents` plugin to customers (quotation + proposal, Word/PDF, no AI, fixed 3 SAR, still disabled by default until an admin enables it). Added a new leading-preset workflow group "Quotes & proposals" with `quotation` (`kind=quotation`) and `proposal` (`kind=proposal`) choices, localized AR/EN labels/descriptions and Mini App choice icons/tones. Updated acceptance fixture coverage to 37 cases / 19 services and workflow CLI docs.
- VALIDATION: Targeted workflow/portfolio/business-document/acceptance/catalog/AI-policy suites passed (including the full native acceptance flow with the new deterministic quotation and proposal cases), plus Mini App entry/service-detail/admin-price/activation tests; Chromium full suite PASS with 8 outcomes / 19 services / 22 choices, AR/EN, 320/390/768, back paths and presets. Project integrity, Ruff and JS checks passed.
- LIMIT: Service remains disabled in existing DBs until an explicit admin activation (`/enable business_documents`) after deploy; new DB sync keeps default-disabled policy. Live production acceptance, activation and browser/Telegram mobile verification still required.

## Telegram bot verification + preflight — 2026-12-27

- VERIFIED: Ran bot-focused local suites against disposable PostgreSQL 17 with fake Telegram transport/MemoryStorage: 167 dispatcher/navigation/catalog/miniapp-entry/handoff/bot-information tests + 34 admin-price/service-label/business-documents tests + 63 Stars tests + 12 Telegram-environment/webhook tests = **276 passed**. Project integrity/Ruff passed. Live Telegram network/real token was not used.
- CHANGE: Added read-only `python -m app.ops.bot_preflight [--json]` checking token presence/format, admin IDs, Telegram mode/API environment, Mini App flag coherence, AI config and registry counts without network/DB or printing secrets; 3 unit tests added.
- LIMIT: Live Telegram polling/webhook, real BotFather profile/menu configuration, mobile keyboard/scrolling and provider acceptance still require operator token and staging checks. Redis is not installed in this workspace so tests used MemoryStorage/fake infrastructure.

## AI provider smoke qualification CLI — 2026-12-27

- CHANGE: Added `python -m app.ops.ai_smoke --confirm-live [--image PATH] [--json]` to qualify a configured OpenAI-compatible provider before enabling customer services. Guarded (requires explicit confirmation before reading config, checks AI enabled/key/rates/HTTPS), bounds estimated call cost by `MAX_JOB_COST_SAR`, tests one text JSON schema and optionally one image call, validates JSON and prints provider/model/host/latency/usage/cost without prompt or credential leakage.
- VALIDATION: 9 unit tests passed (guard reasons, text/image paths, bad JSON/schema, over-budget refusal, confirmation gate); project integrity/Ruff passed. No live provider call was made (AI remains disabled, no key/rates in repo).
- LIMIT: Smoke check is a single synthetic JSON task, not full Arabic/document output acceptance or billing reconciliation. Requires operator key/rates and explicit `--confirm-live` on the deployment host.

## Remaining bot surfaces polish — 2026-12-27

- CHANGE: Focused the service detail view by hiding the main-section switcher/hero illustration when a service is open, freeing the first viewport for the title, price and primary CTA. Hidden the Services/Products switcher on Orders/Account/Intake/Review as well. Orders filter chips now use a balanced 2-column grid; bottom navigation keeps consistent vertical icon/label geometry on active and inactive tabs; order metadata and fine-print/action hints use clearer business-palette contrast and size.
- VALIDATION: Chromium full regression suite (AR/EN, light/dark, 320/390/768, intake/catalog/workflow/orders/account) PASS; Ruff/JS/project integrity passed.
- LIMIT: Live Telegram mobile rendering and real-device scroll/keyboard acceptance remain; no backend behavior changed.

## Restore previous brand name: يسر / Yusr — 2026-12-27

- CHANGE: Per owner request, restored previous brand name **يسر / Yusr** and removed the temporary "خدماتك / Khadamatak" naming from bot welcome/description, Mini App title/brand lockup/eyebrow/loading copy and AR/EN strings. Removed duplicate repetition of the brand in the eyebrow (now "خدمات رقمية") and generic "خدماتك" wording where it could read as a name. Business palette, layout, services, products placeholder and all flows unchanged.
- VALIDATION: i18n parity/project integrity checks; JS syntax; Chromium regression suite (AR/EN, light/dark, 320/390/768, all flows).
- LIMIT: Brand name appears in Telegram bot profile via BotFather (operator-managed, not in repo); update profile separately if needed.

## Bot branding and account copy polish — 2026-12-27

- CHANGE: Unified bot identity copy from "يسر/Yusr" to "خدماتك/Khadamatak" across welcome, Stars welcome, Mini App welcome, and bot description in AR/EN; rewrote welcome copy around the digital workspace and service/product promise. Added a dedicated Account hero subtitle instead of duplicating the support card wording. Mini App title now "خدماتك | مساحة عمل رقمية". Existing commands, buttons, flows and safety text preserved.
- VALIDATION: i18n parity/project integrity checks; JS syntax; browser regression suite (AR/EN, light/dark, 320/390/768, all flows).
- LIMIT: Bot chat UI itself remains Telegram-native (text/buttons); copy/branding only. Live Telegram visual acceptance remains.

## Top main-section switcher (Services / Digital products) — 2026-12-27

- CHANGE: Moved the Digital products main section into a top segmented switcher directly under the brand bar, above the hero. Selecting **المنتجات الرقمية** updates the hero eyebrow/heading/subtitle and replaces the page content below with the empty products card (search hidden while empty); selecting **الخدمات الرقمية** restores the search and 7-category services grid. Buttons expose `aria-pressed`, ids `#section-services`/`#section-products`, and are re-rendered/translated in AR/EN. Future product categories appear below the products tab automatically.
- VALIDATION: Chromium complete suite passed switching sections homes, empty-state/no-search assertion, returning to services, all prior intake/catalog results, AR/EN light/dark 320/390/768; project integrity/Ruff/JS syntax passed.
- LIMIT: Products still intentionally empty; adding categories/products remains code-first (workflow `section="products"`). Hosted CI and Telegram mobile acceptance remain.

## Empty Digital products main section — 2026-12-27

- CHANGE: Per owner request, removed the temporary product categories/products from the active workflow registry. Mini App home still renders the **المنتجات الرقمية** main section with a clear empty-state card ("لا توجد منتجات رقمية بعد / سيتم إضافة المنتجات هنا قريبًا"). `/admin` → App sections lists the 7 service categories and explicitly notes digital products are empty. `section="products"` support remains, so future product categories/products appear automatically once added.
- VALIDATION: Workflow/CLI/API/admin tests (11) passed; Chromium full suite passed with 7 service categories / 18 services + empty Digital products placeholder; project integrity, Ruff and JS syntax passed.
- LIMIT: Products are intentionally empty; adding categories/products remains code-first via workflow registry + translations. Hosted CI/Telegram acceptance remain.

## Two main sections: Digital services + Digital products — 2026-12-27

- CHANGE: Introduced workflow `section` (`services` default / `products`) and replaced the single flat `digital_products` outcome with a first-class **Digital products** main section containing three product categories, each with its own product choices: `product_presentations` (ready presentation), `product_cards` (business card PDF + printable QR), and `product_bundles` (Word + PDF bundle). Mini App home now renders **الخدمات الرقمية** and **المنتجات الرقمية** as separate grids; product cards use the gold storefront strip with dedicated icons. Admin `/admin` → App sections prefixes each category with its main section and automatically lists future product categories.
- VALIDATION: Workflow unit/CLI/API + admin sections tests passed (11 tests); Chromium full suite passed with 10 categories / 18 services, 2 services inside Cards & QR product category, back paths, AR/EN, 320/390/768; project integrity, Ruff and JS syntax passed.
- LIMIT: Adding a product or product category remains code-first via the workflow registry + service plugin/i18n (no no-code form yet); hosted CI and live Telegram acceptance remain.

## Digital products section — 2026-12-27

- CHANGE: Added an eighth customer outcome `digital_products` ("منتجات رقمية" / Digital products) with four productised choices over existing validated services: ready presentation (`text_to_pptx`), business card PDF (`interactive_card`, preset `mode=direct`), Word + PDF bundle (`text_to_word_pdf`, preset `output_format=both`) and printable QR codes (`qr_codes`). Added AR/EN labels/descriptions, dedicated products/pptx icons and a gold-trimmed storefront strip in the Business palette; workflow registry now allows a service to be offered by multiple sections while still rejecting duplicate choices/presets within one workflow. The section appears automatically in the Mini App and `/admin` → App sections.
- VALIDATION: 58 workflow/CLI/API/admin/portfolio/AI-policy tests passed; Chromium suite passed all flows with 8 outcomes / 18 services including opening digital products and returning; project integrity/Ruff/JS syntax passed.
- LIMIT: Digital products currently repackage existing service outputs; no new inventory, external accounts/subscriptions, entitlements or new payment flow. Admin no-code section creation is still not implemented (code-first workflow + automatic dashboard listing). Hosted CI/Telegram acceptance remain.

## Business navy palette + admin app-sections view — 2026-12-27

- CHANGE (UI): Added Business Edition palette after the light porcelain pass: trustworthy navy/steel-blue primary and featured card, teal operations accent, restrained gold details, cool platinum icon tiles, cloud-blue canvas and white surfaces. Contrast checked for white on navy/blue gradients and muted text; all layouts/unlocks unchanged.
- CHANGE (admin/extensibility): `/admin` now includes App sections (`admin:sections:<page>`) listing all workflow sections, their choices and each target service's current enabled/disabled state with pagination; new workflow definitions appear automatically. Documented in `docs/ADMIN_PANEL.md` and added a precise 4-step "Adding a new section later" guide in `docs/SERVICE_WORKFLOWS.md` (service plugin → i18n → Workflow definition → validation; no migration/price change). Added dispatcher regression test.
- VALIDATION: Admin sections regression test passed on disposable PostgreSQL 17; Chromium UI suites all PASS; project integrity and Ruff passed.
- LIMIT: Adding a brand-new section is still code-first (plugin + workflow registry + translations), not a no-code admin form; admin panel view is read-only for sections. Hosted CI and live Telegram acceptance remain.

## Light Porcelain palette using UI/UX design skill — 2026-12-27

- CHANGE: Appended Porcelain Light palette after the violet edition per owner request (lighter, different, harmonious): lavender-mist canvas, iris-violet primary CTAs and featured card with WCAG-checked white text, cream icon tiles across outcome cards, soft mint CV card, warm gold details, lighter glass surfaces and accessible muted text. Contrast targets checked for white on violet gradients and muted/placeholder text; inherited layout, RTL/LTR, 44px targets and interactions unchanged.
- VALIDATION: Chromium suite passed all flows (3 PASS suites, AR/EN light/dark 320/390/768, 7 outcomes/18 services); visual QA at 390px confirms lighter palette; project integrity check and Ruff passed.
- LIMIT: Hosted CI, native mobile visual review and final production design approval remain.

## OpenCode Go / DeepSeek Flash preset + branded Mini App visual redesign — 2026-12-27

- BASE: `chore/ui-polish-hygiene` (`0e07162`).
- CHANGE (AI): Default settings and `.env.example` now target the OpenCode Go OpenAI-compatible preset (`AI_PROVIDER=opencode_go`, `https://opencode.ai/zen/go/v1`, `deepseek-v4.1-flash`). Runtime accepts `opencode_go` plus the existing `openai_compatible` gateway; adapter selects `max_tokens` for the OpenCode Go/DeepSeek hosts while preserving host-based behavior for custom endpoints. AI stays disabled and rate defaults stay zero until operator supplies the secret key, positive current rates and explicitly enables it. Docs updated.
- CHANGE (UI): Redesigned Mini App with emerald/brass brand system, custom brand lockup and hero document SVG, bento outcome grid (featured emerald document, brass CV, 2x2 service categories, compact QR strip), floating glass bottom navigation, glass search and refreshed service/detail/intake surfaces. Added distinct icons for CV/minutes/data/QR, Arabic/English singular count labels, translated brand tag and improved mobile type/contrast. All existing IDs, callbacks, 44px targets, RTL/LTR and legacy fallback preserved.
- VALIDATION: 86 provider/completion + 69 workflow/miniapp + 78 recovery/acceptance tests passed; Chromium browser suite passed all intake/catalog/workflow flows (AR/EN light/dark 320/390/768, 7 outcomes/18 services, back paths, preset request); project integrity checker OK; Ruff OK. Screenshots captured at light/dark AR/EN 390px for visual review and follow-up fixes (icons, singular count, brand localization, contrast/type).
- LIMIT: No live OpenCode Go call was made: no key/pricing/vision-qualification in repo; AI_ENABLED remains false. Verify DeepSeek Flash image-input support for image services and validate provider responses/rates before enabling. Hosted CI, native mobile keyboard/scroll and production rollout remain.

## Project integrity checker — 2026-12-27

- BASE: `chore/ui-polish-hygiene` (`8b34583`).
- CHANGE: Add read-only `scripts/check_project.py`: validates required root files, Python AST parsing, i18n JSON validity/parity/non-empty values, linear single-head migration graph, local Markdown links, and forbidden tracked generated/secret files. Add unit tests and keep project docs index/workflows documentation in the same cleanliness pass.
- VALIDATION: checker reports OK for the project and all 11 local worktrees (617–624 Python files each, single migration head; provenance branch head 0017, others 0016); 2 unit tests passed. No production or network access.
- LIMIT: checker does not replace CI tests, Docker build, provider acceptance or a full secret scanner; it is a fast local hygiene gate.

## Project hygiene and Mini App polish — 2026-12-27

- BASE: `feat/workflow-choice-presets` (`1b020ae`).
- CHANGE: Tighten `.gitignore`/`.dockerignore` (caches, tests, docs, engineering metadata out of runtime image); add `docs/README.md` documentation index and `docs/SERVICE_WORKFLOWS.md`; shorten and align CV variant labels/descriptions; give each workflow choice a distinct icon tone; fix missing `tone-services` mapping for the business-card outcome; raise service-description/category-count/credit-label type to 12/12/11px.
- VALIDATION: 49 backend workflow/CLI/draft/portfolio tests passed on disposable PostgreSQL 17; Chromium check passed all legacy intake/catalog/result and workflow outcome checks (7 outcomes / 18 services, AR/EN light/dark 320/390/768, back paths, preset payload); ruff and JS syntax passed. Visual review of 390px AR/CV screenshots completed with Playwright + vision analysis; no horizontal overflow and all visible buttons ≥44px.
- LIMIT: docs index references existing docs; no visual change to service detail beyond labels/icons; full hosted CI, native device tests and production rollout remain.

## CV outcome variants — 2026-12-27

- BASE: `feat/workflow-choice-presets` (`50c8651`).
- CHANGE: Split the CV outcome into three explicit choices (`cv_pdf`, `cv_text`, `cv_new`) backed by server-owned `mode` presets on the same service. Workflow validation now permits repeated service references only inside one workflow when every duplicate carries a distinct non-empty leading preset. The Mini App renders per-choice cards and preserves the chosen variant when opening intake. No service slug, schema, price or order change.
- VALIDATION: 51 backend workflow/draft/portfolio tests passed (including CV preset opens at language step); real Chromium check passed for three CV choices, back paths, and existing workflow/intake flows. Ruff and JS syntax passed.
- LIMIT: full hosted CI and live provider/Telegram acceptance remain; this branch is ahead of `feat/workflow-outcome-ui` and is mergeable with the CV three-step branch.

## Workflow choice presets — 2026-12-27

- BASE: `feat/workflow-outcome-ui` (`e7408ac`) on main `142fa94`.
- CHANGE: Add validated leading presets to workflow choices (`word` sets `text_to_office.target=word`; `word_pdf` sets `text_to_word_pdf.output_format=both`). The authenticated Mini App draft-open request accepts optional `workflow` + `choice`, validates exact service match, prepends the server-owned preset and starts at the next field. Frontend passes outcome context when opening intake. Unknown/mismatched context is rejected 400; existing draft-open requests unchanged.
- VALIDATION: 36 backend workflow/draft tests passed; real Chromium check passed including payload assertion that opening Word from the professional-document outcome sends `workflow=professional_document&choice=word` and shows the next field. Ruff and JS syntax passed. No provider, Telegram or production call.
- LIMIT: other duplicate-target/intake refinements and live provider/Telegram acceptance remain.

## Workflow outcome UI — 2026-12-27

- BASE: `feat/service-workflows-foundation` (`b51b559`) on main `142fa94`.
- CHANGE: Mini App now renders the seven customer outcomes from the localized `workflows` API field when present; single-choice outcomes open the service directly, multi-choice outcomes show their service choices with back paths, and search/filters stay scoped to the active outcome. Legacy category rendering remains as a fallback when no workflows array is provided. Server workflow groups now include localized name/description/choice labels. Updated the Chromium check with a workflow fixture while preserving the legacy category regression fixture.
- VALIDATION: 28 backend workflow/Mini App tests passed on disposable PostgreSQL 17; real Chromium check passed for 7 outcomes/18 services, direct and multi-choice navigation, back paths, English switch and mobile width, plus the existing catalog/intake/result checks. Ruff and JS syntax checks passed. No production/Telegram/provider call was made.
- LIMIT: not yet merged or deployed; live Telegram device acceptance and Stars display remain required.

## Service workflow foundation — 2026-12-27

- BASE: main `142fa941b95d10a9f826a81f027daf14bca4c946`.
- CHANGE: Add `app/workflows` presentation-only outcome groups: 7 workflows cover all 18 customer-visible service plugins exactly once (internal echo/local_ocr/admin plugins excluded). Registry discovery validates structural grouping and rejects ungrouped customer plugins; Mini App overview now returns an additive `workflows` array grouped in menu order from actually visible services. No service slugs, schemas, prices, orders or payment settings changed.
- VALIDATION: 17 new workflow tests passed; focused Mini App/catalog/portfolio regression set 78 passed on disposable PostgreSQL 17 with migration head `0016`. Ruff check/format passed. No browser acceptance, provider call, Stars or production deployment was performed.
- LIMIT: workflow UI rendering and simplified intake are not implemented yet; current Mini App continues to render service categories until a separately verified frontend change is added.
## Pillow/pypdf dependency compatibility fix — 2026-12-27

- BASE: main `142fa941b95d10a9f826a81f027daf14bca4c946`.
- CHANGE: Upgrade locked dependencies from known-vulnerable pins: Pillow 12.3.0→13.0.0, pypdf 6.19.0→7.4.2, certifi 2026.7.22→2026.11.20, opentelemetry-api 1.45.0→1.46.2; update `pyproject.toml` lower/upper bounds and regenerate `uv.lock` + `requirements.lock`. Normalize CRLF/CR to LF only while measuring Excel cell width (Pillow 13 Raqm layout rejects embedded carriage returns); stored cell values remain unchanged. Adjust the form-extraction length boundary test for pypdf 7's removal of the trailing newline while retaining the exact output and limit assertions.
- VALIDATION: 134 targeted CSV/PDF tests and 692 service tests passed on the upgraded environment; OSV gate with the updated lock now exits 0 with 0 blocking findings (1 MEDIUM advisory). Ruff check/format passed; `uv sync --locked` passed. Full 4,935-test CI suite, browser/native worker acceptance and production rollout remain for owner/CI.
- LIMIT: full targeted dependency-file run exceeded the local 600s tool budget; hosted CI is still required before merge.

## Provider-safe failure diagnostics V1 — 2026-12-04

- BASE: production source `9c82c8a`, CI 47294493472 PASS.
- FACT (operator and acceptance archive): direct DeepSeek balance unavailable;
  OpenCode isolated text proofreading PASS, remaining batch 19/23 PASS.
  Four CV cases failed with generic provider_failed; HTTP/transport cause
  UNKNOWN. Prior uncertain holds remain unreconciled. Production paused.
- CHANGE: log only HTTP status integer or fixed timeout, HTTP transport,
  response-processing category at the compatible adapter boundary.
  No raw response, exception, URL, credentials, source or prompts logged.
  Preserve existing error keys, transient flags, request shapes, holds,
  settlement and no-retry rules. No runtime routing changes.
- TESTS: ten mock failure cases assert error compatibility and redaction.
  Hosted CI and live verification NOT_RUN at authoring.
- LIMIT: diagnostic logging alone does not solve CV schema violations,
  automatically stop a batch, switch model, establish invoice costs or
  authorize production resume. No merge or deployment.

## Isolated provider failure evidence — 2026-12-04

- #257 merged as `4d1af3e` and records safe failure categories in worker
  logs. The isolated results JSON did not include those categories.
- Record the call number, generation or review stage, fixed failure
  category and numeric HTTP status when present in isolated acceptance.
  Keep response bodies, URLs, input, secrets and exception details out of the
  report. Preserve the existing error key, transient flags and cost holds.
- Diagnose provider failures from the archived report of a fresh isolated CV
  run. Model qualification requires live provider evidence.

## Smart AI Gateway V6 — integrated quality-aware shadow review — 2026-12-04

- BASE: #250 exact head `00d62dd`, combined document quality CI
  47222010459 PASS. Current #242 `9f0c968` contains #251 V1
  with no source differences from its qualified head; merged-head CI pending
  at review. No main changes.
- IMPORT: exact V1/V2/V3/V5 non-roadmap blobs from #255 `bf694a0`;
  exact V4-only blobs from #254 `1c64b65`. Blob equality checked at import;
  #254 and #255 were still in CI when selected, so this is an unqualified
  integration candidate, not an approved release. Preserve source roadmap
  entries once below.
- CHANGE: optional strict shadow review combines existing archived fixture
  assessment, per-case operational comparison, current cost envelope and
  native readback of the same synthetic PPTX plans. Reuse native source,
  geometry, estimated text-fit and evergreen design checks. Missing or
  regressing operational evidence and failed native diagnostics exclude
  alternatives. Default legacy shadow behavior retained.
- TESTS: six focused cases (including a real changed-source archive rejection
  and mocked strict decision branches). Exact combined repository tests and
  complete real native archive acceptance NOT_RUN here.
- LIMIT: archived measurements remain unauthenticated; rendered and human
  review NOT_RUN; native PDF-to-Word pilot remains internal. No production
  routing, provider requests, price changes, activation, merge or deployment.
  Combined CI and operator/provider/device acceptance required.

## Smart AI Gateway V5 — paired operational benchmark review — 2026-12-04

- BASE: #252 head `0b4914f` includes merged #253 exact head
  `e03c922`, CI 47284263433 PASS. Compare reports no source differences
  between these heads; merged-head CI 47287104028 pending at selection.
  #254 local conversion remains separate pending qualification.
- CHANGE: extend existing archived presentation trials with optional
  elapsed milliseconds and failed-call counts. Validate bounds and
  compare matching cases for fixture quality, budget, cost, call count,
  latency and failure regressions. An aggregate saving cannot hide a
  single-case regression. Missing observations are NOT_RUN, not zero.
  Retain legacy fixture-only recommendation; stricter operational
  review is explicitly separate and never enables a production route.
- TESTS: sixteen cases for complete observations, per-case regressions,
  absent/invalid metrics, failure precedence, unqualified baseline and
  equal cost. Exact repository tests and live measurement NOT_RUN here.
- LIMIT: archive measurements are caller-supplied, not authenticated
  usage or timing evidence; no actual provider comparison, broader
  multilingual dataset, runtime selection, new calls or financial changes.
  No merge to main, activation or deployment.

## Smart AI Gateway V3 — lossless repair payload optimization — 2026-12-04

- BASE: qualified #252 exact head `f488e0b`, CI 47226274448 PASS.
- FACT: provider schema and review envelopes already use compact JSON.
  Repair envelopes still use ASCII-only JSON, expanding Arabic characters.
- CHANGE: serialize compact Unicode JSON for repair; escape isolated
  surrogates via UTF-8 backslash replacement before transport. Preserve
  decoded source, rejected candidate, diagnostic categories and existing
  16384-character rejected-candidate cutoff. No instruction, schema,
  call/repair cap, reservation policy or provider selection changes.
- EVIDENCE: independent local serialization check PASS; a synthetic Arabic
  repair envelope shrank from 11136 to 4731 UTF-8 bytes (57.52 percent),
  with identical decoded JSON. This is not a measured token/billing saving.
- TESTS: nine cases for Arabic, whitespace, escaped strings, emoji, malformed
  Unicode/control characters and exact candidate cutoff. Exact repository
  tests pending hosted CI; live provider quality/usage NOT_RUN.
  No new dependency, paid request, merge, activation or deployment.

## Smart AI Gateway V2 — evidence-aware shadow routing — 2026-12-04

- BASE: #251 exact head `e57fc44`, CI 47222302386 PASS.
  Independent quality integration #250 `00d62dd`, CI 47222010459 PASS.
- CHANGE: combine existing archived presentation fixture comparator and
  whole-job cost estimator. Require explicit matching configuration
  fingerprints, task eligibility, complete passing fixture batches, lower
  reported archive cost and lower current bound within scenario budget.
  Keep baseline when evidence is insufficient; pin repair/review stages.
- TESTS: eight cases for eligible, unqualified, inaccurate, uneconomic,
  over-budget, mismatched/duplicate fingerprint and absent alternatives.
  Exact-head hosted CI pending.
- LIMIT: trusted caller supplies profile/configuration binding; identity,
  usage evidence and live provider qualification are not verified. Shadow
  recommendations only, no new provider calls, runtime switching, savings
  claims, reservations, price changes, merge or deployment.

## Smart AI Gateway V1 — whole-job cost scenarios — 2026-12-04

- BASE: qualified #242 exact head `6eec6d2` CI 47139857907 PASS.
  Keep independent of #250 combined quality candidate while its CI runs.
- CHANGE: compose the existing offline route comparator across an explicit
  bounded text scenario (generation followed by up to four repair/review
  stages). Sum baseline and suggested Decimal upper bounds, retain pinned
  repair/review routes, report budget fit and the bound difference.
  No provider requests, reservations, runtime routing or pricing changes.
- TESTS: eleven cases including pinned review/repair, full-job budget
  overrun despite a cheaper generation route, unqualified alternative,
  invalid budgets and stage sequences. Hosted exact-head CI pending.
- LIMIT: supplied scenario is not a prediction of actual calls or savings;
  provider rate assumptions and route qualification still require evidence.
  Image/audio and runtime admission remain unchanged. No merge/deployment.

## Smart AI Gateway V4 — local literal PDF-to-Word pilot — 2026-12-04

- BASE: qualified #252 exact head `f488e0b` CI 47226274448 PASS.
  Independent #253 V3 exact head `e03c922` under qualification.
- CHANGE: extract shared guarded PDF source processing from the existing
  AI service without changing page order, source markers, extraction budget,
  refusal behavior or AI contract. Add an internal text-only DOCX path
  that reuses this extractor and the native Word builder, then checks exact
  editable body readback. No AI, storage or billing calls in this pilot.
- LIMITS: <=10 MiB PDF, existing 200-page and 50000-character extraction
  guards, <=100 nonempty paragraphs of <=12000 characters each. Reflow
  extracted text only; no reconstruction of original layout/tables, no OCR,
  and no bypass of marked Arabic, image, form or layer guards. Blank pages
  do not become invented text; original pagination is not preserved.
- TESTS: nine new cases for exact text, repeated records and ordering,
  shared rejection paths, readback mismatch and paragraph limits.
  Independent local PDF fixture smoke PASS (4 pages with blank page 3,
  exact repeated records and 12001-character extraction fixture).
  Exact repository tests and actual pilot rendering NOT_RUN locally.
- Existing service remains AI-required and unchanged in price, activation
  and public input schema. Pilot is not registered or customer-facing;
  hosted qualification and representative Arabic text-layer review required.
  No new dependencies, merge, live provider calls or deployment.

## V6 integration correction and V5 incorporation — 2026-12-04

- #250 initial CI 47215798201: browser job PASS; existing verification
  stopped at a single Ruff formatting diff. Applied exact correction.
- #249 exact head `7e025b5` CI 47212907729 PASS: 4528 tests,
  15 subtests, one warning. Imported both non-roadmap blobs exactly.
  Preserved V5 roadmap entry below.
- Connect native Word fidelity readback to the paired document probe
  and aggregate its independent result. Keep unexecuted review states
  and the production delivery flag false. Corrected combined CI pending.
  No merge, provider call, activation or deployment.

## Document Quality Engine V5 — literal native Word readback — 2026-12-04

- BASE: qualified #242 head `6eec6d2`, CI 47139857907 PASS.
  Independent V1 #245 passed CI 47206794523 (4526 tests, 15 subtests,
  one warning); V2/V3/V4 still undergoing qualification at review.
- CHANGE: compare ordered nonblank body paragraphs and native table rows
  against the typed standard Word plan, including captions and section
  ordering. Preserve literal characters, negation, numeric identifiers
  and cell associations. Opt in to the known LRM formatting exception
  only for date-formatted output; reject ambiguous source direction marks.
  Report issue codes and block indices, not customer text.
- TESTS: twelve cases including standard/professional builders, optional
  title, date formatting, changed negation/amount/date, omitted paragraph,
  swapped table values, lost leading zeros and appended content.
  Exact project tests NOT_RUN locally; hosted CI required.
- LIMIT: checks plan-to-DOCX serialization, not semantic truth of an AI
  plan, PDF rendering, whitespace-only content, resume layouts or
  arbitrary uploaded documents. No production gate or new dependencies,
  provider calls, activation, merge or deployment.

## Document Quality Engine V6 — integrated diagnostic candidate — 2026-12-04

- BASE: #242 exact head `6eec6d2`, CI 47139857907 PASS.
  Import exact non-roadmap blobs from separately qualified drafts:
  #243 `ecfb24c` CI 47202324124 PASS; #244 `d152a45` CI 47152344793 PASS;
  #245 `18c9285` CI 47206794523 PASS; #246 `5683764` CI 47208319563 PASS;
  #247 `e3e80dc` CI 47208653269 PASS; #248 `55b6f6a` CI 47209803886 PASS.
  Imported blob SHAs verified; no overlapping non-roadmap changes.
  Preserve each source roadmap prefix once below this entry.
- CHANGE: attach chart-source and native design readback to existing
  presentation probe, then aggregate actual synthetic presentation, document
  visual and PDF text probes. Explicit PASS/FAIL/NOT_RUN; missing checks
  cannot be green, failure takes precedence, errors are redacted and
  independent checks continue. Separate existing probe pass semantics.
- TESTS: seven aggregation cases (including parameterized invalid inputs).
  Exact integrated CI and real operator probe NOT_RUN at creation.
- EXCLUDED: #249 V5 exact head `7e025b5` CI 47212907729 still running
  when integration selected; word_content remains NOT_RUN. Human/device/
  provider reviews NOT_RUN, #207 unresolved. No runtime gate: synthetic
  operator-only, production_delivery_enabled always false. No merge to main,
  deployment, activation, price change, new dependencies or AI calls.

## Document Quality Engine V4 — native design style readback — 2026-12-04

- BASE: qualified #242 head `6eec6d2`, CI 47139857907 PASS.
  Independent V1/V2/V3 heads still in CI at review; do not stack on them.
- CHANGE: inspect serialized native slide, card and table colors against
  the selected closed palette; inspect run font family and size, compute
  actual solid-color text contrast against its containing fill using the
  existing luminance helper. Flag unexpected/unsupported styles and
  contrast below 4.5; emit positional codes without source content.
- TESTS: nine cases covering three approved themes, incorrect theme,
  low contrast, wrong font, tiny text, header fill and decorative accent.
  Independent local python-pptx RGB/font save/reopen smoke PASS.
  Exact project tests NOT_RUN locally; hosted CI required.
- LIMIT: scope is builder-owned native presentation styles only, not
  rendered contrast, accessibility certification, Word/Excel typography
  or a production refusal gate. Contrast threshold and 12–48pt range
  are diagnostic policy, not proof of design quality. No new dependency,
  provider call, activation, merge or deployment.

## Document Quality Engine V3 — native chart source readback — 2026-12-04

- BASE: qualified #242 head `6eec6d2`, CI 47139857907 PASS.
  #245 V1 remains in CI; #246 V2 formatting failure corrected separately.
- CHANGE: compare a builder-owned single-series native chart preview with
  its explicitly selected source table. Check chart type, series, cached
  categories/values, exact reference ranges and editable embedded workbook
  (literal labels, numeric types/values/precision and dimensions).
  Report issue codes only; preserve original deck and source rows.
- TESTS: eight cases for valid Arabic labels/leading-zero IDs, divergent
  cached categories/values/references and workbook labels/values/formulas/
  header. Independent local python-pptx/openpyxl API smoke PASS, including
  unchanged cached values after embedded workbook formula mutation.
  New exact repository tests NOT_RUN locally; hosted CI pending.
- LIMIT: native chart preview only; no rendered label fit or chart visual
  qualification, no arbitrary workbook ingestion, no new runtime gate.
  Word/Excel table width and chart rendering remain separate follow-ups.
  No new dependencies, AI calls, merge, activation or deployment.

## V2 formatting correction — 2026-12-04

- CI 47207374211 passed lint but stopped at two Ruff formatting differences.
  Applied both exact formatting edits; no assertion or logic changes.
  Full corrected-head qualification pending.

## Document Quality Engine V2 — native text-frame fit estimates — 2026-12-04

- BASE: qualified integrated #242 head `6eec6d2`, CI 47139857907 PASS.
  Independent #245 V1 visual diagnostics head `18c9285` CI 47206794523
  in progress at review; keep separate to avoid stacking on unqualified code.
- CHANGE: estimate fit for native title, body and card frames using the
  existing font-metric wrapping planner, actual serialized margins, explicit
  paragraph line spacing and native bullet inset. Report invalid text areas,
  estimated overflow and unsupported typography separately, with indices
  only. Exclude charts, tables, decorative shapes and footer from scope.
- TESTS: eight synthetic native-frame cases including bilingual healthy
  frames, short title/body/card frames, excessive margins, substituted
  font, excessive line spacing and narrowed width. Add independent fit
  report to the existing visual probe without changing its previous pass
  criterion. Local python-pptx API smoke confirmed line-spacing type and
  explicit wrapping; new repository tests NOT_RUN here.
- LIMIT: estimated fit is not measured viewer clipping or human review.
  Native geometry/overlap checks remain unchanged; no new production
  refusal rules, dependencies, AI calls, activation, merge or deployment.
  Require exact-head CI and combined visual/device review.

## Document Quality Engine V1 — bounded visual page diagnostics — 2026-12-04

- BASE: integrated #242 exact head `6eec6d2`, CI 47139857907 PASS.
  Independent #243 corrected head `ecfb24c` CI 47202324124 PASS:
  synthetic Chromium catalog and tracking plus existing verification.
  #244 `d152a45` CI 47152344793 PASS: 4521 tests, 15 subtests, one warning.
- CHANGE: extract existing presentation raster inspection into a shared
  generated-PDF diagnostic with explicit expected page count and optional
  page ratio. Preserve presentation 16:9 behavior. Add opt-in footer
  exclusion (bottom 10 percent) to flag near-uniform report bodies,
  using the existing bounded native preview path; no page deletion.
- TESTS: ten cases including real synthetic A4 pages, footer-only middle
  page, wrong ratio, invalid ratios, opt-in behavior and both actual
  builder-owned native PDF and Word PDF export paths. Preserve existing
  presentation tests. New project tests NOT_RUN here; hosted CI required.
- LIMIT: near-uniform raster/body is a heuristic, not proof of empty pages,
  clipping, readability, correct text layer, table quality or accessibility.
  Restrict to synthetic builder-owned fixtures, not uploaded files.
  Human/device review and #207 remain open. No production quality gate,
  new dependencies, AI calls, service activation, merge or deployment.

## PDF text-layer engine comparison — 2026-12-03

- BASE: qualified integrated #242 head `6eec6d2`, CI 47139857907 PASS.
  Independent of browser draft #243 (CI 47151210618 in progress).
- LOCAL EXPERIMENT: synthetic RTL DOCX exported with local LibreOffice.
  pypdf omitted Arabic words and misplaced a diacritic; PDFium retained
  more words but reversed dates, bracket order and email domain components.
  Poppler also reordered mixed-direction tokens. This independent fixture
  is not execution of the project's locked renderer or a production sample.
- CHANGE: extend the existing #207 synthetic operator probe to compare the
  already installed PDFium engine against pypdf and the platform visitor.
  Bound PDF bytes, pages and extracted characters, close native handles,
  check identical whole-record fidelity for each engine, never auto-select
  or repair extracted text. Add real English multi-page readback and limit
  checks. No dependency or runtime service change; keep the existing
  lossy marked-Arabic rejection guard.
- NOT RUN: new project tests and exact worker probe locally (Git DNS blocked).
  Require hosted CI, reproducible worker evidence and native viewer checks.
  Issue #207 remains open; no claim of corrected PDF search/copy or release
  readiness. No provider requests, service activation, merge or deployment.

## Mini App browser gate — fixture route correction — 2026-12-04

- FAIL: #243 exact head `f4963cd`, CI 47151210618: existing full
  Python/native job passed; Chromium installed and launched, but catalog
  scenario failed at the synthetic route allowlist (unexpected miniapp.test
  request). Order-tracking scenario was skipped after the failure.
- SOURCE FINDING: index.html loads /miniapp/publications.js, absent from
  the synthetic fixture allowlist. Add exactly that asset; bind mocked API
  and static paths to the synthetic HTTPS origin, and restrict Telegram
  script interception to its declared URL. Keep unexpected requests failing.
  No application behavior or existing assertions removed.
- PASS: independent #244 exact head `d152a45`, CI 47152344793:
  4521 tests, 15 subtests, one warning. PDF text-layer issue #207 remains open.
- PENDING: new #243 exact-head browser/full CI. The original log did not
  include the request path, so the identified missing asset is a likely
  cause, not a confirmed sole cause. No real Telegram or device acceptance,
  merge, deployment, activation or price change.

## Integrated qualification — automated Mini App browser gate — 2026-12-03

- BASE: PR #242 exact head `6eec6d20e05a5460522f47b6c77eaa062701a3a8`,
  hosted CI 47139857907 PASS: 4516 tests and 15 subtests, one warning.
- FACT: Verify workflow exercised Python/API and document worker but did not
  invoke the existing optional Chromium browser scenarios.
- CHANGE: add an independent, bounded CI browser job using the existing
  synthetic catalog and order-tracking scripts, Python 3.12 and locked project
  environment. Install Playwright 1.56.0 into runner temporary storage, not
  application dependencies. Keep read-only workflow permissions, synthetic
  configuration, no persisted checkout credentials and no provider calls.
  Existing Python/native verification remains unchanged.
- NOT RUN: exact new head hosted browser and full verification. Direct local
  checkout blocked by GitHub DNS. Browser tooling installation uses network
  on the disposable runner; this is not an offline supply-chain qualification.
- LIMIT: synthetic Telegram/API and Chromium are not real Telegram iOS/Android
  or human visual review. Axe checks, live provider/device acceptance, native
  output review and issue #207 remain separate gates.
- No main merge, production deployment, service activation or pricing change.

## Isolated acceptance stops on uncertain provider cost — 2026-12-04

- FACT: The isolated OpenCode sweep on `9c82c8a` continued after four CV cases
  left uncertain provider holds. Each hold still needs reconciliation.
- CHANGE: After the first case with an uncertain hold, continue provider-free
  cases and count unattempted AI cases as `not_run`. Retain the attempted case
  and its accounting evidence. Finish the existing report and wallet checks.
- SCOPE: Isolated acceptance only. The worker, customer flows, retry limits
  and provider accounting are outside this change. Live retest is pending.

## December integrated qualification candidate — 2026-12-03

- BASE: current draft #223 head `e8946f6923a5d59ff6789dc0d64be5834e2ed5dd`, including separately
  merged #241 (CI 47115929265 PASS). Base combined CI 47138649489 was running.
- IMPORT SOURCES: exact non-roadmap blobs from independently qualified
  drafts, subject to base-tree overlap checks. Preserve each append-only
  roadmap entry once, below this record.

  - #221: `18d9676b1993a347a402b3b874c314c227d578fd`; CI 46819359588 PASS.
  - #230: `54025dfe7e238ce4633857dcad28984be633e2ae`; CI 46955989075 PASS.
  - #231: `cc9b810f179d3bc487d6149a5e472f98f0a020d5`; CI 46993499615 PASS.
  - #232: `acfd363984c87210ce63c8088f4e1c691a26cf56`; CI 46993678807 PASS.
  - #234: `ccbc96df063fa2b9547b21d74044aee4a4a01ff3`; CI 47091105734 PASS.
  - #235: `dc632553ee0ed940ccbeff6fae32c52e5a1184ce`; CI 47091484374 PASS.
  - #237: `1909ebd89d2f7db0cfeb3eb6b3857f6296b79465`; CI 47101864533 PASS.
  - #238: `bcd3a68f419ac5c5c3c779670223ee186320fc9e`; CI 47102857611 PASS.
  - #239: `f2efc21e4c16d9f064e8035a125f86d4de2d15cc`; CI 47105211747 PASS.
  - #240: `58ca7b34d59f74e9ef3624615dfcf297d43888b7`; CI 47115621156 PASS.

- Separate integration snapshot, not a merge to main or original PR branches.
  Individual CI does not establish combined qualification.
- Legacy #214/#212/#211/#210/#209/#208/#205/#191 require reconciliation:
  many files already match or have evolved in the stacked source. Do not
  blindly replay old patches; retain all original PRs for review.
- PENDING: exact integrated CI; actual browser/device/visual acceptance;
  Arabic PDF text-layer issue #207; real provider/model and budget evidence;
  customer intake/delivery qualification for the new internal builders.
  Business documents pilot remains admin-only and disabled by default.
  No production changes, provider selection, customer price changes,
  activation, tag or release authorized.

## Job application kit V1 — literal source-bound documents — 2026-12-03

- BASE: qualified #223 head `9512ca68bf4c0654f30bf7f154bcdee813690533`.
  #237 corrected test code head `60e5bbc` passed CI 47101781760:
  4392 tests, 15 subtests, one warning. Later documentation head CI pending.
  #238 formatting-corrected head under CI; #239 exact Ruff diff applied.
- CHANGE: bounded internal job-application composition using existing
  validated CV inputs, section order, localized headings and native resume
  layout. Return three typed Word plans: literal CV, cover letter using
  explicitly selected career source IDs, and interview preparation prompts
  from supplied role requirements. Preserve source facts and optional
  motivation; never turn requirements into candidate qualifications,
  invent answers or calculate a suitability/ATS score. No translation.
- TESTS: 12 cases for Arabic/English native documents, exact selected
  evidence, omission of missing experience, privacy of contacts in
  companion plans, invalid references, mutated input and language limits.
  New candidate tests NOT_RUN here.
- SCOPE: single-language internal pilot, not a new registered service
  or replacement for existing AI CV formatting. No provider requests,
  new dependencies, price or activation changes. Require exact-head CI,
  actual DOCX/PDF and mobile review, then intake and delivery qualification.
  No merge or deploy; reconcile independent drafts before release.

## Native data analysis formatting correction — 2026-12-03

- CI 47103418801 passed lint but stopped at two formatting differences
  in the numeric and group-label rejection tests. Applied the exact Ruff
  diff without changing assertions or builder logic. Retest pending.

## Native data analysis V1 — explicit grouping and editable workbook — 2026-12-03

- BASE: #223 `9512ca68bf4c0654f30bf7f154bcdee813690533` passed
  CI 47097734091. #237 fixture correction under CI. #238 lint passed,
  stopped at two Ruff formatting differences, corrected separately.
- CHANGE: extend the existing CSV review workbook with an Analysis sheet.
  Explicit exact category/value columns; 1–500 records and up to 12 groups.
  Canonical signed decimals with at most eight integer and three fractional
  digits, summed exactly as integer thousandths. Reject missing/ambiguous
  values and excess groups rather than silently dropping records.
  Keep complete literal Source/Data and existing Review/Columns sheets,
  first-seen grouping order, count and total; use native chart references
  with string category labels so leading-zero identifiers remain labels.
  Calculated totals are a static snapshot, not automatically recalculated.
- TESTS: 22 focused cases for workbook readback, exact arithmetic, negative
  and zero values, literal source safety, chart associations, invalid
  columns/values and group limits. Actual project tests NOT_RUN here.
  Independent openpyxl API smoke confirmed string category references
  and numeric values survive native workbook save/reopen.
- SCOPE: internal builder only, validated CSV records; arbitrary uploaded
  XLSX ingestion, semantic analysis, richer dashboards and public intake
  remain future work. No provider calls, new dependencies, activation,
  price or financial changes. Require exact-head CI and native app review.
  No merge or production deployment.

## Professional catalog formatting correction — 2026-12-03

- FAIL: CI 47102151289 passed lint, stopped at two Ruff formatting differences.
  Both exact diagnostic edits applied. No runtime or assertion changes.
  Corrected head qualification pending.

## Professional business catalog V1 — reports, profiles and price lists — 2026-12-03

- BASE: #223 head `9512ca68bf4c0654f30bf7f154bcdee813690533` passed CI
  47097734091. #237 service pilot failed three lifecycle setup checks
  (4389 passed); corrected test fixture scope separately, retest pending.
- CHANGE: three bounded native Word plans reuse business source validation
  and approved design. Reports keep supplied section order, paragraphs
  and recommendations. Company profiles keep supplied overview, offerings,
  optional credentials and contacts. Grouped price lists retain each
  item, optional description and explicit two-decimal SAR price, including
  zero; no inferred taxes, discounts, totals or claims.
- TESTS: 15 new cases for Arabic/English labels, native document/table
  readback, source immutability, missing optional claims, malformed prices,
  empty groups, mutated source and control-character rejection.
- SCOPE: internal builders only; no new service registration, pricing,
  provider calls, dependencies or public activation. New tests NOT_RUN
  here. Require exact-head CI, visual review, and customer intake/delivery
  qualification. Price lists can support food menus but are not a fully
  designed digital menu or publishing service. No merge or deploy.

## Business document pilot — lifecycle fixture correction — 2026-12-03

- FAIL: hosted CI 47098910088: 4389 passed, 3 failed, 15 subtests passed.
  All three failures occurred in prepare() because prior tests had enabled
  the pilot row. The existing disposable DB fixture is scoped to tests/
  and did not cover app/services/business_documents/test_service.py.
- CHANGE: move all four database lifecycle cases and their existing setup
  to tests/test_business_documents_flow.py; retain the pure contract tests
  and shared synthetic input factory in the plugin. Preserve all original
  assertions, including disabled default, exact capture, zero provider
  usage, unauthorized admission and failure release. No runtime changes.
- PENDING: corrected exact-head hosted CI. No activation, merge or deploy.

## Business documents — administrative service pilot V1 — 2026-12-03

- PASS: #236 head `44e6168`, [CI 47094849214](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/47094849214),
  4375 tests, 15 subtests, one warning. Separately merged into draft #223 at
  `9512ca68bf4c0654f30bf7f154bcdee813690533`, identical tree confirmed.
  Combined CI 47097734091 was in progress. Main unchanged.
- CHANGE: register one administrative-only, default-disabled pilot with
  quotation/proposal choice and conditional localized intake. Reuse existing
  native business plans and paired Word/PDF delivery, including prepared
  preview behavior and existing cleanup/capture mechanisms. Validate the
  input contract and parse source records before reservation and execution.
  Preserve explicit dates, terms and source facts; no AI or invented taxes.
  Test-credit seed price SAR 3.00 is provisional and not a commercial
  price or a Stars price. Existing DB-owned prices/enabled flags unchanged.
- TESTS: add 17 cases for registry audience/default, malformed inputs,
  CRLF and exact zero price, native pair delivery for both document types,
  single capture, zero provider holds/usage, failure release and non-admin
  or invalid request rejection before reservation. New tests NOT_RUN here.
- PENDING: exact-head CI and real Telegram/visual/Arabic PDF acceptance.
  Pilot remains excluded from public portfolio and bulk public activation;
  require explicit owner approval before any activation or public promotion.
  No change to existing public services, billing, provider configuration
  or dependencies. No merge or production deployment.
  #230/#231/#232/#234/#235 remain to reconcile in integrated qualification.

## Mini App V2 — catalog discovery and accessible controls — 2026-12-03

- PASS: combined #223 head `7b858d858bd63ca13bbd9ad901aac8fbd9867c36`
  completed [CI 47086607081](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/47086607081):
  4350 tests, 15 subtests, one warning. Main unchanged.
- #234 failed CI 47087217593 at one Ruff formatting diagnostic; exact
  formatting corrected separately at `ccbc96d`. pytest was not run on
  the rejected head; corrected head CI remains required.
- CHANGE: compact category browsing, 16px search input and 44px clear/filter
  touch targets; localized in-memory availability filter and live result
  counts. Keep paused services discoverable by default; partial direct-mode
  availability stays visible. Search group labels in both languages,
  independently of current UI language. Clear private catalog query,
  category/filter and scroll on authorization loss.
- TESTS: extend existing synthetic browser scenario for mixed availability,
  focus restoration, language switch, unchanged request counts and
  authorization reset. Keep existing navigation, payment and unsafe-link
  checks. No hard-coded service slugs, local persistence or new APIs.
- PENDING: actual browser/RTL/light-dark/accessibility and exact-head CI
  qualification. The browser script is optional in existing CI; a Python
  CI pass alone does not establish browser acceptance. No changes to
  payment, authentication enforcement, service activation or prices.
  No new dependencies, merge or production deployment in this round.
  Reconcile pending #230/#231/#232/#234 before combined release.

## Native document quality V1 — parallel PDF/OCR/image improvement — 2026-12-03

- PASS: #233 head `2fbf9ed` completed [CI 47026044668](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/47026044668).
  Full pytest: 4350 passed, 15 subtests passed, 1 warning. Separately merged
  into #223 at `7b858d858bd63ca13bbd9ad901aac8fbd9867c36`; compare confirms
  identical files. Exact combined CI 47086607081 was in progress. Main unchanged.
- PDF: measure native text wrapping against SimpleDocTemplate frame content
  width, including its two six-point internal paddings, for all text roles.
  Keep existing shaping, protected tokens and source content. This is not
  a solution to the Arabic PDF text layer issue #207.
- OCR: reject a noncontiguous reappearance of a TSV line identifier instead
  of silently emitting separated fragments as duplicate lines. Retain engine
  ordering, confidence thresholds, size limits and existing review/fallback.
- IMAGE: reuse one validated pixel source for contrast and sharpen candidates
  in a single native preparation call; keep public builder compatibility,
  output bytes, evidence order, original source delivery and AI review policy.
  Calculate validation luminance extrema from one conversion.
- TESTS: five focused regression cases for actual PDF wrap width, OCR line
  integrity, and equivalence of both enhancement candidates with one source
  decode. Adapt cached-delivery regression to guard the new builder binding.
- PENDING: new candidate tests NOT_RUN here; exact-head CI, native OCR and
  PDF rendering regression, representative visual/device/provider acceptance.
  No new dependencies, model calls, price, contract or activation changes.
  No merge or production deployment. Reconcile pending #230/#231/#232.

## Presentation model comparison V1 — archived synthetic trials — 2026-12-03

- BASE: independent qualified #223 tree `b5c143d5ca0d7fe47dfa6fcef741ea4f5dcf727e`.
  #230 passed CI and remains draft. #231 stopped at Ruff formatting;
  exact reported formatting corrected separately on its own branch.
- CHANGE: compare two complete archived trial batches on presentation-v1
  synthetic cases using the existing source-bound fixture evaluator.
  Require distinct configuration fingerprint labels, exact case coverage,
  positive finite Decimal reported costs, a per-case budget and at most
  five reported provider calls per case. Recommend further review only if
  both batches pass every fixture and budget and the alternative costs less.
- TESTS: add 19 cases covering cheaper accurate and inaccurate candidates,
  case completeness, per-case budget, invalid usage, identity and redacted
  reports. No external calls, dependencies, payment or runtime changes.
- LIMITATIONS: archive fingerprints and usage are caller-reported, not
  authenticated telemetry. This exact-reference dataset is small and not
  a general semantic judge. Always report production_qualified=false,
  usage_evidence_verified=false, semantic/visual review NOT_RUN.
  No new routing permission or actual savings claimed.
- PENDING: new candidate tests NOT_RUN here; exact-head CI, reconcile
  #230/#231 and benchmark scope, then operator-approved isolated live
  trials with verified usage and expanded representative source cases.
  No merge, production deployment or model selection changes.

## Model routing V1 — formatting correction — 2026-12-03

- FAIL: hosted CI 46984701585 passed lint and dependency installation, but
  Ruff format rejected one parameterized test decorator. pytest was skipped.
- CHANGE: apply the exact hosted formatting diff, without changing test
  assertions, route policy, configuration or cost accounting.
- PENDING: exact corrected head CI. No runtime integration or merge.
  Independent fixture comparison can be developed on the qualified #223 base.

## Multi-model routing V1 — offline qualified route comparison — 2026-12-03

- PASS: #230 head `54025df` completed [hosted CI 46955989075](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46955989075).
  Full pytest: 4354 passed, 15 subtests passed, 1 warning. #230 remains a
  separate draft. Base #223 `b5c143d5ca0d7fe47dfa6fcef741ea4f5dcf727e`
  passed hosted CI 46955331468; main remains `ab0defd`.
- FACT: the existing gateway uses one provider instance for generation,
  review and repair, with per-call upper-bound reservations, usage settlement
  and uncertain exposure tracking. Do not replace or bypass that lifecycle.
- CHANGE: independent offline comparison of trusted, explicitly qualified
  route profiles using each adapter's existing local upper_bound calculation.
  Consider at most eight alternatives, only for initial text generation and
  an exact versioned task within its reviewed UTF-8 request envelope. Keep
  baseline for images, translation, repair, review, ties or no saving.
  Reject invalid bounds and ambiguous profile identities before selection.
  Return profile identifiers and Decimal bound differences, not source data.
- TESTS: add 23 cases for qualification, request identity, pinned operations,
  deterministic ties, Unicode payload limits, invalid estimates and no
  provider execution. No external dependency or new live provider call.
- LIMITATIONS: profiles require trusted qualification evidence for the
  actual model/configuration and workload. Byte envelope is not a context
  guarantee. Reservation-bound differences are not measured invoice savings.
  This module is not connected to runtime, budget accounting, configuration
  or service delivery; existing model selection is unchanged. No actual
  cheaper-model performance or independent reviewer quality proven.
- NEXT: exact-head CI, reconcile independent #230, qualify actual profiles
  on synthetic Arabic/English fixtures with explicit provider/cost approval,
  then review bounded gateway integration without relaxing existing limits.
  New candidate tests NOT RUN here. No merge, deployment or production changes.

## Visual Quality V1 — bounded synthetic presentation probe — 2026-12-02

- PASS: #229 head `5f06928` completed [hosted CI 46951356103](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46951356103).
  Full pytest: 4339 passed, 15 subtests passed, 1 warning. #229 was merged
  separately into draft #223 at `b5c143d5ca0d7fe47dfa6fcef741ea4f5dcf727e`;
  compare confirms identical files. Exact merge CI 46955331468 was in progress.
  main remains `ab0defd`.
- CHANGE: add diagnostic geometry checks for builder-owned PPTX bounds and
  content rectangle overlap (intentional card accents excluded from overlap).
  Add PDF page count, landscape ratio and near-uniform raster checks for
  at most six pages, reusing the existing bounded PDF preview subprocess.
  No external tools, dependencies, additional model calls or runtime hooks.
- PROBE: `uv run python -m app.ops.presentation_visual_probe` builds a fixed
  four-slide Arabic/English synthetic deck across three approved themes;
  checks native source retention and chart geometry; exports the default
  deck with the existing LibreOffice renderer and rasterizes each PDF page.
  Reports counts and issue codes, no customer text or persistent artifacts.
- TESTS: add 15 cases covering three themes, known rectangle faults, uniform
  and varied raster images, page count/aspect/budget, and actual paired export.
- LIMITATIONS: native bounds do not prove glyph fit; raster variation does
  not prove visual fidelity. Human review, PDF text-layer review (#207),
  chart PDF export, nondefault-theme PDF export, device and provider review
  are NOT_RUN. This is a diagnostic pilot, not a customer delivery gate.
- NOT RUN: new candidate tests here. Require exact-head CI and actual visual
  acceptance before service integration or release. No merge, deployment,
  pricing, service activation or provider changes in this round.

## AI Skills & Professional Services Platform V2 — 2026-12-02

- DECISION: Owner approved the strategic direction: specialized reusable skills,
  bounded multi-model routing, professional design, post-render quality and
  high-value services. Retain existing platform and payment architecture.
  See [architecture decision](../docs/AI_SKILLS_PLATFORM_V2.md).
- FACT: main is `ab0defd`; stacked draft PRs #216–#220 remain unmerged.
  Exact-head hosted checks for #220 (`7a69aad`) passed; its PR reports
  4,257 local tests and 15 subtests. Isolated live-provider/device acceptance
  and Arabic PDF copy/search issue #207 remain outstanding. #218 includes #214;
  reconcile older drafts by diff rather than duplicate application.
- PLAN 1: Close the current stack, resolve remaining quality defects, verify
  actual source-bound provider/native/device acceptance, then seek merge/release
  approval separately. Do not claim production qualification from CI alone.
- PLAN 2: Establish synthetic baseline evaluations and the smallest typed skill
  registry/workflow with a PowerPoint planning pilot. Preserve current gateway,
  single-repair policy and all resource, financial and security gates.
- PLAN 3: Add measured multi-model capability routing, budgeted independent review
  and reusable design/layout components; compare baseline and candidate outputs.
- PLAN 4: Improve PowerPoint, then Word/Excel and data analysis, with editable
  charts, Arabic typography and render-based checks. Benchmark OCR/document
  engines (PaddleOCR, Docling) in isolation before dependency adoption.
- PLAN 5: Qualify premium service bundles, then Mini App request routing, samples
  and previews, and complete commercial acceptance. No new service activation,
  price, payment, provider or production changes in this design round.
- NOT RUN: runtime tests, live AI, VPS deployment and device acceptance for this
  documentation-only decision. Existing AGENTS.md remains binding; no autonomous
  agent loops or unrestricted tools. Implementation proceeds in bounded PRs.
 
## Training kit V1 — native role-separated learning materials — 2026-12-03

- BASE: qualified #223 head `9512ca68bf4c0654f30bf7f154bcdee813690533`.
  #237 exact corrected head passed CI 47101864533; #238 exact corrected
  head passed CI 47102857611. #239 exact corrected head passed CI
  47105211747: 4397 tests, 15 subtests, one warning.
  #240 stopped at one Ruff formatting difference; corrected at
  `58ca7b34d59f74e9ef3624615dfcf297d43888b7`, CI 47115621156 pending.
- CHANGE: internal typed training kit composes editable trainer guide,
  learner guide and PowerPoint plan from explicitly supplied audience,
  objectives, lesson points, exercises and optional assessments.
  Bound lessons and assessment counts, source size and slide text.
  Dedicated answer and trainer-note fields render only in trainer guide;
  learner receives exercises and questions, and deck receives objectives
  and lesson points. No generated answers, inferred content or translation.
  This is role-specific composition, not a security classification of
  arbitrary text copied by the caller into public fields.
- TESTS: 13 targeted cases for native DOCX/PPTX readback, source fidelity,
  lesson order, separation of dedicated trainer-only fields, missing
  assessments, malformed and mutated inputs. New tests NOT_RUN here.
- SCOPE: internal plans only; no registered service, provider requests,
  dependencies, prices, activation or production changes. Require CI,
  native layout review and safe separate delivery before service promotion.
- NEXT: prioritize reconciliation of independently qualified branches
  and shared roadmap entries; combined release-candidate verification
  before further expansion. No merge or deployment in this round.

## Business documents V1 — quotation and proposal foundation — 2026-12-03

- PASS: corrected #234 head `ccbc96d`, hosted CI 47091105734:
  4355 tests and 15 subtests passed, one warning. Mini App #235 head
  `dc63255` hosted CI 47091484374 also passed; actual browser acceptance
  is still required. Both are independent drafts, not deployed.
- BASE: qualified #223 head `7b858d858bd63ca13bbd9ad901aac8fbd9867c36`.
- CHANGE: typed Arabic/English quotation and business proposal plans
  reuse the existing native Word renderer and professional table design.
  Quotation retains supplied parties, reference, issue date, optional
  validity and terms. Explicit quantities and two-decimal SAR strings;
  integer halala multiplication/addition, no automatic tax or fees.
  Document explicitly distinguishes a quotation from a tax invoice.
  Proposal renders supplied objective, deliverables, optional exclusions,
  schedule and terms without inventing commitments. Both revalidate
  inputs before planning and preserve native editable document structure.
- TESTS: add 25 targeted cases for native DOCX source and row fidelity,
  exact totals, strict quantities/prices/dates, missing or unsupported
  inputs and optional sections. Tests NOT_RUN here. Require exact-head CI
  and real DOCX/PDF visual and mobile review.
- SCOPE: builder foundation only, not registered or enabled services.
  No fabricated tax/legal claims, invoice compliance promises, AI calls,
  new dependencies, prices or financial policy changes.
  Next: reviewed customer input contract, default-disabled plugin,
  delivery/credit failure tests and portfolio qualification. Reconcile
  pending #230/#231/#232/#234/#235 and roadmap entries before integration.
  No merge or production deployment.

## Office professional tables V1 — parallel Word/Excel improvement — 2026-12-03

- PASS: #230 visual probe 46955989075, #231 corrected routing 46993499615,
  #232 archived model comparison 46993678807. #232 full pytest: 4358
  passed, 15 subtests passed, 1 warning. All remain independent drafts;
  base #223 is `b5c143d5ca0d7fe47dfa6fcef741ea4f5dcf727e`.
  Main unchanged; reconcile the independent roadmap entries at integration.
- WORD: reuse the existing reviewed palettes for explicitly designed standard
  documents: modern/evergreen, classic/executive, editorial/editorial.
  Use contrast-tested header fill/text and alternating body shading.
  Set native 10pt complex-script size and header weight in all Word tables.
  Retain neutral default colors, existing widths, RTL, repeated headers,
  editable rows, native source strings and current resume design behavior.
- EXCEL: estimate the visible representation of supported native numeric,
  percent, date and Boolean formats for width and row-height measurement.
  Include thousands separators, percent conversion and scientific display
  rather than measuring raw values alone. Keep stored values, types, formulas
  policy, filters, source evidence and existing width/height limits unchanged.
- TESTS: add 11 targeted cases for themes and both Word rendering paths,
  neutral default, native complex-script properties, formatted Excel widths
  and preserved data/types. Actual new candidate tests and visual/device
  review NOT_RUN here; no new provider call or dependency.
- PENDING: exact-head CI, combined integration and real output review.
  No price, service contract, activation, main merge or production deployment.
  Actual alternative-model qualification remains separately gated.

## Presentation Design Skill V1 — bounded native orchestration — 2026-12-02

- PASS: combined #223 head `dad9793acefad28918170f674638cc0662ede8eb`
  completed [hosted CI 46940628164](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46940628164).
  Full pytest: 4325 passed, 15 subtests passed, 1 warning; lint, format,
  migrations, Compose and document worker qualification also passed.
  Operator's isolated QA reported 84 passed and 25 database setup errors
  (connection to intentionally closed port 1), reference baseline PASS.
  Hosted disposable database run resolves that qualification gap.
- CHANGE: register presentation.design as a bounded internal skill that
  validates a typed Deck, maps an explicit trusted purpose to an approved
  theme, reports measured layout kinds and builds the complete native deck.
  An optional explicit slide/column selection can produce one independent
  editable chart preview without removing any source table or adding slides
  to the delivered deck. Reject invalid purpose, index, columns and records
  before rendering. No AI call, automatic intent inference or new dependency.
- TESTS: add 14 checks for closed registry, purpose mapping, source preservation,
  native layout, explicit chart association and invalid input rejection.
  Update the existing exact registry membership assertion for the new skill.
- NOT RUN: new candidate tests and actual visual/device/provider review.
  This pilot is not wired to customer services, renderer delivery or payment
  paths; it does not change the V9 contract. Main unchanged. Require exact-head
  CI, actual chart/PDF review and #207 gates before release.

## Combined presentation qualification — operator formatting follow-up — 2026-12-02

- FACT (operator-reported): isolated candidate `63eae01` fetched, Python
  3.12.3 locked environment installed 77 packages and Ruff lint passed.
  Ruff format rejected one assertion wrapping in
  tests/test_pptx_native_charts_unit.py (709 other files already formatted).
  The command stopped before pytest and the evaluation baseline.
- CHANGE: apply exactly the reported formatting diff; no assertion or
  runtime logic changes. Reuse the isolated checkout and locked environment
  after verifying the new head, unchanged dependency files and clean source.
- PENDING: corrected candidate lint, format, combined tests and reference
  baseline. Full CI and actual PDF/device/provider qualification remain gates.
  No service activation, merge or deployment authorized.

## Combined presentation qualification — 2026-12-02

- FACT: #226 and #227 were separately merged into draft #223, now at
  `bf85003a8c089d337188b7bcbaf0674abd0ee79a`. main remains `ab0defd`.
- FAIL: hosted #226 verification [46937285986](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46937285986):
  locked install and lint passed; format rejected one CardFrame call in
  app/builders/pptx_layout.py. pytest and subsequent checks were skipped.
- CHANGE: apply exactly the diagnostic formatting on a separate repair branch.
  No logic, tests, workflow, dependency, pricing or production changes.
- LOCAL API SMOKE: Python 3.13.5 / python-pptx 1.0.2 serialized and reopened
  a synthetic horizontal chart with reversed category axis, 0.00 data-label
  format, native fill and two embedded workbook rows; text IDs 00123/00017
  and amounts 125.50/28.75 retained their associations and workbook formats.
  This is an API prototype only, not execution of repository tests.
- PENDING: isolated Python 3.12 QA of exact corrected combined candidate,
  including prior presentation checks, new layout and chart tests, native
  reference evaluation, Ruff lint and formatting. Full hosted CI, actual
  PDF/Office/device qualification, provider review and #207 remain required.
  Do not integrate chart preview into service or extend the dependency stack
  before these targeted checks pass. No merge or deployment in this round.

## Presentation Layout V1 — shared geometry and five-card layout — 2026-12-02

- FACT (operator-reported): isolated checkout of combined #223 head
  `e708679ed5ddd5c3103f4521635b5bfc951e1fb2` passed locked Python 3.12
  installation (77 packages), Ruff lint/format (707 files), 34 targeted
  design/skill/evaluation tests, all three native reference cases and source
  integrity. No production changes or live AI. Hosted CI remains absent;
  full suite, provider, semantic, PDF visual and device reviews NOT_RUN.
- CHANGE: use one card geometry source for native rendering and text
  measurement; account for the actual 0.28-inch horizontal inset and bold
  agenda text. Add a five-point arrangement with two paired rows and a
  full-width fifth card. Preserve RTL order, existing protected-value fallback,
  font minima and source text. No new AI call, customer option or dependency.
- TESTS: add 18 parameterized checks for nonoverlap, bounds, mirrored five-card
  ordering, native editability, protected-value fallback and unknown layouts.
  Existing source-bound and readability checks are unchanged.
- NOT RUN: new candidate tests locally; direct Git DNS unavailable. Isolated
  targeted QA of the prior candidate supports development, not release approval.
  Require full qualification, including #207 and actual rendering, before merge
  to main or deployment. No pricing, provider or production changes.

## Professional Design V1 — CI scheduling follow-up — 2026-12-02

- FACT: #225 is open, draft and mergeable, at `44bb596`; main remains
  `ab0defd`. No Actions run, check run or commit status exists for that
  candidate. Combined commit status is pending with zero statuses. The cause
  of the missing scheduling event is UNKNOWN, not a test failure.
- FACT: current Verify workflow runs on pull_request and pushes to main/master;
  no manual workflow_dispatch trigger. Direct local Git still fails DNS
  resolution; local Python is 3.13.5, outside the pinned 3.12 runtime.
- CHANGE: record this evidence only, on the existing draft, generating a new
  head/synchronize event for normal CI. No changes to workflow permissions,
  test assertions, runtime code, service activation or payment policy.
- PENDING: confirm an actual exact-head run and result. Do not merge or start
  dependent layout/chart implementation until this design candidate is qualified.
  If CI is not scheduled, diagnose repository Actions settings/events through
  authorized access. Provider, device and #207 gates remain open.

## Native Charts V1 — source-selected editable bar chart pilot — 2026-12-02

- FACT: #226 was merged separately into #223 at `a32d74e`, with identical
  files to its head `dc8f492`. No exact-head CI or new layout QA evidence
  yet. #225 hosted verification 46935915817 was observed in progress.
- SCOPE: develop independent chart preview on previously targeted-QA-passing
  `e708679`, without depending on unqualified layout changes. The current
  #223 base is ahead; reconcile and verify the combined tree before integration.
- CHANGE: select two explicitly named columns from a typed source table.
  Render one native horizontal bar chart, using a reviewed theme, exact category
  order and an embedded editable spreadsheet. Keep leading-zero categories as
  text and use a uniform decimal display format. Reject ambiguous numeric
  values, unsafe labels, duplicates, unknown columns and all-zero series.
  No automatic selection, aggregation, fabricated data, unit conversion,
  customer-facing options or changes to current service/render paths.
- TESTS: add 21 focused cases for native chart cache, workbook associations and
  number formats, unsafe labels, invalid values and explicit selection.
  LOCAL SMOKE: python-pptx 1.0.2 under Python 3.13 independently serialized
  a two-record bar chart with text identifiers and decimal amount formats;
  reopened workbook preserved both associations. This was an API prototype,
  not an execution of the new repository module or test suite.
- NOT RUN: candidate repository tests, PDF and device rendering. Retain full
  qualification and #207 gates. No new dependencies, live AI, production changes
  or merge authorization. Next: qualify layouts and charts together, then
  consider explicit chart intent and service integration.

## Professional Design V1 — closed presentation theme palettes — 2026-12-02

- PASS: corrected #224 head `3a0fcf5` passed hosted verification 46907441059.
  FACT: #224 was merged into #223's branch at `755cb5c` by a separate
  repository action; compare shows identical files to the passing head.
  main remains `ab0defd`. No separate exact merge-commit CI run was found.
- CHANGE: centralize immutable presentation color tokens; add evergreen
  (existing default), executive and editorial presets. Native PPTX builder
  accepts only registered names from trusted callers; preserve default colors,
  current font/layout/RTL/source fidelity and service input/output contracts.
  No new model choice, automatic theme selection or customer-facing settings.
- CHECK: independent arithmetic for nine text/background pairs per palette
  yielded minimum contrast ratios 5.53, 5.94 and 6.31 respectively.
  Add regression tests for contrast, serialized palette application, native
  table associations, editable content and isolation between builds.
- NOT RUN: new repository tests and native/visual theme qualification locally
  (direct Git DNS blocked and Python 3.13 differs from project 3.12).
  Hosted CI, real PDF/Office rendering and human review still required.
  See docs/PRESENTATION_DESIGN.md. No provider calls, price, service activation,
  new dependencies, main merge or production changes in this round.
- NEXT: layout components and source-bound native charts, then design skill
  and visual review. #207 and isolated live-provider/device gates stay open.

## AI Evaluation V1 — hosted formatting correction — 2026-12-02

- FAIL: hosted run [46904379669](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46904379669)
  at `d44714a`. Dependency installation and Ruff lint passed. Ruff format
  rejected one list comprehension in app/evaluations/presentation.py; pytest
  and subsequent qualification steps did not run.
- CHANGE: apply exactly the two-line comprehension wrapping printed by the
  hosted Ruff diagnostic. No evaluation logic, test assertions, dependencies,
  workflow or service changes. Direct Git connectivity remains DNS-blocked
  locally; a local python-pptx row-iteration smoke check passed, not the suite.
- PENDING: exact-head hosted CI and reference baseline. Do not start a
  dependent design implementation until the evaluation candidate is qualified.
  No merge, provider calls or production changes.

## AI Evaluation V1 — synthetic presentation baseline — 2026-12-02

- PASS: #223 exact head `7803140` passed hosted verification 46887105222.
  Stack remains draft; no production activation or live provider/device acceptance.
- CHANGE: add offline presentation reference dataset and evaluation module with
  Arabic payment restrictions, English record/quantity association and mixed
  language untrusted instruction cases. Validate with existing source-bound
  schema, count exact fixture records/rows and reject additions and omissions.
  Reopen native PPTX bytes to verify text and table associations independently
  of the plan. Record provider, semantic, PDF visual and device review as NOT_RUN.
- CHANGE: add positive and adverse regression checks including missing negation,
  swapped quantities, invented identifier, instruction copying, unsupported
  unnumbered facts and corrupted native table associations.
- RUN: `uv run python -m app.evaluations.presentation` on a qualified environment;
  see docs/PRESENTATION_EVALUATIONS.md. The literal fixture oracle is deliberately
  narrow; no general semantic grading or calibrated commercial score yet.
- NOT RUN: new repository tests and reference baseline locally (direct Git clone
  remains DNS-blocked; local Python is 3.13 vs project 3.12). Hosted candidate
  verification required. No AI calls, pricing, database, payment, service
  activation, production or new dependencies. Next: measured model/visual
  evaluation and typed design planning, retaining #207 and release gates.

## AI Skills V1 — source-bound presentation planning pilot — 2026-12-02

- FACT: #221 architecture decision and #222 diagnostic passed hosted verification
  (46819359588 and 46872245446). Both are still drafts. #207, actual worker text
  probe, real-provider and target-device acceptance remain open; no release.
- CHANGE: isolate a first reviewed, versioned `presentation.plan` skill under
  app/skills and an explicit read-only registry. V9 PowerPoint invokes the skill
  for the existing source-bound planning and continuation validation. Keep
  the exact prompt/source envelope, one job-scoped gateway invocation for
  generation, zero on confirmation, existing validators and render/delivery
  path. Gateway still controls review/repair/accounting; no new tools, provider
  configuration, dependencies, runtime discovery or autonomous agent loops.
- CHANGE: extend network-client architecture checks to the skills package; add
  focused tests for registry immutability, request equivalence, resume without
  AI, null/forged continuation and invented source value rejection.
- SCOPE: behavior-preserving extraction, not a proven visual or AI quality
  improvement. Stack on exact #222 head `8e2405d` to reuse V9 integration; the
  independent #221 roadmap additions must be reconciled on integration.
- NOT RUN: local full repository tests (direct Git DNS unavailable), hosted
  candidate verification, isolated provider acceptance and device checks.
  Existing service version, prices, enabled flags, data/payment boundaries,
  provider call limits and production remain unchanged. Next: baseline
  evaluations and typed design planning before adding new model capabilities.

## CV import and draft correction — 2026-12-05

- Recognize standalone section headings with either colon style and
  optional spaces. Keep lines that carry career information.
- Reject an imported name selection that contains a phone number, email
  address or URL, or has no letters. Keep the existing classification
  repair allowance and record a fixed, content-free diagnostic code.
- Let Mini App users edit a draft after a confirmation conflict even
  when its response body has no readable JSON error detail.

## Early size check for imported two-column CVs — 2026-12-05

- Reject imported CV sources that exceed the one-page bilingual split
  limits even after accounting for the candidate's name.
- Check pasted text at intake and PDF text after extraction. Give the
  customer the separate-pages option before any provider classification call.
- Use the same guidance for the creation form and show it in Mini App
  confirmation, where the user can edit the draft before a credit hold.
- Keep the final render check for drafts that pass the input limits.

## Numeric fidelity in the imported CV PDF companion — 2026-12-05

- The approved Word checker detected numeric changes, while the companion
  PDF still accepted a missing weekly quantity when the credential survived.
- Apply the same exact token check to both delivered formats for the imported
  English CV fixture. Keep the existing acceptance case and provider call budget.
- Arabic PDF copy and search fidelity remains tracked in #207.

## Numeric fidelity in imported CV acceptance — 2026-12-05

- The CV edit fixture contains the weekly quantity `17` and the credential
  `00017`. The previous readback checked only the credential and dates.
- Compare exact numeric token counts in the editable Word deliverable.
  Detect quantities that are missing, changed or duplicated. Keep the same
  acceptance case and provider call budget.

## Arabic text fidelity in CV PDF import — 2026-12-04

- A synthetic CV with a portrait and nested Arabic replacement text sent
  fallback glyph text to the CV classifier. PDF-to-Word already rejects
  this marked diacritic encoding before calling the provider.
- Reuse the bounded inspection for CV import and scan past images to find
  affected spans. Text-selectable CVs with a portrait still import, and
  affected users receive the existing option to paste the CV text. Keep
  unreadable CV inputs out of service outage counts.
- Issue #207 remains open for faithful Arabic PDF copy, search and extraction.

## Arabic PDF text-layer diagnostic — 2026-12-02

- FACT: #221 V2 architecture documentation and stacked #216–#220 passed hosted
  CI; all remain unmerged. #207 and live-provider/device qualification remain open.
- REPRODUCED independently: a synthetic four-paragraph RTL DOCX with diacritics,
  negation, amount, deadline, bracketed reference and contact was exported locally
  with LibreOffice 25.2.3.2 using DejaVu Sans, Noto Naskh Arabic and Noto Sans
  Arabic. Default, tagged and PDF/UA exports (nine combinations) all retained
  text-layer defects in pypdf and Poppler 25.06.0. This was a simplified DOCX
  fixture, not the actual platform worker; no visual qualification is inferred.
- CHANGE: add operator-only `python -m app.ops.pdf_text_probe` using the actual
  typed Word/PDF renderer and both pypdf and platform visitor extraction. Check
  whole synthetic records exactly once in source order, allowing only canonical
  Unicode normalization and whitespace wrapping. English control and Arabic
  mixed cases; nonzero exit if either reader fails. No customer data, AI, DB,
  provider calls or persistent artifacts. Pure diagnostic regression tests
  cover missing negation, duplicates, order, diacritics and protected values.
- NOT RUN: full repository and worker probe locally (Git clone DNS blocked);
  exact-head hosted tests and qualified-worker probe required. Diagnostic is
  not a text-layer repair or a release gate waiver. Existing PDF conversion
  restrictions, pricing, activation, financial and production policy unchanged.

## Saudi riyal amounts in Arabic PDFs — 2026-12-02

- REPRODUCED: Arabic PDF rendering placed `SAR` before an amount and could put its minus sign after the digits.
- CHANGE: Keep signed, grouped and decimal SAR amounts left-to-right and wrap the value and currency together. Apply the same rule to titles, headings, paragraphs and bullets.
- PASS locally: 59 targeted regression tests. Compared rendered before/after samples containing `125.50 SAR`, `-1,250.75 SAR`, `0 SAR`, an ISO date and leading-zero identifiers.
- OPEN: Copy/search fidelity for Arabic meeting minutes remains tracked in #207. A fixture-specific replacement-text experiment recovered four notes in PDFium but left extra zero-width characters and did not recover the notes in pypdf. This round changes the PDF builder's visible amount order only.

## PDF text from printable forms — 2026-12-02

- REPRODUCED: pypdf visitor callbacks record text from a printable Form XObject, then append the same text when the parent receives the form result. Nested and repeated placements could send inflated record and amount counts into PDF-to-Word, CV import and PDF-table source checks.
- CHANGE: Discard an exact callback echo only within one drawing. Keep real repetitions, preserve RTL normalization, and enforce the existing source character limit after removing echoes. A bounded intermediate buffer covers the possible echo and keeps an over-limit error from being swallowed by a recursive visitor.
- PASS locally: 263 targeted PDF-to-Word, Excel table, CV, native Word/PDF and governance tests. The nested-form example produced an editable Word file with one copy of each printed line.
- PASS locally: Replayed the generated, marked-Arabic minutes PDF from #207 through the actual order and worker path. It returned the documented error, released the reserved test credit and made no provider call. Arabic copy/search remains an open PDF text-layer issue.

## Portfolio qualification candidate — 2026-12-02

- FACT: Main baseline `ab0defd`. Foundation #216 at `c505343`, paired delivery #217 at `a852594`, and Excel/PDF table follow-up #214 at `40f25e3` each passed their hosted verification, including document-worker qualification. The new #217 head `f7cc789` adds a real one-slide Impress readiness check and keeps the previous office and preview gates. Track its [exact-head run](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46767196373).
- CHANGE: The combined candidate includes #214, protects dates and contacts at Source cell boundaries, and adds an editable CSV column coverage chart with no provider dependency. Reviewers can compare the chart to the existing typed profile counts.
- CHANGE: Add bounded local OCR padding for tightly cropped light pages with ink at the edge, compact the JSON envelopes sent to the AI provider, and rank bilingual Mini App search by title relevance. Extend the existing QR service with a single PNG or a numbered PNG ZIP while retaining printable PDF as the default. Prices, payment policy and activation settings remain under the existing controls.
- PASS locally: 11 provider-free acceptance cases across nine services. Zero provider calls, active orders and reserved credit after the run. Seven-page Arabic PowerPoint/PDF pair from a fixed validated plan passed exact token checks and local visual review. OCR recovered the leading zeros and amounts in both tightly cropped regression samples. Chromium passed bilingual search, category filtering and width checks at 390 px and 1280 px with synthetic Telegram data.
- OPEN: #207 Arabic copy/search remains reproducible in a synthetic Word/PDF minutes pair. The editable Word retains the source notes. Full hosted verification of this integration, isolated live provider acceptance, and real Telegram/Microsoft Office viewer checks are release gates. Keep this candidate in draft pending those results and owner authorization.

## PowerPoint v9 paired delivery — 2026-12-01

- PASS: Foundation PR #216 revision `c505343` completed hosted verification [46713384189](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46713384189): 4,224 tests, 15 subtests, lint, migration drift, Compose and a source-bound non-root worker export without network access.
- CHANGE (stacked draft): Deliver editable `result.pptx` and `result.pdf` together from one validated deck; use the job-scoped native renderer and existing office-export requirement. No new AI stage, price change, database migration or enablement change.
- CHANGE: Advance the result contract to v9. Preserve cached single-file historical results via generic delivery recovery; old unprepared orders follow the existing version-mismatch settlement policy. Add coverage for paired retry bytes, failure cleanup and historical replay.
- CHANGE: Require both files and exact seven-page PDF in existing live acceptance. Check literal identifiers, amounts, dates and contact in the PDF; the full Arabic restriction remains required in the editable deck and in separate visual/semantic review of every companion page. PDF logical extraction alone is not proof of Arabic visual fidelity.
- FAIL on `b49a18e` (workflow [46718949383](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/46718949383)): 4,229 passed, 3 failed, 15 subtests passed; lint and format passed. Three successful-generation cases in two older test modules lacked the newly required injected presentation renderer. Correct their test runtimes and require the paired artifact contract while retaining source fidelity and settlement assertions. No production logic or guard relaxed.
- NOT RUN: Corrected exact-head verification, live provider acceptance, device review, deployment. Existing office-export capability probe does not independently detect Impress; qualify the exact document-worker image before rollout.

## PowerPoint companion PDF renderer foundation — 2026-12-01

- FACT: PR #213 records a non-passing Telegram/iOS preview of the editable PPTX; the PDF exported from that same presentation displayed the affected slides without the observed dark rectangles. Native PowerPoint remains a separate viewer qualification.
- CHANGE (draft): Add a typed deck-to-PPTX/PDF native renderer using the shared worker slot, private profile, bounded launcher, fixed Impress export filter and exact slide/page count gate. Install Impress in the document-worker target only; retain existing Writer behavior.
- CHANGE: Exercise real 1/7/30-slide exports, exact per-page source markers, editable table and RTL date checks, invalid uploads, incorrect page count, timeout cleanup, and a network-disabled non-root worker export in hosted verification.
- PASS on `18d6c9b` (PR #216 workflow 46677848826): 4,224 tests and 15 subtests, lint/format, migration drift, Compose validation and document-worker image build with Impress. Source-bound worker verification passed before the final inline qualification script failed to compile.
- FAIL: The inline worker qualification had a top-level await outside the async function. Replace only that call with asyncio.run; preserve the same native assertions and all existing checks. Require exact-head hosted rerun before accepting the foundation.
- NOT RUN: Completed non-root worker qualification on the correction, production deployment and real Telegram/mobile/PowerPoint acceptance. Local synthetic feasibility evidence is not qualification of the actual builder.
- SCOPE: No service runtime wiring, artifact contract/version, prices, enabled flags, payment policy, provider calls, migration, merge or deployment. A later reviewed slice must integrate paired delivery, compatibility, caching, financial settlement and service acceptance.


## Smart Excel source reading order — 2026-11-24

- FACT: LibreOffice Calc reordered parts of ISO dates and a date-leading email in a mixed Arabic source line for QA #213.
- CHANGE: Show a reading column with directional isolation for dates and contacts in mixed source text. Keep the original text in column C and retain native row references. The sheet explains how to unhide C for exact copying.
- PASS locally: The original QA source lines rendered with intact dates and date-leading email in Calc. Reopening XLSX confirmed exact original text in C.
- PASS on mobile: The owner confirmed that the date-leading email and ISO date remained readable in Microsoft Excel and that the workbook opened from Telegram on iPhone. Desktop Excel remains unverified.

## PDF table heading review — 2026-11-24

- FACT: In QA #213, the proposed headings in `tables_labels` matched the first source row. The Data sheet repeated the header under its column labels, and the Source sheet retained every extracted cell.
- CHANGE: Explain this exact match in the Arabic and English confirmation when it fits the existing message limit. Point to the existing first-row-as-headings option for files where every table starts with a header. Keep every extracted row in suggested-headings exports.
- PENDING: Telegram client confirmation and Microsoft Excel checks. Automatic cell reading order did not resolve the separate smart Excel Source rendering issue in LibreOffice.

## CV paragraph role contract — 2026-12-04

- FACT: Isolated OpenCode acceptance on `9c82c8a` recorded `cv_paragraph_role`
  in `cv_ar` and `cv_bilingual`. The four failed CV cases also recorded
  `provider_failed`. The underlying transport cause is unverified.
- CHANGE: Bind contact, headline and supplied summary IDs to the paragraph
  role in the provider-facing schema, and make that rule explicit for every
  language in the prompt. Preserve the validator, source fidelity and call limits.
- QUALIFICATION: Require isolated live CV reruns and review both editable Word
  and PDF outputs after hosted CI. Production provider remains paused.

## Resume layouts and existing-CV editing — 2026-11-24

- CHANGE: Offer Arabic and English single-column Word/PDF resumes, plus a one-page editable bilingual layout with Arabic on the right and English on the left. Longer bilingual resumes retain the separate-pages option.
- CHANGE: Edit an owned text-selectable PDF or pasted text through a source-line classification step and the existing source-bound rewrite. Unreadable files stop before provider calls. Oversized split output stops before saving artifacts.
- CHANGE: Provide career-stage and section-density signals to the model. Keep work or education prominent where appropriate, use a separate section for supplied credentials, and use compact spacing for dense content without dropping records.
- PASS: GitHub verification for the adaptive CV draft at `70c4a8f`.
- CHANGE: Add live-acceptance cases for a bilingual graduate CV and professional editing of an uploaded CV PDF. Check page count, editable deliverables, contact and credential fidelity, with explicit review of wording and mobile layout.
- PASS: Live DeepSeek acceptance for split bilingual and PDF editing at `49dbff6`. The mobile PDF preview showed the corresponding headings drifting vertically as translations wrapped to different lengths.
- CHANGE: Align corresponding sections for the split bilingual PDF using a shared row height. Preserve the editable native-column Word export. Keep the existing one-page check.

## Arabic smart Excel acceptance — 2026-11-19

- FACT: Earlier smart Excel acceptance verified that one identifier occurred somewhere in the workbook. It did not check each value against its source row.
- CHANGE: Exercise an Arabic workbook with leading-zero identifiers, sortable dates, a date-leading email, a decimal, and distinct zero/blank cells. Check the typed rows in the native Records table and each row's source reference. Retain the existing case and provider limits.
- PASS locally: 95 workbook, source-binding and acceptance checks. A fixed valid plan passed through the actual Excel builder and acceptance inspector for all three records.
- FAIL on `2ad2b3b`: isolated DeepSeek returned two invalid plans classified only as `constraint`. No workbook was delivered, both provider holds settled, and no active order or wallet reservation remained. The exact rejected constraint was not recorded.
- FOLLOW-UP: Add content-free Excel rejection categories and clarify delimited headers, missing cells, and verbatim evidence. Preserve the existing validation rules and retry allowance.
- FAIL on `acb94a7`: both live plans failed with `excel_cell_value`; neither was delivered and no active order or wallet reservation remained.
- REPRODUCED: the supplied header `المبلغ (رقم)` rejects a valid numeric amount when copied verbatim. Accept its explicit numeric hint while retaining the identifier guard for other headers. This is a local reproduction from the fixture, not a reconstruction of the rejected provider plans.
- PENDING: Repeat isolated provider acceptance with the new diagnostics, then review the workbook in Microsoft Excel.

## Arabic PowerPoint dates in Microsoft 365 mobile — 2026-11-18

- FACT: Live provider acceptance passed for the seven-slide Arabic deck at `fc2c7bf`. Microsoft 365 on Android displayed the task deadline as `18-11-2026` despite the original `2026-11-18` text.
- CHANGE: Keep protected dates and date-leading contacts in separate native DrawingML runs with explicit LTR direction. Keep the Arabic paragraph right-to-left and the original text editable.
- PASS locally: 196 focused tests, lint and formatting; LibreOffice retained both dates, and native paragraph text matched the original deck. The second screenshot from Microsoft 365 on Android confirms the task deadline `2026-11-18`, email and report number `00017` on slide 5.
- PENDING: Hosted CI on this follow-up and production release.

## Arabic PowerPoint task layout — 2026-11-18

- FACT: Isolated PowerPoint v8 acceptance at `b90d330` passed for the seven-slide Arabic deck. LibreOffice left the recipient introducer at the end of the first line of slide 5, separated from the email and deadline.
- CHANGE: Keep the introducer, email and deadline together with an editable soft break when both resulting lines fit the existing two-line budget. Add a rendered Impress regression for the task.
- PASS locally: 256 focused PowerPoint and governance tests on disposable PostgreSQL/Redis, migration and lint/format checks. The seven-slide comparison in LibreOffice changed slide 5 only. The rendered task retained the original recipient, deadline and report number.
- PASS on `fc2c7bf`: hosted CI and isolated provider acceptance. Microsoft 365 mobile kept the soft break and exposed the date-order issue tracked above. Cover and information hierarchy remain follow-up work.

## PowerPoint source restriction retention — 2026-11-05

- FACT: Live v7 run service-acceptance-uE2Bk94W passed automation/review but omitted the unapproved inventory reservation/delivery restriction. Visual/manual review did not approve content completeness.
- CHANGE: v8 adds bounded literal retention of selected nonnumeric restriction sentences in numeric paragraphs, including visible continuation validation. Keep one repair and existing semantic review. Prefer prose when a table cannot carry its restriction.
- PASS locally: 145 unit/service/acceptance checks and repository lint/format; 36 database-backed flow tests collected, NOT RUN locally (no PostgreSQL/Docker).
- PENDING: hosted full CI, rebuilt-worker source verification and actual-provider visual acceptance. No production deployment.
- Evidence: [restriction report](REPORTS/2026-11-05-pptx-source-restrictions.md).

## PDF-to-Word table header title — 2026-11-03

- FACT: v8 live English table preserves cells but adds a header-derived cover title.
- CHANGE: v9 narrowly suppresses that redundant title after validation/review;
  preserve actual/ambiguous titles, literal values and editable cells.
- PASS locally: 45 focused tests and repository lint/format.
- PENDING: full hosted CI, rebuilt-worker source verification and v9 live review.
- Evidence: [header title report](REPORTS/2026-11-03-pdf-word-header-title.md).

## Smart PDF source references — 2026-11-03

- OPERATOR-REPORTED: direct PDF PASS; smart PDF rejects source tokens twice on
  `9ad78b9`, with no active test orders or reserved customer credit.
- CHANGE: PDF v8 adopts the established protected-value reference protocol;
  preserve literal/count validation, one repair, direct output and continuations.
- NOT RUN: actual-provider qualification of this fix and deployment.
- Evidence: [PDF qualification report](REPORTS/2026-11-03-pdf-protected-values.md).

## Acceptance effective-worker source — 2026-11-02

- FACT: the existing acceptance ZIP records checkout HEAD, not worker-image source.
- CHANGE: compare effective application/migration/build-declaration file hashes in
  preflight and actual execution; preserve manifest/verification evidence with results.
- PASS locally: 19 focused manifest/wrapper tests, lint/format/shell syntax/diff checks.
- Require real built-worker CI and deployment source checks before live editing
  qualification. Installed dependency/native/provider/mobile evidence remains separate.
- Evidence: [acceptance source report](REPORTS/2026-11-02-acceptance-worker-source.md).

## Text editing protected-token order — 2026-11-02

- FACT: reproduced same-line numeric/contact swaps accepted by the baseline schema.
- CHANGE: text editing v3 preserves a combined ordered sequence of numeric/contact
  tokens per source line, with one existing repair allowance and no price changes.
- PASS locally: 106 focused DB-independent tests, repository lint/format/diff checks.
- NOT RUN locally: PostgreSQL lifecycle/full suite, live provider/client and deployment.
- Require hosted regression evidence and real editing acceptance before qualification;
  summary follows editing in the owner's sequential service review.
- Evidence: [protected-token order report](REPORTS/2026-11-02-editing-protected-order.md).

## Administrative private-profile dispatch — 2026-11-01

- Continue from main 0e91f4a. Add a minute/startup scan of pending prepared profile
  handoffs, limited to ten per run and current administrators with immutable
  purchase evidence. Require the existing publication configuration gate.
- Reuse purchased transfer and its atomic owner/payment/hash checks. No AI,
  charging, publication consent or public visibility change. Pending DB evidence
  survives worker interruption; duplicate/concurrent consumption cannot recreate
  an applied page. Failures retain evidence until its original processing expiry.
- Use an in-memory keyset cursor only for fairness, never as a durable receipt.
  Wrap at the end; failed rows do not starve later work during continuous operation.
  Restart may repeat native verification, never AI or a committed projection.
  Log only order IDs and fixed failure text; last-run counters are ephemeral.
- Keep the service administrator-only and disabled by default. No customer launch,
  live migration, price change or VPS deployment. Durable retry diagnostics/backoff,
  post-projection revocation, actual provider/mobile and restore qualification remain
  release gates. Add focused interruption/replay/private-only tests before full CI.

## Administrative hosted-profile pilot — 2026-10-31

- Continue from verified main 9cb30d3. Register a disabled, administrator-only page
  plugin using the existing schema-driven chat/Mini App intake and job runner.
  No bot/core/worker branches or customer portfolio/activation changes.
- Collect literal name, free-form profession, introduction, optional sections,
  supplied links/phone, free design brief and independent QR embedding choice.
  Normalize documented Saudi/international WhatsApp numbers; classify social hosts
  literally. AI chooses bounded composition and hierarchy, never destinations or
  invented credentials. No profession-template menu or unmetered provider path.
- Bind the approved six-month contract and 29 SAR reference test-credit price.
  Persist owner-bound HTML, QR PNG/SVG and share-card files plus the exact prepared
  completion using existing capture/retention. Delivery retry reuses the persisted
  result/identity, not AI. Failed input/provider/runtime gates release test credit.
- Synthetic DB integration exercises the actual plugin, metered gateway with
  native generation, cleanup, trusted private transfer and separate publication
  consent. Explicitly call transfer in qualification: no automatic dispatcher is
  installed yet. Customer ordering remains blocked even if its DB flag is enabled.
- Local pure source/QR/registry/policy checks PASS; exact-head hosted PostgreSQL,
  full suite, migration/Compose and worker checks required before merge. Actual
  provider design, Telegram mobile, dispatcher recovery/diagnostics, post-application
  refunds, immutable export upgrades and backup/restore remain activation gates.
  No live provider request, VPS update or customer enablement in this slice.

## Immutable six-month purchase terms — 2026-10-31

- Continue from main e5b42a7. The owner approved a 29 SAR reference creation offer
  with six calendar months on the existing VPS, replacing the proposed year.
  SAR remains administrator-issued test credit; native Stars prices are independent.
- Add optional generic server-declared purchase contracts to shared chat/Mini App
  review and confirmation. Show exact Riyadh start/end and full bilingual terms.
  Start is fixed when the draft opens; the quote is valid for one hour. Reject
  missing, expired or changed contracts before reservation/invoice creation.
- Migration 0016 retains immutable terms/hash on the order, separately from Stars
  payment terms and ordinary input/file retention. Exact purchase replay preserves
  its original evidence, with no new charge or silently refreshed hosting period.
- A concrete DB-only profile resolver reads this evidence and the trusted prepared
  handoff under existing payment/owner locks. Transfer creates only a private draft
  with the original six-month expiry; publication needs independent owner consent.
- Renewal requires a new offer and consent; its price is undecided. No automatic
  renewal charge, catalog registration, live price/enablement or VPS change here.
- Local pure contract/review checks and architecture/lint checks qualify this slice;
  financial concurrency, immutable SQL evidence, shared chat/HTTP confirmation,
  Stars rejection and cleanup-to-private-transfer cases require exact-head hosted
  PostgreSQL CI. Customer intake, recoverable dispatch, post-application refunds,
  real provider/mobile and backup/restore remain activation gates.

## Metered prepared profile to private draft transfer — 2026-10-31

- Continue from main a56a3c3. Join the job-scoped design/prepared snapshot with
  generic completion consumption and a private publication, without adding a
  service-specific branch to orders/workers or enabling a customer purchase.
- Validate destination/source/embedding before AI, then retain the literal source,
  validated design and exact four-file hashes in the bounded completion capability.
  Transfer re-renders exact native bytes outside the DB transaction, never AI.
- Require a trusted DB-only resolver backed by explicit reviewed hosting rights;
  no production issuer/resolver or default entitlement exists. Match owner/order,
  preallocated page, service/version, payment/price/terms and aware expiry. A model
  instance is not proof of a commercial right; arbitrary completed orders reject.
- Add DB-only create/revise primitives while retaining repository wrappers. Private
  allocation/revision and applied handoff marker commit together; failures roll
  back all DB writes and preserve prepared data. Recheck owner/ban/refund after
  native work. Concurrent/replayed transfer cannot duplicate or resurrect a page.
- Keep publication consent independent. No automatic publish, migration, service,
  menu, dispatcher, price/hosting duration, live provider call or VPS change.
  Authoritative hosting checkout/rights, recovery/diagnostics, revocation policy,
  immutable exports, real provider/mobile and backup/restore remain release gates.
- Local pure generation/strict-right and prepared/repository contract checks pass;
  PostgreSQL tests cover private projection, exact retry, concurrency, rollback,
  entitlement mismatch, export drift and preflight owner/refund races. Local DB is
  unavailable; require bounded focused and full exact-head hosted checks before
  merge. No real-provider aesthetic, browser/Telegram or production qualification.

## Generic completed-order handoff — 2026-10-31

- Continue from main a0153ed. Independent generic refactor required before a page
  plugin: ordinary order results/files expire, so a durable draft projection cannot
  rely on later file access or repeated AI. No named service branch in core policy.
- Add bounded data-only Result.completion and migration 0015. Stage one immutable
  owner/order/kind/hash-bound payload atomically with capture/completion. Exact
  staging replay cannot change content, extend deadline or restore scrubbed data.
- Internal DB-only consumption locks customer/order/handoff, checks owner/ban,
  completed status/kind/hash/deadline, and commits handler writes and applied marker
  together. Concurrent replay runs the handler once; failure rolls back everything.
  Stars require the currently accepted paid charge at the confirmed amount; refund
  processing/uncertainty blocks consumption even while the order remains completed.
  No automatic retry around the trusted callback, network call or public consent.
- Pending payload retention uses the existing FILE_TTL_HOURS as a fixed processing
  deadline, not hosting entitlement. A bounded minute sweep scrubs expired/refunded
  pending content; ordinary file cleanup remains unchanged. Minimal hashes remain.
- No registered service emits the capability, and no handler/dispatcher is installed.
  The future page adapter still needs schema/version, eligible purchase and explicit
  hosting terms, a DB-only publication projection and recovery/revocation policy.
  Publication remains a separate owner decision. No price, enablement or VPS change.
- PASS LOCALLY: focused pure completion/provider contract checks, architecture gates,
  lint/format/diff. Fifteen PostgreSQL lifecycle/concurrency/atomicity/recovery checks
  added; local DB unavailable. Full exact-head hosted tests/migration checks required.
  Actual-provider design, Telegram/mobile rendering and deployment NOT RUN.

## Gated owner publication review and public reading — 2026-10-29

- Continue from main f47e163. Add a default-disabled My pages account flow for
  existing owner-bound prepared publications; preserve the three main tabs and
  existing PDF/QR service contracts. No purchase, entitlement, generation or price.
- Review uses a script-free opaque iframe, separate exact contact-link inspection,
  explicit public-data notice, configured bilingual terms, timezone-labelled expiry
  and unchecked publication consent. A distinct confirmation stops public access.
- Fresh signed Telegram identity and same-origin HTTPS POSTs protect decisions.
  Bind revision/content/expiry/policy plus state and immutable consent count. This
  blocks old review reuse after stop/republish cycles; combine that gate into the
  receipt terms commitment without a schema change. Exact replay never republishes.
- Owner POSTs return only verified native HTML for opaque srcdoc. Fresh per-response
  style nonces authorize native CSS under inherited CSP without changing public
  bytes or script policy. No cookies, preview URLs, form posts or browser storage;
  renderer failure removes publication approval but retains owner stop capability.
- Public HTML and three export paths recheck active/expiry/ban state, use no-store,
  restrictive CSP/no-referrer/noindex and no AI calls. Redis caps public
  GETs globally; two native rendering slots remain held through HTTP cancellation.
- PASS LOCALLY: 157 focused pure HTTP/auth/proof/resource/renderer and actual
  JavaScript controller checks; lint/format/diff and three architecture gates.
  Nine new real PostgreSQL HTTP journeys collected but NOT RUN locally. An expanded
  attempt also hit 48 existing tests' shared PostgreSQL setup; defer those to hosted
  CI rather than weakening fixtures. Full exact-head DB/migration/worker gates remain
  required. Real Telegram WebView/mobile visual/provider/load/restore checks NOT RUN.
- PUBLICATIONS_ENABLED remains false. No live activation, Caddy/VPS mutation or
  provider call; explicit hosting terms/rights and generation integration remain
  prerequisites. Keep version-compatible/durable immutable assets before activation.

## Prepared profile review and publication binding — 2026-10-29

- Continue the owner's hosted-profile direction from main 7a6068d. Bridge the
  native renderer and generic durable revisions before exposing customer controls.
- Derive whole-page URLs from a trusted bare HTTPS origin and stable publication
  UUID. Persist bounded source/plan/embedding plus exact hashes for HTML, PNG/SVG
  QR and share-card bytes; never trust stored raw HTML or let AI select the URL.
- Owner review rebuilds exact bytes. Consent is bound atomically to the reviewed
  JSON hash, latest revision, expected active revision, expiry and terms. New drafts
  preserve the live revision; old retries cannot resurrect unavailable content.
- Any renderer/font/library/translation drift fails closed instead of silently
  changing a consented design. Compatible versioned rendering or newly reviewed
  migration is required before public upgrades; this is not yet an availability
  or durable immutable export-storage solution. Public reads must later be bounded.
- No new schema migration, live AI call, public route, customer UI, price, service
  activation or VPS change. Hosting entitlement and commercial terms remain explicit
  future prerequisites; internal functions rely on verified adapter-supplied identity.
- PASS LOCALLY: 113 focused pure origin/content/hash/drift and existing renderer/
  publication bounds tests; lint/format/diff and three architecture gates. Eleven
  PostgreSQL ownership/race/consent/visibility/replay cases collected but NOT RUN
  locally (no PostgreSQL server). Exact-head hosted DB/migration/worker checks
  remain required before merge; no live-provider or browser/mobile acceptance.

## Profile composition and whole-page QR bundle — 2026-10-29

- Owner adopts an original platform visual signature and free-form AI composition.
  QR must open the whole page/design; deliver it separately and optionally embed
  the same symbol. Preserve existing live PDF card and standalone QR services.
- Implement bounded source/plan contracts, an injected-AI design function, native
  responsive HTML rendering and PNG/SVG QR plus an optional-QR PNG share card.
  Keep literal names/content/HTTPS targets; validate all section/action indices and
  color contrast. No executable AI HTML/CSS or visitor-time provider calls.
- Arabic/English catalogs, RTL isolation, original geometric detail, dark/light
  surfaces and a prominent source action support distinct compositions without
  named profession templates. Native details/links/downloads need no JavaScript.
- Separate QR export and embedding are independent. The URL is a trusted caller
  input, not model output; future publication integration must derive the real
  page URL from configured origin and stable ID. Synthetic previews use .invalid.
- Local pure bounds/render/AI/CSP/independent QR checks and architecture gates
  pass; full exact-head hosted tests and added network-disabled worker qualification
  are required before merge. No local PostgreSQL or Docker server is available.
- Browser preview NOT RUN: local Chromium download failed; the separate cloud
  browser could not reach local HTTP and denied file URL access. Native PNG share
  design inspected; actual-provider design, mobile/browser visual acceptance,
  public routes, customer intake, publication consent UI and pricing remain pending.
  No deployment, migration, public hosting or live provider call in this slice.

## Generic publication persistence foundation — 2026-10-29

- Owner continues the hosted-profile work after the completed PDF card release.
  Implement the generic publication foundation proposed in HOSTED_PROFILES.md;
  do not add a profile-specific branch to wallet, orders or worker policy.
- Migration 0014 and DB-only repository keep durable JSON apart from expiring
  order files. One completed owner-bound order creates one stable opaque ID.
  Store numbered immutable revisions and exact content/terms/expiry consent;
  owner checks, optimistic revision checks and row locks protect mutations.
- New drafts preserve live content. Old retries cannot restore old content or
  resurrect suspended/deleted pages. Expiry and owner bans hide public lookup
  immediately; owner deletion purges revision content while retaining hash receipts.
- Bounds: 32 KiB JSON, depth eight, twenty revisions, explicitly supplied aware
  expiry at most 366 days ahead. These are technical limits, not price/hosting
  terms. Customer eligibility, rendering, public routes, owner UI, renewal and
  expired-content purge policy remain separate work. No service/price enabled.
- Local 24 pure bounds checks and three directly executed architecture gates PASS; lint/format/diff PASS. Fifteen
  real PostgreSQL concurrency/ownership/consent/cleanup cases added; hosted
  migration, DB tests and alembic check required before merge. No local PostgreSQL
  server, VPS mutation, network provider call or production migration in this round.

## Card release closure and hosted-profile proposal — 2026-10-29

- Verified remote main remains 5c563f6. Operator reports CARD_DEPLOY_OK followed
  by CARD_FINAL_CHECK_OK: interactive_card v2 enabled at 1500 halalas of existing
  test credit, provider available, application health PASS and public HTTP 200.
  These are operator-reported VPS checks, not local access to production.
- Independently reviewed uploaded acceptance ZIP: source 5c563f6, three card
  cases PASS, four actual AI calls, calculated cost 0.005834 SAR (not an invoice),
  settled holds and matching PDF hashes/URI targets. Rendered native/AR/EN PDFs
  visually; owner subsequently confirmed mobile button testing.
- Next discussion distinguishes a hosted profile page from the completed PDF
  card. Recommend a stable hosted link with future paid revisions, pending defined
  hosting term and commercial price. No new service is enabled or priced here.
- Existing short-lived artifact storage is unsuitable for durable public pages.
  Propose a generic publication/consent/retention foundation before adding routes
  or altering core orchestration, as required by AGENTS.md. See
  [hosted-profile proposal](../docs/HOSTED_PROFILES.md).
- CHECKS: source inspection and documentation link/diff checks only. Public-page
  implementation, security/DB/provider/mobile qualification and deployment NOT RUN.

## Social-link intake and AI priorities — 2026-10-28

- Owner authorizes social/contact buttons to follow the customer's business and
  design goal. Preserve six total actions and exact targets; do not invent accounts.
- Accept full HTTPS social URLs as standalone rows, alongside existing Label|URL
  rows. Localize known platform names; keep explicit customer labels unchanged.
  Reject username-only input. No URL fetching, account lookup or ownership claim.
- Match exact parsed hosts for Instagram, X/Twitter, TikTok, Snapchat, LinkedIn,
  YouTube, Facebook and WhatsApp; lookalike hosts and domain text in path/query
  stay generic. Pass only platform kinds, indices and labels to the metered AI.
  Do not send URL targets/handles through that metadata path.
- Prompt AI to prioritize the supplied actions using profession, audience and the
  explicit goal, maintaining one coherent accent and every original index. Update
  existing AR/EN smart acceptance fixtures with public platform homepages (not real
  customer accounts). Catalog count and run/call/cost limits remain unchanged.
- PASS: 301 focused local URL/URI/classification/AI-context checks and architecture
  gates; require exact-head hosted DB/worker checks before merge. Three DB label
  tests could not initialize locally because PostgreSQL is unavailable.
- Visual refinement #175 passed 3674 hosted tests and worker qualification, merged
  as 6bca6b7. This social extension needs its own fresh CI and final live/mobile
  acceptance. No deployment, price change, provider pause or provider call here.

## Contact card visual hierarchy — 2026-10-28

- Owner rejects the first live card appearance and requests a cleaner, more
  professional result. Baseline main a2f8c66; keep the free-form AI design schema,
  source-grounded text/targets, default 15 SAR and DB activation/price unchanged.
- Rework only the shared renderer: lighter paper/frame, source-derived letter
  identity mark (not a generated logo), clipped decorative linework, clearer name
  hierarchy, quieter secondary buttons and generic vector message/external icons.
- Respect AI accent/header/alignment/grid/radius decisions within renderer-owned
  bounds. Prefer whole-word wrapping; expand long action labels to full-width and
  move the identity mark above unusually long leading text for readability.
  Keep shared QR wrapping helpers unchanged and preserve exact URI hit areas.
- PASS: 285 focused local checks, architecture gates, lint/format/diff and four
  Arabic/English visual samples using synthetic plans and fictitious identities.
  New regressions cover word integrity, maximum leading identity and numeric-name
  duplication. Exact-head hosted CI and new mobile visual acceptance pending.
- Earlier a2f8c66 live evidence: uploaded ZIP independently contains two PASS cards
  and the correct source commit, four deepseek-flash calls and calculated 0.005207
  SAR (not invoice verification). Operator reports restored production pause=false.
  That evidence qualifies the old renderer only; no new provider call, production
  rollout, service enablement or DB price update in this visual round.

## Free-form AI card composition and qualification — 2026-10-28

- Owner supersedes the fixed activity/style selection: customers describe any
  profession, audience and visual preference in a free-form brief. Remove the
  profession/style menus and their catalog entries from the unmerged v2 contract.
- AI now composes validated design primitives: arbitrary dark hex accent, header
  treatment/alignment, one/two button columns, full-width primary action, corner
  radius and optional frame. No profession branches or named card templates remain.
  The native renderer owns bounds, font handling, exact names and URI annotations;
  invalid design does not silently fall back to a native result in smart mode.
- Reject low-contrast accents, invalid geometry/booleans, missing/duplicate button
  indices and fabricated taglines. Preserve deterministic WhatsApp generation,
  six-button limit, default 15 SAR and DB-owned activation/price.
- PASS: 280 focused local tests, lint/format/diff, architecture gates and six
  compositional Arabic/maximum-length visual samples. Plans are synthetic and
  must not be described as real AI output. DB tests add invalid contrast release
  and metered retry checks; require new hosted exact-head CI.
- Add real-provider synthetic Arabic aircraft-maintenance and English music-teacher
  cases, with exact URI-set checks and explicit visual/mobile review. Native-only
  selection rejects both. Portfolio becomes 33 cases; keep existing 5 SAR/96-call
  run caps and standard gateway admission. Provider qualification NOT RUN here;
  no server credentials/session or production changes. See OPERATIONS.md.
- Suggested later work: owner-supplied logo/photo and a bounded revision workflow;
  these require separate upload/retention and price/consent design before delivery.

## Activity-specific card layouts — 2026-10-28

- Owner authorizes multiple card designs for legal, retail, food, creative and
  professional profiles. Extend the existing unmerged v2 contract on PR #174.
- Implement five native layouts and modern/formal/minimal styles. Retail uses a
  two-column action grid, creatives a full-width primary action plus grid, legal
  a double-frame identity and food a colored hero. Arabic grids start at right.
- Preserve exact source link order in direct mode and exact validated AI order in
  smart mode. AI receives the explicit activity/style, but cannot override the
  selected layout or invent action targets. Long labels expand to full-width rows.
- Expose localized activity/style choices through the existing schema, including
  clear professional/modern defaults. No new upload, hosted page or invented logo.
- Earlier head d953906 passed full hosted workflow 40614302668, including DB and
  worker checks. Require a new exact-head hosted result for this extension.
- PASS: 201 focused local template/content/URI/hit-area tests, architecture gates and 15 Arabic native
  previews cover all layouts/styles. Real-provider aesthetics, cost and mobile
  click acceptance remain pending; activation and live 15 SAR price unchanged.

## Business card design and bounded AI arrangement — 2026-10-28

- Owner requests a 15 SAR premium card and automatic WhatsApp links from phone
  input. Set the new-service default to 15 SAR; existing DB prices still require
  the audited admin price workflow and are not overwritten by registry sync.
- Optional phone accepts documented Saudi mobile forms and explicit international
  forms, including Arabic digits. Generate HTTPS wa.me targets deterministically,
  without AI guessing, account verification or network calls. Phone-only cards
  are supported; deduplicate exact targets and enforce six total buttons.
- PASS: 164 focused local checks after phone/pricing changes. Financial DB checks
  now fund enough synthetic credit for 15 SAR; hosted checks remain required.
- BASELINE: main 89c8246. Owner rejects the v1 card presentation and requests
  better design and AI inside the service. No hosting/public-card route in this slice.
- IMPLEMENTED: interactive_card v2, adaptive PDF height, three curated palettes,
  emphasized primary action and vector affordances on exact HTTPS link annotations.
  Preserve original name, subtitle, labels and targets. QR shared helpers unchanged.
- Smart arrangement uses the injected metered AI gateway to select palette, order
  every button exactly once and extract a short literal phrase from an optional
  business profile. Reject fabricated taglines, dropped links and duplicate indices.
  This is constrained content selection, not unrestricted marketing copy generation.
- Explicit original-order output remains native; acceptance case stays native-only.
  Preserve DB-owned activation/prices and require a fresh draft for the v2 contract.
- PASS: 149 focused local checks, architecture gates, lint/format/diff and Arabic
  one/six-button visual review. Preview plans are synthetic, not real provider output.
- Added smart capture/release, metered usage and no-regeneration DB regressions;
  hosted CI pending. Real-provider design quality, cost qualification and mobile
  clicks remain separate gates. No production deployment or activation here.

## QR intake and single-code presentation — 2026-10-27

- BASELINE: main 3f860b9. Operator reports ROLLOUT_OK and public Mini App HTTP 200.
  The returned v1 PDF independently decodes the synthetic URL with id=00123 intact.
- FIX: qr_codes v2 accepts bare literal content with localized automatic labels;
  retain named label|content rows, exact UTF-8 bytes, limits and no AI/network calls.
  Center/enlarge the single-code PDF; preserve the six-code batch grid.
- FIX: Mini App maps input_invalid to input correction, clears consent after a
  definitive confirmation rejection and permits editing. Ambiguous failures retain
  the same token/retry operation; no change to reservation or receipt authority.
- PASS: 73 focused local checks, three architecture gates, lint/format/diff,
  Arabic/English PDF visual inspection and independent QR read-back.
- Added real DB capture/release/re-execution and invalid-input/no-reservation
  regressions; hosted full CI required before merge. No production change here.
  Existing v1 drafts must be reopened after the v2 contract is deployed.

## Static QR generation — 2026-10-26

- BASELINE: main e8c97d6; owner continues approved service expansion.
- IMPLEMENTED: qr_codes v1, one to 24 exact UTF-8 payloads in vector PDF sheets,
  Arabic/English labels, default disabled, no AI/dependency or core branching.
- PASS: 193 focused checks, independent QR read-back through four-page batches,
  all-page Arabic visual review, three architecture gates and lint/format/diff.
- Add isolated acceptance case, DB capture/release/re-execution regression and
  non-root network-disabled worker read-back. Full hosted checks still required;
  production activation, real mobile/print scans and provider quality separate.
- Evidence and remaining boundaries: REPORTS/2026-10-26-qr-sheets.md.
  Next bounded slices remain barcode decoding and menu/service-list documents.

## Interactive card and architecture review — 2026-10-26

- Owner authorizes building new services in the bot and researching GitHub/AI models.
  Baseline main 678904b. Preserve plugin/provider/builder boundaries and core policy.
- Implement interactive_card v1: Arabic/English PDF with 1–6 explicit HTTPS buttons,
  default disabled, no provider/network calls or new dependencies. Generic intake,
  execution, pricing and wallet delivery remain authoritative.
- Add exact-target, validation and Arabic/six-link tests, DB capture/failure release,
  isolated acceptance case and actual non-root network-disabled worker qualification.
- Record architecture findings, pending taxonomy/service batches and upstream license,
  model-weight and runtime qualification boundaries in
  REPORTS/2026-10-26-structure-and-components.md. Do not claim model adoption.
- Require full exact-head hosted checks before merge. No production rollout or
  activation; real Telegram/mobile link behavior remains an operator acceptance gate.

## Portfolio audit and commercial expansion — 2026-10-26

- Owner requests all 16 services reviewed in one round and useful commercial
  services including Saudi invoicing. Baseline main 27e5a7a.
- Combined local service baseline: 426 PASS; all sixteen included, no skips.
  Record limits and actual operator artifacts in REPORTS/2026-10-26-portfolio-audit.md.
- Fix image-enhancement rollback to attempt remaining deletions and retain original
  save/cancellation after a cleanup failure; add regression tests, no version change.
- Specify commercial document queue and genuine Saudi invoice system requirements
  in docs/COMMERCIAL_SERVICES.md using official ZATCA sources. Specification only:
  no new plugin, tax compliance claim, activation or production configuration change.
- Require full exact-head hosted checks before merge. Live 29-case semantic/visual
  acceptance and target Office/mobile qualification remain separate outstanding gates.

## Compact review sheet printing — 2026-10-26

- FACT: Uploaded native acceptance bundle at f7551c4 passes seven cases with no
  provider usage. Visual review confirms complete bilingual Word/PDF and native
  PDF operations. CSV Columns and PDF-table Review split across horizontal pages.
- CHANGE: Bound audit-only column widths and recompute wrapped row heights before
  print setup. Preserve native font size and all data/source sheets and cell types.
- VALIDATION: English/Arabic layout checks plus actual LibreOffice print rendering;
  require exact-head full hosted checks before merge. No service version, price,
  schema, provider, wallet or production configuration change.

## Native acceptance isolation mode — 2026-10-26

- FACT: Operator updated to 0e919ef; selection preflight passed, then isolated()
  rejected AI_ENABLED=false before migrations or case execution. No case results
  exist; the subsequent copy error is a consequence of that early rejection.
- FIX: Pass native_only explicitly into the isolation guard in both wrapper and
  executor. Native mode requires AI disabled; ordinary mode still requires AI
  enabled. Preserve all DB, storage, administrator, Stars and budget guards.
- FIX: Skip provider-rate configuration preflight only for native mode, whose
  adapter refuses calls; keep ordinary provider validation unchanged.
- VALIDATION: Cover all four AI/mode combinations and retained native guards;
  real DB native flow uses disabled AI with no provider key or rates.
  Require full hosted CI before merging. No production setting/container change.

## Native-only acceptance without production pause — 2026-10-25

- BASELINE: main b9fb494. Operator-reported rollout completed: API/bot/worker
  healthy, monitor running; CSV 4/PDF tables 7/OCR 6 match. Backup path reported
  /home/aidev/telegram-deploy-RUzCnKVK. This is operator evidence, not a remote
  session executed here. The subsequent native test stopped before DB creation
  because the wrapper requires PROVIDER_PAUSED=true while production is false.
- CHANGE: Explicit --native-only mode requires a nonempty valid selection of
  cases whose registered plugins need no AI. Validate before test DB creation and
  again before migrations. Disable AI only inside the isolated worker and refuse
  outbound calls in its acceptance adapter. Production pause is read/snapshotted,
  never changed, and checked unchanged afterward. Live-provider mode retains its
  pause requirement and now prints the reason instead of silently exiting.
- VALIDATION: Unit coverage for requested seven cases, invalid/default/mixed AI
  selections, a hard provider-call refusal and pre-DB rejection. Extend real DB
  capture/no-cost case to native-only mode. Hosted checks required before merge;
  source mounts update the existing worker for acceptance only, not production.
- BOUNDARY: No service contract/version, price/gate, provider budgets, schema or
  production container/config change. Keep existing fresh DB/storage/report and
  wallet guards. User-authorized isolated testing remains the operational scope.

## Integrated service readiness rollout — 2026-10-25

- AUTHORIZATION: Owner now approves merging the pending drafts and deploying to
  the server, followed by continued development. Earlier merge-deferred notes
  below describe historical draft preparation, not the current authorization.
- BASELINE: main `04357a5`; consolidate reviewed changes from #161 CSV newlines,
  #162 PDF table forms, #163 OCR paired-output cleanup, #164 service review record,
  and #165 shared Word/PDF rollback cleanup. Preserve their independent PR evidence.
- INTEGRATION: Functional edits are disjoint. Combine the appended output-quality
  sections and prepend all five phase records without dropping source/history.
  No price, gate, provider, dependency, migration or wallet-policy changes.
- VALIDATION: Require combined exact-head hosted lint/format, full PostgreSQL/Redis
  suite, Alembic drift, Compose and network-disabled document-worker checks before
  merging the release. Per-draft green checks do not substitute for integration.
- ROLLOUT: Coordinate API/bot/worker and monitor image replacement; protect current
  settings and database with private backup and retain prior runtime image IDs.
  Production connection is unavailable here; operator execution and returned
  health/version evidence remain required. Do not claim deployment from CI alone.

## Shared Word/PDF failure cleanup — 2026-10-25

- BASELINE: Verified main `04357a5`; owner continues development with merge
  deferred. OCR draft #163 separately passed 3424 hosted tests/37 worker checks.
- FACT: The shared Word/PDF export helper stops cleanup if one delete fails,
  leaving later artifacts untouched and masking the original save/cancel error.
  Four reproducer cases fail on baseline (first/second deletion, save/cancel).
- CHANGE: Attempt deletion of each saved artifact independently; preserve the
  original exception. A file whose deletion failed still awaits existing TTL
  retention; this is not a guarantee of successful deletion during storage failure.
- SCOPE: Shared helper used by CV, meeting minutes and text-to-Word/PDF. Successful
  schemas/filenames/order, previews, prepared delivery, provider calls, versions,
  prices/gates and financial policy remain unchanged. No production deployment,
  migrations, dependencies, new services or service-specific core branching.
- LOCAL PASS: 135 output-selection/cleanup/plugin tests, including actual CV,
  minutes and Word/PDF renders via the installed local Office binary. Three
  architecture gates and global lint/format/diff pass. Full hosted lifecycle and
  native-worker checks remain pending; live provider/mobile acceptance is separate.
- MERGE: Keep this bounded fix as its own draft. Do not combine or merge the other
  independent CSV/PDF-table/OCR/review drafts without owner authorization.

## Sequential baseline review of 16 services — 2026-10-25

- BASELINE: main `04357a5`; owner requests continued service-by-service development,
  explicitly deferring merge. Independent draft changes are not folded into main.
- LOCAL PASS: 426 baseline plugin tests across all 16 public services, with no
  skips; CV/minutes native cases pass after setting the existing local Office
  test binary override. Supplementary image/PDF checks pass 154 overlapping cases.
- EVIDENCE: ENGINEERING/REPORTS/2026-10-25-service-by-service-review.md records each
  service count, local runtime adjustment, separate draft work and remaining
  provider/mobile qualification. These checks are not paid-launch authorization.
- FOLLOW-UP: Existing CSV/PDF-table drafts remain unmerged. A demonstrated OCR
  partial-output cleanup issue is handled in a separate bounded branch.
- BOUNDARY: No production, activation, price, provider calls or financial changes.

## OCR paired artifact cleanup — 2026-10-25

- BASELINE: main `04357a5`; owner requests sequential service review/development
  without merge. Keep this bounded fix as a draft separate from CSV/PDF tables.
- FACT: Long OCR output saves TXT before Word rendering. A render exception or
  second artifact save failure leaves the TXT unreferenced by any Result. Two
  reproducer cases fail on baseline with input plus orphan output present.
- CHANGE: Finish Word rendering before saving either artifact; on second-save
  failure/cancellation, remove the first artifact and preserve the original
  exception. Existing TTL remains the fallback if deletion itself fails.
- CONTRACT: Input/output schemas, successful filenames/order/text and provider
  calls do not change, so service version stays 6. Historical prepared delivery,
  prices/gates, wallets and provider budgets are untouched. No migration/dependency,
  new service or production action. This is failure-path resource cleanup.
- LOCAL: Regress build failure, first/second save failure and cancellation with
  input retained, no orphan output and one mocked AI call; success retains exact
  TXT and editable Word text. Existing long-text cases stay in the focused run.
  Hosted full lifecycle/native-worker results and live OCR quality are separate.

## PDF table form-value fidelity boundary — 2026-10-25

- BASELINE: Verified main `04357a5`; CSV draft #161 is independent and its exact
  head passed 3458 hosted tests/37 native checks. Owner requests service-by-service
  development with merge deferred. Keep this round separate and draft; no merge.
- FACT: A valid ruled table with a text field whose /V is 00999 is accepted by
  both actual Camelot methods. Both omit the field and return the underlying
  =1+1 cell text. The field has a nonempty appearance; accepting selectable page
  text alone is not evidence of a complete visible table.
- CHANGE: Use the existing shared form/widget/signature declaration boundary in
  the native table preflight before extraction. Propagate its nontransient safe
  error without stream fallback, AI, continuation or workbook output. Cover empty
  declarations, indirect/orphan widgets and later pages. Localized intake/errors
  require a reviewed static text copy, without claiming signature preservation.
- VERSION: pdf_tables_excel 6 -> 7; extend v6 cached/unprepared upgrade tests.
  Preserve admin enablement/prices and prepared historical delivery. New input
  rejection does not count toward the circuit. No migration/dependency/provider,
  financial policy, production image or production deployment change.
- LOCAL PASS: 85 native/schema/service/layer regression cases, three architecture
  gates, global lint/format/diff and native-worker script compilation. Added real
  DB lifecycle cases require hosted validation for once-only release, no cost or
  delivery, cleanup and no circuit trip. Native worker adds both-method boundary
  checks. Full hosted results remain pending; target viewer/Telegram/live-provider
  qualification remains separate. This is not flattening or a PDF sanitizer.

## CSV quoted source newline fidelity — 2026-10-25

- BASELINE: Verified main `04357a5`; owner requests further development with merge
  deferred. Keep this round on its own branch/draft PR; do not merge or deploy.
- FACT: The document-text validator normalizes CRLF/CR to LF before CSV parsing,
  changing quoted source cell strings in the Source workbook sheet.
- CHANGE: Validate printable content without replacing CSV input. Parse using
  newline-preserving StringIO so record separators and embedded quoted separators
  stay distinct. Preserve literal Source/Data cell values; trim mode removes only
  selected outer spaces/tabs. Count CRLF/CR/LF as logical line separators for the
  existing 11-line cell bound; reject multiline headers in every newline style.
- VERSION: csv_review 3 -> 4. Extend old-version cached/unprepared cases to v3,
  preserving admin gates, both prices, source history and prepared delivery.
  No provider, wallet policy, migration, dependency or production change.
- LOCAL: Test all 9 record/cell separator combinations in preserve/trim modes,
  XLSX reopen fidelity, quoted punctuation, IDs, formula-like literal text,
  logical-line limits and invalid controls. Full hosted PostgreSQL/Redis and
  native-worker results remain separate from local checks; no merge authorized.
- BOUNDARY: No viewer layout certification or raw CSV-file attachment support is
  added. Scope is pasted CSV parsed cell fidelity. Existing whitespace choices,
  record order, numeric interpretation and formula protection remain unchanged.

## Text PDF numeric contact fidelity — 2026-10-25

- BASELINE: Verified live main `b5862fd` after #159, no open PRs. Owner requests
  continuing service quality/readiness improvements; source is authoritative.
- FACT: Text PDF renders Arabic-adjacent `00123@e.invalid` as `e.invalid@00123`.
  Date-only shaping protection does not cover a numeric email local part. Long
  contacts also outvote short Arabic prose for alignment, and a wrapped final
  contact-only line loses the direction of its source paragraph.
- CHANGE: Reuse the shared complete-contact-before-date matcher for temporary LTR
  shaping overrides, consumed before PDF writing. Determine base direction from
  prose excluding matched identifiers, consistent with Office contact handling.
  Keep each logical source paragraph's direction across wrapped lines in titles,
  headings, body and bullets. Preserve exact source documents, date order, escaped
  markup and the existing font sizes/page geometry. No added output bidi controls.
- VERSION: text_to_pdf 6 -> 7; preserve administrator gates, halala/Stars prices,
  provider pause and prepared historical output replay. Extend unprepared/cached
  upgrade coverage to versions 5/6 alongside version 4. Coordinate API/bot/worker
  rollout; no production deployment, migration or dependency change in this PR.
- QUALIFICATION: Actual glyph order/count/bounds for numeric/dated/ordinary emails
  and dated URLs at start/middle/end of all four text roles, English/standalone
  identifiers, long-contact alignment and contact-only wrapped lines. Direct,
  mocked smart and continuation paths retain their expected provider call counts.
  Render and inspect before/after fixtures, and retain existing date/pagination/
  extraction checks. Full exact-head hosted PostgreSQL/Redis and non-root native
  worker gates required before merge; local SQL execution is unavailable.
- BOUNDARY: No AI prompt, price, activation, wallet/order policy or image change.
  No claim of internationalized email handling, arbitrary oversized unbroken
  token layout, PDF hyperlink creation, or repair of literal Word/Calc viewer
  failures. Representative Telegram/mobile/live-provider acceptance remains
  separate; these synthetic PDF checks do not qualify paid launch.

## PDF extraction optional-layer boundary — 2026-10-25

- BASELINE: Live main `2dfa248` after #158; tree matches the tested PDF page-tools
  round. Owner requests continuing bounded service-quality improvements.
- FACT: A valid synthetic text PDF renders its hidden region blank in PDFium but
  pypdf returns Hidden 00999. Both real Camelot lattice/stream backends extract
  optional-layer hidden values into table cells. Word's former path sends hidden
  text to AI even when a later fidelity check rejects the eventual response.
- CHANGE: Share catalog optional-content detection across page tools, PDF-to-Word
  and native table preflight. Word rejects before text extraction/AI; the table
  child rejects before native extraction, with its exact nontransient safe error
  propagated without stream fallback. Include on/off/empty/indirect declarations
  and later pages. Arabic/English intake and errors explain a reviewed flat export.
- VERSION: PDF-to-Word 7 -> 8 and PDF tables 5 -> 6 reflect stricter input contracts.
  Generic registry sync releases unprepared prior-version reservations; prepared
  historical results retain existing cached delivery. Preserve administrator
  enablement, halala and Stars prices. Coordinate API/bot/worker rollout; no
  production deployment or migration is part of this source round.
- QUALIFICATION: Pixel witness plus underlying native backend reproductions,
  pre-AI/pre-output rejection, both native extraction methods and plain positive
  service cases. Extend upgrade/cache cases to the immediately prior versions.
  Hosted PostgreSQL lifecycle checks must prove one release, no capture/provider
  cost/output and unchanged circuit availability; native network-disabled worker
  checks must prove both preflight paths before merge. Microsoft/mobile/live
  provider and Telegram qualification remain separate and NOT RUN here.
- BOUNDARY: Existing forms/image checks remain. No layer flattening/redaction,
  general hidden-content sanitizing or blanket PDF fidelity claim. Input errors
  do not count toward circuit failures. No price, activation, provider, budget,
  dependency, migration or production image change.

## PDF optional-layer visibility boundary — 2026-10-25

- BASELINE: Live main `1fcca61` after #157; source tree verified identical to the
  tested Excel round. Owner requests continuing service-quality improvements.
- FACT: Page copying drops the catalog /OCProperties defaults. A synthetic PDF 1.5
  with a hidden red rectangle renders zero red pixels before extraction and
  134400 after the former page-copy path, exposing previously hidden content.
  Source/baseline output were rendered and visually inspected with PDFium.
- CHANGE: Reject any declared optional-content configuration before constructing
  output for merge, extract and rotate, including empty/indirect declarations,
  later merge inputs and layers on unselected pages. Arabic/English intake and
  safe rejection explain the unsupported scope and exporting a reviewed flat copy.
  This is not a layer editor, flattening implementation or general PDF sanitizer.
- VERSION: PDF tools 4 -> 5 reflects the stricter processing contract. Generic
  registry sync cancels unprepared prior-version work and releases its reservation;
  already prepared historical results keep the existing cached delivery path.
  Preserve administrator enablement and both price fields. Coordinated API/bot/
  worker rollout is required so intake/catalog and execution use the same version;
  this round has not deployed to production. No schema migration is needed.
- QUALIFICATION: 132 local native/builder/service/form/rotation cases, three actual-
  source architecture gates, lint/format/diff and native-worker script compilation
  pass. New DB cases cover one release/no capture/no provider cost/no output and
  unchanged circuit availability. Extend cached/unprepared version-upgrade checks
  to version 4. Full exact-head hosted PostgreSQL/Redis/native-worker CI required
  before merge; these DB checks cannot run locally without PostgreSQL.
- BOUNDARY: No provider, price, activation, budget, dependency or migration change.
  The new input-rejection error is excluded from circuit failure samples. Plain
  PDF content/order/geometry behavior and existing forms/signature rejection stay
  in place. Microsoft/mobile and live Telegram acceptance remain NOT RUN here.

## Readable Excel horizontal print layout — 2026-10-25

- BASELINE: Live main `cf14538` verified with no open PRs before this bounded round.
- FACT: A seven-column source-backed workbook prints its Data sheet on one page
  with actual median glyph size 4.2pt despite stored 11pt cell fonts. The former
  page-width decision uses column count rather than final physical column widths.
- CHANGE: Choose A4 orientation using final widths and margins; retain one-page
  width for compact sheets. Wide sheets print at 100% with horizontal pagination
  and native row/column headings for record-position matching across panes. Reapply
  after source padding/reference widths and preserve print options in CSV/PDF-table
  sheet assembly. Keep source cells, types, order, filters, edits and source links.
- LOCAL PASS: 88 focused print/source/wrapping/contact/CSV cases (including actual
  English/Arabic Calc exports), 35 existing Excel/native builder checks and three
  actual-source architecture gates. Global lint/format/diff pass.
  Native PDF checks cover all ten unique field markers at >=10.5pt, IDs, table glyph
  bounds, first-pane title and record row labels. The baseline is visibly unreadable;
  all three English and three Arabic fixture pages were visually inspected at 11pt.
- TRADEOFF: More printed pages; English and Arabic native regression fixtures each
  use three horizontal pages. Calc emits clipped merged-title glyph copies outside
  later horizontal panes, so first-pane title/table geometry are
  checked separately. Long titles and target Office/mobile printing remain unqualified.
- CI: Add Calc to hosted test dependencies for real print regression. Production
  Docker images, worker capabilities and dependency locks are unchanged. Full exact-
  head PostgreSQL/Redis/native-worker CI required before merge; no local DB available.
- BOUNDARY: Output print metadata only. No public schemas/versions, prompts, calls,
  activation, price, payments, budgets, migrations or production rollout changes.

## Word table word widths and final margins — 2026-10-25

- BASELINE: Live main `d3475a4` verified, with no open PRs before this round.
- FACT: A rendered 35-record six-column table splits Reference, Amount and
  Responsible inside their words. Named designs size tables against the initial
  margins and then widen the body, leaving table widths 287655 EMU short of the
  final printable width in the baseline professional fixture.
- CHANGE: Resolve existing design margins before table construction. Give words
  measured in regular/bold DejaVu Sans at the existing 10pt size bounded column
  minima, retain date space and distribute remaining space by bounded content
  length. Compress impossible minima within the page; long identifiers wrap.
  Missing local fonts retain a conservative fallback, without blocking DOCX.
- GATES: Native cell/source equality, all three designs and both authoring paths,
  Arabic/English, exact final table width, fixed font size, repeated headers,
  long contacts/date saturation and missing fonts. Real PDF regression checks
  complete English header words, all 35 IDs/dates/amounts, page bounds and editable
  source cells. Full hosted DB/Redis/native-worker CI required before merge.
- LOCAL PASS: 106 focused builder/template/CV/contact/title/native-render cases
  plus three actual-source architecture gates; global lint/format/diff checks.
  Copied pure tests ran outside the database autouse fixture. One copied governance
  test initially failed because its source-root path pointed outside the repo; all
  three original architecture functions then passed against the actual source.
  Full DB/Redis CI is still required.
- VISUAL: Baseline problem reproduced; all five English and four Arabic pages
  rendered/inspected locally with bundled LibreOffice. Header words remain intact
  and records complete in these fixtures. English sample uses five pages rather
  than four, retaining 10pt text and all records. Rendering is not Microsoft Office
  or mobile acceptance; impossible widths and substituted fonts still need review.
- BOUNDARY: Native Word layout only. No provider calls, prompt/schema/service
  version, enabled status, prices, financial policy, migrations or dependencies
  changed. No production rollout or fresh live-provider execution performed here.

## Service readiness organization — 2026-10-25

- BASELINE: Live main `4293251` verified before this bounded reporting change.
  Owner requests reorganizing work around service readiness and output quality.
- FACT: Selected acceptance runs can pass without covering the complete service
  or portfolio. Existing report rows retain individual outcomes but do not expose
  an explicit all-service progress matrix. Uploaded historical ZIPs also omit the
  checkout source file retained separately by the wrapper.
- CHANGE: Recompute service-level automated status from all current fixtures after
  every saved case and show the complete untested portfolio in plan mode. Include
  missing cases, failed cases, specific manual review checks and the next action.
  No automatic visual/semantic/mobile or launch approval. Preserve the original
  selected-run and financial checks. Package checkout provenance in the ZIP without
  claiming worker-image provenance. SERVICE_READINESS.md records the improvement
  order across all 16 services and links the existing quality/Telegram criteria.
- LOCAL PASS: 97 reporting/wrapper/representative/delivery/output-contract cases,
  global lint/format, shell syntax and diff checks. Full PostgreSQL/Redis/native-worker
  CI required before merge; local PostgreSQL is unavailable. Three governance
  tests could not run locally because their autouse fixture requires PostgreSQL. No fresh provider, Telegram, mobile or
  production execution. Existing viewer failures remain unresolved.
- BOUNDARY: Operational reporting/documentation only. No customer input/output
  contract, service version, activation, prices, payment, provider, budget, schema,
  migration, dependencies or customer-facing menu changes.

## Shared dated-contact direction — 2026-10-24

- BASELINE: Main `1b21ee8`, no open PRs, and successful main workflow
  `40068081359` verified before this bounded follow-up to #153.
- FACT: Shared Word/Excel token detection matches a leading date before the full
  email at the same position. Word can split/mark the address internally and
  mistake its remaining domain for English prose; Excel can choose left alignment.
  The initial focused baseline reproduces 11 failures in 15 cases.
- CHANGE: Consume complete HTTP/www/ASCII email tokens before dates. Word keeps
  one LTR contact run in Arabic paragraphs, headings, captions and tables; native
  worksheet cells retain exact text with prose-aware alignment. PowerPoint reuses
  the shared matcher, removing its duplicate expression while preserving #153's
  complete-token boundaries. No additional display controls enter XLSX data.
- LOCAL PASS: 228 focused native/unit cases, 24 existing builder/architecture
  checks and five actual Word/PDF renderer checks with the configured local binary.
  The new PDF gate verifies displayed glyph order for all three dated email
  addresses in both paragraphs and native table cells, not logical extraction alone. New tests cover template/non-template, literal/professional date modes,
  source immutability, save/reopen, year/day-first addresses and English/standalone
  controls. Full exact-head PostgreSQL/Redis/native-worker CI required before merge.
- VISUAL: Before/after synthetic Word and Calc files rendered with bundled
  LibreOffice. Professional Word paragraphs/tables display complete dated email
  addresses correctly. Literal Word retains exact text with no new controls but
  LibreOffice still reorders these weak-leading contacts. Calc also reorders portions
  of numeric-leading addresses
  inside Arabic cells; this was present in the baseline and remains a known failed
  viewer case. Logical alignment/text assertions do not certify visual XLSX quality.
- CI QUALIFICATION: Run `40112787087` passed 3257 cases but failed one real draft
  replay test. Its helper re-signed initData for every request, allowing identical
  operations to acquire different auth timestamps across a second boundary. Cache
  one signed launch string per test session, matching intake.js and the existing
  memory-FSM fixture. Preserve the two-200/equal-response and single-purchase
  assertions; add a deterministic test that a changed signed payload remains a
  stale replay and cannot mutate the saved draft. Production replay policy stays
  unchanged. 27 injected-memory HTTP cases pass in a DB-free isolated harness;
  fresh full hosted DB/Redis qualification is still required.
- BOUNDARY: Native text direction only; no schema, service version, prompt, provider
  call, payment, budget, price, migration or dependency changes. Worker-only rollout
  through existing operations checks. Production deployment, live-provider and
  Microsoft Word/Excel/PowerPoint mobile acceptance NOT RUN here.

## PowerPoint dated-contact fidelity — 2026-10-24

- BASELINE: Main `2b8b375` verified with no open PRs; hosted baseline run
  `40032836984` passed. This is source evidence, not a production rollout claim.
- FACT: Arabic PowerPoint paragraphs insert invisible date direction marks inside
  supplied URLs/email addresses containing ISO dates. Native reopen reproduces
  changed contact strings in titles, cover/content bullets and table cells.
- CHANGE: Match complete HTTP/www/email contacts before numeric dates. Leave
  contact characters exact and detect prose direction after removing whole
  identifiers, including date-leading email addresses. Direction boundaries wrap
  free dates or a date-leading email as one complete token, never its interior.
  Reuse the Word date pattern (hyphens/slashes, year-first/day-first and digit script).
  English prose and standalone LTR identifiers retain their text. No parsing or
  calendar inference; the validated source plan remains unchanged.
- LOCAL PASS: 139 focused PowerPoint unit cases, four existing native quality
  checks and three architecture gates. New cases reopen/save/reopen native PPTX;
  regression reproduced on the baseline, with supported fixtures passing after
  the correction. Existing density gates remain enforced. Three synthetic
  cover/content/table slides rendered with bundled LibreOffice were visually
  inspected: date notation, whole date-leading email and complete URL display
  correctly with no observed clipping. This is not Microsoft Office qualification.
- BOUNDARY: Native rendering only; no prompt, input/output schema, service version,
  AI call, provider, payment, pricing, migration or dependency change. Full hosted
  PostgreSQL/Redis/native-worker checks required before merge. Microsoft
  PowerPoint/mobile visual behavior and real-provider acceptance NOT RUN here.
- ROLLOUT: Worker-only after source verification, following existing operations
  checks and preserving admission/settings. No server deployment performed here.

## Standard Word report title scale — 2026-10-24

- BASELINE: PR #151 merged as ade24addf42c56507bb7d1d8a0c1ad5f93436356;
  hosted checks passed 3204 tests and 34 native worker cases. This confirms bot
  source behavior, not operator deployment or Telegram mobile acceptance.
- FACT: The owner's generated project report preserves requested facts and its
  editable task table, but a 28-point modern title wraps with excessive emphasis.
- CHANGE: Named standard-document designs cap title styles at 24 points and use
  20-point title runs above 30 characters, setting both Latin and complex-script
  sizes. Keep full title text, subsequent titles/page breaks, body and tables.
  Resume typography, unthemed exports and literal no-title exports are unchanged.
- BOUNDARY: Native rendering only; no prompt, validated plan, service version,
  AI call, reservation, provider, migration or dependency changes. Do not infer
  semantic redundancy to delete customer headings/captions.
- GATE: 67 local title/template/CV/PDF-title checks pass with the configured local
  LibreOffice binary. Arabic/English report fixtures rendered and visually reviewed.
  Full hosted/native CI required before merge; worker-only rollout after bot home.
- CI: Run 40028631796 exhausted the 20-minute job budget after slow Office package
  setup and stopped at 49 percent of pytest without an observed test failure.
  Allow 30 minutes for setup plus the unchanged full/native gates; no test is skipped.

## Compact bot home with Mini App intake — 2026-10-24

- OWNER: Continue service quality work and simplify the bot now that services live
  in the Mini App. Main ee6bd4a verified before this bounded navigation round.
- FACT: Owner's new Arabic PDF Word result has one title, exact editable table
  values and complete notes. A separate generated Word report preserves supplied
  facts but has an oversized title and a redundant table caption; those rendering
  improvements remain a separate round, not bundled into navigation.
- CHANGE: When both Mini App URL and intake are enabled, the home keyboard and
  inline menus show Services, My orders, Support and Help. Services and /start
  offer an authenticated inline Web App launch; no simple reply-keyboard launch.
  Welcome/help explain app ordering and chat delivery, with payment-mode copy.
- COMPATIBILITY: Missing URL or disabled intake retains the complete bot catalog
  and six-item home. Historic callbacks, language/balance commands, admin entry,
  support, saved drafts and bot fulfillment/decisions remain supported. No order,
  payment, provider admission, budget, service contract or database changes.
- GATE: AR/EN UI unit checks and real dispatcher tests for launch, drafts and
  payment copy; hosted full/native CI required before merge. Bot-only rollout;
  existing customers receive the new reply keyboard after /start or /menu.
  Actual inline launch on Telegram mobile requires operator confirmation.

## PDF Word opening-title presentation — 2026-10-23

- FACT: Main 0d54649 verified. Owner deployed v7 and resumed provider admission.
  The live Arabic PDF conversion preserves the complete editable cell matrix and
  notes but repeats the document title as its first section heading.
- CHANGE: After existing plan validation/review, omit that opening heading only
  when the source has one exact whitespace-equivalent title line and the candidate
  has exactly two occurrences. Keep the main title, tables and reviewed plan.
  Numeric/contact titles, real repetitions, later headings, page breaks, resume
  layout and heading-only documents retain their existing presentation.
- BOUNDARY: This is a native rendering correction with no prompt, schema, service
  version, pricing, enabled state, dependency, budget or financial-policy change.
  PDF Word remains v7; existing v7 jobs keep the same validated input/output contract.
- GATE: Real PDF-to-DOCX regression plus Arabic/English rendered fixtures, protected
  tokens, repeated source headings and existing fidelity/table/lifecycle checks.
  Hosted full/native checks before merge. Worker-only rollout; preserve the active
  provider admission state. No additional provider call is required for cleanup.

## PDF to editable Word tables — 2026-10-23

- OWNER: Continue output-quality improvements after the Mini App chat fix.
- FACT: Main b5fe4ce verified. Reviewed live portfolio output flattened the
  synthetic PDF table to bullets; the PDF Word plan did not permit tables even
  though the shared Word builder already supports editable native tables.
- CHANGE: PDF-to-Word v7 uses the bounded existing Word document contract and
  includes every visible table/header/cell/block in numeric/contact fidelity.
  Clear extracted tables may become native tables; ambiguous/oversized structure
  remains complete text. No original-page-layout or scanned-table claim.
- ACCEPTANCE: The existing pdf_word case now requires its exact editable cell
  matrix, including leading zeros, decimals, row and column associations. No
  additional live calls/cases or budget changes. Paragraph-only output no longer
  passes that fixture. Real provider acceptance remains a deployment gate.
- GATE: Focused real-PDF/DOCX, fidelity/bounds and output-contract tests; hosted
  job settlement/retry and version-upgrade tests plus full native worker checks.
  Preserve prices, enabled state, credit/history and provider admission state.
- ROLLOUT: Drain active work before updating API/bot/worker together. No migration,
  dependency, schema input, price, payment policy or provider configuration change.

## Mini App return to result chat — 2026-10-23

- OWNER: Completed-order chat button appears unresponsive on Telegram mobile.
- FACT: The shared chat action opened a validated bot link without closing the
  Mini App; modern Telegram clients no longer close it automatically.
- CHANGE: Open the validated bot chat first, then explicitly close the Mini App.
  Missing/unsupported link APIs retain the return-to-launching-chat fallback.
  Shared result-review and orders actions use the same behavior.
- GATE: Synthetic browser checks cover open-before-close, throwing/missing link
  API, untrusted URLs and unchanged service-entry handoff. Actual mobile behavior
  requires operator confirmation after API-only deployment. No provider, payment,
  service version, migration or bot/worker configuration change.

## Automatic document intake and service execution review — 2026-10-23

- OWNER: Review all services and make AI use depend on the task; remove customer
  engine choices while retaining meaningful output, fidelity and consent choices.
- FACT: Main 267803a and no open PRs verified. Operator deployed it successfully;
  two real Word/PPTX requests failed provider validation with full credit release.
  Their exact rejection categories/content were not persisted and remain UNKNOWN.
- CHANGE: Word/Excel v9, PDF v6 and Word/PDF v4 intake hide engine-mode controls;
  default automatic improvement and explicit literal-export directives share one
  pure routing contract. Legacy payloads and saved schema positions stay valid.
- FOUNDATION: Optional legacy-only leaf fields remain server-validated; unchanged
  false defaults normalize without version-bumping unrelated services. No migration,
  new dependency, provider budget, price, enablement or payment-policy change.
- DIAGNOSTICS: Separate content-free schema/quality rejection events; validated
  missing source information stops with needs_information after one settled call,
  before quality/correction calls. No silent native fallback or relaxed fidelity.
- REVIEW: docs/SERVICE_REVIEW.md maps all 16 services. Historical uploaded tests:
  29/29 full portfolio PASS; later focused summary failure then PASS. These do not
  certify the new source or 100% arbitrary/live provider/mobile/output success.
- GATE: Local unit/intake/privacy/architecture checks, exact-head full hosted
  PostgreSQL/Redis plus native worker checks before merge; isolated live acceptance
  and artifact inspection after API/bot/worker rollout. Preserve active orders,
  administrator settings and intended provider admission state.

## Mini App native test-credit result decisions — 2026-10-23

- FACT: Live main 7c92dee verified; owner continues the organized Mini App journey.
  Previous production/mobile rollout is not independently verified here.
- CHANGE: Explicit result consent, prepared-file delivery approval, structural
  continuation and two-step cancellation inside Mini App, using existing engine.
  Existing intake/confirmation flags only; Stars and missing-preview fallback stay
  in bot. No new reserve, financial policy, migration or dependency.
- SECURITY: Owner/purpose/one-hour proof binds exact Result, payment and monotonic
  Job attempt, checked under customer/order/job locks. Notification updates do not
  stale consent; identical later worker rounds do. No provider/Telegram HTTP call.
- REPLAY: At most one decision applies. Lost committed response is ambiguous;
  frozen same-decision retry returns 409 and directs refresh, not a durable receipt.
- LOCAL PASS: 119 focused unit cases, three architecture gates, global lint/
  format/diff checks and synthetic native/legacy browser journeys with consent,
  AR/EN, accessibility, responsive layouts, stale/late/auth and ambiguous retries.
  Hosted PostgreSQL/Redis financial/race, cached-delivery and postcommit tests
  are required before merge; results recorded in the PR.
- ROLLOUT: API only; preserve bot/worker/provider/payment/proxy configuration.
  Actual Telegram/mobile consent, file delivery and output quality remain separate.

## Mini App read-only result review — 2026-10-23

- FACT: Live main 3f8e843 and no open PRs verified; owner asks to continue the
  organized Mini App journey. Prior tracking deployment remains unverified here.
- CHANGE: Owner-bound waiting-result review with complete existing AR/EN summary
  and validated stored PNG first-page image; explicit scope and missing-image hints.
  Approve/cancel and result delivery remain in existing bot contracts.
- BOUNDARY: Existing intake flag, signed fresh identity, origin/rate/lock/deadlines,
  registered unbanned owner, current phase/result and post-storage snapshot checks.
  No raw storage keys, original files, continuation or cost payloads; no provider,
  Telegram, preview generation, financial or FSM-data write from this endpoint.
- LOCAL PASS: 110 focused tests, global lint/format/diff and three architecture gates.
  Synthetic catalog/tracking/confirmation/review browser journeys pass; full text,
  safe PNG, first-page scope, AR/EN accessible responsive themes, focus/back/filter,
  aborted/late response isolation and auth privacy. Review images inspected.
- GATE: Hosted PostgreSQL/Redis structural/visual repeated-read qualification must
  preserve reservation, job/result/notification, files and independent bot support
  state before merge. No new environment flag, migration or dependency.
- ROLLOUT: API only; preserve bot/worker/provider/payment settings and edge/proxy.
  Real Telegram/mobile, full output-quality P0 and commercial payment acceptance
  remain separate; native review decisions are not implemented in this slice.

## Mini App order tracking and next actions — 2026-10-23

- FACT: Live main d7eb612 and no open PRs verified. Operator reports applying the
  preceding confirmation update; independent VPS/mobile verification NOT RUN.
- CHANGE: All/In progress/Finished filters, state-specific next steps and safe
  same-bot chat actions; historical order payment amounts retain SAR/Stars labels
  across current price/mode changes. No automatic payment or repeated submission.
- READ CONTRACT: Separate eight-active/eight-other recent owner windows in one
  SQL snapshot, stable creation/ID ordering, explicit displayed-count limits.
  Unknown states remain visible in All; disabled services retain order history.
  No inputs/results/storage/terms/error payloads or order/job/ledger writes.
- LOCAL EVIDENCE: 92 focused unit cases, three architecture gates, global lint/
  format/diff; synthetic browser catalog, confirmation and tracking PASS, including
  filter/language/focus preservation, history labels, state changes, safe chat
  actions, privacy, unknown/empty states, AR/EN accessibility and responsive themes.
  Hosted PostgreSQL window/privacy/read-only tests required before merge.
- ROLLOUT: API only, no flag/configuration/migration/dependency change. Preserve
  bot/worker/provider/payment settings and proxy/edge networks. Real Telegram
  mobile/result quality and commercial payment acceptance remain separate.

## Explicit Mini App test-credit confirmation — 2026-10-23

- OWNER AUTHORITY: Continue the organized Mini App service journey and retain the
  bot for chat delivery/support; merge reviewed ready changes.
- CHANGE: Default-disabled MINIAPP_CONFIRM_ENABLED extends shared intake with
  complete review, current test-credit price, explicit consent and a receipt linked
  to Orders. Stars retains existing bot confirmation/invoice/receipt.
- INVARIANTS: Owner-bound short-lived revision proof, shared FSM lock/rate/deadline,
  server-side current admission and existing orders.engine.submit. Durable order
  replay recovers ambiguous commits/cleanup without duplicate reserve or deleting
  a newer draft/support session. No provider/Telegram/payment API call from HTTP,
  migration, dependency, wallet-policy or production configuration change.
- LOCAL EVIDENCE: 141 focused unit cases; synthetic consent/ambiguous-success
  receipt, catalog and legacy intake journeys pass AR/EN, accessibility and
  responsive light/dark checks; three architecture gates and global lint/format.
  Hosted PostgreSQL/Redis financial and bot/API race tests required before merge.
- NOT RUN: VPS rollout, real Telegram/mobile consent/file delivery and live
  provider/output qualification. Output-quality P0 and commercial Stars acceptance
  remain open.

## Shared Mini App request drafts and uploads — 2026-10-23

- FACT: Main 31c592e and no open PRs verified at start; owner asks to continue
  after the category/navigation slice. Production UI deployment is not confirmed.
- CHANGE: Optional schema-driven Mini App intake into the same Redis FSM/lock as
  chat: text/choices/conditional fields, validated owner-bound uploads, review,
  edit/abort and bot confirmation handoff. Shared draft snapshot/upload helpers;
  no HTTP order submission, invoice, wallet write, provider call or new migration.
- SAFETY: Signed fresh identity and same-origin requests, existing rate/ban and
  service/payment/AI gates, bounded bodies/time/quotas, atomic Redis state/expiry,
  revision/operation replay checks, and invalidation of old bot confirmation keys.
  Default MINIAPP_INTAKE_ENABLED=false; enable only for the reviewed rollout.
- PASS LOCALLY: 142 focused mocked HTTP/FSM/file/review/recovery checks; existing
  catalog and new intake browser journeys cover replay/failure, owner isolation,
  uploads, edits, private-data removal, AR/EN and responsive light/dark layouts.
  Five synthetic intake screens pass automated accessibility rules; review images
  inspected. Three architecture gates, Ruff, JS syntax/format and diff checks pass.
  These are not live Telegram/payment acceptance.
- GATE: Full exact-head hosted workflow, including new PostgreSQL/Redis/dispatcher
  scenarios, before merge. Rebuild API/bot only; preserve worker/provider/budgets,
  financial history and proxy networks. See docs/MINI_APP.md for rollout/rollback.
- NEXT: Dedicated real mobile acceptance; later in-app confirmation/payment and
  delivery using existing contracts. Professional output-quality P0 remains open.

## Mini App service presentation — 2026-10-23

- FACT: Live main def9e18 and no open PRs verified at start. Owner requests a
  simple, organized customer experience and a clear role for bot chat.
- CHANGE: Category-first catalog, normalized search, concise priced service
  details, Services/Orders/Account navigation, recent orders and clear credit
  labels. Group registry categories rather than named services; preserve verified
  bot handoff, selection/back/focus, payment gates and paused/mixed availability.
  Clear stale private views on authentication/ban rejection during refresh.
- PASS LOCALLY: Headless Chromium with synthetic Telegram/API covers grouping,
  search, selected-service handoff, focus/back/language, refresh/error privacy,
  Stars/empty/unknown/untrusted data and AR/EN light/dark at 320/390/768px.
  Review images inspected; 54 existing DB-free Mini App/bot unit checks, three
  architecture gates, Ruff, JS syntax/format and diff checks pass locally.
  No production Telegram/provider claim is made.
- GATE: Complete exact-head hosted workflow before merge. UI rollout rebuilds API
  only; preserve production
  environment, proxy networks, provider state and all financial history.
- NEXT: Bot retains input/files, authoritative review/confirmation, payment,
  delivery and support. Native Mini App drafts/uploads remain a dedicated slice;
  professional output-quality P0 remains unchanged. See docs/MINI_APP.md.

## Mini App service-to-chat request bridge — 2026-10-23

- FACT: Live main a26eb68 verified; no open PRs at start. Owner reports phase-1
  HTTPS/menu deployment and initial display success. Full mobile/payment/provider
  acceptance remains separate; professional output-quality P0 is unchanged.
- CHANGE: Add an optional configured same-bot request link in service details,
  using public Telegram start payloads. Reuse guarded bot intake/current gates;
  preserve active drafts and recover pending prompts. No purchase on opening,
  HTTP mutation, browser uploads, new payment engine, migration or dependency.
- PASS LOCALLY: 54 DB-free Mini App auth/assets/config/entry checks, three
  architecture gates, global Ruff lint/format, JS syntax and diff checks.
  Headless Chromium smoke covers 320/390px, AR/EN selected-service links,
  absent/malicious URL fallback and prior navigation. Telegram/API mocked.
- GATE: New PostgreSQL dispatcher/replay/admission tests and the complete exact-head
  hosted workflow required before merge. Actual Telegram handoff acceptance and
  production rollout are not claimed. Dedicated in-Mini-App drafts/uploads are next,
  not completed by this bridge. See docs/MINI_APP.md.

## Telegram Mini App — phased customer interface (2026-10-22)

- OWNER: Approved the Mini App roadmap alongside, **not instead of**, P0 professional
  deliverable/output quality and service acceptance. Keep the existing Telegram bot,
  registered 16 services, wallet, orders, payment gates and customer history authoritative.
- SLICE 1: Read-only same-origin mobile Mini App catalog, verified Telegram signed
  initData, private recent order overview, test-credit display and AR/EN responsive UI.
  Purchasing and uploading intentionally stay in the bot pending dedicated contractual
  work; no false launch/Stars qualification or automatic production change.
- GATES: Hosted exact-head CI; invalid/future/expired/duplicate auth; real
  Telegram iOS/Android, private ownership, banned account, service activation and
  provider-pause UX; production remains unchanged. Follow \`docs/MINI_APP.md\`.
- NEXT: Dedicated generic drafts/file validation/consent slice; later reuse existing
  Stars flows, true mobile file-delivery acceptance and BotFather HTTPS menu launch.
  Quality P0 tracked in issue #124 remains the first launch gate.

# Master engineering roadmap

## Mini App navigation review — 2026-10-23

- FACT: Owner requests continued implementation from the latest review. Main d905c7e and draft Mini App PR #138 head 1a9972d verified. Its latest hosted run 39780251917 was cancelled during pytest; later checks were skipped, not passed.
- CHANGE: Preserve service detail across language changes; add in-page and Telegram BackButton navigation with selected-category and keyboard-focus restoration. Keep price and AI availability hints on details. Localize navigation/accessibility labels and loading, authentication failure and outside-Telegram notices even before overview succeeds.
- PASS LOCALLY: 24 existing DB-free Mini App auth/assets/entry checks, JavaScript syntax, global Ruff lint/format and diff checks. Executable jsdom journeys cover AR/EN details, both back paths, focus/category retention, tab resets, price/pause hints, bot return and translated failure/outside states without additional API calls.
- LIMIT: Chromium download unavailable; DOM simulation is not browser/mobile visual qualification. PostgreSQL-backed ownership tests, full hosted verification, real Telegram iOS/Android and formal Arabic provider rerun remain open. No checkout, upload, provider call, production deployment or merge in this round.
- Evidence: [scope and validation](REPORTS/2026-10-23-miniapp-navigation.md).

## Formal Arabic rewriting register qualification — 2026-10-22

- FACT: Native review of the earlier representative ZIP accepts proofreading, both translation samples and the exact-source two-page Word/PDF export. Formal Arabic rewriting retains colloquial grammar (`ولا ترسلونه`) despite an accepted model review and operational PASS. The new summary-only ZIP separately passes generation/review with three correctly grounded points, two calls and calculated usage 0.003909 SAR; this qualifies that sample, not all summaries or a deployment.
- CHANGE: Clarify formal Arabic rewriting as natural Modern Standard Arabic syntax, including transformation of colloquial constructions and preservation of prohibition strength/conditions. The same task contract reaches content review, which should reject remaining colloquial grammar as quality. Respect direct address and literal quotations; retain proofreading/casual register and already suitable formal prose. No word blacklist or deterministic grammar guarantee.
- PASS LOCALLY: 64 focused professional-quality/gateway/acceptance checks, three architecture gates and global lint/format/diff. Add the observed failure to existing scripted correction/refusal tests and three valid-register unit cases; two inherited parameterized PostgreSQL scenarios require hosted full checks before merge.
- LIMIT: Scripted verdicts prove pipeline behavior, not real model judgement. Build the worker image and rerun only editing_rewrite in isolation; inspect the actual result before qualification. Keep contract/version, per-call budgets, one-correction envelope, prices/gates, dependencies, migrations and production containers unchanged.
- Evidence: [review finding and bounded improvement](REPORTS/2026-10-22-formal-arabic-rewrite.md).

## Selected summary point limit in provider schema — 2026-10-22

- FACT: Operator's 6d7323b summary-only run and uploaded report both record two generation rejections as `summary_point_limit`, no delivered artifacts and zero active orders/reserved synthetic credit. Calculated usage is 0.005908 SAR. Exact candidate content/count is unavailable. Code advertises maxItems=7 for short summaries while the prompt and runtime require at most three: a reproduced schema contradiction.
- CHANGE: Specialize the generated points field to the selected 3/7 bound, shared by initial generation and the existing correction. Retain a fixed point-limit diagnostic before field-length rejection and the existing post-validation guard. No truncation, extra retry, relaxed point/reference/numeric/compression rule or content logging. Accepted payloads, service version, prices/gates and prepared replay remain unchanged; only the provider's declared constraint is corrected.
- PASS LOCALLY: 58 focused summary/reference/acceptance checks (nine new), three architecture gates and global lint/format/diff. Four scripted real-gateway cases verify identical selected maxItems on both generation attempts, review only after a valid correction, and per-call admission/settlement. Add two PostgreSQL order/replay/capture/release/cleanup cases; hosted full checks required before merge.
- LIMIT: This fixes the observed contract inconsistency, not proof of live-provider success. Build the new worker image and rerun summary in isolation without replacing production containers or changing pause/budgets. The uploaded ZIP contains only this failed report; the prior five passing outputs remain unreviewed.
- Evidence: [finding, fix and remaining acceptance](REPORTS/2026-10-22-summary-point-limit.md).

## Specific content-free summary validation diagnostics — 2026-10-22

- FACT: Operator's 497edd9 targeted run passes five of six representative cases. Summary fails generation twice as `provider_invalid` with only `constraint`; no candidate text or detailed validation cause was retained. Run reports ten calls, calculated usage 0.016179 SAR, zero active orders/reserved credit, production pause unchanged. Five passing outputs still require inspection of the ZIP.
- CHANGE: Assign seven fixed summary validator codes through the existing diagnostic-category declaration. The same codes reach isolated diagnostics and the existing bounded in-memory correction request. Preserve accepted payloads, original JSON schema and validation order, source references/values, point/compression limits, review, per-call accounting and one repair. No raw exception, candidate or source content added to diagnostics.
- PASS LOCALLY: 49 focused summary/reference/acceptance checks (15 new), including each rejection class, successful correction or persistent invalidity after exactly two calls, and per-call reservation/settlement mocks. Full hosted suite and worker qualification required before merge.
- LIMIT: This makes the next rejection diagnosable; it does not identify or fix the unknown historical model error. Rebuild the worker image before a targeted isolated summary rerun; do not replace production containers or change settings. Contract/version, prices, dependencies and database schema stay unchanged.
- Evidence: [diagnosis scope and rerun procedure](REPORTS/2026-10-22-summary-diagnostics.md).

## Representative editing, translation and multi-page acceptance — 2026-10-22

- FACT: Operator reports successful deployment of 4a53ceb with healthy application services; native inspection of the subsequent PPTX ZIP confirms three English slides, exact order/amount values and the unapproved payment meaning. This qualifies that synthetic sample, not all input lengths or mobile Office behavior.
- CHANGE: Strengthen six existing cases without adding services/jobs: English proofreading with errors, formal rewriting of colloquial Arabic, actual translation in both directions, a twelve-paragraph summary and a long bilingual direct Word/PDF source. Require multiple PDF pages and all twelve section markers. Reject unchanged/whitespace-only revision or translation files only for these known-change fixtures, and include fixed manual review criteria in the report.
- PASS LOCALLY: 83 focused acceptance checks, three architecture gates, global lint/format/diff and a real native Word/PDF export. Source preservation and visual review remain separate from live-provider output quality. Two added DB scenarios require hosted checks: echo rejected despite an accepted scripted model review, and native long-source export with no provider calls.
- LIMIT: Existing 29 cases, 16 services, SAR 5/96-call run caps and per-job limits remain; longer sources can cost more. No production service contract, price, setting, dependency, migration or container change. These operational files are already mounted read-only by the isolated wrapper. Live six-case results must be inspected before qualification.
- Evidence: [scope and readiness limits](REPORTS/2026-10-22-representative-acceptance.md).

## Uploaded service-output review and PowerPoint language preservation — 2026-10-22

- FACT: Uploaded ZIP matches all 45 artifact hashes and records 29/29 cases, 16 services, 40 calls and zero pending accounting. Visual review covers all 16 PDF pages, three unpaired DOCX pages, three PPTX slides and 12 workbook tabs. Actual native PPTX translates the English fixture into Arabic despite the existing source-language contract; model review accepted it. Native checks passing do not certify professional content.
- CHANGE: Conservative single-script AR/EN source hint and whole-deck opposite-script rejection, after contact exclusion and numeric restoration. Expose a fixed language diagnostic/schema/prompt hint and reuse the one existing repair. Mixed/short/other-script inputs stay with semantic review. Preserve all service/admin/financial contracts and prepared replay.
- PASS LOCALLY: 140 focused PowerPoint/repair checks (22 new), uploaded deck reproduces and now rejects specifically for source language, three architecture gates, lint/format/diff. Four DB order-flow cases added; NOT RUN locally. Full hosted suite required before merge; actual updated-provider PPTX rerun remains open.
- LIMIT: No source-file attachment edits, server/provider calls, new dependency or version/schema migration. Secondary office rendering resolved false Arabic-order/leading-zero preview anomalies. Correct-input editing, same-language translation and very short documents remain acceptance gaps.
- Evidence: [native output review, observed defect and verification](REPORTS/2026-10-22-native-service-acceptance-review.md).
- HOSTED LIMIT: First run 39680325972 prints 2893 tests and 34 native-worker passes but is cancelled just beyond the 15-minute job cap; it is not a successful workflow. Allow 20 minutes for the same complete checks and require a successful rerun before merge.

## Acceptance bind-mount readability preflight — 2026-10-22

- FACT: Operator's b05d60b acceptance attempt failed importing `/opt/app/app/ops/service_acceptance.py` with PermissionError before service cases ran; the subsequent result-folder copy failed because no results existed. Earlier checkout commands used umask 077, a plausible cause; host file modes were not inspected here.
- CHANGE: Read one byte from both exact read-only acceptance mounts using the existing worker identity before any SQL, test DB creation or backup directory. Reuse the mount array for execution; fail with a bounded diagnostic and a chmod 0644 command for those two public source files if the probe/container cannot start. No automatic chmod, root execution or provider call.
- PASS LOCALLY: Three subprocess wrapper regressions cover unreadable mounts, container-start failure and successful preflight reaching the existing provider-pause gate. Assert no test resource creation, unchanged worker identity and closed stdin. Shell syntax, architecture gates and global lint/format/diff pass; full hosted verification required before merge.
- LIMIT: Docker unavailable locally; subprocess tests use a fake CLI. Real operator rerun is separate. Preserve production pause, prices/gates, test isolation/budgets and prior failed-run accounting/backup data. No application or database schema change.

## GitHub reuse and native PowerPoint table readiness — 2026-10-21

- AUTHORITY/BASELINE: Owner prioritizes service readiness, GitHub reuse and merging ready improvements. Live main b05d60b verified; operator reports successful deployment and healthy application services. Runtime evidence remains operator-reported.
- FINDING/CHANGE: Equal column widths reject a four-record AR/EN table whose ID/amount columns need much less room than its note column. Reuse existing MIT python-pptx native column APIs and Pillow glyph metrics. Compare three bounded candidates, keep at least 90pt per column and equal widths on ties, choose lower total height, then serialize matching widths with an exact integer-EMU total. Reproduced fixture heights fall from 393.2/489.2pt to 297.2pt within the existing 349.2pt limit.
- PASS LOCALLY: 101 focused PowerPoint checks (11 new), 17 existing native compatibility checks in a DB-free harness, three architecture gates and global lint/format/diff. Add AR/EN non-root worker geometry/source/edit-save-reopen qualification; full hosted tests/container checks required before merge.
- LIMIT: Native structure/metrics do not certify actual Office/mobile appearance or live-provider semantics. Preserve source values/order, font minimums, slide limits/count, dense-content rejection, prices/activation, prepared replay and financial/provider settings. No new dependency, vendored code, migration or server change. Six upstream repositories reviewed with license/fit decisions; remaining readiness gates stay explicit.
- Evidence: [upstream review, implementation and remaining acceptance](REPORTS/2026-10-21-github-service-readiness.md).

## Excel contact-aware Arabic reading direction — 2026-10-21

- FACT: Main 9abc34e treats long ASCII contacts as English prose in Excel's direction probe; Arabic notes can become left-aligned/LTR, and Source Excel also forces ASCII-leading Arabic source chunks to LTR.
- CHANGE: Reuse the existing Word identifier matcher only for direction detection in Excel and its Source sheet. Preserve exact values and labels. This improves Text-to-Office Excel, CSV review and PDF-table Excel through the shared builder; Word/PowerPoint already have contact-aware handling. Standalone contacts/dates and English prose remain LTR.
- PASS LOCALLY: 93 focused checks (25 new) and 26 existing Excel quality/filter assertions in a DB-free harness; three architecture gates, lint/format/diff and embedded worker syntax. Two added native-worker cases pass locally; require full hosted tests, migrations and container qualification before merge.
- LIMIT: Native XLSX style/structure and editable readback evidence, not Excel/mobile visual certification or live-provider quality. No contract/version, width/height, price/activation, source normalization, provider/payment, dependency, migration or deployment change. Prepared artifacts replay unchanged.
- Evidence: [affected services, checks and limits](REPORTS/2026-10-21-excel-contact-direction.md).

## PDF section-heading pagination — 2026-10-21

- FACT: Main 070492b can leave an Arabic/English section heading at a page foot with its opening content on the next page. Twelve new boundary assertions reproduce the defect before the fix.
- CHANGE: Keep all heading lines and leading source blank spacers with the first content flowable, allowing the rest of a long section to paginate. Heading-only sections remain independent; oversized prefixes retain the splitting fallback. Preserve text, dates/numbers, styling, contracts/versions, prices, activation and prepared replay. No provider, financial-policy or deployment change.
- PASS LOCALLY: 13 new real-export cases; all eight pages of four before/after AR/EN PDFs rendered and visually inspected. Broader invocation has 116 PASS (includes the new cases) plus 30 ERROR_ENV from unrelated PostgreSQL-dependent setup. Eight existing PDF date/source assertions pass in a DB-free harness; three architecture gates, lint/format/diff and embedded worker syntax pass. Four native-worker assertions pass locally; exact-head hosted full tests and container qualification required before merge.
- LIMIT: Prefixes larger than a page may split to preserve source whitespace and avoid layout failure. This fixes the reproduced section-heading transition; live-provider semantics, arbitrary layout and mobile qualification remain separate.
- Evidence: [pagination finding, checks and limits](REPORTS/2026-10-21-pdf-heading-pagination.md).

## Processing choice before source input — 2026-10-21

- FACT: Main 1688401 provides early mixed-service availability hints, but Text PDF and PDF tables still ask for the source first. Owner requests continuation.
- CHANGE: Text PDF v5 and PDF tables v5 collect mode before text/file through their existing schemas and generic handlers. All four current mixed services now collect their AI-dependent choice before initial source intake. Preserve choices, limits, optional title/order, confirmation and processing; neutral AR/EN PDF source instructions also suit old drafts.
- PASS LOCALLY: 161 focused checks (22 new), three architecture gates and global lint/format/diff. 139 affected dispatcher/lifecycle/upgrade cases collected, including 14 new DB cases; NOT RUN locally (PostgreSQL unavailable). Require exact-head hosted full tests, migrations and native worker qualification.
- COMPATIBILITY: Preserve administrator activation and SAR/Stars prices. Saved v4 drafts keep their schema/index/source but require a fresh version to purchase. Existing prepared historical files replay; unprepared old work cancels/releases under unchanged policy. Drain outstanding work before eventual deployment. No new admission/payment rule, provider/activation change, dependency, migration or deployment. This completes the mode-before-source UX portion of R04, not live output-quality qualification.
- Evidence: [scope, checks and upgrade limits](REPORTS/2026-10-21-mode-before-source.md).

## Early mixed-mode availability hints — 2026-10-21

- FACT: Main 06d900f protects required-AI starts and final admission but does not mark/block unavailable mixed choices during intake. Owner authorizes continuing review improvements.
- CHANGE: Generic validated plugin declarations mark Excel/smart/suggested-heading choices and warn from the first question in AR/EN. Recheck pause/disabled-AI on click; preserve inputs, price, key and edit restoration. Direct paths and legacy direct skip remain usable. Current version/schema matching avoids applying new declarations to historical drafts. Final admission remains authoritative; no fabricated partial-input needs_ai calls.
- PASS LOCALLY: 139 focused checks (35 new), three architecture gates and global lint/format/diff. Ten new actual-dispatcher/DB cases collected (77 affected dispatcher cases total), NOT RUN locally because PostgreSQL is unavailable; require exact-head hosted tests, migrations and native worker qualification before merge.
- LIMIT: R04 early-warning/choice portion only. Source-first field order remains unchanged, with a warning before source intake; moving mode earlier requires a versioned follow-up. Availability hints cover disabled AI/provider pause, not provider health/budgets. No contract/version, price, activation, payment/provider/server or deployment changes. Live Telegram/provider/mobile qualification remains open.
- Evidence: [scope and checks](REPORTS/2026-10-21-early-mixed-mode-availability.md).

## PDF tools shared interactive-content boundary — 2026-10-21

- FACT: R02 from the comprehensive review reproduces on main 3af2a5a: empty AcroForm/Perms declarations and orphan Widgets (including indirect Subtype) pass page extraction. These operations cannot preserve form semantics or signatures.
- CHANGE: PDF tools v4 shares the existing conservative PDF-to-Word declaration/Widget checks, inspecting every source page before merge/extract/rotate. Malformed inspected annotations fail closed; ordinary links remain supported. PDF-to-Word retains its existing per-page inspection and extraction-limit ordering. Existing localized disclosures/errors and input-failure circuit classification apply.
- PASS LOCALLY: 155 focused builder/service/form/rotation/merge checks; three architecture gates, lint/format/diff and embedded worker Python syntax. Four before-fix fixtures reproduce acceptance. Added 12 PostgreSQL rejection cases and v3 prepared/unprepared upgrade coverage; 43 PDF-tools DB cases collected but NOT RUN locally (PostgreSQL unavailable). Hosted tests and worker qualification required before merge.
- SAFETY: Preserve administrator prices/activation and prepared v1–v3 results; incompatible unprepared work cancels/releases under existing guards. No AI, dependency, payment, migration, provider setting or server action. Synthetic fixtures do not validate signatures or prove native/mobile output quality.

- SYNC 2026-10-21: Includes main c9df79b and synchronized #122–123; merge after those PRs. Preserve both roadmap records. 142 current focused PDF tests, architecture gates, global lint/format/diff and embedded worker syntax pass locally. Re-run all hosted tests and the added native PDF-form cases; no production/provider/settings action.

## Professional service value and task-sensitive AI quality review — 2026-10-21

- AUTHORITY: Owner requests reviewing the remaining services and explicitly permits AI where it improves a professional paid result. Keep meaningful content-change consent and internal bounded processing. Source inventory confirms 16 public contracts: nine required AI, four conditional AI and three deterministic operations.
- FINDING/CHANGE: Shared review checked fidelity but lacked a fixed category for identifiable grammar, fluency, organization or selected-tone defects. Add `quality` with task-sensitive guidance; clarify editing and AR/EN translation style/mode expectations. Correct text and literal OCR/table/source outputs are exempt from forced polishing. Preserve existing one-correction envelope, actual per-call cost admission, public contracts/versions, prices, activation, pause settings and cached replay.
- PASS LOCALLY: 35 focused gateway/professional-quality tests (15 new) and 505 broader service/source checks. Broad invocation also has five FAIL_ENV native exports (`document_render_unavailable`, LibreOffice absent) and 41 unrelated autouse-DB fixture errors (PostgreSQL absent). All 41 existing pure Excel/PPTX builder assertions pass in an isolated DB-free harness. Three architecture gates, lint/format/diff pass. Counts overlap; no full-suite PASS claim. Twelve new DB-backed repair/rejection/single-settlement/cost/cache/cleanup scenarios collected but NOT RUN locally; exact-head hosted checks required before merge.
- LIMIT: All model verdicts in local tests are scripted; these prove orchestration, not real semantic/style judgement. No live-provider calls, production changes or native mobile certification. The source review matrix covers all 16 services and explicit remaining value gates; #120 PDF/image and #121 PDF forms remain separate pending rounds.
- Evidence: [professional service review and 16-service acceptance matrix](REPORTS/2026-10-21-professional-service-review.md).

- SYNC 2026-10-21: Reconciled with main c9df79b, preserving #125–126 draft review/editing. Historical observations above stay scoped to their baseline; new combined-source hosted verification is required before merge.

## Generic editing of unsubmitted input — 2026-10-21

- FACT: Main 05f4ebb shows the input review, but changing inputs still requires a new draft. Owner requests continuation of the review improvements.
- CHANGE: Add generic active-field editing and return-without-changes. Preserve unrelated inputs, recollect explicit transitive conditional dependencies and rotate callback/purchase keys before edits/restores. A durable owner/key check blocks editing any accepted order, including invoice/FSM failure windows. Reuse collection/skip/upload/Done and pending-send recovery. No service-specific core branches or price/version/payment/provider/deployment changes.
- PASS LOCALLY: 107 focused checks (34 new editing cases), three architecture gates and global lint/format/diff. Eight new actual-dispatcher/DB cases collected, NOT RUN locally because PostgreSQL is unavailable; require hosted one-purchase/stale-key/zero-admission-during-edit evidence before merge.
- LIMIT: Final admission still validates undeclared cross-field relationships and availability. Orphan uploads follow existing age expiry. Real Telegram, live-provider/mobile quality, Stars checkout/refund and deployment remain unqualified here.
- Evidence: [scope and checks](REPORTS/2026-10-21-draft-editing.md).

## Draft input review before purchase — 2026-10-21

- FACT: Confirmation on main 272c511 shows service/price but omits collected choices. Owner prioritizes professional deliverables and a clear paid journey.
- CHANGE: Generic active-field AR/EN summary shows selected output/mode, bounded titles/orders/counts and received text/upload sizes. Preserve original payment text, plain-text parsing, callback keys, pending-send recovery and all acceptance/financial/service contracts. No bulk content or storage keys in the summary.
- PASS LOCALLY: 73 focused checks (18 new), three architecture gates and global lint/format/diff. A broader invocation has the same 73 passes plus 37 unrelated DB-fixture setup errors because local PostgreSQL is unavailable; full hosted checks remain required.
- LIMIT: R05 summary subtask only; earlier-field editing and early mixed-mode availability remain open. Input review does not establish final admission or generated-output quality. No provider/server/payment activation or deployment.
- Evidence: [scope, checks and limits](REPORTS/2026-10-21-order-review-summary.md).

## Clarify PDF conversion and document-image quality decisions — 2026-10-20

- FACT: Operator's full d63d896 run passes 27/29 cases, including PowerPoint, Word and Text PDF. PDF-to-Word emits a schema-valid missing_information=true which its content review accepts; the service then rejects it. Enhancement independently declines with enhancement_not_improved; the existing quality guard intentionally delivers no image and releases credit on that path. Neither historical response text nor image-assessment reasoning is retained.
- CHANGE: PDF-to-Word v6 requires a document for the already extracted conversion input. Missing/null body or missing_information=true gets the fixed pdf_word_missing_body schema error and enters the existing one-repair envelope before semantic review. Explain sparse table cells/notes/fragments as valid text to preserve without added context. Expose a fixed pdf_word_source_tokens diagnostic while retaining the exact prior numeric/contact regexes, counts, text/page/image/form guards, editable builder and semantic review.
- IMAGE POLICY: Enhancement v4 explicitly accepts meaningful improvement in paper-illumination uniformity/background texture as well as legibility/edges, even when the original is already readable. Expected luminance changes do not waive preservation of characters, numbers, marks or color-coded distinctions. Reject trivial/no improvement and uncertain fidelity through the existing none path. Native processing, evidence order, source bytes, output files and call allowance are unchanged; the historical assessment reasoning remains unknown.
- SAFETY: Persistent PDF refusal fails as provider_invalid with no file; no fallback, invented facts, increased call/cost caps, pricing/activation change, provider unpause or production deployment. Prepared PDF v5/image v3 files replay; unprepared old work cancels/releases under existing version policy, retaining admin overrides. An image decline is not positive output qualification and still requires review.
- PASS LOCALLY: 132 focused conversion/native/source/repair/form/image checks, 30 existing PDF fidelity checks and three architecture gates; global lint/format/diff checked. The unchanged synthetic contrast candidate demonstrably reduces blank-paper luminance variation and retains dark stroke cores; these metrics do not prove character fidelity. Thirty-eight PostgreSQL conversion/image tests collected, NOT RUN locally, covering repair/rejection/settlement/replay and v5/v3 upgrades. Hosted qualification required before merge; simulated provider tests do not establish live-model correction or image quality.
- LIMIT: Conversion retains the supplied extracted text, including incomplete notes, rather than requesting absent authoring facts. It does not establish original layout/table reconstruction, reading order, name/meaning accuracy or source coverage. Latest whole-portfolio live qualification remains REVIEW_REQUIRED until outstanding cases and output quality are resolved.

## Bounded contextual numeric reuse in PowerPoint v7 — 2026-10-20

- FACT: Operator's targeted c69bf5f run reports zero added numeric/contact values and exactly two excess numeric occurrences in third-slide bullets on both attempts. Word/PDF passed the previous live run. Rejected response text/meaning is not retained, so the exact sentences and whether the repetition was useful remain unknown.
- POLICY CHANGE: PPTX v7 deliberately permits each exact numeric literal one additional use across the deck, on a different slide. Each slide keeps the original source occurrence budget; contacts keep the original whole-deck budget. New/changed values, in-slide excess and further repetition still fail. This accepts normal contextual recap patterns without deleting content. Prompts explain the limit; mandatory semantic review still checks meaning, coverage, duplicate records and padding.
- CHANGE: Production validation and isolated diagnostics share the same content-free violation iterator. The acceptance fixture now requires both original ID/amount literals in native output, including editable table cells. Version bump preserves administrator price/activation overrides, replays prepared historical files and cancels/releases unprepared old-version work under existing policy.
- PASS LOCALLY: 204 focused policy/reference/native/diagnostic/repair/acceptance checks, 17 existing native layout/quality checks and three architecture gates; global lint/format/diff clean. Added PostgreSQL cases exercise accepted context versus a simulated semantic rejection of reversed payment meaning through the normal review gateway, per-call settled cost, single capture/release and cached replay. Added v6 upgrade cases; 33 PPTX DB tests collected, NOT RUN locally (PostgreSQL unavailable). Full hosted qualification required before merge.
- LIMIT: This changes presentation policy, not source facts or exact-value matching. Token budgets do not prove semantic truth or source coverage. The supplied counts reproduce a failure class, not the unavailable exact historic response. No provider unpause, live call or production deployment here; build the new worker image and rerun isolated PPTX live acceptance before readiness claims. Word/PDF policies, call/cost caps and prices are unchanged.

## Content-free isolated PowerPoint rejection evidence — 2026-10-20

- FACT: Operator's live run on abe7bb8 passes Word smart and Text PDF smart; PPTX still fails pptx_source_tokens on both creation attempts. This does not identify an added/altered value versus excess repetition, or the affected slide field. No rejected response is retained in the historical report.
- CHANGE: In isolated acceptance only, resolve the same references and validate the original deck shape before counting excess numeric/contact occurrences against the synthetic case source. Record four fixed counts plus at most 32 locations with slide ordinal, fixed field/category and occurrence count. Print existing safe diagnostics for failed cases, avoiding a second report-extraction command.
- LIMIT: Locations identify occurrences beyond the source budget in traversal order, not which copy should be removed. Altered and wholly new literals both count as added. Numeric matches inside contacts mirror the existing source validator and may overlap contact counts. No values, hashes, source/model text, raw validation paths/context or candidate bodies are recorded.
- SAFETY: Same production schemas, prompts, prices/versions, fidelity rules, provider calls/correction caps, settlement and pause state. No fix or live readiness claim. Only already-mounted operational code changes; with the abe7bb8 worker image, a targeted isolated PPTX run needs no image rebuild.
- PASS LOCALLY: 92 focused observer/acceptance/repair/reference/diagnostic checks and three architecture gates; global lint/format/diff clean. Full hosted qualification required before merge; no local PostgreSQL/live-provider/server execution.

## Literal references for smart Word and PowerPoint — 2026-10-20

- FACT: Operator's live run on 62ab996 passes Text PDF smart after correction, but Word smart and PPTX still reject protected source tokens twice. Exact historical altered/extra/missing values remain unknown; this is not evidence of a renderer failure.
- CHANGE: Supply request-local references plus a literal dictionary for numeric/contact values in smart Word and PPTX source input. Restore known references before all schema, source-count, layout and semantic-review checks. Keep resolved continuations and native output free of generated internal references; raw valid responses remain compatible. PDF and Excel provider inputs remain unchanged.
- SAFETY: Reject unknown/incomplete current references, guesses and duplicate values through fixed reference errors and existing source guards. No fuzzy matching, inserted missing values, tolerance change, added calls, contract/version, price, activation or financial-policy change. Mapping stays transient in provider input, not JSON schemas or diagnostic logs; it is not encryption. Existing exposure reservations/caps apply to the larger input.
- PASS LOCALLY: 289 focused reference/source/service/repair/review/completion/acceptance checks; actual editable Word/PPTX readback verifies exact literals and no generated references. Three architecture gates and lint/format/diff checked. Ten PostgreSQL settlement/rejection/replay cases collected, NOT RUN locally; require full hosted qualification before merge.
- LIMIT: References reduce literal rewriting opportunities, not omissions, wrong associations or semantic errors. Existing semantic review remains required. No live call, provider unpause or production deployment here; isolated Word/PDF/PPTX live acceptance is still required before claiming readiness.

## Context-aware bounded schema repair — 2026-10-20

- FACT: Operator's new three-case live run reports document_source_tokens for Word/PDF and pptx_source_tokens for PPTX, on both creation attempts. These establish a protected-token fidelity rejection, not the precise historical changed/extra/missing occurrence. Source inspection confirms the correction previously discarded the rejected candidate and specific rejection category.
- CHANGE: Supply original source, a bounded rejected candidate and fixed content-free categories as untrusted input to the existing correction. Share the safe classifier with isolated diagnostics, forwarding trusted declarations through its schema observer. Preserve original contract/source for content review and reserve the complete actual repair request before sending.
- SAFETY: At most the existing two creation calls; unchanged schemas/versions, fidelity rules, prices/activation, caps, financial ledger and unknown-cost handling. Candidate is omitted entirely above 16384 characters, held transiently only and never logged. No production setting/unpause, deployment or live call here.
- PASS LOCALLY: 181 focused repair/review/completion/source/acceptance checks, three architecture gates and global lint/format/diff. Six DB-backed repair/rejection cases collected, NOT RUN locally (PostgreSQL unavailable); hosted execution must verify all three services with one capture/release, settled per-call usage, zero reserved credit and no duplicate delivery before merge.
- LIMIT: Simulated correction proves orchestration and guards, not that a live model will correct every result. Three-case isolated live requalification remains required; larger repair input may be rejected by existing budgets.

## Document plan guidance and safe rejection diagnosis — 2026-10-20

- FACT: Operator's 26/29 live sweep reports two generation constraints each for Word smart/PPTX, and a valid generation plus accepted review followed by needs_information for Text PDF smart. All supplied completions finish with stop and remain below the requested 8192-token cap. The generic constraint category cannot identify either historical failing rule; no truncation evidence appears in these calls.
- CHANGE: Explain existing document/deck/clarification requirements in provider-visible schema descriptions and clarify PDF handling of short supplied notes versus genuinely missing facts. Add fixed rejection codes for missing output/question, protected source tokens, document text and explicit slide-count mismatch; retain accepted/rejected payload boundaries. Isolated diagnostics record fixed plan booleans without source/output/question text.
- PASS LOCALLY: 251 focused schema/source/service/gateway/completion/acceptance checks, three architecture gates, global lint/format/diff. Rejection tests verify exactly two accounted creation calls and content-free codes; valid missing-information output remains observable and accepted by the same schema. Hosted qualification required before merge.
- SAFETY: Same customer inputs, versions, renderers, prices/activation, financial settlement, token caps and repair/call limits. Schema descriptions add prompt text within existing cost reservation. No provider unpause, live call or server deployment here.
- LIMIT: This corrects unclear guidance and insufficient diagnostics, not a proven root cause of the two historical constraints. New three-case isolated live acceptance is required before claiming those services fixed or enabling production AI.

## Integrated service presentation — 2026-10-20

- AUTHORITY: Owner requests integrated AI inside eligible services without an external AI option button. Existing required services already route automatically; mixed services retain explicit consent to change wording.
- CHANGE: AR/EN document buttons, mode explanation, previews and temporary-unavailability notice describe deliverables/content outcomes instead of engine selection. Help explains automatic internal processing. Retain format, language, heading and count controls; preserve existing values, old callbacks, service versions and request contracts.
- RUNTIME FACT: Latest operator inventory has all 16 services enabled, matching versions and all native capabilities present; production AI paused. Isolated live acceptance is operator-reported 26/29, with word_smart/provider_invalid, text_pdf_smart/needs_information and pptx/provider_invalid. Source presentation work is independent of diagnosing those failures from the pending results archive.
- PASS LOCALLY: 159 existing mode/output/AI-routing/readiness/portfolio/PPTX checks, three architecture gates, global lint/format/diff. Hosted lifecycle checks remain required before source merge. No new live-provider or production test was run in this presentation round.
- SAFETY: No provider unpause, budget/retry increase, price/payment/history change or production deployment. Integration is already internal; a label change does not fix provider validation or certify all-service quality.

## Document intake choice clarity — 2026-10-20

- FACT: Owner reports deployment of 248fafd; screenshots reproduce duplicate Preserve text choice/skip buttons and ambiguous provider-unavailable wording.
- CHANGE: Hide a skip alias already present in choice keys in the generic renderer; preserve explicit choices, distinct skips, old callbacks and schemas. Update AR/EN mode instructions and unavailable-service wording.
- PASS LOCALLY: 75 focused checks including 10 actual callback/in-memory-state regressions cover both languages, direct/smart/old-skip paths, optional titles, distinct skips and retained drafts after rejected submission; three architecture gates and global lint/format/diff. Full source-bound hosted checks required before merge.
- SAFETY: No service version, provider pause/credentials, pricing, wallet/order policy, dependency or migration change. Live provider output and updated Telegram/server verification remain separate.
- Evidence: [intake choice clarity](REPORTS/2026-10-20-intake-choice-clarity.md).

## Portfolio shared file-save recovery — 2026-10-20

- FACT: Main 88f98b1 includes #110. Fault injection reproduces failed writes/renames leaving temporary bytes that consume customer quota.
- CHANGE: Best-effort temporary-file/directory cleanup under the existing quota lock, preserving the original failure. Existing retention is the fallback when cleanup is unavailable. Refresh the 16-service source inventory to current versions/capabilities.
- PASS LOCALLY: 485 portfolio/source/output checks including six new failure/retry/cleanup cases; seven additional existing pure quota tests; architecture/lint/format/diff. Full hosted PostgreSQL/native worker checks required before merge.
- SAFETY: No plugin contract/version, AI allowance, prices/activation, financial/provider policy, dependency, migration or server change. Deployment remains one later batch.
- LIMITS: Catchable write/rename errors only; not a multi-artifact transaction or SIGKILL guarantee. Live provider/mobile/server acceptance remains separate.
- Evidence: [shared storage recovery](REPORTS/2026-10-20-shared-storage-recovery.md).

## PDF input rejection circuit classification — 2026-10-19

- FACT: Official main 25de614 includes #109, qualified by 2408 tests and 30 worker checks. Source inspection finds six explicit PDF content/limit/selection rejections still entering failed-service circuit samples.
- CHANGE: Exclude pdf_image_content, pdf_text_unreadable, pdf_text_too_long, pdf_tools_form, pdf_tools_limit and pdf_page_selection through the existing SQL input filter before its window limit. Generic file_invalid, unknown and provider/service failures remain counted.
- PASS LOCALLY: Three architecture gates, lint/format/diff and collection of 55 touched operational/PDF flow tests. PostgreSQL is unavailable locally. Hosted regressions cover repeated excluded inputs preserving queued work, three genuine/ambiguous failure cases behind newer input rejections, and actual form/page rejection under one-sample circuit/alert thresholds. Full hosted workflow/worker qualification required before merge.
- SAFETY: Same plugin versions, customer outputs, AI allowance, prices/activation, financial mechanics, provider pause and circuit thresholds/reset. No dependency, migration, production setting or server action. Existing disabled services are not re-enabled; deployment remains one later batch.
- LIMITS: Six explicit input codes only; no blanket file-error exemption, production incident claim or live-provider/mobile qualification. No audit rewrite.
- Evidence: [PDF input circuit](REPORTS/2026-10-19-pdf-input-circuit.md).

## PDF-to-Word interactive-content safeguard — 2026-10-19

- FACT: Official main ababfbd includes #108, qualified by 2385 tests and 29 native worker checks. A real filled PDF field has value Account 00999 absent from page text; v4 accepts conversion without it.
- CHANGE: PDF-to-Word v5 rejects catalog AcroForm/Perms declarations, including empty forms, and orphan page Widgets before provider calls/output. AR/EN intake and errors explain limits and request a static text-based copy. Ordinary links and text-only Form XObjects remain supported; malformed inspected annotations fail closed. Classify only this new rejection as customer input for circuit/alert exclusion; retain genuine-failure handling and test both paths.
- PASS LOCALLY: 68 focused new/existing PDF tests (53 existing pure cases without unavailable DB fixtures), three architecture gates, global lint/format/diff and workflow/worker syntax. Reproduced and closed an indirect Widget Subtype reference bypass during local adversarial review. Hosted flows add no-provider-cost rejection, release/no capture, notification/cleanup, and v4 upgrades/admin settings/cached replay. Offline non-root worker adds five declaration rejection fixtures. Full exact-head qualification required before merge.
- SAFETY: Same source-token/image/page/text guards, editable builder, AI allowance, dependencies, prices/activation and financial/provider policy. Prepared old files replay; unprepared old work cancels/releases through existing guards. No production action; deployment remains one later batch.
- LIMITS: Conservative rejection, not form flattening, field conversion or signature validation. Synthetic permission fixtures are not cryptographically signed files. Other annotations and original layout remain outside this qualification; live/provider/mobile acceptance NOT RUN.
- Evidence: [PDF Word form safeguard](REPORTS/2026-10-19-pdf-word-form-safety.md).

## Long OCR Word whitespace fidelity — 2026-10-19

- FACT: Official main 3e6ff34 includes PDF merge order (#107), qualified by 2354 tests and 28 native worker checks. Native DOCX readback reproduces loss of internal whitespace at the 12000-character chunk boundary while TXT remains intact.
- CHANGE: ImageToText v6 retains the delimiter in the preceding Word chunk and no longer strips the remaining text. Existing outer trim, artifact threshold, paragraph/source limits, editable builder and recognition/review routes remain unchanged.
- PASS LOCALLY: 48 focused export/source/follow-up/service tests (16 existing pure tests without the unavailable DB fixture), three architecture gates, global lint/format/diff and workflow/worker syntax. Hosted flows cover long exact text, cached v5 replay without rebuilding, single call/capture/cost, and v5 cancellation/admin settings. Offline non-root worker adds Arabic/English DOCX/TXT readback with injected recognition. Full exact-head hosted qualification required before merge.
- SAFETY: Same customer inputs, AI calls, dependencies, prices/activation, financial/provider policy and production settings. Prepared output replays; unprepared old work cancels/releases through existing guards. Deployment remains one later batch by owner request.
- LIMITS: Word paragraph structure, XML-safe text handling and outer trim remain; no original-layout or arbitrary control-character retention claim. Export checks do not certify OCR accuracy or native mobile appearance. Live acceptance NOT RUN.
- Evidence: [OCR long-text whitespace](REPORTS/2026-10-19-ocr-long-text-whitespace.md).

## Explicit PDF merge-file order — 2026-10-19

- FACT: Official main 55010c8 includes PPTX contact direction (#106), qualified by 2321 tests and 27 native worker checks before merge. PDF merges previously followed upload order only.
- CHANGE: PDF tools v3 adds optional file_order for merge only, after uploads. Arabic/Western/Persian digits and existing comma/space syntax express a complete permutation; skip/omitted/null keeps upload order. Entire source files move as units; internal page order is unchanged. AR/EN previews state actual file sequence. Reuse a bounded helper extracted from ImagesToPdf without changing its v3 contract.
- PASS LOCALLY: 157 focused merge/order/image/rotation/native-service tests, including all 2–5-file permutations and unchanged image-order tests; three architecture gates, global lint/format/diff and workflow/worker syntax. Hosted flows extend zero-AI capture, invalid admission, cached merge replay and v1/v2 upgrades/admin overrides. Native offline worker adds merged source-image readback. Full exact-head qualification required before merge.
- SAFETY: Same PDF builder, page/byte limits, forms/signature/encryption rejection, ownership, prices/activation and financial/provider policy. No new dependency, AI call or production action. Prepared old outputs replay; unprepared older work cancels/releases through existing guards. Deployment remains one later batch by owner request.
- LIMITS: Numbers refer to actual upload sequence, not filenames or inferred page numbering. Reordering does not restore outlines/metadata, repair PDFs or rewrite page content. Live Telegram/mobile acceptance NOT RUN.
- Evidence: [PDF merge file order](REPORTS/2026-10-19-pdf-merge-file-order.md).

## PowerPoint direction with Arabic contact prose — 2026-10-19

- FACT: Official main 07ecdb3 includes acceptance contracts (#105), qualified by 2299 tests and 26 native worker checks before merge. Reopened native PPTX for «تواصل: help@demo.invalid» had rtl=0 in both title and body because identifier letters dominated Arabic prose.
- CHANGE: PPTX v6 reuses the existing Word contact/date matcher solely for direction detection. Titles, bullets, table heading direction and individual cells follow remaining prose; actual text, source tokens, fonts, count/density contracts and centered covers remain unchanged. Pure contacts stay LTR; mixed prose still follows its dominant script.
- PASS LOCALLY: 112 focused contact/source-count/service/native-layout tests (95 normal focused plus 17 pure native tests without the unavailable DB fixture); three architecture gates, global lint/format/diff and workflow/worker syntax. Hosted flow adds source-owned contact output and extends v5 cancellation/cached replay/admin overrides. Native offline worker adds exact-email/RTL readback. Full exact-head hosted qualification required before merge.
- SAFETY: Same customer inputs, one artifact, AI schema/prompt/review/call limits, price/activation and dependencies. Prepared v4/v5 files replay; unprepared legacy work cancels/releases under existing guards. No server or production action; deployment remains deferred to one later batch.
- LIMITS: Reuses conservative contact/date recognition, not a language detector or arbitrary-identifier parser. Native XML/text assertions are not PowerPoint/mobile visual acceptance; unknown contact forms retain existing dominant-script behavior.
- Evidence: [PowerPoint contact direction](REPORTS/2026-10-19-pptx-contact-direction.md).

## Acceptance output contracts for recent improvements — 2026-10-18

- FACT: Official main 9fd8e67 includes explicit image ordering (#104), qualified by 2278 tests and 26 native worker checks before merge. Synthetic acceptance inspected minimum PDF pages/nonempty PPTX/general Excel cells, but did not enforce selected slide count, exact native page count, rotation flags or required sheets.
- CHANGE: Extend internal Case expectations and enforce exact PDF page counts, complete declared rotation tuples, exact PPTX slide counts and required workbook sheets when declared. Existing variable-layout minimum PDF policy remains. Current plan exercises reordered images, optional minutes titles and three-slide PPTX, requires CSV Columns, and adds one provider-free rotation case (29 cases/16 services; same AI case count/caps).
- PASS LOCALLY: 43 acceptance/contract tests; three architecture gates and global lint/format/diff. Hosted DB tests exercise three current native cases with zero provider calls/single capture each, plus output-contract failure producing REVIEW_REQUIRED with no capture or stranded reservation. Full exact-head hosted suite/non-root worker qualification required before merge.
- SAFETY: No live acceptance execution, provider call, production access, budget increase, plugin/schema/version/price/activation change or dependency. Existing production-isolation/fresh-database guards and one-batch deployment deferral retained.
- LIMITS: Structural expectations do not prove semantic completeness, actual image order, native/mobile appearance or all output filenames. Those remain covered by dedicated native tests and representative output review. Source qualification is not production acceptance.
- Evidence: [Acceptance output contracts](REPORTS/2026-10-18-acceptance-output-contracts.md).

## Explicit image-to-PDF page order — 2026-10-18

- FACT: Official main d0366a0 includes summary references (#103), qualified by 2225 tests and 25 native worker checks before merge. Image PDF pages previously followed upload order only.
- CHANGE: Images-to-PDF v3 offers optional page_order after uploads and before orientation. Western/Arabic decimal digits, commas/Arabic commas/spaces are accepted; each uploaded image must appear exactly once. Skip/omitted/null keeps upload order. Result preview names the exact source-image order in AR/EN.
- PASS LOCALLY: 74 order/native pixel/source-preservation/service tests, including all bounded permutations for 1–5 images, invalid admission, omitted/null defaults, EXIF-aware per-page orientation and literal pixels. Three architecture gates, global lint/format/diff and worker syntax. Hosted tests extend zero-provider cost/capture, invalid-order admission and v1/v2 upgrades/prepared replay. Full exact-head qualification required before merge.
- SAFETY: Existing native renderer, limits, ownership, metadata removal, price/activation, file count, zero-AI policy and ledger unchanged. No omission/repetition, crop, new dependency or production change. Existing version guards cancel/release unprepared legacy jobs and replay prepared results. Deployment remains one later batch by owner request.
- LIMITS: Image numbers refer to actual upload sequence, not filenames or inferred document pages. Reordering does not restore quality reduced by Telegram; send files for source resolution. Live Telegram visual acceptance NOT RUN.
- Evidence: [Image PDF order](REPORTS/2026-10-18-images-pdf-page-order.md).

## Inline source references for summaries — 2026-10-18

- FACT: Official main 41b0865 includes optional meeting-minute titles (#102), qualified by 2211 tests and 24 native worker checks before merge. Summary v2 showed citation mapping only inside the attached TXT report.
- CHANGE: Summary v3 numbers displayed points and adds a localized source-paragraph reference line to each. Chat and report use identical ascending source IDs, without mutating AI plans or source text. The notice explicitly distinguishes references from semantic/completeness certification.
- PASS LOCALLY: 45 summary/source-reference/service tests, including seven dense points with 80 references and Telegram chunk limits; three architecture gates, global lint/format/diff and workflow/worker syntax. Hosted coverage extends one-call/repair capture, cached v1/v2 replay and unprepared upgrade cancellation preserving administrator prices. Full exact-head hosted qualification required before merge.
- SAFETY: Same customer inputs, artifact count, AI schema/prompt/review, cost/repair limits, price/activation, financial policy and dependencies. Prepared historical results replay unchanged; no new provider stage or production action. Deployment deferred to one later batch by owner.
- LIMITS: Source IDs refer to nonempty physical input lines, not sentence-level evidence or proof of semantic accuracy. A long source paragraph remains one source unit; existing semantic review is unchanged.
- Evidence: [Summary inline references](REPORTS/2026-10-18-summary-inline-sources.md).

## Optional meeting-minute titles — 2026-10-18

- FACT: Official main 8b0b451 includes explicit PPTX counts (#101), qualified by 2183 tests and 23 native worker checks before merge. Meeting minutes still required a title before language/source intake.
- CHANGE: Minutes v4 makes the existing first title field optional through the generic Skip action. Missing/null titles use a neutral Arabic/English heading in the selected document language, shared by complete review and Word/PDF. Supplied titles retain existing validation; no name/date is inferred from source.
- PASS LOCALLY: 65 focused title/source/action/service tests; three architecture gates; global lint/format/diff and workflow/worker syntax. One existing LibreOffice export test excluded because the binary is unavailable locally; full hosted qualification remains required. Added hosted coverage includes dispatcher skip, native approved output, single call/capture, cached replay and v3 upgrades preserving administrator overrides.
- SAFETY: Same source classification, mandatory approval, artifact pair, provider limits, price/activation, dependencies and financial policy. Existing version guards cancel/release unprepared legacy work and replay prepared files. No server changes; deployment remains one later batch at owner request.
- LIMITS: Skip uses a visible generic heading, not a titleless document or automatic source-based title. Native structure/text checks do not replace live-provider/Telegram visual acceptance.
- Evidence: [Optional minutes titles](REPORTS/2026-10-18-minutes-optional-title.md).

## Explicit PowerPoint slide counts — 2026-10-18

- FACT: Official main 4eeecd8 includes CSV column summaries (#100), qualified by 2139 tests and 22 native worker checks before merge. PowerPoint count instructions in source prose were prompt-only, without a separate count contract.
- CHANGE: PPTX v5 asks an optional 1–30 slide count before content, accepting Western/Arabic decimal digits and including the cover. Request-local schema exposes exact minItems/maxItems and enforces the count during generation, revalidation and continuation. A trusted prompt names the selected output count separately from source facts; skip retains legacy automatic behavior.
- PASS LOCALLY: 86 focused count/source-contract/service/palette/native tests; three architecture gates, global lint/format/diff and workflow/worker Python syntax. Added hosted flows cover exact output, existing bounded repair and release/cost, invalid admission, approval reuse, cached retry and v1/v3/v4 upgrade/admin overrides. Native worker qualification adds 1/3/30-slide output checks. Full hosted qualification required before merge.
- SAFETY: Same renderer, source tokens, file result, administrator price/activation, provider/financial limits and dependencies. Prepared historical output replays; unprepared older jobs release/cancel through existing version guards. No extra AI call allowance, dependency, migration or production action. Owner defers deployment to one later batch.
- LIMITS: Exact count applies to the separate selected field; automatic/free-prose counts remain best effort. Count validation does not prove semantic completeness or fit every dense source; existing density/budget/source safeguards remain active.
- Evidence: [PowerPoint count contract](REPORTS/2026-10-18-pptx-slide-count.md).

## Source-owned CSV column summaries — 2026-10-18

- FACT: Official main 40aa7fa includes provider-free PDF rotation (#99), qualified by 2124 tests and 21 native worker checks before merge. CSV review had row-level audit but no compact per-column quality view.
- CHANGE: CSV v3 adds a native Columns sheet with source/Data headings and nonempty/empty/distinct-nonempty/trimmed counts for each original column. Uses exact case-sensitive post-rule values, includes duplicate records, excludes generated references, and explains static counts and literal emptiness in AR/EN. Customer headings remain exact literal text; counts are native integers, never formulas.
- PASS LOCALLY: 69 focused profile/CSV/similarity/whole-word-layout tests; three architecture gates, global lint/format/diff. Added/extended hosted flows cover zero-AI capture, cached retry and v1/v2 upgrades/admin overrides, including a historical workbook without Columns. Native worker qualification gains bilingual column-count checks. Full exact-head hosted workflow required before merge.
- SAFETY: Same inputs, price/activation, source rows/order/cell values, one artifact, similarity limits, provider/financial policy and dependencies. Existing version guards cancel/release unprepared legacy jobs and reuse prepared legacy files. No production action; owner requests one deployment after improvements.
- LIMITS: Counts describe literal values at creation, not business correctness, inferred missing data or spreadsheet formulas that recalculate. Native structure/readback is separate from mobile appearance acceptance.
- Evidence: [CSV column summaries](REPORTS/2026-10-18-csv-column-profile.md).

## Provider-free selected PDF page rotation — 2026-10-17

- FACT: Official main a4a307d includes translation contact fidelity (#98), qualified by 2081 tests and 20 native worker checks before merge. PDF utilities previously offered merge/extract only.
- CHANGE: PDF tools v2 adds selected-page rotation by an explicit additional clockwise 90/180/270 degrees. Keeps every source page in original order; modifies only selected rotation flags, normalizes modulo 360, retains text/content streams/images/page boxes. Conditional angle field and AR/EN prompts explain additive rotation versus extraction order.
- PASS LOCALLY: 55 native builder/contract/injected-service and existing merge/extract tests; three architecture gates; global lint/format/diff. New hosted flows cover no-AI cost/capture, invalid admission, failure/release/ownership, prepared retry and v1 upgrade/admin overrides. Non-root network-disabled worker qualification adds an image/page/order preservation check. Full hosted workflow required before merge.
- SAFETY: Existing limits, encrypted/form/signature rejection, price/activation, financial policy and dependencies retained. Prepared v1 files replay; unprepared v1 jobs cancel/release through existing guards. No new service, AI call, migration or production setting change. Owner confirms development first and one production deployment later; no server action.
- LIMITS: Rotation changes page display, not OCR, deskew, cropping, compression or original-layout reconstruction. Outlines/metadata remain unsupported as disclosed; signed/form PDFs stay rejected. Structural/native fixture evidence is not universal mobile-viewer acceptance.
- Evidence: [selected PDF rotation](REPORTS/2026-10-17-pdf-page-rotation.md).

## Translation email and URL fidelity — 2026-10-17

- FACT: Official main 94147fa includes editing reports (#96) and CI image fallback (#97), qualified by 2051 tests and 20 native worker checks before merge. A baseline reproduction accepts changed@example.invalid for source@example.invalid in independent text translation despite prompt instructions.
- CHANGE: Translation v2 checks exact email/HTTP(S)/www URL occurrence counts per original nonempty source line, using the existing contact-token matcher and request-local schema. Missing/changed/added/repeated/moved tokens trigger the existing bounded repair; no extra review call or retry allowance. Numeric/source/blank-line checks remain.
- PASS LOCALLY: 78 pure contract/service tests, three architecture gates, global lint/format/diff. Added hosted tests cover AR/EN success and one repair, persistent contact changes releasing credit, provider cost accounting, and v1 cached delivery/unprepared cancellation preserving administrator prices and activation. Full hosted workflow required before merge.
- SAFETY: Same customer inputs, files, prices and activation; historical prepared output replays unchanged. No core/ledger/provider budget/AI adapter/other translation path/dependency/migration/production change. Deployment remains deferred by owner.
- LIMITS: Conservative literal token recognition, not all contact formats or semantic correctness. Existing matcher includes adjacent punctuation in URLs; source spelling/case/punctuation must remain exact. No live-provider or Telegram qualification claimed.
- Evidence: [translation contact fidelity](REPORTS/2026-10-17-translation-contact-fidelity.md).

## CI official-image registry fallback — 2026-10-17

- FACT: Official main 409828c includes editing comparisons (#96), qualified by 2037 tests and 20 native worker checks before merge. Previous main a898e82's post-merge run 39032364723 failed twice before checkout while pulling ECR PostgreSQL: Data limit exceeded. No application test ran in those failed attempts.
- CHANGE: Pull the existing three official image tags after checkout, bounded to one 90-second client pull per ECR/Docker Hub candidate. Start only disposable CI PostgreSQL/Redis through a separate run/attempt-scoped Compose project, require existing health probes with --wait and no extra pulls, and always clean only that CI project. Selected Python reference feeds the unchanged native worker build.
- PASS LOCALLY: 17 helper/fallback/failure/context/architecture checks; lint/format/diff, workflow/Compose YAML and embedded Python syntax. Native worker qualification body is byte-for-byte unchanged. Hosted full workflow required before merge.
- SAFETY: Every original lint/format/migration/full-pytest/drift/production-Compose/native worker gate remains required; no continue-on-error, new credential or registry publisher. Production Dockerfile/Compose, dependencies, services, financial policy and settings unchanged. Deployment remains deferred by owner.
- LIMITS: Both registries may fail; CI then fails rather than bypasses gates. Tags are the existing series/version tags, not immutable cross-registry digest identity. Mocked fallback checks do not certify registry uptime or actual hosted service readiness.
- Evidence: [registry fallback](REPORTS/2026-10-17-ci-registry-fallback.md).

## Editing comparison reports — 2026-10-17

- OWNER: Continue service improvements/testing/merging without repeated approval; defer production deployment until development is complete. Official main a898e82 includes source-owned PDF table headings (#95).
- CHANGE: Text editing v2 keeps clean edited chat text and revision.txt, adding a deterministic changes.txt. It shows changed physical lines with exact before/after text and a full normalized-original appendix for context, including an explicit no-change result. Report labels follow source direction; no extra AI/schema/repair calls.
- PASS LOCALLY: 84 comparison/source-policy/existing-service/architecture checks; global lint/format/diff. Tests cover AR/EN, blank lines, CRLF, complete bounds, exact source/contact/zero preservation and partial-save cleanup. Full hosted lifecycle/cost/native worker qualification required before merge.
- SAFETY: Same inputs/price/activation, provider limits and financial policy. v1 upgrade cancels/releases unprepared work and replays historical one-file results without generating a report. New cached results replay both files. A failed second save attempts first-file deletion; existing TTL handles unreferenced files if deletion fails. No dependencies, migrations or production change.
- LIMITS: Literal line comparison is not a semantic/style/grammar assessment or a Microsoft Word tracked-changes file. Original context is present in the customer-owned report and follows existing retention. Live provider/Telegram quality NOT RUN; deployment remains deferred by owner.
- Evidence: [editing comparison report](REPORTS/2026-10-17-editing-change-report.md).

## Source-owned PDF table headers — 2026-10-17

- FACT: Official main 6d3a39f includes whole-word Excel sizing (#94). PDF-table direct export still uses generic columns and retains the source header as a data record; the portfolio review calls for an explicit source-first-row choice.
- CHANGE: PDF tables v4 adds a provider-free first-row heading choice for every extracted table. Data uses that row as native headers and starts at original R2; Source retains all cells and R1. Complete bilingual review shows every heading. Blank/duplicate/multiline/oversized or edge-whitespace headings are rejected rather than silently renamed. Existing optional visual Arabic recovery applies to Data headings only with explicit consent.
- PASS LOCALLY: 87 focused contract/native/source/Arabic/provider/architecture checks, global lint/format and diff checks. Native provider tests cover AR/EN ruled/unruled extraction; full DB lifecycle/upgrade and non-root worker source-heading export require hosted CI before merge.
- SAFETY: Existing direct/proposed modes retained; source mode never calls AI. Price/activation overrides and prepared-file replay retained; v2/v3 upgrade regression covers cancellation/release versus cached delivery. No dependency, migration, financial policy, provider pause, cap/retry or production change.
- LIMITS: The customer must decide whether every first row is really a header; merged/multiline/blank headers and per-table mixed choices are unsupported. Workbook readback is not native/mobile visual acceptance. Actual server deployment remains UNKNOWN pending operator output.
- Evidence: [source-owned table headers](REPORTS/2026-10-17-pdf-source-headers.md).

## Excel whole-word row sizing — 2026-10-17

- FACT: Official main f056e92 includes PowerPoint visual hierarchy (#93). Excel row sizing divided total text width by available width, underestimating paragraphs where whole words leave unused space at line ends.
- CHANGE: Shared Excel measurement now counts word boundaries, explicit blank lines and long unbroken values, with a request-local token measurement cache. CSV review, PDF-table workbooks and source-bound Office workbooks reuse this layout helper; cells, types, source references and native table ownership are unchanged.
- PASS LOCALLY: 41 focused wrapping/source tests; global lint/format/diff and three architecture gates. Arabic/English native workbook readback verifies six wide words receive at least six lines; exact values and the 409-point row-height ceiling survive. Full hosted CI/native worker qualification required before merge.
- LIMITS: This is a bounded sizing estimate, not Microsoft Excel/mobile visual certification. Very long cells still reach Excel's row-height ceiling; full text remains in the editable cell. No input/schema/service-version, provider-call, price/gate, dependency, migration or payment changes. Prepared files stay reusable. Owner now authorizes deployments after successful checks; no direct server connection is available here.
- Evidence: [Excel whole-word sizing](REPORTS/2026-10-17-excel-word-wrap.md).

## PowerPoint contrast and Arabic date display — 2026-10-17

- FACT: Official main aa58e16 includes selected document formats (#92). Native slide preview exposed reversed ISO-date components inside Arabic paragraphs despite intact source strings.
- CHANGE: PPTX v4 uses a dark cover/light text, restrained paper content background and explicit native table borders. Arabic paragraphs wrap ISO dates in display-only LTR marks; exact date characters retained, English unchanged. Existing measured geometry/font sizes/density rejection remain.
- PASS LOCALLY: Focused palette/native editability/service tests, lint/format/diff and architecture. Eight AR/EN fixture slides rendered in LibreOffice and inspected; Arabic cover/content rerendered after date fix and display order checked. Hosted full CI required before merge.
- LIMITS: No new AI schema/call, price/gate, retry/cap, dependency, migration or production change. Native shapes/text/tables remain editable. Preview is LibreOffice evidence, not Microsoft PowerPoint/mobile/provider semantic certification.
- Evidence: [PowerPoint visual hierarchy](REPORTS/2026-10-17-pptx-visual-hierarchy.md).

## Document delivery formats — 2026-10-17

- FACT: Official main 4098b7d qualifies explicit Office Word mode (#91). The existing Word/PDF bundle still always delivers two files while separate document entry prices remain DB-owned.
- CHANGE: Document v3 offers Word, PDF or both before one content intake; preserves direct/smart choices and optional title. Shared preparation stores only requested files and discloses selected output in both normal and visual review. Existing CV/minutes helper calls keep paired delivery unchanged.
- SAFETY: Same service price/admin activation, unchanged AI calls/bounds and rendering/source fidelity. Legacy internal inputs default to both; existing version guards handle old unprepared jobs. No retiring/rerouting other services or silently reconciling their prices, no financial/provider/migration/dependency changes or production action.
- PASS LOCALLY: 117 focused output/AI/source-policy/acceptance and existing bundle-service tests; lint/format/diff and architecture. New native/dispatcher/prepared-delivery/retry/upgrade flows require hosted full CI. Live provider/Telegram/production qualification NOT RUN.
- Evidence: [document delivery formats](REPORTS/2026-10-17-document-delivery-formats.md).

## Explicit Word intake before content — 2026-10-17

- FACT: Official main eeb33c1 includes qualified provider completion safeguards (#90); new live CV evidence is still unavailable. Office v7 exposed direct Word through a first-line directive rather than a visible choice.
- CHANGE: Office v8 asks file type, then required direct/smart choice for Word, then content. Excel skips the Word-only field and retains its AI contract. New direct requests preserve every supplied line; legacy internal parser/default behavior remains unchanged.
- SAFETY: Existing version/snapshot guards handle old drafts/jobs; upgrade regression covers v7 cancellation/release and administrator price/activation preservation. No core branching, renderer, service consolidation, price, provider, payment, dependency, migration, cap/retry or production setting change.
- PASS LOCALLY: Focused schema/routing/source fidelity/acceptance checks and existing Office service regressions, lint/format/diff. Dispatcher, lifecycle and upgrade flows require hosted full CI before merge; no new live-provider, visual redesign or production qualification.
- Evidence: [explicit Office Word mode](REPORTS/2026-10-17-explicit-office-word-mode.md).

## Explicit DeepSeek completion mode and truncation handling — 2026-10-17

- FACT: Official DeepSeek docs now state thinking/high effort defaults on; earlier adapter omitted a switch. Latest bilingual provider_usage remains unclassified without its archive. PR #89 is separate review-only work, preserved.
- CHANGE: Default explicit thinking.disabled for exact official Flash/Pro, validated operator override, fixed completion audit including finish reason and optional reasoning count (never text). Length-truncated JSON settles then uses the existing bounded repair; actual overrun accounting/pause retained.
- SAFETY: No new provider call, retry loop, cap/price/activation/service contract/migration/dependency change, historical rewrite, unknown-hold clearance or unpause. Other vendors/proxies/models untouched. Old billing is not a prerequisite for isolated development tests.
- PASS LOCALLY: 88 focused pure tests and lint/format/diff. New accounting flows and legacy DB-backed adapter checks require hosted full CI. New live provider/visual/production qualification NOT RUN; no permanent-reliability claim.
- Evidence: [provider completion contract](REPORTS/2026-10-17-provider-completion-contract.md).

## Complete portfolio review and accurate AI presentation — 2026-10-16

- FACT: Reverified official main ad1d2c1 and reviewed all 16 public contracts, catalog/admin/inventory, source policy tests and available acceptance evidence. Nine required AI, four conditional, three direct. CV v7 operator AR/EN PASS, bilingual provider_usage FAIL; new report/artifacts not supplied, no inferred root cause.
- CHANGE: Explicit optional-AI presentation metadata for four mixed plugins; shared required/conditional/none classification, registry validation, accurate no-AI admin text, paused mixed-option catalog notices and inventory warnings. Admission/activation/needs_ai, contracts, prices, versions, ledger, retries/caps and production pause unchanged.
- PLAN: Preserve six registry categories; diagnose current CV incident, then explicit document mode/unified Word/PDF entry, richer CV/PPTX/Excel and real image/PDF/text semantic acceptance. Preserve old contracts and reconcile differing admin prices before consolidation. No blanket activation or new unapproved services.
- PASS LOCALLY: focused policy/readiness/private/inventory tests; lint/format/diff. New DB flow coverage requires hosted full CI before merge; no new provider or production execution here.
- Evidence: [full review and phased plan](REPORTS/2026-10-16-service-portfolio-review.md).

## Resume visual hierarchy — 2026-10-16

- FACT: Operator CV v6 English acceptance passed: three calls, calculated SAR .070128, settled holds, no test active orders/reserved credit; production pause retained. Uploaded hashes matched, Word/PDF sample inspected. Review needed one JSON repair; this is one synthetic sample, not universal qualification.
- CHANGE: CV v7 opts into a smaller name/header hierarchy, muted contact text, restrained section accents, lighter long qualification leads, and plain skills/language blocks. Native editable text, existing language pages and source safeguards retained. Standard Word designs unchanged.
- PASS LOCALLY: 34 focused contract/layout checks including two dense Arabic/English native exports; 75 existing CV regressions; lint/format/diff. Nine three-language/theme fixtures plus the prior live short content rendered (13 pages); visual review found no clipping/overlap in these fixtures. Hosted full workflow required before merge.
- LIMITS: Typography improvement only; no new structured employer/date fields, provider calls, retry/cap/financial/price/gate/dependency/migration changes or production deployment. New v7 live quality NOT RUN.
- Evidence: [resume hierarchy](REPORTS/2026-10-16-cv-visual-hierarchy.md).

## Request-specific CV generation contract — 2026-10-16

- FACT: Targeted operator cv_en rerun failed twice in generation with generic constraint errors, before content review. Test orders/credit closed cleanly; production pause retained. The exact custom rule is not recoverable from that report.
- CHANGE: CV v6 exposes request-specific IDs, sections/counts, target language/count and summary presence/reference requirements in provider JSON schema. Existing fidelity checks remain; fixed custom codes make isolated diagnostics more useful without retaining content.
- SAFETY: No retry/cap increase, gateway/financial/renderer/dependency/migration/price/activation changes. One career intake and existing design preserved. A new worker image is needed for the service-code test; production containers need not be replaced for isolated acceptance.
- PASS LOCALLY: 69 focused contract/redaction/review/architecture checks and 56 existing CV input/fidelity/profile regressions; lint/format/diff/Bash syntax. Full hosted workflow required before merge. New live CV result NOT RUN; no claim of a proven English CV fix.
- Evidence: [CV generation contract](REPORTS/2026-10-16-cv-source-contract.md).

## Live output review and targeted acceptance diagnostics — 2026-10-16

- FACT: Uploaded #84 archive reviewed: all 40 artifact hashes match, 27/28 cases passed, 41 settled holds, calculated SAR .253417 versus cumulative call bounds 1.979355; production pause retained per operator.
- QUALITY: Native output inspection confirms small fixtures are readable. CV English standalone failed; exact validation stage unknown. CV/PPTX design remains basic; PDF-to-Word does not reconstruct the table grid. Long/dense Arabic and reverse translation need richer acceptance fixtures.
- CHANGE: Exact-case reruns, isolated-only content-free generation/review validation diagnostics, and separate calculated usage total. Original schema, bounded repair, budgets and production code/gates retained.
- PASS LOCALLY: 21 pure/architecture checks, lint/format/diff/Bash syntax. Hosted full qualification required. Targeted live rerun NOT RUN; no claim that CV failure is fixed.
- Evidence: [output review](REPORTS/2026-10-16-acceptance-output-review.md).

## Isolated all-service live acceptance — 2026-10-15

- OWNER AUTHORITY: Test all services now; historical cost reconciliation is not a prerequisite. Baseline c3a61f3 deployed/healthy/paused. Real synthetic C6F5D1AD succeeded: 458 input/93 output <=128, calculated SAR .000934, one settled hold; no universal/provider-quality/invoice claim.
- CHANGE: Default read-only plan and guarded isolated test execution for 28 cases across all 16 public services, normal job/budget/review/confirmation/replay paths, native artifact/readback checks and per-case safe reports.
- ISOLATION: Fresh uniquely named test DB, synthetic subject/test credit, dedicated files; no production pause/gate/ledger/price/history mutations. Conservative whole-run call-bound allowance SAR 5/96 calls plus DB limits. Failed/unknown usage retained; direct cases continue after AI block.
- PASS LOCALLY: 15 focused pure/architecture cases, lint/format/plan/Bash syntax. Hosted financial/native checks required before merge. Operator full live sweep and output review NOT RUN.
- Evidence: [isolated acceptance](REPORTS/2026-10-15-isolated-service-acceptance.md).

## Strict provider pause across admission paths — 2026-10-14

- OWNER AUTHORITY: Continue existing review and provider recovery preparation after #82. Source baseline 0576026; deployment of #81/#82 unconfirmed, last supplied operator runtime remains #80.
- FACT: UI pause hint was strict, but submit/Stars/provider reservation/readiness used generic truthiness; malformed falsey values could allow AI or raise an unclassified exception.
- CHANGE: One read-only pause reader reused by UI, order submission, Stars pre-checkout, budget reservation and readiness. Only absent row or explicit boolean false allows admission; malformed state blocks AI. Direct modes and legacy missing-setting default retained.
- PASS LOCALLY: 46 focused pure pause/UI/readiness/architecture tests and lint/format/diff. Hosted financial, concurrency, migration and native qualification required before merge.
- LIMITS: No live probe, pause bypass, financial reconciliation, rate/env/price/service/gate/dependency/migration changes. Unknown exposure stays held. Live cap verification remains blocked by operational pause and unresolved billing evidence.
- Evidence: [strict pause admission](REPORTS/2026-10-14-strict-provider-pause.md).

## Provider-paused customer intake — 2026-10-14

- OWNER AUTHORITY: Continue existing service review/improvement after #81 source merge. Baseline af8b118; #81 deployment not confirmed, latest operator runtime remains #80 (624c853).
- FACT: Required-AI selection/resume could collect a long draft before final submission rejected provider pause; translation followups checked AI-off but not global pause.
- CHANGE: Generic metadata-based required-AI early gate for new/resumed drafts, read-only pause hint in category browsing, and authoritative paused followup suppression. Existing drafts preserved; direct/mixed services remain browsable.
- PASS LOCALLY: 35 focused availability/catalog/order/architecture cases; lint/format/diff. Full hosted dispatcher/financial/native workflow required before merge.
- LIMITS: UI hint is not live-provider readiness. Mixed mode and pause races still checked by existing submit gate before reservation/invoice; no engine/ledger/rate/config/service-version/price/gate changes or unpause. Mid-collection pause does not discard inputs.
- Evidence: [paused intake UX](REPORTS/2026-10-14-provider-paused-intake.md).

## Provider usage audit and independent output cap — 2026-10-14

- OWNER AUTHORITY: Review supplied billing export and continue provider recovery improvements. Baseline/operator deployment 624c853 (#80), healthy with provider pause retained; backup EvFsFgt1.
- FACT: Two platform holds in the supplied hour; aggregate provider export has two requests. Calculated internal rates differ from exported hour rates/cache billing. Aggregate data does not identify exact per-attempt billed costs; unknown hold remains retained.
- CHANGE: Bounded cache/request/cap metadata in existing rate_snapshot JSON; calculations explicitly distinguished from invoices. Independent gateway cap breach pause after full usage settlement even within monetary bound. Historical records not rewritten.
- PREPARATION: Owner-only, read-only synthetic cap preflight (<=128 output tokens) prepares request/body hash/bound; no provider call, order, reservation, customer content or unpause.
- PASS LOCALLY: 60 focused audit/adapter/diagnostic/architecture tests; lint/format/diff. Hosted financial/lifecycle/native workflow required before merge.
- BLOCKED LIVE: Actual cap qualification still requires a separately controlled budgeted operational probe; preparation is not cap proof. No current pricing changes, invoice settlement, estimated unknown-cost reconciliation, secret changes or global resume.
- Evidence: [usage audit and cap guard](REPORTS/2026-10-14-provider-usage-audit.md).

## Smart Word and Text PDF source fidelity — 2026-10-14

- OWNER AUTHORITY: Continue improving all existing services with selective AI; baseline b2a41b6. #79 server deployment not confirmed; latest operator deployment remains #78.
- CHANGE: Office v7 smart Word and Text PDF v4 validate numeric/contact occurrence counters across all visible titles/sections/paragraphs/bullets/blocks/tables. Request-local schema applies existing bounded repair; injected responses and continuations revalidated before output writes.
- PASS LOCALLY: 103 focused source/service/template/architecture checks; global lint/format/diff. Full hosted lifecycle and native worker gates required before merge.
- LIMITS: Token checks do not prove semantics, names, correct field association or instruction/fact distinction. Direct literal modes, Excel provenance, prices/gates, dependencies/migrations and provider pause retained. No live provider or visual redesign claimed.
- Evidence: [smart document fidelity](REPORTS/2026-10-14-smart-document-fidelity.md).

## Source-bound Excel records and precision — 2026-10-14

- OWNER AUTHORITY: Continue office quality improvement after operator-confirmed #78 deployment, with provider pause retained. Baseline 63d2587.
- CHANGE: Office v6 Excel source IDs, verbatim cell quotes and conservative typed conversion checks; complete row/context accounting, revalidated continuations and original nonempty source lines in a separate worksheet. Word modes/intake retained.
- OUTPUT: Sortable native source references, quote-derived decimal precision, literal phone/formula-like strings and print padding. Source long lines split into exact reconstructable parts. No generated totals/formulas or extra AI calls during cached approval/delivery.
- PASS LOCALLY: 122 focused service/source/builder/policy/architecture checks and four final Arabic/English native Calc print pages; lint/format/diff. Full hosted lifecycle/native gates required before merge.
- LIMITS: Context/column/unit meaning and live provider/mobile quality remain unverified; no universal identifier, sorting, layout or output-capacity certification. Prices/gates, dependencies/migrations, financial policy and provider pause unchanged.
- Evidence: [Excel record source and precision](REPORTS/2026-10-14-excel-source-provenance.md).

## Optional Word/PDF content and design improvement — 2026-10-14

- OWNER AUTHORITY: Continue service quality work with selective AI. Baseline 9f22e97; operator confirms deployment, CV v5/PPTX v3 and retained provider pause.
- CHANGE: Word/PDF v2 optional direct/smart choice; omission/skip remains literal. Single source intake, ordered complete source IDs and per-ID numeric/contact fidelity; typed native design/section/block planning and existing bounded semantic review/repair.
- GENERIC FIX: Word prose direction excludes inline date/ASCII contact identifiers; trusted LTR runs/formatting marks keep embedded email/URLs readable without changing source characters.
- PASS LOCALLY: 89 focused service/policy/template/native/architecture cases and all six final rendered Arabic/English fixture pages; global lint/format/diff. Hosted lifecycle and native worker gates required before merge.
- SAFETY: Administrator prices/gates, dependencies/migrations, financial rules and provider pause unchanged. Live AI/mobile output quality, new deployment and historical invoice reconciliation remain unverified.
- Evidence: [optional Word/PDF improvement](REPORTS/2026-10-14-word-pdf-ai-improvement.md).

## Public service audit and source safety — 2026-10-14

- OWNER AUTHORITY: Review/improve all existing public services, permitting AI where useful. Baseline 995f03a, 16 customer services; private verification/retired OCR excluded.
- REVIEW: Nine required-AI, three conditional-AI and four direct contracts. Existing structured review/cost/cache controls retained; source review is not live output or deployment certification. Service-by-service gaps and ordered qualification documented.
- CHANGE: PowerPoint v3 source validation before admission, numeric/contact anti-invention counters, revalidated continuations and no-provider cached approval. Generic invalid-encoding/JSON digest returns safe input error before DB work; valid request hashes unchanged.
- PASS LOCALLY: 91 focused source/native-structure/policy/architecture cases; lint/format/diff. Full hosted financial/concurrency/native gates required before merge.
- SAFETY: No price/gate/dependency/migration/renderer/provider-pause changes. Last supplied server source remains 288d044; CV v5 deployment and real AI acceptance unconfirmed.
- NEXT: Source-bound optional Word/PDF improvement, then smart document/Excel/PPTX provenance and real OCR/text/minutes/image acceptance. No blanket AI toggles or silent unknown-cost clearing.
- Evidence: [public service quality review](REPORTS/2026-10-14-service-quality-audit.md).

## Single-entry AI CV content and design — 2026-10-14

- OWNER AUTHORITY: Improve the poor CV output, allow AI editing/translation/design, enter the career details once, and later improve other services selectively. Baseline 288d044.
- CHANGE: CV v5 removes duplicate English intake, edits/translates source-bound career segments, synthesizes an optional grounded summary, and uses the existing bounded semantic review/repair. Model selects source-owned typography, density, section order and native lead/bullet presentation. Complete Arabic body followed by English on a fresh page in one Word/PDF pair.
- GENERIC FOUNDATION: Opt-in typed Word design, mixed ordered blocks, section alignment and titled page breaks; standard document defaults retained. No service branches in bot/core/financial policy.
- PASS LOCALLY: 105 pure/source/builder/native regression checks and all eight rendered QA pages across three bilingual designs, a graduate and an academic fixture. Hosted PostgreSQL/financial/native workflow required before merge.
- LIMITS: Provider remains paused for the unresolved cost incident; no live AI calls, invoice reconciliation, deployment or customer/mobile acceptance claimed. Prices/default service gates, unrelated AI flags, dependencies and migrations unchanged.
- NEXT: After source qualification/deployment, reconcile the old uncertain exposure and qualify a real CV response. Later selective AI rounds use the shared needs_ai/review/cost/replay contracts, preserving direct tools where useful.
- Evidence: [single-entry AI CV](REPORTS/2026-10-14-cv-ai-single-entry.md).

## Required CV education intake — 2026-10-14

- OWNER AUTHORITY: Necessary fields must not show skip. Baseline e19f746; owner draft showed both education and experience absent in both languages, causing final validation failure.
- CHANGE: CV v4 requires education in root and English content/input fields, preserving optional experience. Localized prompts explain the requirement; existing generic skip guard reused, no bot/core branch.
- PASS LOCALLY: 66 pure/plugin/architecture cases, lint/format/diff. Hosted UI cases assert no skip and forged skip rejection without draft mutation; full CI required before merge.
- SAFETY: No price/activation/provider/template/financial/dependency/migration changes. New deployment and Telegram required-field acceptance NOT RUN.
- Evidence: [required CV education](REPORTS/2026-10-14-cv-required-education.md).

## Bilingual CV in one document — 2026-10-14

- OWNER AUTHORITY: Arabic-English in the same file after market-offer verification; implement and merge. Baseline 0d42d1d.
- CHANGE: CV v3 third language choice with conditional nested English intake; independently validated final bodies, paired Arabic/English sections in one editable Word/PDF pair. Four purpose profiles and existing compact layout retained.
- SAFETY: No automatic translation, invented counterparts, new dependency, bot/core branches, price/activation/provider changes. Bounded 9000 characters per language; no forced single-page promise.
- PASS LOCALLY: 59 focused pure/plugin/architecture cases and eight visually inspected pages across four native bilingual samples, lint/format/diff. Hosted native/zero-AI flow expanded; full CI required before merge.
- LIMITS: Server deployment, Telegram bilingual acceptance, translation and universal ATS qualification NOT RUN.
- Evidence: [bilingual CV](REPORTS/2026-10-14-bilingual-cv.md).

## CV purpose profiles and compact layout — 2026-10-14

- OWNER AUTHORITY: Integrate useful CV tools and research meaningful request choices. Baseline ad569b9.
- CHANGE: CV v2 optional professional/graduate/career-change/academic choices, headline and optional projects/languages/research/publications; source-preserving section ordering. Generic opt-in resume layout reuses existing docxtpl/native Word-PDF path; no imported third-party engine or copied assets.
- PASS LOCALLY: 45 focused pure/plugin/architecture checks and eight visually reviewed Arabic/English native sample renders, lint/format/diff. Full hosted financial/native regression gates required before merge.
- LIMITS: New runtime acceptance and ATS qualification NOT RUN. No factual rewriting, translation, date inference, provider/price/activation changes.
- Evidence: [CV profiles](REPORTS/2026-10-14-cv-profiles.md).


## Excel contact/text print layout — 2026-10-13

- OWNER AUTHORITY: Continue improving the extended PDF-table result. Baseline main d188667; supplied workbook retains all values but telephone/email wrap within a low row in LibreOffice print preview.
- CHANGE: Shared Excel layout measures installed DejaVu glyphs with explicit font sizes, separate bold/title metrics and bounded spacing estimates. Cache holds fonts only; missing-font fallback retained. No value/type/formula/table/reference/service-contract/payment/provider changes.
- PASS LOCALLY: 136 focused Excel/CSV/PDF-table/Arabic/architecture cases; global lint/format/diff. Rebuilt operator extraction has identical values in all five sheets; all LibreOffice print previews inspected and telephone/email fit on one line.
- LIMITS: Font substitution and existing column/row caps still limit general layout guarantees. Full exact-source hosted qualification required before merge; actual server re-export NOT RUN.
- Evidence: [Excel text layout](REPORTS/2026-10-13-excel-text-layout.md).

## Explicit Arabic visual-order PDF table recovery — 2026-10-13

- OWNER AUTHORITY: Continue fixing the operator-confirmed Arabic Excel display defect. Baseline main 4a852dc; actual supplied table output preserves numeric values but carries Arabic presentation forms in visual order.
- CHANGE: PDF tables v3 optional explicit visual-order recovery for simple Arabic cells in Data only; legacy/skip preserves extraction, Source stays exact, numeric/mixed/normal Arabic cells are untouched. Counts and confirmation disclose the selected transformation and limits.
- COMPATIBILITY: Existing confirmation/cache flow, prices and gates retained; stale unprepared v2 jobs cancel through existing release. No AI calls for correction, dependencies, migration, activation or provider-pause change.
- PASS LOCALLY: 57 focused pure/plugin/architecture cases, operator-extraction rebuild and global lint/format/diff; added hosted native/zero-AI/confirmation/upgrade/cache cases. Local Camelot subprocess unavailable; full exact-source CI required before merge.
- LIMITS: Explicit choice asserts direction, not content correctness; mixed cells intentionally remain unresolved. Server deployment/repeat Telegram acceptance NOT RUN.
- Evidence: [Arabic PDF table recovery](REPORTS/2026-10-13-pdf-tables-arabic-order.md).

## Read-only order diagnostics — 2026-10-13

- OWNER AUTHORITY: Continue development while the provider remains paused and historical cost exposure remains uncertain. Baseline d97c040; operator reports healthy deployment and max_tokens/8192, not a live provider trial.
- CHANGE: Private owner-authorized CLI, indexed prefix/full-UUID lookup with ambiguity rejection, bounded metadata-only repeatable-read/read-only PostgreSQL snapshot and five-second statement limits. Exact test-credit release evidence, recorded usage/overruns, unknown holds and provider pause/cap configuration; no raw content/customer identities.
- SAFETY: No provider call, row write, file mutation, financial settlement, automatic unpause or partial report on overflow. Unknown costs stay null. No migration/dependency/service contract/price/activation changes.
- PASS LOCALLY: 15 focused pure/architecture cases, lint/format/diff. Hosted financial/read-only/ambiguity/privacy cases added; full exact-source PostgreSQL/Redis/native qualification required before merge.
- LIMITS: Database metadata does not recover missing provider invoices or prove unknown-call billing. Deployment and historical reconciliation NOT RUN for this change.
- Evidence: [order diagnostics](REPORTS/2026-10-13-order-diagnostics.md).

## Provider output token contract — 2026-10-13

- OWNER EVIDENCE: f352c27 deployed; DeepSeek official endpoint/deepseek-flash with 8192 configured output limit. One settled call returned 15532 output tokens above held cost; another hold uncertain. Customer test credit released and provider paused. No automatic recovery authorized by diagnosis.
- FIX: Validated generic output-limit parameter; auto uses documented max_tokens for the exact official DeepSeek host and retains max_completion_tokens elsewhere. Same cap, bound, reasoning/model/timeouts and accounting; no named-service branching or financial-policy change.
- PASS LOCALLY: 29 adapter/config/architecture cases; hosted integration checks added for excess accounting/pause and retained uncertain exposure. Full exact-source PostgreSQL/Redis/native CI required before merge.
- LIMITS: Live API acceptance, deployment, billing reconciliation and operator unpause NOT RUN. Never clear unknown exposure or invent zero provider cost.
- Evidence: [provider contract report](REPORTS/2026-10-13-provider-token-contract.md).

## PDF to Word source token fidelity — 2026-10-13

- OWNER AUTHORITY: Accepted the review recommendation to improve current-service content fidelity. Baseline main 914df9d / PR #67.
- CHANGE: PDF-to-Word v4 request-local numeric/contact multiset validation across title/headings/body/bullets; preserve real source footers, exclude synthetic page markers, validate printable content and recheck injected plans before output writes. Existing bounded repair/content review reused.
- COMPATIBILITY: Same inputs/default gate; registry retains administrator prices/activation. Old unprepared v3 cancels via existing settlement; cached artifacts replay without regeneration. No migration/dependency/financial/provider/payment configuration changes.
- PASS LOCALLY: 46 focused source/plugin/Arabic-extraction/architecture cases, lint/format/diff. Full hosted PostgreSQL/Redis/native qualification required before merge.
- LIMITS: Token counts do not prove semantic associations, name/prose fidelity or original layout/table reconstruction. Deployment and representative live-provider acceptance NOT RUN for this change.
- Evidence: [source-fidelity report](REPORTS/2026-10-13-pdf-word-source-fidelity.md).

## All-current-service preflight and audited activation — 2026-10-13

- OWNER AUTHORITY: Develop and activate all services. Baseline main 3095ecf / PR #66; no direct server access available here.
- INVENTORY: 16 public outcomes plus private verification and retired OCR; only public canonical services enter the activation command.
- CHANGE: Validated plugin worker requirements, fixed environment-stripped native/import probes and read-only worker portfolio report. Explicit enablement reuses configured admin authorization and immutable per-service activation audit/fingerprint checks, retaining prices.
- SAFETY: All initial blockers prevent writes; later concurrent changes stop with reported partial progress. Existing enabled rows skip audit/reset. Unknown commit outcomes stay unknown. No new ledger/reservation, input/version/default flag, migration, dependency or provider/payment setting changes.
- PASS locally: Nine pure cases, three architecture gates, lint/format/diff and CLI help. Local worker probes correctly detect missing office/native OCR; Python engines/fonts present. Full suite collects 1357; exact-source hosted financial/native qualification required before merge.
- LIMITS/NEXT: Actual deployment/all-service activation and provider/mobile quality acceptance NOT RUN. Obtain host source/health/active-order evidence, then prepare verified update and worker activation. Future portfolio contracts remain separate; payment configuration stays last.
- Evidence: [portfolio activation report](REPORTS/2026-10-13-portfolio-activation.md), [runtime commands](../docs/SERVICE_ACTIVATION.md).

## Complete minutes review before approval — 2026-10-13

- OWNER AUTHORITY: Continue verified development and merges; runtime/manual/provider acceptance and payment remain later gates.
- BASELINE: Main 89d1508 / PR #65; no VPS deployment assumed.
- CHANGE: Optional generic bounded review details retain the 3000-character short preview. MeetingMinutes displays all categorized source units and complete owners/deadline conditions, not only two samples. Current UI language, UTF-16 message splitting and final-message-only approval apply to notification and order details.
- COMPATIBILITY: Same version 3, input/classification/continuation; cached legacy reviews and artifact replay preserved. No migration, dependency, new AI call, price/flag/activation or financial/provider-policy change.
- PASS locally: 39 review/schema/preview/DOCX cases, 19 existing pure service cases, three architecture gates and lint/format/diff. Full suite collects 1334; final hosted financial/native qualification required before merge.
- LIMITS: Long reviews span multiple messages; retry can repeat earlier messages. Real Telegram/mobile/provider acceptance and deployment NOT RUN. Correction uses cancellation/re-entry, without in-place edits.
- Evidence: [complete-review report](REPORTS/2026-10-13-complete-minutes-review.md).

## Meeting note name boundaries — 2026-10-13

- OWNER AUTHORITY: Continue the last development conversation; retain earlier verified-development/merge authority, manual acceptance and payment later.
- BASELINE: Main 5321530 / merged PR #64; VPS source not assumed updated.
- FIX: MeetingMinutes v3 retains common dotted AR/EN titles, uppercase initials, dotted Latin abbreviations and leading numeric list markers inside their original source unit. Explicit newline boundaries, numeric/date notation, duplicates and input limits retained. Uncertain mixed units remain review candidates.
- COMPATIBILITY: Unit IDs may change; existing version policy cancels unprepared v1/v2 work including unrendered continuation. Cached artifact delivery replays. Administrator prices/flags retained; no migration, dependency, core/provider/payment-policy changes or activation.
- PASS locally: 27 schema/preview/DOCX tests, 19 existing pure service cases and three architecture gates, lint/format/diff. Native/DB cases remain enabled in full hosted qualification, required before merge.
- LIMITS: Lexical protection is conservative, not complete language segmentation. Real provider/Telegram/mobile visual acceptance and deployment NOT RUN; later deployment must resolve unfinished minutes work.
- Evidence: [name-boundary report](REPORTS/2026-10-13-minutes-name-boundaries.md).

## Meeting action register and natural notes — 2026-10-12

- OWNER AUTHORITY: Continue development before manual trials; automated qualification required, payment last.
- BASELINE: Main f0bea18 / PR #63; latest operator VPS report is 1bf5e0d. No deployment assumed.
- CHANGE: MeetingMinutes v2 separates ordinary punctuation-delimited sentences, retains quoted units/classification, adds same-note quoted assignee/deadline and a localized action register in Word/PDF. Unknowns stay explicit; existing AI production review checks role/date meaning before customer approval.
- COMPATIBILITY: 80 notes/1200 characters each/12000 total. Prices/flags/payment controls retained; v1 unprepared jobs use existing version policy. Approved v2 continuation renders without another AI call. No dependencies, migration or activation.
- LIMITS: Abbreviations may split; ambiguous fragments go to review. Source spans/whole numeric tokens prove presence, not semantic assignment. Actual provider/manual visual acceptance deferred.
- Evidence: [minutes report](REPORTS/2026-10-12-meeting-action-register.md). Full exact-head hosted financial/native workflow required before merge.


## Administrator-only verification service — 2026-10-12

- OWNER AUTHORITY: Remove the verification-only customer category, retaining the tool for administrators.
- BASELINE: Main 1bf5e0d / PR #62; owner screenshots show updated category/admin labels, not complete runtime qualification.
- CHANGE: Generic validated admin_only metadata; echo is private. Customer menu/intake/followup/new-order and unpaid Stars pre-checkout recheck authenticated role. Admin management and verification menu remain available. Empty categories disappear dynamically; future public services can still use Other.
- HISTORY: Existing accepted jobs/results, idempotent replays and receipt/refund reconciliation retained; role change is not retroactive cancellation. No price/default/version/schema/migration/provider changes or payment activation.
- TESTING: Existing financial tests use echo as an explicit synthetic public plugin fixture, not production access policy; dedicated tests restore production private metadata and check role loss, stale buttons, no reservation, paid continuation and generic future-service restrictions. No assertions or financial cases removed.
- Evidence: [private verification report](REPORTS/2026-10-12-private-verification.md). Full exact-head hosted financial/native workflow required before merge; VPS/mobile private-menu acceptance separate.


## Consistent service labels and navigation — 2026-10-12

- OWNER AUTHORITY: Correct ambiguous names and simplify customer/admin browsing after editing/summary labels caused confusion.
- BASELINE: Main 9cb58fa / PR #61; latest source is not assumed deployed on VPS.
- CHANGE: Clear AR/EN outcome names, text/images/documents/PDF/data/professional category order and plugin-declared menu priority shared by customer/admin. PDF-to-Word belongs in PDF; intake/execution unchanged. Admin labels distinguish Manage services and Service prices; details show category and browser shows page count.
- COMPATIBILITY: Stable slugs, input contracts, versions, defaults, prices, Stars gates and financial operations. Registry metadata sync refreshes names without resetting administrator overrides. Future plugins inherit validated presentation priority and generic ordering.
- Evidence: [navigation report](REPORTS/2026-10-12-service-labels-navigation.md). Full exact-head hosted financial/native workflow required before merge; mobile/VPS acceptance separate.


## Grounded text summaries — 2026-10-12

- OWNER AUTHORITY: Improve the demonstrated near-copy and omitted meeting date; natural single-paragraph intake, automatic AI meaning review, preserved source evidence.
- BASELINE: Main d9f4ab2. Operator reported deployment/migration 0013 and enabled trials; source changes here are not deployed.
- CHANGE: text_summary v2 generates concise AR/EN points with known source citations, cited numeric/contact token bounds, duplicate/output/compression bounds and the existing production AI review/one-repair gateway. Full normalized source and references stay in the TXT report; customer message contains the summary only.
- COMPATIBILITY: No core branching, dependencies, financial policy, prices, flags, migration or payment activation. Old unprepared v1 jobs retain existing version-mismatch settlement; prepared results replay.
- LIMITS: Numeric/source checks cannot prove meaning. Fixture reviewer decisions exercise orchestration, not model accuracy; actual provider/customer acceptance remains required.
- Evidence: [summary report](REPORTS/2026-10-12-grounded-summary.md). Exact-head full hosted financial/native workflow required before merge.


## Confirmed administrator activation and durable cancellation — 2026-10-12

- OWNER AUTHORITY: Continue service activation controls with an explicit review of unfinished-order impact; preserve manual prices and professional quality boundaries.
- BASELINE: Main b810384 / PR #59. Source and runtime deployment remain distinct.
- CHANGE: Service details gain enable/disable proposals, five-minute actor-scoped fingerprint confirmation, impact counts and immutable history. Required version/AI/pause/Stars-price checks for enable; existing circuit reset retained.
- SAFETY: Gate/audit/fixed-target cancellation task commit together; separate worker recovery uses terminal-safe DB-only settlement/customer-first locks, no external refund claims. No earlier operation replay changes a later flag or cancels later orders. Bounded 100 orders/500 receipts; pending prior panel cancellation blocks enable.
- COMPATIBILITY: Additive 0013 migration and bounded worker cron, no plugin contracts/default flags/prices/provider/payment policy or dependencies changed. Existing commands/circuit behavior retained and not retroactively audited.
- Evidence: [activation report](REPORTS/2026-10-12-admin-activation-controls.md), [operator instructions](../docs/ADMIN_PANEL.md). Exact-head full hosted financial/migration/native workflow required before merge; VPS/mobile/provider/real Stars acceptance NOT RUN.

## Private service configuration inspection — 2026-10-11

- OWNER AUTHORITY: Continue professional service development and easier administrator controls, manual prices retained.
- BASELINE: Main 1c053b7 / PR #58; no VPS update or image-quality acceptance claimed.
- CHANGE: Read-only admin configuration browser, six entries/page, live refresh, stored/code version mismatch, activation/listing filters, local AI enabled/paused/cost-configuration evidence, current payment mode and Stars price; existing audited price shortcut.
- LIMITS: No provider request, native/worker probe, budget/admission approval or output-quality certification. Mixed services retain actual input-dependent admission; no guessed inputs. Retired plugins omitted; existing private-chat/owner gates retained.
- COMPATIBILITY: No contracts, migration, dependencies, pricing, activation, payment or financial policy changes. Customer draft/support state retained.
- Evidence: [configuration report](REPORTS/2026-10-11-admin-service-configuration.md), [admin instructions](../docs/ADMIN_PANEL.md). Exact-head hosted full workflow required before merge; VPS/mobile/provider acceptance NOT RUN.

## Image enhancement candidate selection and rejection — 2026-10-11

- OWNER AUTHORITY: Continue quality-first automatic AI improvement without engine choices.
- BASELINE: Main 5ecde14 / PR #57.
- CHANGE: Enhancement v3 evaluates source, native contrast and bounded sharpen evidence with the production AI gate. Deliver selected candidate only; no reliable improvement fails before artifact save and uses ordinary settlement.
- COMPATIBILITY: Administrator prices/flags retained; AI now required for this outcome, no extra intake option. Old unprepared v2 jobs settle under version policy; cached results replay. No new models/dependencies, activation or deployment.
- Evidence: [candidate review report](REPORTS/2026-10-11-enhancement-candidate-review.md). Full exact-head hosted financial/native checks required before merge; actual AI visual acceptance NOT RUN.


## OCR source detail and native candidate review — 2026-10-11

- OWNER AUTHORITY: Continue automatic AI quality work without customer engine choices; translation independent and optional.
- BASELINE: Main 462e8b2 / PR #56, no deployment claim.
- CHANGE: ImageToText v5 retains validated received bytes; metadata-free 2048px evidence, lossless native PNG; automatic production review of confident native text, one correction, maximum four accounted calls. Existing AI fallback gate retained.
- COMPATIBILITY: No new dependencies, activation, price, payment mode or migration; existing job/usage caps and prepared-result replay. Old unprepared contracts settle through version cancellation.
- Evidence: [OCR report](REPORTS/2026-10-11-ocr-source-review.md), [quality scope](../docs/AI_QUALITY.md). Exact-head hosted DB/financial/native workflow required before merge.
- NOT RUN: Real AI review, Arabic uploaded-photo acceptance, VPS/mobile/load. Blurred image restoration remains separate.


## Bot information and per-order Stars navigation — 2026-10-11

- OWNER AUTHORITY: Identify professional AI-supported services in bot information; make Stars payment accessible without a fictitious internal wallet.
- CURRENT SLICE: Arabic/English welcome/description, explicit authenticated `/syncprofile`, safe partial-failure/retry message, Stars-specific help and Payments label. Existing callback/old label compatibility, test-credit UI and private admin button retained.
- COMPATIBILITY: No activation, pricing, terms, ledger or provider-policy changes. Stars page does not query test-credit balance. Telegram metadata written only by the explicit admin command after deployment.
- Evidence: [bot information report](REPORTS/2026-10-11-bot-information.md), [usage](../docs/BOT_INFORMATION.md). Exact-head hosted workflow required before merge.
- NOT RUN: Production profile writes, VPS/mobile acceptance and actual Stars purchase/refund qualification.


## Private admin service prices — 2026-10-11

- OWNER AUTHORITY: Admin buttons and manual owner-set Stars selling prices, independent of provider expense; continuous verified development/merges.
- CURRENT SLICE: Private `/admin` and owner home button, six services/page with prices/state, order totals, Stars report, last-five immutable price edits. Reply-bound five-minute price proposal, frozen confirmation, server authorization, optimistic stale-price detection and atomic audit/idempotency.
- COMPATIBILITY: Additive migration 0012; no price defaults/activation/payment conversion. Paid prices retained, old unpaid invoices invalidated by existing policy. Customer draft/support FSM states preserved. Existing `/setstars` enters audited price change; `/setprice` test credit unchanged.
- Evidence: [admin report](REPORTS/2026-10-11-admin-service-prices.md), [usage](../docs/ADMIN_PANEL.md). Full hosted migration/financial/native verification required before merge.
- NOT RUN: VPS deployment and real Telegram/mobile ForceReply acceptance. Enable/disable confirmation, support buttons and rendered-image restoration remain later slices.



## Bounded automatic AI content quality — 2026-10-11

- OWNER AUTHORITY: Continue verified development and merges, internal automatic AI improvements, manual owner prices, independent optional translation.
- VERIFIED BASELINE: Main 2ac05a7 / PR #53; original-image PDF intake and bounded native worker retained.
- CURRENT SLICE: Production AI extraction reviews source/task/schema/candidate automatically; one creation repair shared by schema/content defects, final source-based review; at most five calls per extraction, ordinary job/global/user caps and usage ledger.
- COMPATIBILITY: No dependency/migration/service contract or activation changes. Prices, Stars policy, native paths and cached result replay preserved. Same-model review is not accuracy certification or rendered-file inspection.
- Evidence: [quality report](REPORTS/2026-10-11-bounded-ai-quality.md), [scope](../docs/AI_QUALITY.md). Exact-head hosted lifecycle/native gates required before merge.
- NOT RUN: Real-provider meaning/false-verdict acceptance, VPS/mobile/load and all-page visual AI review.


## Preserve received image quality in PDF — 2026-10-11

- OWNER AUTHORITY: Continue quality-first development after the full review; internal engines, manual prices, independent operating costs.
- BASELINE: Verified local/remote main f288f7a / PR #52. Separate pending AI-review/profile work preserved.
- CHANGE: ImagesToPdf v2 exact validated received-source admission; injected resource-bounded native PDF generation, shared per-worker capacity. Retain pixel/EXIF/output/storage limits and builder page behavior.
- COMPATIBILITY: Real contract bump preserves administrator enabled/SAR/Stars overrides; unprepared v1 cancels through existing settlement policy; prepared result delivery reuses the saved PDF.
- QUALIFICATION: Actual intake-to-PDF high-resolution pixel tests; full hosted lifecycle and additional native worker source gate required before authorized merge.
- Evidence: [Source-quality report](REPORTS/2026-10-11-images-pdf-source-quality.md). No pricing, activation, migration, model or payment changes; real Telegram/VPS quality/load NOT RUN.

## Automatic document image enhancement v2 — 2026-10-11

- OWNER AUTHORITY: Improve the weak document image result; one customer outcome, internal implementation selection, payment last.
- BASELINE: Main 47aee09 / PR #51; operator reported healthy deployment. Uploaded comparison is not the raw source and is not a fidelity fixture.
- CHANGE: One image question; opt-in exact validated received source; lossless decode and 2048px bound; conservative illumination/noise/luminance contrast processing; enhanced/comparison/source delivery order.
- COMPATIBILITY: Generic preserve_image default is a no-op for all existing plugins. v2 real contract bump preserves admin price/enabled settings; incompatible queued v1 releases, prepared results replay. No dependencies, migration, AI or payment changes.
- Evidence: [Enhancement v2 report](REPORTS/2026-10-11-document-image-v2.md). Full exact-head hosted lifecycle and twelve actual native worker gates required before merge.
- NOT RUN: Updated VPS/mobile acceptance, source-photo moire/faint handwriting/general OCR acceptance and production load.

## Completion navigation across services — 2026-10-11

- OWNER AUTHORITY: Home/another-service controls after any service; continue service development/activation, payment last.
- BASELINE: Main fbffa58 / PR #50; 1072 hosted cases and eleven native worker gates passed.
- CHANGE: Generic Telegram delivery sends one completion panel after all text/artifacts. Existing eligible plugin followups remain optional; ordinary services receive only Home/another-service. Existing drafts, purchase confirmation and cached retry policy retained.
- AUDIT: 18 registered plugins, one historical replacement, 17 customer-visible source entries including the test echo. Runtime enabled flags are UNKNOWN here; preserve DB-owned settings. Local file services first, provider-assisted semantics and proposed extensions need separate acceptance.
- Evidence: [Completion report](REPORTS/2026-10-11-service-completion-navigation.md), [activation plan](../docs/SERVICE_ACTIVATION.md). Full exact-head hosted/native qualification required before merge.
- NOT RUN: VPS activation/update, representative customer/mobile and real-provider acceptance. No default activation, migration, dependency, price, contract/version or payment change.

## Clearly optional result translation — 2026-10-11

- OWNER AUTHORITY: Add Home/another-service exits and explicitly optional translation after original OCR delivery.
- BASELINE: Main 7cf4b7c / PR #49; 1070 hosted cases and eleven native worker gates passed.
- CHANGE: Existing eligible followup panel now offers three separate rows: Home, another service, optional translation. Reuse ordinary navigation and owner-bound translation callbacks; no automatic draft/order/reservation.
- COMPATIBILITY: No contract/version, activation, dependency, schema, payment, price or engine change. Existing availability gates and original result retained.
- Evidence: [Optional translation navigation report](REPORTS/2026-10-11-optional-translation-navigation.md). Exact-head hosted regression/native qualification required before merge.
- NOT RUN: Updated VPS/mobile acceptance.

## Explicit original-text OCR guidance — 2026-10-11

- BASELINE: Main 444f25a / PR #48; 1070 hosted cases and eleven native worker gates passed.
- OPERATOR EVIDENCE: VPS HEAD 444f25a, healthy API/bot/worker and database/cache, successful migration. Pasted English wording differs from earlier English image, but source/service/translation step remains UNKNOWN.
- CHANGE: Explicit verbatim/no-translation/no-editing/source-instructions-as-data guidance in OCR prompt/output field description. Existing contract/version, routing/thresholds, cached results, costs/prices and optional independent translation unchanged.
- LIMIT: Model guidance is not deterministic fidelity validation. Require full exact-head hosted regression/native checks and separate live-provider/source acceptance.
- Evidence: [Verbatim OCR report](REPORTS/2026-10-11-ocr-verbatim-guidance.md). No new dependency, migration, activation or payment work.
- NOT RUN: Updated VPS/live-provider acceptance. Do not claim the ambiguous pasted output proves a specific engine bug.

## Unified customer outcomes, internal engines — 2026-10-11

- OWNER AUTHORITY: One OCR service, no customer local/AI selection; apply outcome-first policy to all current/future services. Payment work last.
- BASELINE: Main 7a7c5c2 / PR #47, 1043 hosted cases and ten native gates passed.
- SLICE: OCR v4 mixed native-first/classified AI fallback within one order/price; generic replacement metadata hides/rejects new legacy purchases and resolves old buttons to current-price canonical drafts. Retain historical execution/admin overrides.
- CURRENT AUDIT: All 18 plugins reviewed. PDF tables v2 automatically selects bounded extraction methods; document/heading choices describe outputs, not engines. Preserve format/language/operation and rewriting consent choices.
- SAFETY: Owner-bound bytes, numeric native thresholds retained, AI budgets unchanged, no extra fee/auto activation/migration/dependency/payment change. Confidence is not a correctness guarantee.
- Evidence: [Unified service report](REPORTS/2026-10-11-unified-service-experience.md). Exact-head full lifecycle and eleven native worker gates required before authorized merge.
- NOT RUN: VPS/mobile acceptance and real-provider OCR fallback on the owner screenshots.

## Original OCR and optional independent translation — 2026-10-11

- OWNER AUTHORITY: Extract original text first; translation remains independent with an optional result button. Continue verified development/merges; payment work remains last.
- VERIFIED BASELINE: Main 79d063e / PR #46; 1005 hosted tests and ten native worker gates passed.
- CURRENT SLICE: AI OCR v3 accepts images only. Both OCR plugins declare generic text followups to the existing translation service. Prefill the retained original result, then collect target language/style and use ordinary purchase confirmation.
- SAFETY: Owner/status/version/expiry checks, current target gates/schema/price, original text preserved, no truncation, no order/reservation on click, no active-draft replacement. Target printable-text/12000-character/80-line limits checked before offering the shortcut.
- COMPATIBILITY: No migration/dependency/payment policy or admin activation change. DB-owned price/enabled flags retained; queued old AI OCR contracts follow existing cancellation/release policy. Source content uses existing retention and draft TTL.
- Evidence: [OCR followup report](REPORTS/2026-10-11-ocr-translation-followup.md). Exact-head full lifecycle/native qualification required before authorized merge.
- NOT RUN: VPS update, real Telegram/provider/translation meaning and mobile acceptance for this change.

## Service categories and bounded browsing — 2026-10-11

- OWNER AUTHORITY: Finish/organize services; payment work last. Reuse existing payment policy without adding activation or pricing changes.
- VERIFIED BASELINE: Main 9633359 / PR #45; 977 tests and ten actual worker gates passed.
- CURRENT SLICE: Plugin-owned category metadata, six customer sections plus generic fallback; only currently enabled/payment-eligible services, no empty sections. Up to six services/page, back/previous/next, stale page clamp and safe empty-category response.
- COMPATIBILITY: No DB migration, dependencies, input contracts/version bumps, service activation or price changes. Legacy service callbacks still select directly; browsing preserves drafts and reserves nothing. No named service list in bot/core.
- Evidence: [category report](REPORTS/2026-10-11-service-categories.md). Exact-head full lifecycle/native CI required before authorized merge.
- NOT RUN: Server update/mobile acceptance and paid launch. Payment completion deferred per owner instruction.

## Optional lexical CSV candidate review — 2026-10-11

- OWNER AUTHORITY: Continue useful GitHub integrations and verified merges; no server/activation evidence inferred from continuation.
- VERIFIED BASELINE: Main 0b5603e / PR #44; qualified source passed 950 hosted tests and nine actual non-root/network-disabled worker gates.
- CURRENT SLICE: CSV v2 optional local RapidFuzz 3.14.6 report. Up to 200 records when enabled (usual review still 500); minimum differing-cell ratio >=90, no extra preprocessing, changed numeric/empty cells excluded. No AI, deletion, merging or same-entity probability claim.
- REPORT: Source-bound pairs/different column numbers; first 1000 pairs in stable source order, total and omissions disclosed. Data/Source and exact-equality Review preserved; static Similarities sheet.
- PASS LOCAL: 52 CSV/unit cases plus three pure architecture cases; lint/format/diff and single-package dependency delta, 977 suite cases collected. Local DB/native container qualification NOT RUN.
- COMPATIBILITY: Missing/null option keeps usual output. Registry version bumps to 2 and preserves DB-owned prices/enabled flags; queued v1 orders follow existing cancellation/release policy, not transparent cross-version execution.
- LOCAL/HOSTED evidence: [CSV similarity report](REPORTS/2026-10-11-csv-similarity.md). Full exact-head hosted lifecycle/native qualification required before authorized merge.
- NOT RUN: Server update, mobile workbook acceptance, representative false-positive/missed-pair usefulness and load; do not enable or market by passing synthetic checks alone.

## Document image contrast enhancement — 2026-10-11

- OWNER AUTHORITY: Continue recommended preview/image-quality improvements and verified merges.
- BASELINE: Main 38fbd5b and PR #43 visual-review foundation candidate 1f942a2; exact candidate/full hosted evidence required before each merge.
- CURRENT SLICE: Independent default-disabled image contrast/grayscale service; exact received bytes, processed PNG and left/right comparison; no AI or core branching. Existing packages promoted to explicit direct declarations with unchanged package/version sets.
- PASS LOCAL: 57 focused checks, real numeric OCR fixture after both modes, synthetic visual inspection, lint/format/diff; hosted lifecycle/native qualification required.
- Evidence: [document image report](REPORTS/2026-10-11-document-image-enhancement.md).
- NOT RUN: Server installation/enablement, representative customer image/mobile/load acceptance and commercial Stars pricing.

## Source-owned document visual review — 2026-10-11

- OWNER AUTHORITY: Continue recommended previews/image-quality improvements and verified merges.
- VERIFIED BASELINE: Main 38fbd5b / PR #42; 912 tests and seven native worker gates passed.
- CURRENT SLICE: Optional first-page PDF visual review for source-owned Word/PDF pairs; cached file delivery after approval, owner-bound preview retention and phase-safe notification/controls. No new dependency or migration.
- PASS LOCAL: 56 focused checks, native PDF first-page image and visual inspection, lint/format/diff; PostgreSQL/full native Word qualification requires hosted CI. Local LibreOffice unavailable.
- Evidence: [visual review report](REPORTS/2026-10-11-document-visual-review.md).
- NOT RUN: Server installation/enablement, customer/mobile/throughput acceptance; independent image enhancement is next.

## Service menu and confirmation price layout — 2026-10-10

- OWNER AUTHORITY: Prices only in the confirmation review, clearer service buttons and related workbook instructions.
- VERIFIED BASELINE: Main aef8b6a / PR #41; 904 tests and seven native gates passed.
- CURRENT SLICE: Name-only service buttons, price disclosure notice and separate price line in SAR/Stars confirmation; one workbook sheet per instruction bullet.
- PASS LOCAL: 27 UI unit checks, lint/format/diff, 912 tests collected. Full hosted dispatcher/payment/native qualification required before merge.
- Evidence: [price layout report](REPORTS/2026-10-10-service-price-layout.md).
- NOT RUN: Server installation and mobile visual acceptance.

## Telegram mobile UI review — 2026-10-10

- OWNER AUTHORITY: Fix screenshot issues and check related interface paths; continuous verified merge authority persists.
- VERIFIED BASELINE: Main 1421359 / PR #40; post-merge workflow 38075628816 SUCCESS.
- CURRENT SLICE: Adaptive full-width choice labels, separate cancellation/approval rows, display-only short references, complete UTF-16 preview splitting and localized service reviews independent of file heading language.
- Source UUIDs/ownership/financial policy remain authoritative; legacy previews retain fallback. Full IDs remain in order details for support.
- PASS LOCAL: 63 independent UI/provider/PDF-table/architecture checks; 904 tests collected; extended preview regressions and native-local prerequisite limits recorded in the report. Exact published head requires full hosted lifecycle and seven native gates before merge.
- Evidence: [mobile UI report](REPORTS/2026-10-10-mobile-ui.md).
- NOT RUN: Updated device/font screenshots, live AI heading qualification, server update.

## PDF tables to Excel — 2026-10-10

- OWNER AUTHORITY: Complete independent development slice; prior verified continuous merge authority persists.
- VERIFIED BASELINE: Main 822efbd / PR #39; 829 tests and six native worker gates passed on its published head.
- CURRENT SLICE: Default-disabled `pdf_tables_excel`, Camelot 2.0.0, bounded text-only PDF extraction with lattice/stream; source-preserving Excel and mandatory structure confirmation.
- Optional AI proposes headings only; original cells remain literal text in Data/Source sheets with stable references and Review metrics. Metrics do not prove extraction correctness.
- PASS LOCAL: 44 independent plugin/native/architecture checks; full hosted lifecycle/native qualification required before merge.
- Evidence and constraints: [PDF tables report](REPORTS/2026-10-10-pdf-tables-excel.md).
- NOT RUN: Representative customer PDF/mobile Excel/live AI/Telegram, server installation, activation and commercial prices.

## Extractive source-bound key points — 2026-10-10

- OWNER AUTHORITY: Continue independent useful services under prior verified merge
  instruction. Current bounded slice implements extractive points, not free-text claims.
- VERIFIED BASELINE: Main e624000 / PR #38. Post-merge workflow 38070202160,
  job 114265871891: 785 tests, migration/drift, Compose and all six native worker gates PASS.
- CURRENT SLICE: Default-disabled `text_summary`: 12000 characters, 2–80 nonempty
  source lines (one paragraph per line); short/standard selects at most 3/7 points,
  always fewer paragraphs than the source. Original source strings only in source order.
- AI returns strict unique known integer IDs only; no AI-produced prose is delivered.
  Heading language AR/EN does not translate source. Chat points plus owned UTF-8
  summary-source.txt containing selected points and all numbered source paragraphs.
- Semantic importance, coherence and omitted context remain unqualified; exact quotes
  do not establish summary completeness or customer value. Live provider/user acceptance
  required before activation; rewriting/study questions remain separate proposals.
- PASS LOCAL: 90 independent source/service/architecture checks, lint/format/diff;
  829 tests collected, including 30 new unit cases and 14 new DB lifecycle cases.
- LOCAL/HOSTED evidence: [key-points report](REPORTS/2026-10-10-text-summary.md).
  Exact published head must pass full lifecycle/native CI before authorized merge.
- NOT RUN: Live provider/Telegram, server update, pricing and activation.

## Independent proofreading and rewriting — 2026-10-10

- OWNER AUTHORITY: Continue the proposed independent writing/proofreading service;
  prior continuous verified merge instruction persists. No deployment/activation implied.
- VERIFIED BASELINE: Main 68ae143 / PR #37. Post-merge workflow 38069092755,
  job 114262659938: 740 tests, migration/drift, Compose, all six actual native worker gates PASS.
- CURRENT SLICE: Default-disabled `text_editing`: original-language Arabic/English
  pasted text, proofread-only or rewrite; tone intake shown only for rewrite.
  12000 characters/80 nonempty source lines; output bounded to 24000 characters.
- Exact source ID coverage/order, per-line numeric/contact-token occurrence counts,
  original blank lines and owned UTF-8 revision.txt. Existing AI budget/one repair,
  cached delivery and financial policy reused; no new vendor SDK/dependency/migration.
- Structural validation cannot prove language, meaning, names, negations, qualifiers
  or promises. Draft needs customer review and real-provider semantic qualification.
- PASS LOCAL: 82 service/source/architecture checks and lint/format; 785 tests collected.
- LOCAL/HOSTED evidence: [editing report](REPORTS/2026-10-10-text-editing.md).
  Exact published head must pass hosted lifecycle/native gates before authorized merge.
- NOT RUN: Live AI/Telegram, server update, operator pricing and activation.
  Next bounded proposals: source-bound summaries/revision and actual-fact CV writing.

## Independent source-bound text translation — 2026-10-10

- OWNER REQUEST: Add separately discoverable text translation and useful paid services;
  preserve modular architecture and existing source/payment/quality boundaries.
- VERIFIED BASELINE: Main 99f4b6f / PR #36; post-merge workflow 38066931365 passed
  708 tests and every existing financial/native document qualification gate.
- CURRENT SLICE: Default-disabled `text_translation`: pasted text, AR/EN target, four
  existing styles; 12000 input characters/80 nonempty lines, 24000 output characters.
- Strict source IDs exactly once, numeric-token multiset per line, original ordering
  and blank lines retained; text and UTF-8 TXT delivery. Shared existing numeric validator
  moved without changing the OCR contract; old imports retained for compatibility.
- PASS LOCAL: 49 independent service/schema/OCR-number/architecture checks; lint/format.
  Full lifecycle/financial/DB/native hosted gates required before authorized merge.
- NOT RUN: Live semantic/style/names/links qualification, Telegram/server deployment,
  operator prices and paid launch. Structural/source-ID checks are not semantic proof.
- Next proposals and existing deliverables: [service portfolio](../docs/SERVICE_PORTFOLIO.md).
  Evidence: [translation report](REPORTS/2026-10-10-text-translation.md).

## Dedicated Telegram test-server qualification — 2026-10-10

- VERIFIED BASELINE: main a0ab15c includes Stars PR #32 and corrections #33–#35.
  Workflow 37992934577/job 114031500940 passed 696 tests, lint/format, migration/drift,
  Compose and all six actual non-root/network-disabled native worker qualifications.
- CONFIRMED GAP: All four runtime processes constructed production-only Telegram bots;
  the documented dedicated-test-environment Stars journeys could not select the test API.
- CURRENT SLICE: Explicit validated `TELEGRAM_API_ENVIRONMENT=production|test` and one
  provider bot factory, used by API/polling/worker/monitor for methods and file URLs.
  Production remains the default; no automatic endpoint fallback or Stars activation.
- Verification and boundaries: [test-server report](REPORTS/2026-10-10-telegram-test-environment.md).
- NEXT: On an identified isolated installation, execute the source-bound
  [Stars acceptance guide](../docs/STARS_ACCEPTANCE.md), then representative provider/native
  Office output, restart/recovery, support, alerts and off-server backup/restore journeys.
  These require private operator configuration; no live payment/deployment evidence claimed.

## CSV organization and review — 2026-10-09

- MERGED BASELINE: Main f4dc678 includes PR #30; workflow 37933829212 passed
  598 tests, migration/drift, Compose and all native network-disabled worker checks.
- CURRENT SLICE: Independent default-disabled csv_review turns pasted bounded CSV
  into Data/Source/Review Excel tables. Explicit delimiter and optional ASCII edge
  trimming; source IDs/numbers/dates remain text. No AI, deleted rows or inferred totals.
- Stable generated record references remain attached during sorting; review reports
  empty fields, full-record duplicates and changed source-column numbers.
- PASS: 31 local unit cases, lint/format/diff. Full lifecycle/worker qualification
  required on the exact published head before authorized merge; evidence on the PR.
- NOT RUN: Production deployment, Telegram/staging, representative Excel/mobile
  qualification and actual customer willingness to pay. Test-credit price only.
- Evidence: [CSV review](REPORTS/2026-10-09-csv-review.md).

## Current service expansion verification — 2026-10-09

- MERGED: CV formatting PR #28 at 00848f7; reviewed workflow 37927874220 and
  merged-main 37928968731 passed 545 tests/native Arabic-English CV worker checks.
- MERGED: Images PDF PR #29 at 30ec14c; reviewed workflow 37930551954 and
  merged-main 37931140860 passed 571 tests/native ordered pixel checks.
- MERGED PR #30 at f4dc678: Source-bound meeting-note categories, every source ID visible
  in review, mandatory approval before native Word/PDF; no invented fields/content.
- PASS: Local execution recovered; exact implementation head 27423a9 passes 73
  independent cases (CV 20/images 19/minutes 19/Word-PDF 12/governance 3), lint/format.
- PASS: Native AR/EN minute PDFs and both pages of synthetic receipt/review image PDF
  rendered and visually inspected. Earlier local unavailability is historical below.
- PASS: PR #30 final-head workflow 37933171985 and merged-main 37933829212
  passed 598 tests and all native worker checks. Live AI
  category accuracy, representative/native Office/mobile/Telegram/staging/server
  deployment and service activation remain separate NOT RUN gates. All new plugins
  default disabled; SAR values remain administrator-issued test credit.
- Service contracts and next priorities: docs/SERVICE_PORTFOLIO.md; see linked reports.

## Source-bound meeting note organization — 2026-10-09

- MERGED BASELINE: Images PDF PR #29, main `30ec14c`, reviewed
  workflow `37930551954` passed 571 tests and network-disabled ordered image checks.
- CURRENT SLICE: Independent disabled `meeting_minutes` classifies existing note
  IDs only; every note exactly once, no generated assignees/deadlines/free text.
- Customer reviews counts/sample categories before Word/PDF creation. Confirmation
  resumes without another AI call; source notes retained with traceable IDs.
- Prompt treats ambiguous/mixed notes as review. Category correctness still needs
  live-provider/customer acceptance; structural coverage is not semantic proof.
- Uses existing job AI budget/one repair, confirmation, abstract renderer and
  financial policy. 80 notes/12,000 characters, no audio/transcription or translation.
- Local execution unavailable: local/visual checks NOT RUN. Exact-head hosted
  lifecycle/native worker checks required before merge; enablement remains separate.
- Evidence: [meeting minutes](REPORTS/2026-10-09-meeting-minutes.md).

## Ordered images to PDF — 2026-10-09

- MERGED BASELINE: CV formatting PR #28, main `00848f7`, reviewed workflow
  `37927874220` passed 545 tests and native Arabic/English CV worker checks.
- CURRENT SLICE: Separate disabled-by-default `images_to_pdf`, one image per page
  in supplied order, A4 portrait/landscape/automatic orientation and 10 mm margins.
  EXIF orientation, alpha on white, no cropping/aspect distortion or new AI call.
- Limits: five files, 10 MiB each/20 MiB total, 20 million total decoded pixels,
  10 MiB output. Decode to pixels before embedding; original metadata omitted.
- Existing Telegram intake normalizes images to 1024 pixels and JPEG quality 88;
  this service does not restore source resolution or promise scan enhancement.
- New tests target exact embedded pixels/order/geometry, rotation/transparency,
  bounds/rejection, native lifecycle capture/release/ownership/cleanup/cached retry.
- Local execution became unavailable during this round. Local image tests/visual
  inspection NOT RUN; hosted exact-head checks required before merge and retained
  on the task PR. Representative/mobile/client/staging acceptance remains NOT RUN.
- Evidence: [images PDF report](REPORTS/2026-10-09-images-pdf.md).

## Valuable service expansion — 2026-10-09

- OWNER DECISION: Integrate useful services gradually; paid value means a clear usable
  deliverable, explicit source-preservation rules and source-bound quality checks.
  No blanket deployment/enablement or untested tool-installation claim.
- MERGED BASELINE: PR #27, main `081de25`; reviewed workflow `37925068485` and
  merged-main `37925579559` passed 516 tests and actual native worker image checks.
- CURRENT SLICE: Independent `cv_formatting` turns final structured career details into
  a classic single-column Word/PDF pair, with Arabic/English headings and no AI or
  invented qualifications. Generic optional Word alignment, default auto unchanged.
- PASS locally: 35 independent checks; native bilingual fixtures visually inspected,
  90-record multi-page CV retained. Hosted lifecycle/image checks required before merge.
- NEXT: Bounded ordered images-to-PDF with A4 fit/original aspect ratio and EXIF handling.
- Remaining premium candidates and qualification criteria: [service portfolio](../docs/SERVICE_PORTFOLIO.md).
- Evidence: [CV formatting](REPORTS/2026-10-09-cv-formatting.md).

## Native Word/PDF bundle — 2026-10-09

- MERGED BASELINE: PR #26 at `b1f86fe`; reviewed workflow `37920858118` and
  merged-main workflow `37921298499` passed 481 tests, migrations/drift, Compose
  and non-root worker image build with actual Arabic/English/mixed OCR.
- NEXT SLICE: Separate default-disabled `text_to_word_pdf` formats final text with
  the source-owned Word template and exports that same DOCX through LibreOffice.
  No AI calls, rewriting, translation, uploaded Office parsing or core service branches.
- Shared native capacity serializes OCR/export; per-request profile and temporary
  files, fixed headless export, CPU/address-space/output/wall limits and group cleanup.
- REPRODUCED/FIXED: Native PDF visually reversed an Arabic-adjacent ISO date despite
  correct text extraction. Existing date-direction formatting fixes the new renderer;
  an actual glyph-position regression test failed before and passed after the fix.
- PASS: 25 new independent cases plus existing OCR/architecture regressions: 61 cases;
  single-page Arabic/bilingual sample and all three pages of a 55-row table inspected.
- Full suite collects 516 tests. Exact-head hosted lifecycle/image checks required
  before merge; real Telegram, native Office and server deployment remain NOT RUN.
- Evidence: [Word/PDF bundle](REPORTS/2026-10-09-word-pdf-bundle.md).

## Local printed-text OCR — 2026-10-09

- MERGED BASELINE: PR #25 at `02d11c8`; exact-head workflow `37918022653`
  and merged-main workflow `37918332000` passed 439 tests and all existing gates.
- NEXT SLICE: Independent default-disabled local OCR plugin, injected document provider
  and worker-only Tesseract packages. No AI calls, translation or automatic fallback.
- Limits: five images/20 MiB total, existing 1024-pixel normalization; serialized
  subprocesses with CPU/memory/output/wall limits and cancellation cleanup.
- PASS: 33 local independent tests, including actual Arabic/English/mixed native OCR
  and exact English identifier/amount/date matching; full suite collects 481 tests.
- Hosted lifecycle, migration/drift, Compose and actual worker image checks required
  before merge. Representative images, Telegram staging and deployment NOT RUN.
- Evidence: [local OCR report](REPORTS/2026-10-09-local-ocr.md).

## Deterministic PDF utilities — 2026-10-09

- MERGED: PR #24 at `27d67a6`; exact-head workflow `37917138383` passed 406 tests,
  lint/format, migrations/drift and Compose. Template and structural gate in main.
- NEXT SLICE: Registry-discovered `pdf_tools` merges PDFs and extracts selected pages
  without AI, using the existing pypdf library. Native page text/images/geometry retained.
- Limits: five files, 10 MiB each/20 MiB total, 200 source pages; explicit source order.
  Forms/signatures unsupported. New service remains disabled until operator acceptance.
- No bot/core branches, dependency, migration, existing price or financial-policy change.
- PASS: 24 local independent cases and lint/format; 439 full tests collected. Hosted
  capture/release/ownership/retry checks required before merge; no deployment performed.
- Evidence: [PDF utilities](REPORTS/2026-10-09-pdf-tools.md).

## Document engines adoption — 2026-10-09

- OWNER DECISION: Adopt specialized deterministic tools and professional templates
  gradually, preserve clean registry-driven architecture and default professional output.
- FIRST SLICE: Reusable source-owned docxtpl Word template with escaped request values,
  native tables and existing Arabic/date handling; no additional provider calls.
- FIRST SLICE: Structural DOCX/XLSX/PPTX/PDF gate before storage/delivery, with generic
  failure/release lifecycle regression. No financial/intake/DB contract changes.
- PASS: 117 local database-independent checks, lint/format; 406 tests collected.
  Synthetic single-page and all three pages of 55-row Arabic output visually inspected.
- NOT RUN locally: Full DB/Redis CI, deployment, live provider and native Office acceptance.
- Remaining candidates and isolated-worker sequence: [document engines](../docs/DOCUMENT_ENGINES.md).
  See [template report](REPORTS/2026-10-09-document-templates.md). Only used dependencies
  are installed; approval of the direction does not imply all candidates are implemented.

## PDF Arabic numeric extraction — 2026-10-09

- FACT: A supplied one-page text PDF visually contains order 00123 and SAR 125.50;
  default extraction omits both with the project's locked pypdf 6.19.0.
- PASS: A generated synthetic Arabic/English regression fails on baseline and passes
  with bounded visitor-fragment collection and Arabic-presentation-form normalization.
- PASS: The supplied PDF retains its order, amount and date with the new extractor.
- FACT: PDF-to-Word version 3 invalidates older pending contracts while preserving
  administrator-owned enabled/price overrides. No new dependencies or schema migration.
- UNKNOWN: The exact real-provider reason for the earlier missing-information response.
  Provider success, native Word acceptance and production deployment remain NOT RUN.
- Hosted CI is recorded on the task PR separately from local unit verification.
- See REPORTS/2026-10-09-pdf-arabic-extraction.md.

Reconciled with live GitHub on 2026-10-08. This roadmap is not a production release approval.

## Current verified state

- FACT: Source of truth is n923760-rgb/telegram-services-platform, official branch main.
- FACT: PRs #1–#4 and #6 are merged: Compose CI setup, recovery/retention safeguards,
  text-to-PowerPoint, text-to-PDF and shared Office builder quality.
- FACT: PR #7 is merged at a8f70f7eb58d457dfefb4e378c5085e6fc9d3092:
  persistent Arabic/English menus, intake, support and delivery notices.
- PASS: Reviewed UX head f498413 passed 152 tests, lint, format, migrations, schema drift
  and Compose configuration in workflow 37575252712. Post-merge main workflow
  37575645208 also completed successfully.
- FACT: PR #5 is merged at a3aaf573238a497659bfa3137073185bf10b7340. PDF-to-Word
  is discovered, disabled by default, and rejects encrypted, unreadable, mixed and oversized
  input before an AI call. Original page-layout/image/table reconstruction is outside scope.
- PASS: Reviewed PDF-to-Word head a0cce87 passed 171 tests, lint/format, migrations,
  schema drift and Compose configuration in workflow 37576254914. Nineteen focused cases
  cover extraction, ownership/limits, credit release and cached delivery recovery.
- PASS: Local smoke used actual PDF parsing and DOCX reopening. Hosted integration evidence
  is retained in EVIDENCE/README.md separately from real-provider qualification.
- NOT RUN here: Container runtime and authenticated Telegram/provider journeys; no access to
  the operator's server or private configuration is available in this workspace.
- FACT: No production deployment or service enablement was performed in this review.
- Historical environment limitations in dated reports remain historical evidence, not the
  current hosted test result. See REPORTS/2026-10-07-pdf-to-word-review.md.

## Customer experience continuation — 2026-10-07

- FACT: Task branch adds persistent two-column navigation, owner-scoped paginated order
  history, localized state/time details, prompt steps and scoped cancellation.
- FACT: Menu/support/home navigation preserves drafts; language changes redraw the current
  question. Existing service-selection, payment and settlement contracts remain in place.
- PASS: Locked local install, lint/format/diff and collection of 203 tests (32 new cases).
- PASS: Task source d3d10b04 passed [hosted workflow 37659108407](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/37659108407):
  203 tests, lint/format, migrations/drift and Compose configuration. The later evidence
  update changes documentation only; inspect its final-head workflow separately.
- NOT RUN: Authenticated Telegram/provider and deployment qualification.
- Evidence: [customer-navigation report](REPORTS/2026-10-07-customer-navigation.md).

## Direct document continuation — 2026-10-08

- FACT: Baseline main faab75a includes merged PR #9; post-merge workflow 37727678417 passed
  203 tests, lint/format, migrations/drift and Compose configuration.
- OPERATOR-REPORTED: Compose build succeeded, services healthy and migrations exited 0;
  the operator's `/health` response was HTTP 200 on 2026-10-08. No SSH access is available here.
- OPERATOR-REPORTED: Telegram screenshots show echo delivery, completed order history,
  persistent navigation and zero reserved credit. Real Office/PDF output quality and full
  before/after financial audit remain unqualified.
- FACT: Current task adds explicit direct Word/PDF modes without AI, a shared bounded input
  contract and pure per-request AI gating. Existing smart behavior, prices, ledger, general
  cost admission limits and cached-delivery rules are preserved. Plugin contracts become version 2.
- FACT: No dependency, database schema, new service, agent loop or workflow was added;
  no unused-code deletion was justified in this bounded inspection. Shared input validation
  replaces repeated parsing, and a duplicate import was removed.
- PASS: Local service tests and Word/PDF render inspection; final counts and limits in
  [the direct-document report](REPORTS/2026-10-08-direct-documents.md).
- PASS: Application/test source 798f023 passed [workflow 37771104090](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/37771104090):
  240 tests, lint/format, migrations/drift and Compose configuration. Final evidence-only
  update CI must be inspected separately before merging PR #10.
- NOT RUN: New direct-mode server deployment/Telegram acceptance. This section is task
  evidence, not post-merge proof.

## Optional document title continuation — 2026-10-08

- OPERATOR-REPORTED: Main 67b46d1 deployed; clean source, healthy API/bot/worker,
  migrations exited 0 and `/health` returned `{"status":"ok"}`.
- FACT: Uploaded PDF sample is readable with correct title and leading-zero numbers.
  Uploaded Word repeats the whole body as its title; the file cannot prove how that title
  was entered. Uploaded Excel is one text column, not typed structured data.
- FACT: This bounded task makes direct Word/PDF titles optional with localized No title
  buttons and single-line validation; preserves strict smart-mode document schemas.
- FACT: No provider call, dependency, migration, price or financial policy change.
  Contracts increment to version 3; stale drafts restart and unprepared old jobs release.
- PASS: Local lint/format and 39 service tests; full integration evidence requires CI.
- NOT RUN: Updated server deployment, Telegram optional-title acceptance and financial audit.
- Excel specialization remains a separate next slice.

## Legacy snapshot startup repair — 2026-10-08

- OPERATOR-REPORTED FAIL: Main f325f75 runs API and migrations, but bot/worker repeatedly
  fail `registry.sync` with the unchanged-version input-contract guard. Worker teardown
  additionally raises `KeyError: bot` because startup failed before constructing the bot.
- FACT: Adding default `skip_key` and `single_line` to InputField changes every serialized
  plugin schema; fresh-database CI did not exercise pre-upgrade stored snapshots.
- FIX: Compare contracts after removing only these two explicit no-op defaults recursively.
  Preserve every other/unknown difference and the version-bump guard; sync retains admin
  settings and stores the current schema. Worker teardown closes only a constructed bot.
- CHECKS: Add legacy-snapshot upgrade, repeated sync, unchanged queued-order settlement,
  actual/unknown contract-change rejection and failed-startup teardown regression tests.
- NOT RUN: Repaired server deployment and Telegram acceptance. No DB/ledger rewrite,
  dependency, migration, service version or price change is required.

## Professional Word continuation — 2026-10-08

- OPERATOR-REPORTED: PR #12 deployment at 949e040 is healthy; migrations exited 0 and
  `/health` returned `{"status":"ok"}`. Untitled literal Word preserves the sample but
  the owner rejects mere text transfer as the professional service experience.
- FACT: This task adds a clearly labeled first-choice professional Word route: concise
  AI-proposed title, task-appropriate sections/lists and bounded editable native tables.
  Literal transfer remains explicit, title optional and without provider calls.
- FACT: Word/Excel contract becomes version 4; PDF stays 3. No dependency, migration,
  price, financial policy or new service changes. Existing generic lifecycle stays intact.
- PASS: 47 local service tests; Arabic/English single-page and 55-row five-page builder
  samples visually inspected with repeated headers, legible cells and page numbers.
  Samples use explicit plans, not a real AI provider; they do not prove factual fidelity.
- PASS: Application head 0e003c5 passed [hosted workflow 37805173177](https://github.com/n923760-rgb/telegram-services-platform/actions/runs/37805173177):
  268 tests, lint/format, migrations/drift and Compose configuration. Includes rich-table
  delivery/capture, bounded repair/failure release, literal/Excel regressions and version-3
  snapshot upgrade retaining admin settings. Inspect the final documentation-head check too.
- NOT RUN: New server deployment and live professional Word/source-fidelity acceptance.
  Excel quality improvements remain a later independent task.

## Automatic Word intake — 2026-10-08

- OWNER DECISION: Professional Word should be automatic; remove the additional mode/title
  questions. Preserve literal text on explicit request without searching phrases inside prose.
- FACT: Office version 5 asks only content and format. Exact Arabic/English first-line
  directive selects literal rendering without provider calls; only the directive is removed.
  The remaining body retains whitespace/lines/identifiers. Empty body fails before reservation.
- FACT: No bot/core branch, dependency, migration, rendering, price or financial-policy change.
  PDF retains version 3 and its existing explicit modes/optional title. Removed unused mode labels.
- PASS: 57 local service tests, lint/format/diff; 276 tests collected. Full hosted CI must pass
  before merge, including generic intake, default-provider gating, literal settlement/recovery,
  rich Word delivery and old version-3/4 snapshots retaining admin settings.
- NOT RUN: New server deployment and source-bound professional Word acceptance. The latest
  screenshot shows the PR #13 prompt, not a newly reviewed output document.

## Word date layout qualification — 2026-10-08

- FACT: Reviewed the owner's actual three-order report against the supplied test source.
  Names, IDs 00123–00125, amounts, dates, customer notes and required actions are retained;
  no total or third-order delivery deadline was invented. The report is one editable page.
- FAIL: ISO dates display in reversed order within Arabic prose; the narrow receipt-date
  column wraps each date onto two lines. Logical source date strings themselves are intact.
- FIX: Isolate date text runs and use invisible LTR boundary marks only in professional
  Word mode; literal/default builders add no characters. Date-bearing table columns gain
  a 2.7 cm minimum width within existing page margins. No date conversion/calculation.
- PASS: Local structural/date-fidelity tests and 57 service tests; visually confirmed the
  same report content with correct displayed dates and single-line date cells. All four
  pages of a 55-row date fixture were inspected: repeated headers, intact dates and IDs,
  no clipped rows, and no blank terminal page.
- FACT: No dependency, migration, contract version, price or financial-policy change.
  PR #14 main workflow 37809651597 was cancelled during setup, not a passed main check;
  its reviewed identical application head passed 276 tests in workflow 37809263650.
- NOT RUN: New server deployment, Microsoft Word/iPhone rendering and broad provider
  quality qualification. This one real output is evidence for this sample only.

## All-service output quality request — 2026-10-08

- OWNER REQUEST: Professional, native-editable Office outputs across the approved services.
  This supersedes the earlier deferral of Excel/PowerPoint inspection, not payment/deployment gates.
- FACT: Baseline main `25529b5` retains the recent Word/date improvements; main workflow
  `37813772656` passed. Operator reports `/health` ok, without a current source-bound output sample.
- IMPLEMENTED ON TASK BRANCH: First bounded slice upgrades Excel to a native table with visible
  title, typed formats, source missing/duplicate observations, safer precision/header handling
  and read/edit/save/reopen plus lifecycle regression tests. Legacy plans remain supported.
- NOT RUN: Live-provider, visual renderer and Microsoft Excel acceptance for this new slice.
- NEXT SLICES: PowerPoint readability/overflow and richer native layouts; PDF-to-Word reconstruction
  within approved scope; service-specific OCR/PDF fidelity qualification. Do not advertise
  unimplemented charts, original-layout reconstruction or guaranteed AI fidelity.
- Use [output quality gates](../docs/OUTPUT_QUALITY.md) for every service; preserve the existing
  [Telegram acceptance guide](../docs/TELEGRAM_ACCEPTANCE.md). Evidence and local limits:
  [Excel quality report](REPORTS/2026-10-08-excel-quality.md).

## PowerPoint quality round — 2026-10-08

- FACT: PR #16 is merged as `ac14b10`; main workflow `37822366757` passed 308 tests.
- MERGED PR #17: Native editable text/tables, readable bounded layouts, normal
  content on dense first/single slides and schema-level density checks using existing one-repair
  handling. Service contract version 2 retains administrator-owned price and enablement.
- PASS: Local lint/format and 35 focused builder/plugin/governance tests; 332 tests collected.
- FAIL / UNKNOWN: Artifact Tool import/render produced all three synthetic slides without
  clipping, but reversed Arabic word order and ignored the table RTL column flag. This renderer
  does not qualify Arabic output. Native PowerPoint behavior remains UNKNOWN, not a passing gate.
- PASS: Head `d94cbe5` workflow `37826017821` and merged main `76613b9` workflow
  `37827248529` passed 332 tests, lint/format, migrations/drift and Compose validation.
- NOT RUN: Live-provider fidelity and Microsoft PowerPoint edit/render acceptance.
  See [PowerPoint quality report](REPORTS/2026-10-08-pptx-quality.md) and PR #17's final CI evidence.

## PDF date rendering round — 2026-10-08

- FAIL: Poppler rendering confirms the existing PDF builder displays source `2026-10-08`
  as `08-10-2026` inside Arabic text, including headings. This is a rendering error.
- MERGED PR #18: Protect matched numeric date order only during bidi shaping, and use
  the same shaped text for width measurement. Dates remain literal, with no parsing,
  conversion, calendar inference or added formatting controls in delivered text.
- PASS: 29 focused local builder/PDF-plugin/governance tests, lint/format. Inspect every page
  of the corrected one-page mixed fixture and four-page 80-record fixture with Poppler.
- PASS: Head `77aba3a` workflow `37827978286` and merged main `b3deb01` workflow
  `37829349423` passed 340 tests, lint/format, migrations/drift and Compose validation.
- NOT RUN: Live-provider source fidelity, new server/iPhone viewer acceptance.
  See [PDF date report](REPORTS/2026-10-08-pdf-dates.md). No contract, version, dependency,
  payment, database or runtime changes are included in this rendering fix.

## PDF-to-Word mixed-content fidelity round — 2026-10-08

- FAIL REPRODUCED: Four real hybrid PDFs pass the old service because selectable text masks
  raster content: ordinary image, inline image, nested Form image and later mixed page.
- MERGED PR #19: Reject raster drawing instructions before AI/output without
  decoding image pixels. Follow invoked Forms with cycle/depth/instruction traversal limits;
  retain text-only Forms and allow unused image resources. Localized intake/error explain scope.
- FACT: Contract version 2; preserve admin price/enablement and generic cancellation/release
  for old pending version-1 orders. No new OCR, provider, database or dependency changes.
- PASS: 24 local helper/plugin/governance tests; hosted lifecycle tests must prove release,
  one notification, no AI/delivery, cleanup and old-order settlement. Full suite collects 355 tests.
- PASS: Head `de90211` workflow `37830310598` and merged main `6415e57` workflow
  `37831298533` passed 355 tests, lint/format, migrations/drift and Compose validation.
- NOT RUN: Real provider/Word fidelity or deployment. This is a
  rejection safeguard, not image reconstruction or full-fidelity conversion qualification.
- Evidence: [mixed-content report](REPORTS/2026-10-08-pdf-word-image-fidelity.md).

## OCR translation numeric fidelity round — 2026-10-08

- FACT: The old translation model validates JSON/text length, but accepts changed amounts,
  dropped identifier zeros, missing/extra numbers and reformatted dates.
- MERGED PR #20: Request-local translation validation compares literal numeric
  tokens and their occurrence counts with the extracted text. Schema instructions preserve
  signs/separators/date notation/percentages and digit script; existing one-repair flow applies.
- FACT: Version 2; unchanged input fields, price/default gates, renderer, provider and financial
  policy. Old pending version-1 work releases; admin settings remain intact.
- PASS: 26 focused local schema/plugin/governance tests; 383 tests collected. Hosted cases
  cover repair, failure release, single capture, cost recording and cached TXT/DOCX delivery.
- PASS: Reviewed head `ea3b7d0` workflow `37832745093` and merged main `6ce0c5e`
  workflow `37862487540` passed 383 tests, lint/format, migrations/drift and Compose validation.
- NOT RUN: Live image/source fidelity, semantic translation and native Word acceptance.
  Matching numbers alone does not verify their associations, names, units or prose.
- Evidence: [OCR translation report](REPORTS/2026-10-08-ocr-translation-numbers.md).

## Excel filter interoperability round — 2026-10-09

- OPERATOR-REPORTED: Main `6ce0c5e` deployed with backup/migrations PASS, healthy application
  containers and `/health` ok. Actual uploaded XLSX retains the four synthetic source rows,
  IDs, dates, blank amount, zero and duplicate row, but Excel on iPhone requests repair and
  the owner reports recovery cannot open it. Native Excel acceptance is FAIL, not qualified.
- FACT: Both worksheet and native-table filters cover exactly the same range in the upload
  and current builder. Three new tests reproduce this filter-ownership defect before the fix.
- FIX ON TASK BRANCH: Remove only the overlapping worksheet filter; keep the native Records
  table and its filter. Existing values, formatting, RTL, print settings and freeze panes stay.
- INFERENCE: This known interop defect may explain the reported failure. Native iPhone
  opening/edit/save/reopen still must confirm the fix; no repaired-output claim is made.
- NOT RUN: Final hosted checks and post-fix native Excel/provider qualification.
- Evidence: [filter interoperability report](REPORTS/2026-10-09-excel-filter-ownership.md).

## Chat/app consolidation and sequential qualification — 2026-11-02

- FACT: source-bound owner archive on main `a46fc6f` reports 11 native cases PASS
  across nine services; all 12 artifact hashes verified. No provider or mobile quality
  qualification is implied.
- CHANGE: one app-led welcome, removal of persistent legacy keyboards, compatible
  redirects for old service/category buttons, saved-draft recovery and admin access.
- PASS locally: 145 selected DB-independent tests, whole-repository lint/format.
- NEXT: qualify text editing first with actual provider outputs and source review;
  then summary, translation and remaining services in the recorded order.
- NOT RUN locally: full PostgreSQL suite, live Telegram/provider and deployment.
- Evidence and sequence: [navigation and qualification report](REPORTS/2026-11-02-chat-app-navigation.md).

## Architecture and state owners

Use registry-driven plugins and generic bot intake. Purchases belong to orders, execution
attempts to jobs and credit authority to the immutable PostgreSQL ledger.
PostgreSQL owns durable dispatch/results/deletion recovery; Redis supplies queues and
short-lived coordination. Inject provider/storage interfaces and use typed file builders.
Keep specific service names out of core policy.

## Closed historical work

| Milestone | Retained result |
| --- | --- |
| Foundation and registry | Revised phase 1: 51 tests |
| Operations and financial recovery | Revised phase 2: 58 tests |
| Shared AI/file layers | Revised phase 3: 72 tests |
| Real services and complete recovery paths | Revised phase 4: 83 tests |
| Governance adaptation | Inspection complete; focused checks recorded in evidence index |

Details: [validation](../docs/VALIDATION.md),
[baseline](REPORTS/2026-10-04-governance-baseline.md), [evidence](EVIDENCE/README.md).

## Findings and release blockers

1. NOT RUN: Real source-bound Telegram/provider acceptance on a dedicated staging account.
2. NOT RUN here: Docker build/start/recovery and server-specific deployment qualification.
3. NOT RUN: Representative Arabic/English PDF extraction and live provider output quality.
4. UNKNOWN current provider rates/billing need operator configuration and reconciliation.
5. FACT SAR wallet credits remain test credits; separate direct Stars checkout is default-disabled and requires source-bound Telegram acceptance.
6. FACT external delivery is at least once; send/commit crashes can duplicate output.

## Ordered qualification gates

| Gate | Required proof / authority |
| --- | --- |
| Remote source | Verified target and write access; preserve existing initialization and verify the uploaded tree |
| Hosted checks | Run the existing workflow against the published source and inspect actual logs |
| Container staging | Build Compose, migrate, check health and test restart/recovery on an available machine |
| Private setup | Configure Telegram/AI credentials and rates on the operating machine |
| Real journeys | Echo first, then clear/unclear Arabic/English OCR and Word/Excel; inspect ledger/deletion |
| Operations | Verify alerts, reports, backup/restore and off-server copying in staging |
| Candidate freeze | Bind source SHA, artifact hash and retained evidence |
| Production decision | Explicit deployment authority and resolved digital-sales payment contract |

## Owner decisions and deferred work

Identify staging and configure secrets privately; retain remote/hosted evidence separately from deployment.
Keep payment gateways, dashboards, unapproved extra services, agent loops and n8n out of current scope.
Do not purchase infrastructure, merge, tag, release or deploy implicitly.

## Exact immediate next round

Owner's 2026-10-09 completion request authorizes the independent direct Stars V1 round.
Scope: existing registered services and generic customer/admin/payment/recovery flows.
See [design](../docs/STARS_DESIGN.md) and [acceptance](../docs/STARS_ACCEPTANCE.md).
Local lint/source checks and hosted PostgreSQL tests must pass before authorized merge.
Do not mark real Telegram purchase/refund, provider quality, or server deployment complete
without their actual evidence; future portfolio candidates remain separate work.

Verify the latest main workflow before using that source for runtime qualification.
Complete the Excel filter-ownership fix and inspect its source-bound hosted checks.
Retest the same synthetic source in native Excel before considering Excel qualified.
Qualify professional Word, Excel and PowerPoint against supplied source and native Office;
keep literal Word/PDF checks distinct. The all-service quality request supersedes the earlier
Excel/PowerPoint deferral. Continue PDF/OCR fidelity rounds within their approved contracts.
Run the [Telegram acceptance guide](../docs/TELEGRAM_ACCEPTANCE.md) on an available staging
server with a dedicated test account and operator-configured secrets. Use echo first, then
Office/PDF and clear/unclear OCR; inspect reservations, capture/release and file cleanup.
The operator must identify the installation and deployment method before runtime changes.
Keep real-provider quality and billing evidence separate from mocked integration checks.
Do not reopen completed phases without a confirmed finding or invent runtime evidence.

Publication history: [initial permission rejection](REPORTS/2026-10-04-publication.md) and
[authorized import](REPORTS/2026-10-04-import.md).

Hosted evidence and CI correction: [report](REPORTS/2026-10-04-compose-ci.md).

## Portfolio acceptance deliverable integrity — 2026-10-21

- FACT: Main 272c511 includes merged #120. Existing acceptance accepts any nonempty valid package, so missing Word/PDF companions or text-change reports are not guaranteed to fail. Identical source PDFs mask merge reversal, and exact page count alone does not prove image retention/order. Original checker reproduces acceptance of reversed distinct PDFs and wrong image pixels.
- CHANGE: All 29 synthetic cases across all 16 public services declare exact output filenames, including required chat text. Check the complete set before writing acceptance outputs. Use distinguishable merge sources with page-local literal assertions and decoded RGB dimensions/pixel signatures for every selected images-to-PDF page. Keep the same 29 cases, AI call/cost caps and synthetic isolation; no production plugin/schema/version, pricing or runtime changes.
- PASS LOCALLY: 68 acceptance/output/delivery checks, three architecture gates, lint/format/diff. Ten DB-backed acceptance cases collected but NOT RUN locally (PostgreSQL unavailable); hosted cases cover four correct native paths and failed package/order checks with no capture, one release, no outbound calls and no residual reservations/active work. Exact-head hosted checks required before merge.
- LIMIT: These stricter gates verify package completeness and synthetic native content, not semantic meaning, original document layout, image placement/visibility or mobile appearance. No live-provider call, server access/deployment or all-service professional readiness claim. Requalify the latest built worker with the existing isolated acceptance runner and review saved outputs.

- SYNC 2026-10-21: Includes synchronized #122 quality review and main c9df79b draft UX. Merge after #122; require new combined-source hosted verification. Original acceptance scope/case count/cost caps remain unchanged.

## Arabic meeting minutes acceptance — 2026-11-05

- FACT: Live minutes_ar and minutes_en passed on fb4f9ad, but both used English notes; Arabic headings alone did not qualify Arabic source handling.
- CHANGE: Strengthen existing minutes_ar with six Arabic notes covering explicit negation, pending status, a proposed date, an approved pending decision, an assigned task and an unassigned discussion. Preserve case count and provider budget.
- Evidence and remaining qualification: [report](REPORTS/2026-11-05-arabic-minutes-acceptance.md).

## Arabic PowerPoint acceptance — 2026-11-05

- FACT: Prior live PowerPoint acceptance used a three-line English source and produced three sparse slides; Arabic long-content quality was NOT ASSESSED.
- CHANGE: Strengthen the existing pptx case with seven Arabic topic paragraphs and seven requested slides, preserving exact identifiers, monetary precision, dates, inventory counts and contact. Keep case count, service version and budgets unchanged.
- Evidence and manual qualification: [report](REPORTS/2026-11-05-arabic-pptx-acceptance.md).

## Arabic Word/PDF v5 acceptance — 2026-11-09

- FACT: baseline Word/PDF v5 passed isolated live acceptance, but smart input was English without formatting notes.
- CHANGE: strengthen the same smart case with Arabic title/label duplication, separate notes, protected facts and opt-in editable Word occurrence checks. Keep case count and financial bounds unchanged.
- Evidence, limits and remaining live/manual qualification: [report](REPORTS/2026-11-09-word-pdf-arabic-acceptance.md).

## Transparent document images and OCR — 2026-11-21

- FACT: Shared image validation discarded transparency during RGB conversion. In transparent PNGs with black text, this could turn the entire document black and reject it as unclear.
- CHANGE: Composite transparent images onto white before checking visible contrast. Reuse that normalization for enhancement, native OCR and JPEG evidence. Keep the received attachment available byte-for-byte through the existing preservation path.
- PASS LOCALLY: 226 focused tests, including transparent PNG/WebP, partial opacity, fully hidden pixels, enhancement comparisons, Arabic/English/mixed native OCR and exact English numeric text from a transparent scan. Ruff lint/format and diff whitespace checks passed.
- NOT RUN: Isolated live-provider acceptance and the Telegram/mobile journey for this revision.

## Arabic PowerPoint table column display — 2026-11-21

- FACT: On main `5d1e627`, LibreOffice showed an Arabic stock table from the left despite the native table RTL flag. The first source column appeared at x=68.4 pt and the last at x=625.2 pt.
- CHANGE: Store RTL table columns in visual order, moving each header, width and corresponding cells together. Native editable tables retain per-cell text direction, row order and the exact source values.
- PASS LOCALLY: 249 checks, Ruff and diff checks. LibreOffice rendering of the same 12-slide fixture changed only the table slide and moved the first source column to x=625.2 pt. Reopened table cells remain editable.
- NOT RUN: Microsoft PowerPoint desktop/mobile and live Telegram/provider acceptance.

## PDF-to-Word Arabic replacement-text guard — 2026-11-21

- FACT: Reproduced [#207](https://github.com/n923760-rgb/telegram-services-platform/issues/207) on a synthetic Arabic DOCX exported by LibreOffice. Its PDF contains `/ActualText` for Arabic letters with diacritics. The existing pypdf visitor emitted fallbacks such as `عتمد8ي` instead of the original text. Enabling tagged PDF or PDF/UA did not correct that extraction.
- CHANGE: In PDF-to-Word, stop at the bounded page-content inspection when Arabic diacritics occur in marked replacement text. The localized input rejection prevents provider calls and delivery. Ordinary Arabic or English text without this source marker continues through the existing extractor.
- PASS LOCALLY: 125 focused checks and 69 PostgreSQL/Redis integration checks, including successful normal conversion, release on rejection and circuit exclusion. Three real LibreOffice exports with this marker were declined before the provider.
- PENDING: Faithful PDF text-layer reconstruction and target-client acceptance remain tracked in #207.

## QR and direct business-card destination acceptance — 2026-11-21

- FACT: The synthetic direct card and QR cases could pass by retaining their visible identifier even when the embedded destination was missing or different.
- CHANGE: Require the exact clickable URL for the direct card. Decode the single rendered vector QR PDF and compare the complete source URL, including its query. Keep production services and the live case/cost allowance unchanged.
- PASS LOCALLY: 269 focused tests, Ruff and diff checks. The artifacts from the isolated native workflow satisfy both stricter contracts. Tests reject wrong destinations, a removed PDF link and a PDF without a QR code.

## Native PDF-table lattice memory budget — 2026-11-21

- FACT: On the current local Linux worker, two-page Arabic and English ruled-table fixtures failed in the bounded Camelot child. Instrumenting the synthetic run found an OpenCV allocation failure in contour detection under the existing 1 GiB address-space limit. OpenCV reported nine pthreads despite the BLAS/OpenMP settings.
- CHANGE: Limit OpenCV to one thread in the table-extraction child. Keep the child memory limit, deadlines, extraction options and service contract intact.
- PASS LOCALLY: 87 targeted tests and Ruff, including real two-page Arabic and English lattice and stream extraction with exact native cell strings.

## AI PDF-to-Word serialized content gate — 2026-12-05

- FACT: Main `aedfc3f` includes #266 CV intake/recovery and #267/#268 corrupt Word readback handling. Opening a valid DOCX alone cannot detect missing prose, negation changes or swapped table cells.
- CHANGE: Reuse the builder-owned ordered body/table readback before storing AI PDF-to-Word output, using the exact post-cleanup plan and title policy. Keep the synthetic evaluation API, native resume layout support, price, provider-call bounds and default gate unchanged.
- LIMIT: This is a plan-to-native-file content check, not semantic source-to-plan or visual fidelity assurance. Real provider/Telegram acceptance and Arabic PDF replacement-text reconstruction remain separate.
- PASS LOCALLY: 45 focused service/readback tests; repository-wide Ruff and formatting checks. NOT RUN successfully here: 32 additional title/architecture tests blocked during fixture setup by unavailable disposable PostgreSQL; hosted CI required.

## Native PowerPoint pair delivery integrity — 2026-12-06

- FACT: Main `b82c7fb` includes #269 with successful hosted CI. A PPTX that opens successfully and a companion PDF with the right page count do not guarantee that every title, bullet, card or table cell is preserved in the editable file.
- CHANGE: Read back each native slide's ordered role-bound content, footer and exact visual-order table cells before converting to PDF. Preserve source direction marks, expected renderer-inserted date marks and native soft breaks. Reject corrupted or mismatched PPTX without invoking PDF conversion. Keep the existing renderer error contract, prices, AI-call limits and delivery lifecycle.
- PASS LOCALLY: 68 focused checks; 297 passed in the expanded 306-case presentation group. Nine real-render cases stopped at the unavailable LibreOffice executable (`document_render_unavailable`); hosted CI is required. Repository-wide Ruff and formatting checks passed.
- LIMIT: This checks approved plan-to-editable-file fidelity, not AI understanding, PDF visual fidelity or customer-device rendering. Those remain separate qualification steps.
