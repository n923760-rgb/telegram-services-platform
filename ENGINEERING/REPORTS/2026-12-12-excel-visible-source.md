# Excel source delivery visibility

- FACT: main 27b0853 contains #290. Native source readback validated cell values but not hidden sheets/rows or active table filters.
- CHANGE: verify sheet visibility, expected hidden columns (mixed-direction raw source intentionally remains hidden), native filter ownership and source title before storage.
- PASS: 64 focused cases, repository-wide Ruff and formatting, diff check.
- BLOCKED: 3 additional filter ownership cases require unavailable disposable PostgreSQL. Hosted CI required. No production changes or extra AI calls.
