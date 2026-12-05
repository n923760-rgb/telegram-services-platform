# Native Excel delivery integrity — 2026-12-06

- FACT: Main `b82c7fb` validates source evidence before constructing its typed workbook, but the final package validation does not compare serialized cell content to that approved record.
- CHANGE: Inspect the final XLSX before storage: exact typed data, source reference IDs, date values, zero versus missing, decimal/percent display precision, native table bounds/headers, and complete original/display source parts. Reject formulas and unexpected hyperlinks. Normalize failures to the existing safe reliable-result error; no additional provider calls.
- PASS LOCALLY: 129 focused service, source, native delivery and formatting checks. Repository-wide Ruff and format checks passed. Regression tests mutate otherwise valid workbooks (wrong values, types, references, precision, formula, hyperlink, table, and source), and assert no delivery storage on rejection.
- LIMIT: This checks approved plan-to-file fidelity and source evidence, not independent semantic analysis, native application visual appearance or real provider acceptance. Hosted CI must pass before merge. Separate report avoids concurrent roadmap edits with #270.
