# Native PowerPoint visibility guard

- FACT: main 0ae2e2e includes #291. Native text readback did not reject hidden slides/shapes or frames positioned outside the canvas.
- CHANGE: verify expected canvas dimensions, visible slides and shapes, positive frame size, in-bounds coordinates and unrotated builder-owned frames before PDF conversion.
- PASS: 197 of 205 presentation unit cases, including six new mutation cases; repository-wide Ruff and format checks.
- BLOCKED: eight real rendering tests require unavailable LibreOffice; hosted CI required. Native bounds do not establish visual text fitting or client rendering. No production changes or extra AI calls.
