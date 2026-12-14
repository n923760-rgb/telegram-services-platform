# Representative text-service success acceptance

- FACT: Main 62cadafd includes #300; its exact-head hosted workflow 49156271703 passed.
- CHANGE: Exercise the existing representative proofreading, Arabic rewriting, and both translation directions through acceptance, HTTP mock, validation, review, delivery and ledger settlement. Assert exact delivered revision, successful review sequence, one capture and settled provider usage per call.
- PASS locally: 137 related service and acceptance-contract tests; Ruff and format/diff checks.
- NOT RUN locally: four new database-backed integration cases; disposable PostgreSQL unavailable. Hosted CI required before merge.
- LIMIT: Responses and review are synthetic; not live model quality or Telegram customer-device qualification. No production changes, pricing changes or paid calls.
