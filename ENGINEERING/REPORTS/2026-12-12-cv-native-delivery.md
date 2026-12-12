# CV skill — paired native Word delivery

- FACT: main 8bacc2b includes #289 (CI 48974970701 PASS). The shared LibreOffice Word/PDF renderer built a DOCX and exported it without native content readback; deck export already checks its native source.
- CHANGE: use the existing Word readback before PDF conversion. Reject invalid, missing or changed visible blocks via document_render_invalid, preserving explicit LRM marks and hidden-title compatibility. This covers CV and other Word/PDF consumers. Existing schemas, calls, pricing, limits and provider policy unchanged.
- PASS: 60 focused offline checks including eight new cases (four CV language modes, three corruptions, explicit marks/hidden title). Ruff lint/format and whitespace checks.
- BLOCKED: two existing dense CV PDF rendering cases could not run successfully because LibreOffice is not installed locally. Hosted CI must run real export tests; no test weakening. The native check does not certify transformed PDF layout, semantic source accuracy or live AI acceptance.
- No production changes.
