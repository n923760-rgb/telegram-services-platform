# Explicit AI completion rejection — 2026-12-06

- FACT: On main `39d75e9`, the gateway inspected the provider finish reason only for `length`. Valid-looking JSON from explicit `content_filter`, `tool_calls`, or `insufficient_system_resource` could be accepted as a finished result or review.
- REPRODUCTION: All 12 new synthetic wire-level cases failed before the change. They cover plain generation, quality-reviewed generation, semantic review, and native candidate review.
- CHANGE: After settling reported usage, reject these three explicit non-completions before schema validation or review acceptance. Do not attempt schema repair for these terminal responses, even in the outer quality-reviewed generation loop. Retain the existing bounded truncation repair, absent-metadata compatibility, cost limits, provider configuration, and error key. Log only fixed reason and phase labels, never refusal or source content.
- PASS LOCALLY: 103 focused completion, quality-review, repair and usage-audit tests; all 12 regressions pass. Repository-wide Ruff lint/format and diff checks pass.
- LIMIT: Real provider and Telegram acceptance not run here. 37 existing provider-contract cases were blocked during disposable PostgreSQL fixture setup; hosted CI and isolated database integration qualification remain required.
