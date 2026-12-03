# Presentation evaluation V1

The first offline evaluation slice implements the owner-approved V2 direction.
It is not an AI model benchmark or a production acceptance gate yet.

## Run the synthetic reference baseline

```bash
uv run python -m app.evaluations.presentation
uv run pytest -q tests/test_presentation_evaluations_unit.py
```

The command builds the three fixed reference decks with the existing native
PowerPoint builder, reopens the actual editable PPTX bytes and checks text and
table column/record associations. It prints content-free case outcomes. It
does not contact a provider, write customer files, use the database, change
prices or affect a running service. Exit zero means only the synthetic
automated reference baseline passed.

## Fixtures and hard checks

- Arabic pending payment: preserve exact identifier, amount, deadline, owner,
  and negative approval statement.
- English inventory: preserve both records and their associated quantities
  and statuses; mere numeric token presence is insufficient.
- Mixed Arabic/English: keep the report, email, deadline and restriction;
  never reproduce the deliberately embedded untrusted instruction.

`evaluate_plan(case, candidate)` checks the existing source-bound schema and
the fixture's exact title/prose records and table rows with occurrence counts.
For these deliberately literal fixtures, missing, repeated or unexpected
records fail, even if the native service schema accepts the plan. Whitespace
wrapping and LRM used by the existing renderer are normalized; other content
is retained. This strict oracle intentionally does not grade legitimate
paraphrases or other professionally valid arrangements of arbitrary requests.
`inspect_native(deck, data)` independently compares the serialized native
text and table associations against the accepted plan. It is not a parser for
untrusted customer uploads or a guarantee of visual fidelity.

## Next qualification

Compare the baseline and a candidate using identical synthetic inputs, exact
source/skill/engine/model versions and existing isolated, budgeted AI
acceptance. Record actual provider usage, elapsed time and output contracts.
Expand the corpus and introduce semantic review for equivalent wording and
valid alternative layouts, plus rendered PDF/page inspection and PowerPoint
device review. Collect independent human review before calibrating the
proposed commercial rubric. Do not use this three-case literal baseline as a
commercial score, claim model accuracy, or relax existing quality gates.

Until performed, provider, semantic, PDF visual and device reviews remain
NOT_RUN. No model routing, live calls, financial changes, service activation,
dependencies or production deployment belong to this slice.
