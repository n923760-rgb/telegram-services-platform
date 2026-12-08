import re
from copy import deepcopy
from functools import lru_cache
from io import BytesIO

from docx import Document as Word
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT, WD_TABLE_DIRECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from docx.text.run import Run
from PIL import ImageFont

from app.builders.direction import is_rtl
from app.builders.quality import validate
from app.builders.schema import Document
from app.builders.word_schema import WordDocument, WordTable
from app.builders.word_template import render
from app.design.themes import Theme, get_theme

BODY_FONT = "DejaVu Sans"
DARK = RGBColor(0, 0, 0)
DATE_PATTERN = r"(?<!\d)(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4})(?!\d)"
DATE_TOKEN = re.compile("(" + DATE_PATTERN + ")")
INLINE_LTR = re.compile(
    # Consume complete contacts before a date at the same starting position.
    # A date-leading email must not leave its domain voting as English prose.
    r"(https?://[^\s<>]+|www\.[^\s<>]+|[a-z0-9.+_-]+@[a-z0-9.-]+\.[a-z0-9-]+|" + DATE_PATTERN + ")",
    re.IGNORECASE,
)


def safe_text(value):
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", value)


def _direction(paragraph, rtl):
    # Isolate dates and ASCII contacts in LTR runs rather than forcing them into Arabic
    # ordering. Preserve the exact characters and existing formatting properties.
    # A long email/URL is an identifier, not evidence that Arabic prose is English.
    if INLINE_LTR.search(paragraph.text):
        rtl = is_rtl(INLINE_LTR.sub("", paragraph.text))
    if rtl:
        for run in list(paragraph.runs):
            if INLINE_LTR.search(run.text):
                for text in INLINE_LTR.split(run.text):
                    if text:
                        element = deepcopy(run._r)
                        run._r.addprevious(element)
                        Run(element, paragraph).text = text
                paragraph._p.remove(run._r)
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT if rtl else WD_ALIGN_PARAGRAPH.LEFT
    ppr = paragraph._p.get_or_add_pPr()
    bidi = ppr.find(qn("w:bidi"))
    if bidi is None:
        bidi = OxmlElement("w:bidi")
        ppr.insert_element_before(bidi, "w:spacing", "w:ind", "w:jc", "w:sectPr")
    bidi.set(qn("w:val"), "1" if rtl else "0")
    # Logical leading-edge alignment (Office 2010+) avoids RTL mirroring differences
    # between Word and LibreOffice. start is right for RTL and left for LTR.
    ppr.find(qn("w:jc")).set(qn("w:val"), "start")
    for run in paragraph.runs:
        run.font.name = BODY_FONT
        rpr = run._element.get_or_add_rPr()
        fonts = rpr.find(qn("w:rFonts"))
        if fonts is None:
            fonts = OxmlElement("w:rFonts")
            rpr.append(fonts)
        fonts.set(qn("w:cs"), BODY_FONT)
        rtl_el = rpr.find(qn("w:rtl"))
        if rtl_el is None:
            rtl_el = OxmlElement("w:rtl")
            rpr.append(rtl_el)
        rtl_el.set(qn("w:val"), "1" if rtl and not INLINE_LTR.fullmatch(run.text) else "0")


def _mirror_complex_typography(properties):
    """Keep explicit Latin and complex-script font properties identical."""
    if properties is None:
        return
    for plain, complex_script in (("b", "bCs"), ("i", "iCs"), ("sz", "szCs")):
        source = properties.find(qn("w:" + plain))
        if source is None:
            continue
        target = properties.find(qn("w:" + complex_script))
        if target is None:
            target = OxmlElement("w:" + complex_script)
            source.addnext(target)
        target.attrib.clear()
        target.attrib.update(source.attrib)


def _finalize_script_typography(document):
    # Run after theme/resume styling so late direct overrides (including the
    # compact name/contact header) cannot leave stale complex-script sizes.
    for name in ("Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "List Bullet"):
        _mirror_complex_typography(document.styles[name].element.rPr)
    for properties in document.element.body.iter(qn("w:rPr")):
        _mirror_complex_typography(properties)


def _heading(doc, text, level):
    style = "Title" if level == 0 else f"Heading {level}"
    paragraph = doc.add_paragraph(style=style)
    run = paragraph.add_run(safe_text(text))
    run.bold = True
    run.font.name = BODY_FONT
    run.font.size = Pt(22 if level == 0 else 14)
    run.font.color.rgb = DARK
    paragraph.paragraph_format.space_before = Pt(0 if level == 0 else 14)
    paragraph.paragraph_format.space_after = Pt(14 if level == 0 else 6)
    paragraph.paragraph_format.keep_with_next = True
    _direction(paragraph, is_rtl(text))
    return paragraph


def _body(doc, text, style=None):
    paragraph = doc.add_paragraph(style=style)
    run = paragraph.add_run(safe_text(text))
    run.font.name = BODY_FONT
    run.font.size = Pt(11)
    run.font.color.rgb = DARK
    paragraph.paragraph_format.widow_control = True
    _direction(paragraph, is_rtl(text))
    return paragraph


@lru_cache(maxsize=2)
def _table_font(bold):
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size=40)
    except OSError:
        # DOCX generation still works on installations without local render fonts.
        return None


def _table_widths(data, available):
    weights, minimums = [], []
    for column in range(len(data.columns)):
        values = [data.columns[column], *(row[column] for row in data.rows)]
        weights.append(max(12, min(48, max(map(len, values)))))
        demand = 0
        for index, text in enumerate(values):
            font = _table_font(index == 0)
            for token in text.split():
                width = font.getlength(token) / 4 if font is not None else len(token) * 6.5
                demand = max(demand, width)
        # Prefer whole words at the existing 10pt font, including bold headers.
        # Bound long identifiers so one URL cannot consume the entire page.
        minimum = max(Cm(1), min(Cm(4.2), Pt(demand + 12)))
        if any(DATE_TOKEN.search(text) for text in values[1:]):
            minimum = max(minimum, Cm(2.7))
        minimums.append(minimum)
    total = sum(minimums)
    if total > available:
        # Impossible minima share the available width; never exceed the margins.
        return [int(available * minimum / total) for minimum in minimums]
    remaining = available - total
    return [
        int(minimum + remaining * weight / sum(weights))
        for minimum, weight in zip(minimums, weights, strict=True)
    ]


def _table(doc, data: WordTable, *, palette: Theme | None = None):
    # Separate adjacent uncaptained tables without adding a terminal blank paragraph
    # that could spill onto an otherwise empty page.
    if not data.caption and len(doc.element.body) > 1 and doc.element.body[-2].tag == qn("w:tbl"):
        spacer = doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.line_spacing = Pt(4)
    if data.caption:
        caption = _body(doc, data.caption)
        caption.runs[0].bold = True
        caption.paragraph_format.keep_with_next = True
        caption.paragraph_format.space_before = Pt(10)
    table = doc.add_table(rows=1, cols=len(data.columns))
    table.autofit = False
    table.table_direction = (
        WD_TABLE_DIRECTION.RTL if is_rtl(" ".join(data.columns)) else WD_TABLE_DIRECTION.LTR
    )
    properties = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for name in ("top", "left", "bottom", "right", "insideH", "insideV"):
        edge = OxmlElement(f"w:{name}")
        for key, value in {"val": "single", "sz": "4", "color": "D9D9D9"}.items():
            edge.set(qn(f"w:{key}"), value)
        borders.append(edge)
    properties.append(borders)
    margins = OxmlElement("w:tblCellMar")
    for name in ("top", "left", "bottom", "right"):
        edge = OxmlElement(f"w:{name}")
        edge.set(qn("w:w"), "100")
        edge.set(qn("w:type"), "dxa")
        margins.append(edge)
    properties.append(margins)
    section = doc.sections[0]
    available = section.page_width - section.left_margin - section.right_margin
    widths = _table_widths(data, available)
    for column, width in zip(table.columns, widths, strict=True):
        column.width = width
    header = OxmlElement("w:tblHeader")
    table.rows[0]._tr.get_or_add_trPr().append(header)
    for _values in data.rows:
        table.add_row()
    for index, (row, values) in enumerate(zip(table.rows, [data.columns, *data.rows], strict=True)):
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, text, width in zip(row.cells, values, widths, strict=True):
            cell.width = width
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            paragraph = cell.paragraphs[0]
            run = paragraph.add_run(safe_text(text))
            run.font.size = Pt(10)
            run.font.color.rgb = (
                DARK
                if palette is None
                else RGBColor.from_string(palette.cover_text if index == 0 else palette.dark)
            )
            run.bold = index == 0
            # Explicit complex-script sizes and weight keep Arabic headers at
            # the same native typography as Latin text.
            run.font.cs_bold = index == 0
            properties = run._r.get_or_add_rPr()
            size = OxmlElement("w:szCs")
            size.set(qn("w:val"), "20")
            properties.insert_element_before(size, "w:highlight", "w:u", "w:rtl")
            paragraph.paragraph_format.space_after = Pt(2)
            paragraph.paragraph_format.space_before = Pt(2)
            paragraph.paragraph_format.keep_with_next = index == 0
            _direction(paragraph, is_rtl(text))
            if re.fullmatch(r"[\d.,+% /:-]+", text):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            shading = OxmlElement("w:shd")
            background = "E9EEF2" if index == 0 else "FFFFFF"
            if palette is not None:
                background = (
                    palette.accent
                    if index == 0
                    else palette.table_stripe
                    if index % 2
                    else "FFFFFF"
                )
            shading.set(qn("w:fill"), background)
            cell._tc.get_or_add_tcPr().append(shading)


def _page_number_footer(document):
    paragraph = document.sections[0].footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    run.font.name = BODY_FONT
    run.font.size = Pt(9)
    run.font.color.rgb = DARK
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.append(begin)
    run._r.append(instr)
    run._r.append(end)


def build(
    data: Document,
    *,
    include_title: bool = True,
    format_dates: bool = False,
    professional_template: bool = False,
) -> bytes:
    data = WordDocument.model_validate(data.model_dump() if isinstance(data, Document) else data)
    doc, slots = (
        render(data, include_title=include_title) if professional_template else (Word(), {})
    )
    palette = None
    if data.design is not None and data.layout == "standard":
        theme = {"modern": "evergreen", "classic": "executive", "editorial": "editorial"}
        palette = get_theme(theme[data.design.theme])
    title_properties = doc.styles["Title"].element.get_or_add_pPr()
    for border in list(title_properties.findall(qn("w:pBdr"))):
        title_properties.remove(border)
    for name in ("Title", "Heading 1", "Heading 2", "List Bullet"):
        doc.styles[name].font.name = BODY_FONT
        doc.styles[name].font.color.rgb = DARK
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(11)
    normal.font.color.rgb = DARK
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    normal.paragraph_format.line_spacing = 1.15

    section = doc.sections[0]
    section.top_margin = Cm(2.2)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    if data.design is not None:
        # Resolve final margins before sizing any native table.
        section.top_margin = section.bottom_margin = Cm(1.9)
        section.left_margin = section.right_margin = Cm(2.1)
    if data.resume_columns:
        columns = section._sectPr.find(qn("w:cols"))
        columns.set(qn("w:num"), "2")
        columns.set(qn("w:space"), "430")
        columns.set(qn("w:sep"), "1")
        section._sectPr.insert_element_before(OxmlElement("w:bidi"), "w:docGrid")

    if professional_template:
        alignment = "auto"
        for paragraph in list(doc.paragraphs):
            if paragraph.text in slots:
                table = slots.pop(paragraph.text)
                if isinstance(table, str):
                    alignment = table
                    doc.element.body.remove(paragraph._p)
                    continue
                if table is None:
                    if data.resume_columns:
                        paragraph.clear()
                        run = paragraph.add_run()
                        run.font.size = Pt(1)
                        run.add_break(WD_BREAK.COLUMN)
                        paragraph.paragraph_format.space_after = Pt(0)
                        paragraph.paragraph_format.line_spacing = Pt(1)
                    else:
                        following = paragraph._p.getnext()
                        following.get_or_add_pPr().append(OxmlElement("w:pageBreakBefore"))
                        doc.element.body.remove(paragraph._p)
                    continue
                previous = paragraph._p.getprevious()
                if not table.caption and previous is not None and previous.tag == qn("w:tbl"):
                    spacer = doc.add_paragraph()
                    spacer.paragraph_format.space_after = Pt(4)
                    spacer.paragraph_format.line_spacing = Pt(4)
                    _direction(spacer, False)
                    paragraph._p.addprevious(spacer._p)
                before = set(doc.element.body)
                _table(doc, table, palette=palette)
                for element in list(doc.element.body):
                    if element not in before:
                        paragraph._p.addprevious(element)
                doc.element.body.remove(paragraph._p)
            else:
                _direction(paragraph, is_rtl(paragraph.text))
                _align(paragraph, alignment)
        if slots:
            raise ValueError("unfilled professional table slots")
    elif include_title:
        _heading(doc, data.title, 0)
    for part in [] if professional_template else data.sections:
        paragraph_start = len(doc.paragraphs)
        first = None
        if part.title:
            first = _heading(doc, part.title, 0)
        if part.subtitle:
            subtitle = _body(doc, part.subtitle, style="Subtitle")
            first = first or subtitle
        if part.heading:
            heading = _heading(doc, part.heading, 1)
            first = first or heading
        if part.page_break_before:
            if data.resume_columns:
                boundary = doc.add_paragraph()
                first._p.addprevious(boundary._p)
                run = boundary.add_run()
                run.font.size = Pt(1)
                run.add_break(WD_BREAK.COLUMN)
                boundary.paragraph_format.space_after = Pt(0)
                boundary.paragraph_format.line_spacing = Pt(1)
            else:
                first.paragraph_format.page_break_before = True
        for paragraph in part.paragraphs:
            _body(doc, paragraph)
        for bullet in part.bullets:
            _body(doc, bullet, style="List Bullet")
        for block in part.blocks:
            if block.kind == "lead":
                _heading(doc, block.text, 2)
            else:
                _body(doc, block.text, style="List Bullet" if block.kind == "bullet" else None)
        for table in part.tables:
            _table(doc, table, palette=palette)
        for paragraph in doc.paragraphs[paragraph_start:]:
            _align(paragraph, part.alignment)

    if format_dates:
        paragraphs = [
            *doc.paragraphs,
            *(
                p
                for table in doc.tables
                for row in table.rows
                for cell in row.cells
                for p in cell.paragraphs
            ),
        ]
        for paragraph in paragraphs:
            properties = paragraph._p.pPr
            bidi = properties.find(qn("w:bidi")) if properties is not None else None
            if bidi is not None and bidi.get(qn("w:val")) == "1":
                for run in paragraph.runs:
                    if INLINE_LTR.fullmatch(run.text):
                        # Strong LTR boundaries are portable to Word and LibreOffice.
                        # Only professional mode adds these invisible formatting marks.
                        run.text = "\u200e" + run.text + "\u200e"
    if data.alignment != "auto":
        # Align the document edge consistently while preserving each paragraph's script direction.
        for paragraph in doc.paragraphs:
            properties = paragraph._p.get_or_add_pPr()
            bidi = properties.find(qn("w:bidi"))
            rtl = bidi is not None and bidi.get(qn("w:val")) == "1"
            properties.find(qn("w:jc")).set(
                qn("w:val"), "start" if (data.alignment == "right") == rtl else "end"
            )
    if data.layout == "resume":
        # Keep content in the body and retain script-aware runs from the shared builder.
        normal.paragraph_format.space_after = Pt(4)
        normal.paragraph_format.line_spacing = 1.08
        for name, size in (("Title", 20), ("Heading 1", 12)):
            style = doc.styles[name]
            style.font.size = Pt(size)
            style.paragraph_format.space_before = Pt(0 if name == "Title" else 10)
            style.paragraph_format.space_after = Pt(8 if name == "Title" else 4)
        for paragraph in doc.paragraphs:
            if paragraph.style.name == "Heading 1":
                paragraph.paragraph_format.keep_with_next = True
    if data.design is not None:
        _design(doc, data.design, layout=data.layout)
        if data.layout == "resume":
            _resume_design(doc, data.design)
    else:
        _page_number_footer(doc)
    _finalize_script_typography(doc)
    buffer = BytesIO()
    doc.save(buffer)
    return validate(buffer.getvalue(), "docx")


def aligned_resume_pdf_source(docx: bytes) -> bytes:
    """Pair corresponding sections of a builder-owned bilingual resume for PDF export."""
    doc = Word(BytesIO(docx))
    columns = [[[]]]
    for paragraph in doc.paragraphs:
        if any(br.get(qn("w:type")) == "column" for br in paragraph._p.iter(qn("w:br"))):
            columns.append([[]])
            paragraph._p.getparent().remove(paragraph._p)
            continue
        if paragraph.style.name == "Heading 1":
            columns[-1].append([])
            border = paragraph._p.xpath("./w:pPr/w:pBdr/w:bottom")
            if border:
                # Keep the rule aligned even when one heading needs a second line.
                border[0].tag = qn("w:top")
        columns[-1][-1].append(paragraph)
    arabic, english = columns
    section = doc.sections[0]
    section._sectPr.find(qn("w:cols")).attrib.clear()
    section._sectPr.remove(section._sectPr.find(qn("w:bidi")))
    width = (section.page_width - section.left_margin - section.right_margin) // 2

    table = doc.add_table(rows=0, cols=2)
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.table_direction = WD_TABLE_DIRECTION.LTR
    for col in table.columns:
        col.width = width
    borders = OxmlElement("w:tblBorders")
    divider = OxmlElement("w:insideV")
    for key, value in (("val", "single"), ("sz", "4"), ("color", "CCDCD9")):
        divider.set(qn("w:" + key), value)
    borders.append(divider)
    table._tbl.tblPr.insert_element_before(borders, "w:tblLayout")

    for left, right in zip(english, arabic, strict=True):
        row = table.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for index, (cell, paragraphs) in enumerate(zip(row.cells, (left, right), strict=True)):
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            margins = OxmlElement("w:tcMar")
            for name, value in (("left", 215 if index else 0), ("right", 0 if index else 215)):
                margin = OxmlElement("w:" + name)
                margin.set(qn("w:w"), str(value))
                margin.set(qn("w:type"), "dxa")
                margins.append(margin)
            cell._tc.get_or_add_tcPr().append(margins)
            if paragraphs:
                cell._tc.remove(cell.paragraphs[0]._p)
                for paragraph in paragraphs:
                    cell._tc.append(paragraph._p)
                paragraphs[-1].paragraph_format.keep_with_next = False
    buffer = BytesIO()
    doc.save(buffer)
    return validate(buffer.getvalue(), "docx")


def _resume_design(doc, design):
    """Resume-only hierarchy; retain native text, source order and script direction."""
    compact = design.density == "compact"
    accent = RGBColor.from_string("174C48" if design.theme != "classic" else "273744")
    muted = RGBColor.from_string("404B56")
    sizes = {"Title": 22, "Subtitle": 11.5, "Heading 1": 11, "Heading 2": 11}
    header = True
    for paragraph in doc.paragraphs:
        name = paragraph.style.name
        if name == "Title":
            header = True
        elif name == "Heading 1":
            header = False
        paragraph.paragraph_format.widow_control = True
        if name in sizes:
            paragraph.paragraph_format.space_before = Pt(
                (10 if compact else 12) if name == "Heading 1" else 0
            )
            paragraph.paragraph_format.space_after = Pt(3 if name != "Heading 1" else 5)
            paragraph.paragraph_format.keep_with_next = True
            if name == "Heading 1":
                border = OxmlElement("w:pBdr")
                bottom = OxmlElement("w:bottom")
                for key, value in (
                    ("val", "single"),
                    ("sz", "4"),
                    ("space", "3"),
                    ("color", "CCDCD9"),
                ):
                    bottom.set(qn("w:" + key), value)
                border.append(bottom)
                paragraph._p.get_or_add_pPr().insert_element_before(border, "w:spacing", "w:jc")
            for run in paragraph.runs:
                run.font.size = Pt(sizes[name])
                run.font.color.rgb = accent if name == "Heading 1" else DARK
                # Long qualification lines must not compete with section headings.
                run.bold = name in {"Title", "Heading 1"} or (
                    name == "Heading 2" and len(paragraph.text) <= 70
                )
                props = run._r.get_or_add_rPr()
                for tag, value in (
                    ("szCs", str(int(sizes[name] * 2))),
                    ("bCs", "1" if run.bold else "0"),
                ):
                    item = props.find(qn("w:" + tag))
                    if item is None:
                        item = OxmlElement("w:" + tag)
                        props.append(item)
                    item.set(qn("w:val"), value)
        if header:
            paragraph.paragraph_format.keep_with_next = True
            if name not in {"Title", "Subtitle"}:
                paragraph.paragraph_format.space_after = Pt(2)
                for run in paragraph.runs:
                    run.font.size = Pt(10)
                    run.font.color.rgb = muted
        if name == "Subtitle":
            for run in paragraph.runs:
                run.font.color.rgb = muted


def _design(doc, design, *, layout="standard"):
    """Generic source-owned typography; all content remains editable body paragraphs."""
    compact = design.density == "compact"
    sizes = {"modern": (28, 12), "classic": (24, 12), "editorial": (26, 11)}
    title_size, heading_size = sizes[design.theme]
    if layout == "standard":
        title_size = min(title_size, 24)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(3 if compact else 5)
    normal.paragraph_format.line_spacing = 1.08 if compact else 1.15
    for name, size in (
        ("Title", title_size),
        ("Heading 1", heading_size),
        ("Heading 2", 11),
        ("Subtitle", 12),
    ):
        style = doc.styles[name]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.color.rgb = DARK
        style.font.bold = name != "Subtitle"
        style.font.italic = False
        properties = style.element.get_or_add_rPr()
        for tag, value in (
            ("szCs", str(size * 2)),
            ("bCs", "0" if name == "Subtitle" else "1"),
            ("iCs", "0"),
        ):
            item = properties.find(qn("w:" + tag))
            if item is None:
                item = OxmlElement("w:" + tag)
                properties.append(item)
            item.set(qn("w:val"), value)
        style.paragraph_format.keep_with_next = True
        style.paragraph_format.space_before = Pt(
            0 if name != "Heading 1" else 10 if compact else 14
        )
        style.paragraph_format.space_after = Pt(5 if name == "Title" else 4)
    doc.styles["List Bullet"].paragraph_format.space_after = Pt(3 if compact else 5)
    doc.styles["List Bullet"].paragraph_format.line_spacing = 1.08 if compact else 1.15
    bullet_ids = {rtl: _bullet_numbering(doc, rtl) for rtl in (False, True)}
    in_header = True
    for paragraph in doc.paragraphs:
        name = paragraph.style.name
        if name == "Title":
            in_header = True
        elif name == "Heading 1":
            in_header = False
        if design.theme == "modern" and in_header:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if name in {"Title", "Heading 1", "Heading 2", "Subtitle"}:
            size = doc.styles[name].font.size
            if name == "Title" and layout == "standard" and len(paragraph.text.strip()) > 30:
                size = Pt(20)
            for run in paragraph.runs:
                # Also replace direct formatting from the non-template authoring path.
                run.font.size = size
                if name == "Title" and layout == "standard":
                    properties = run._r.get_or_add_rPr()
                    cs_size = properties.find(qn("w:szCs"))
                    if cs_size is None:
                        cs_size = OxmlElement("w:szCs")
                        properties.append(cs_size)
                    cs_size.set(qn("w:val"), str(int(size.pt * 2)))
                run.font.color.rgb = DARK
            if design.theme == "modern" and name in {"Title", "Subtitle"}:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if name == "List Bullet":
            rtl = is_rtl(INLINE_LTR.sub("", paragraph.text))
            paragraph.paragraph_format.left_indent = Cm(0 if rtl else 0.45)
            paragraph.paragraph_format.right_indent = Cm(0.45 if rtl else 0)
            paragraph.paragraph_format.first_line_indent = Cm(-0.22)
            num = paragraph._p.get_or_add_pPr().get_or_add_numPr()
            num.get_or_add_ilvl().val = 0
            num.get_or_add_numId().val = bullet_ids[rtl]


def _align(paragraph, alignment):
    if alignment == "auto":
        return
    properties = paragraph._p.get_or_add_pPr()
    rtl = properties.find(qn("w:bidi")).get(qn("w:val")) == "1"
    properties.find(qn("w:jc")).set(
        qn("w:val"), "start" if (alignment == "right") == rtl else "end"
    )


def _bullet_numbering(doc, rtl):
    """Request-local native bullets with an explicit space after the glyph."""
    root = doc.part.numbering_part.element
    abstract_id = (
        max(int(n.get(qn("w:abstractNumId"))) for n in root.findall(qn("w:abstractNum"))) + 1
    )
    num_id = max(int(n.get(qn("w:numId"))) for n in root.findall(qn("w:num"))) + 1
    abstract = OxmlElement("w:abstractNum")
    abstract.set(qn("w:abstractNumId"), str(abstract_id))
    level = OxmlElement("w:lvl")
    level.set(qn("w:ilvl"), "0")
    for tag, value in (
        ("start", "1"),
        ("numFmt", "bullet"),
        ("lvlText", "•"),
        ("lvlJc", "right" if rtl else "left"),
        ("suff", "space"),
    ):
        item = OxmlElement("w:" + tag)
        item.set(qn("w:val"), value)
        level.append(item)
    abstract.append(level)
    root.append(abstract)
    number = OxmlElement("w:num")
    number.set(qn("w:numId"), str(num_id))
    link = OxmlElement("w:abstractNumId")
    link.set(qn("w:val"), str(abstract_id))
    number.append(link)
    root.append(number)
    return num_id
