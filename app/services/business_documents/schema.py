"""Convert bounded intake strings to existing typed business document plans."""

import re

from app.builders.business_documents import Invoice, Proposal, Quotation
from app.services.base import ServiceError


def _lines(value):
    if value is None:
        return []
    if not isinstance(value, str):
        raise ValueError("expected text lines")
    return value.replace("\r\n", "\n").split("\n")


def parse(inputs):
    try:
        if not isinstance(inputs, dict):
            raise ValueError("expected intake")
        data = {key: value for key, value in inputs.items() if value is not None}
        kind = data.pop("kind")
        data["terms"] = _lines(data.get("terms"))
        if kind in {"quotation", "invoice"}:
            rows = []
            for line in _lines(data.pop("entries")):
                fields = line.split("|")
                if len(fields) != 3:
                    raise ValueError("three item fields required")
                description, quantity, price = (field.strip() for field in fields)
                if not re.fullmatch(r"[1-9][0-9]{0,4}", quantity):
                    raise ValueError("invalid quantity")
                rows.append(
                    {
                        "description": description,
                        "quantity": int(quantity),
                        "unit_price_sar": price,
                    }
                )
            model = Quotation if kind == "quotation" else Invoice
            return model.model_validate({**data, "items": rows})
        if kind == "proposal":
            for key in ("deliverables", "exclusions", "schedule"):
                data[key] = _lines(data.get(key))
            return Proposal.model_validate(data)
        raise ValueError("unknown business document kind")
    except (ValueError, KeyError, TypeError):
        raise ServiceError("input_invalid") from None
