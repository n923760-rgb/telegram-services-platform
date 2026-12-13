# Acceptance presentation visibility

- FACT: main e315a00 includes #297; hosted Verify run 49103656997 passed. Acceptance covered 35 cases across 18 services, but PPTX token checks could count hidden or off-canvas content as delivered.
- CHANGE: independently reject hidden slides, hidden shapes, invalid shape dimensions and out-of-canvas frames in acceptance inspection.
- PASS: 173 focused acceptance tests (five new visibility mutations), Ruff and format checks.
- BLOCKED: Docker, PostgreSQL and LibreOffice are unavailable in this workspace. Full isolated service acceptance and live provider/target viewer qualification were NOT_RUN. No production changes.
