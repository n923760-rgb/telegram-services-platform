# PDF page resource names readback

- FACT: main 3e220ef includes #292. Page-copy readback verified encoded content and geometry but not the resource names referenced by content.
- CHANGE: compare named resource entries per page without inflating streams; reject missing/changed resource names before delivery.
- PASS: 149 focused checks including missing font and XObject mutations, plus repository-wide Ruff, format and diff checks.
- LIMIT: resource names do not prove resource identity or visual fidelity. Hosted CI and representative rendering remain required. No production changes or additional AI calls.
