# OCR multi-frame source guard

- FACT: main dae1cce includes #293. Shared image normalization could silently discard later frames of APNG or animated WebP when used for OCR.
- CHANGE: opt both native and outbound OCR into single-frame validation; preserve other services' existing contracts.
- PASS: 74 focused checks including both engine paths and formats, image delivery and long OCR exports; repository-wide Ruff and formatting.
- LIMIT: animations are rejected rather than transcribed frame-by-frame. Real provider acceptance remains separate. No additional AI calls or production changes.
