# Professional presentation design V1

This first slice of the approved V2 design engine centralizes native design
tokens in app/design/themes.py. It adds three immutable named palettes:

- evergreen: original green presentation palette and current default.
- executive: navy/blue palette for potential business and analytical decks.
- editorial: plum palette for potential educational and editorial decks.

The existing PowerPoint service still uses evergreen. Alternate palettes are
available to trusted builder callers via build(deck, theme="executive") or
build(deck, theme="editorial"). They are not exposed to customer inputs or AI
output, and no automatic theme selection is enabled. Unknown names fail closed.
No new fonts, remote assets, arbitrary styles, dependencies or AI requests.

The renderer uses the selected palette consistently for backgrounds, native
titles, body text, footers, cards, table headers, stripes and borders. All
existing font metrics, RTL handling, layout choices and editable native shapes
remain in place. Existing default palette constants are retained for the
current regression contract.

Verification:
- Each of the nine text/background pairs must have a contrast ratio >= 4.5.
  This is a color-token check, not a complete accessibility certification.
- Reopen each candidate PPTX and verify source text and associated table rows
  using the existing synthetic native evaluator; verify actual serialized colors.
- Retain existing default, Arabic, source-bound, paired delivery and layout tests.

Run in the qualified repository environment:

```bash
uv run pytest -q tests/test_design_themes_unit.py tests/test_pptx_palette_unit.py tests/test_presentation_evaluations_unit.py
```

Actual PDF rendering, PowerPoint/device inspection and human aesthetic review of
the alternate palettes remain required before enabling theme selection in
customer services. Next work may add measured layout components and source-bound
native charts; it must not weaken readability or factual constraints.
