# Summary and meeting minutes success lifecycle

- FACT: Main 0638778 includes #302 after exact-head workflow 49228799566 succeeded.
- CHANGE: Run the existing twelve-paragraph summary and both meeting-minute language cases through the mocked HTTP provider, real validation/review, confirmation, native output and ledger capture. Require one generation and one review, exact summary points, full original source in the report, all numbered Word paragraphs, the explicit action register, readable PDF and settled usage. Acceptance already checks artifacts before sending and replays completed jobs.
- PASS locally: validated all three synthetic plans against current sources; built and inspected both native Word files, preserving each source paragraph and action table; 123 related tests passed. Ruff check, format and diff passed.
- BLOCKED locally: one existing service test failed at the unavailable LibreOffice executable (document_render_unavailable); three new integration cases not run locally because disposable PostgreSQL and LibreOffice are unavailable. Require hosted CI before merge.
- LIMIT: Model output and review verdict are synthetic; no real model semantic or visual/customer-device qualification, cost invoice verification, production change or paid provider call.
