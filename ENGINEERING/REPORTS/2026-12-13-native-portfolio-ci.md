# Native portfolio acceptance in CI

- FACT: main bbce6ab includes #298 with hosted CI PASS. Existing acceptance integration tests exercised subsets, not the complete deterministic portfolio in one run.
- CHANGE: add a full native-only portfolio integration regression for the 11 deterministic cases. Require successful delivery, exact case coverage, zero provider calls and cost holds, zero active orders/reservations, and one capture per case. No launch approval implied.
- PASS: 173 independent acceptance checks, Ruff, formatting and diff checks.
- BLOCKED LOCALLY: new lifecycle test needs disposable PostgreSQL and native document tools; hosted CI required. Paid-provider and live Telegram acceptance remain separate. No production changes.
