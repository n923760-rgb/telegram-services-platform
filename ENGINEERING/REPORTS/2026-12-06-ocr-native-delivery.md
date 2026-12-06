# OCR native delivery integrity — 2026-12-06

- FACT: Main `a4c56d9` includes #271. OCR long-text export preserves chunk whitespace but trusted the serialized DOCX before storing TXT and Word; injected results were not revalidated after review.
- CHANGE: Reject invalid transcription characters and revalidate recognized/reviewed schema. Read exact native editable paragraph sequence, including whitespace-only chunks and expected Word line breaks, before saving either artifact. Preserve existing build/storage rollback, provider budget, output thresholds, prices, and gates.
- PASS LOCALLY: 67 focused OCR/service/readback tests, full Ruff and formatting checks. Corrupt/missing/altered/extra text or whitespace in otherwise valid DOCX is rejected without saving either result; invalid short and reviewed native text are rejected without additional provider calls.
- LIMIT: This is transcription-to-file consistency, not independent OCR recognition accuracy or live provider/Telegram acceptance. Hosted CI required. No production changes.
