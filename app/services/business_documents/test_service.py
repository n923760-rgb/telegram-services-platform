"""Business document contract tests."""

import pytest

from app.services.base import ServiceError
from app.services.business_documents.schema import parse
from app.services.business_documents.service import BusinessDocuments
from app.services.registry import registry


def inputs(kind="quotation", **updates):
    details = (
        {"entries": "Document preparation | 3 | 125.50\nReview | 7 | 0.10"}
        if kind in {"quotation", "invoice"}
        else {
            "subject": "Project 00017",
            "objective": "Improve document processing",
            "deliverables": "Editable report\nSource records",
            "exclusions": "No ongoing operation",
        }
    )
    return {
        "kind": kind,
        "language": "en",
        "reference": "00017",
        "supplier": "Supplier",
        "customer": "Customer",
        "issued_on": "2026-12-03",
        **details,
        **({"due_on": "2026-12-17"} if kind == "invoice" else {}),
        **updates,
    }


def test_service_is_registered_in_public_portfolio():
    plugin = registry.types["business_documents"]
    assert plugin is BusinessDocuments
    assert not plugin.admin_only and not plugin.enabled_by_default
    assert registry.can_request(plugin.slug)
    assert registry.can_request(plugin.slug, admin=True)
    assert not plugin.requires_ai
    assert plugin.worker_requirements == ("office_export",)


@pytest.mark.parametrize(
    "changes",
    [
        {"entries": "Item | 0 | 1.00"},
        {"entries": "Item | 01 | 1.00"},
        {"entries": "Item | 1 | 1.001"},
        {"entries": "Item | 1 | 1.00\n"},
        {"entries": "Item | 1 | 1.00 | extra"},
        {"entries": "Item | ١ | 1.00"},
        {"valid_until": "2026-12-02"},
        {"terms": "Term\n\nTerm"},
        {"subject": "Hidden proposal input"},
        {"items": []},
        {"reference": "000\u202e17"},
    ],
)
def test_invalid_intake_rejected_before_provider_or_reservation(changes):
    with pytest.raises(ServiceError):
        BusinessDocuments.needs_ai(inputs(**changes))


def test_crlf_rows_and_literal_zero_price():
    values = inputs(entries="Item | 1 | 0.00\r\nReview | 2 | 0.10")
    assert BusinessDocuments.needs_ai(values) is False
    plan = parse(values)
    assert [item.amount_halalas() for item in plan.items] == [0, 20]
