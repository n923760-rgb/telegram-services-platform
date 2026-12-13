# Presentation design skill native integrity

- FACT: main b44b891 includes #295. The explicit presentation design skill returned a builder artifact without the deployed paired-renderer's native content/visibility guard.
- CHANGE: reuse that guard before returning the editable deck or constructing an optional chart preview. Customer outcome remains a source-bound editable deck with an explicitly requested independent chart preview. Typed Deck and ChartIntent contracts, source ordering, selected theme, deterministic operations and zero AI calls remain unchanged. Fail with a native mismatch before chart construction.
- PASS: 66 focused regression checks covering design, native PPTX, training and application skills, including hidden slide, changed title and out-of-bounds mutation tests.
- LIMIT: internal pilot, not a live service activation. Visual/rendered and provider qualification remain separate; no production changes.
