# AI explicit completion-state guard

- FACT: main dbc558a includes #294. Unrecognized explicit finish reasons were normalized to absent metadata; a syntactically valid partial candidate could pass.
- CHANGE: classify reported, absent and invalid finish-reason metadata without retaining raw values. Reject invalid explicit reasons after settling usage, without spending repair allowance. Legacy absent metadata remains compatible.
- PASS: 54 independent completion and repair tests, including eight new cases; Ruff/format/diff checks.
- BLOCKED: expanded provider checks require unavailable disposable PostgreSQL; hosted CI required. No live AI calls, model changes or production changes.
