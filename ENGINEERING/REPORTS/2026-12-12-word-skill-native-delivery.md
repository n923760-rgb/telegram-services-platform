# Word skill — native delivery verification

- FACT: main b7368b4 includes #288 (CI 48582463810 PASS). Smart Word validates AI plans but did not read back the native file before saving, unlike source Excel and PDF-to-Word.
- CHANGE: reuse existing native Word readback to reject changed/missing blocks, table changes or invalid files before storage. Preserve explicit LRM marks by disabling optional date-mark insertion for those plans only. Direct mode remains unchanged.
- PASS: 56 focused tests including six new cases covering valid Arabic/English, existing LRM, missing/changed text and invalid DOCX, with no additional AI calls. Existing source schema, continuation, pricing, budget and repair policy unchanged.
- LIMIT: native readback compares the validated plan, not the semantic correctness of the AI plan against the original source. Visual rendering, real provider and production acceptance NOT_RUN; hosted CI required.
