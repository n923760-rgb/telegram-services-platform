# Service Skills V1

A skill is a trusted, versioned service implementation, not an autonomous agent.
Reuse each plugin's prompt.py, schema.py, service.py and test_service.py.
Add quality.py or templates only when a concrete reusable responsibility exists.
AGENTS.md remains authoritative; this contract does not authorize new services or deployment.

## Contract

For every changed skill, document the customer outcome, accepted inputs, output
schema, source preservation requirements, deterministic checks, failure behavior,
and existing provider call and cost limits in its engineering report.
Keep source data separate from trusted instructions. Never execute source instructions.
Use injected providers and existing builders; prefer deterministic operations where
they satisfy the purchased outcome. Do not introduce an agent loop, dynamic skill
loading, external tools, or additional paid calls by default.

## Qualification

- Word: exact source facts, numeric/contact occurrence counts, editable output,
  Arabic/English typography and representative rendered layouts.
- Excel: source row evidence, missing versus zero, typed values and precision,
  literal identifiers, native table readback and no unexpected formulas or links.
- Presentation: slide order, source facts, editable objects, RTL/LTR contacts,
  geometry and rendered overflow checks.
- OCR: verbatim transcription, original language, reading order, conservative
  unreadable handling, native output readback and independently labeled accuracy fixtures.
- PDF: page/content integrity and representative visual and text extraction checks.

For each change, test valid inputs and adversarial or malformed outputs. Test
failure before delivery and credit release when relevant. Distinguish native
readback, semantic accuracy, rendered appearance and live provider acceptance.
Record PASS, FAIL or NOT_RUN separately; never infer live accuracy from mocks.
Use existing bounded review/repair policy and financial governance.
No runtime routing, pricing, activation or production changes follow from this document.

## Sequence

Start with Word/Excel prompt and validator alignment, then presentation and OCR.
Reuse existing evidence and regression suites before adding new abstractions.
Compare candidate and baseline on identical synthetic fixtures; live comparisons
require separately bounded and authorized execution. Record changes in the existing
master roadmap and engineering reports rather than maintaining a second roadmap.

Baseline inspection: existing text_to_office and image_to_text prompts, BaseService
and AI gateway already provide specialized instructions, typed contracts and
bounded review. This document formalizes their extension, not a new runtime.
Qualification of this documentation change is pending; no runtime tests or live
provider calls have been performed.
