# AI Skills & Professional Services Platform V2 — architecture decision

Owner accepted the strategic direction on 2026-12-02. This is a design baseline,
not a runtime implementation, release approval, or authorization to merge/deploy.
The single implementation roadmap remains ENGINEERING/MASTER_ROADMAP.md.

## Product decision

Sell verified, editable, professionally designed outcomes, not model access.
Retain Telegram/Mini App, the service registry, existing service identities, order
and wallet lifecycle, source-bound validation, document builders and worker stack.
Arabic-first with English and mixed-direction support. Use AI when it improves
outcomes; deterministic operations stay native. Do not rewrite the platform.

## Target boundaries

- A service owns its customer contract and composes reusable, versioned skills.
- A trusted skill is a bounded typed workflow, not an independently operating
  agent. Its declarative manifest identifies the skill/version, input/output
  schemas, allowed tools, permitted model capabilities, limits and validators.
  SKILL.md, curated examples and prompts are reviewed source assets, not executable
  customer instructions. No runtime downloads or dynamic third-party plugins.
- Start with an in-process registry and explicit Python functions. Add shared
  app/skills, app/design and app/quality components only as demonstrated by the
  pilot. Do not migrate all existing plugins or introduce a new orchestration
  framework before a measured need.
- All AI calls flow through the existing job-scoped budget and accounting gateway.
  A routing layer can select explicitly configured provider/model profiles by
  capability, data policy, benchmark evidence and cost. Preserve global/user/job
  admission, conservative reservations, settlement and uncertain-call reconciliation.
  Provider fallback is explicitly bounded; no retry of uncertain spend outside
  existing reconciliation. Retain original price and payment terms.
- Native tools and builders receive validated typed plans. AI never executes shell,
  SQL, arbitrary code, raw HTML/CSS, or writes customer files directly. Tools are
  explicitly allowlisted; inputs and retrieved documents are untrusted data.
- Content review precedes rendering. Post-render quality checks inspect every
  page/slide, native editability, source fidelity, language, overflow and layout.
  Add an independent reviewer profile only when it demonstrably improves results.
  A repair is bounded and targeted; it cannot relax factual or payment gates.
- Keep private job storage, owner authorization, retention, redacted logs,
  worker limits and production isolation. Review provider retention, cross-border
  data policy, licensing and resource demands before approving a new provider/tool.
  No unrestricted agent loops, n8n dependency or MCP access in core execution.

## First vertical slice: professional PowerPoint

Close the existing V9 integration and qualification first. Use its paired editable
PPTX/PDF contract as the baseline. Pilot one shared presentation planning skill:
source facts and protected references, audience/purpose, story structure, typed
layout selection, render, source/visual validation, bounded repair. Start with
existing python-pptx and Impress. Add native charts only for verified source
data; calculations are deterministic. No fabricated facts, images, references or
numbers. Design system should support accessible Arabic typography, varied
layouts and approved assets without text clipping or changing source semantics.
Compare the pilot against the current engine before any activation.

## Quality and model evaluation contract

Build synthetic/authorized Arabic, English and mixed-direction fixtures, with
expected facts, negative cases and reference outputs. Evaluate baseline and
candidate on identical cases. Include misleading source instructions, missing
facts, ambiguous dates, leading zeros, long content, low-quality scans and
provider failure. Record exact commit, service/skill version, engine, model,
tokens, estimated and actual available cost evidence, latency, and output review.
No customer files or prompts in Git or CI logs.

Hard gates: no unsupported material facts, lost essential facts, changed protected
values, malformed output, privacy breach, unapproved tool use, unreconciled
financial state or resource-bound bypass. No aesthetic score overrides a hard gate.
Proposed calibrated rubric: factual fidelity 30, completeness 25, design 20,
language 15, file integrity/editability 10; target >=90/100 on representative
professional deliverables. This target is not a measured score or proof of
commercial readiness. Establish reproducible baseline and human/target-app
review before using it as an acceptance threshold. Report PASS/FAIL/NOT RUN
separately for automated, visual, provider, and device tests.

Cost/latency targets should be based on measured per-service baseline and owner
commercial limits, not assumed API prices. Existing caps and single-repair
policies remain in force unless separately approved and qualified. No real-provider
calls in ordinary CI; use explicitly budgeted isolated acceptance.

## Candidate dependencies (not approved for installation)

PaddleOCR and Docling: compare Arabic extraction, tables, reading order, RAM,
CPU, cold-start latency, licenses (including model weights), and offline behavior
against Tesseract/Camelot. Promptfoo: evaluate whether it complements existing
pytest-based evaluation. Pydantic AI: examine patterns without bypassing the
existing gateway. PptxGenJS: only compare if native builder limits justify another
runtime. Playwright: target browser/RTL and Mini App regression. Pin and audit
any dependency in a separate PR. No GPU deployment on the current VPS by default.

## Commercial expansion

Prioritize professional presentations, documents/reports, data analysis and CV
packages. Then evaluate business proposals, job application bundles, menus,
hosted profiles, catalogues and meeting transcription. New services require
their own approved scope, contract, cost, data rights and acceptance evidence.
Saudi e-invoicing is a separate compliance qualification, never an unsupported
compliance claim. Customer-facing UI sells outcomes with previews, explicit
price, deliverables and revisions; never expose internal model choice by default.
Preserve Stars payment governance and existing DB-owned prices/activation.

## Non-goals and release rules

No automatic merge/deploy, provider/price/activation change, production customer
test, external gateway, unbounded agent execution, data migration or replacement
of the existing registry. This document does not supersede AGENTS.md. Any later
governance amendment must be explicit, narrowly scoped and reviewed. Each
implementation slice needs a clean branch, exact-head CI, relevant isolated
acceptance, reviewable diff, and roadmap evidence. Resolve outstanding stacked
PRs and overlapping earlier changes without duplicate application.
