# Mini App mixed order search and date clarity

- FACT: main cd8c95c includes #296. Order search required all tokens to match a single field; mixed service/reference queries failed. Order dates omitted the year.
- CHANGE: support mixed reference fragments (at least four ASCII alphanumeric characters including a letter and digit) and service names, retaining existing single-field behavior and avoiding numeric false positives. Display Gregorian year in the existing Riyadh date formatting.
- PASS: 41 focused tests including actual JS controller with synthetic DOM and Arabic/English/numeric queries; Node syntax, Ruff, format and diff checks.
- LIMIT: searches only loaded owner-bound orders. Synthetic DOM is not real Telegram/WebView qualification. No API, pricing, payment or production changes.
