import unicodedata

from app.services.base import ServiceError


def extract_page_text(page, *, limit: int) -> str:
    """Keep visitor fragments that pypdf's final bidi string may discard.

    Normalize only Arabic presentation forms, leaving identifiers, amounts,
    punctuation and all other source characters unchanged. This is text
    extraction, not reconstruction of the original page layout.
    """
    parts = []
    forms = []
    length = 0
    exceeded = False

    def before(operator, _operands, _cm, _tm):
        if forms and forms[-1] is None:
            # The first recursive operator follows the parent text flush.
            forms[-1] = len(parts)
        if operator == b"Do":
            forms.append(None)

    def after(operator, _operands, _cm, _tm):
        nonlocal length, exceeded
        if operator != b"Do":
            return
        start = forms.pop()
        # pypdf emits the Form's text through its visitor, then emits its
        # concatenated return value to the parent visitor. Drop only an exact
        # echo within the same drawing, keeping separate placements verbatim.
        if (
            not exceeded
            and start is not None
            and len(parts) > start + 1
            and parts[-1] == "".join(parts[start:-1])
        ):
            length -= len(parts.pop())
        if not forms and length > limit:
            exceeded = True

    def collect(text, _cm, _tm, _font, _size):
        nonlocal length, exceeded
        if exceeded or not text:
            return
        text = "".join(
            unicodedata.normalize("NFKC", char)
            if "\ufb50" <= char <= "\ufdff" or "\ufe70" <= char <= "\ufeff"
            else char
            for char in text
        )
        length += len(text)
        # Keep a bounded buffer for the possible trailing Form echo. A
        # callback exception can be swallowed while pypdf visits a Form.
        if length > (2 * limit if forms else limit):
            exceeded = True
            return
        parts.append(text)

    page.extract_text(
        visitor_text=collect, visitor_operand_before=before, visitor_operand_after=after
    )
    if exceeded or length > limit:
        raise ServiceError("pdf_text_too_long")
    return "".join(parts).strip()
