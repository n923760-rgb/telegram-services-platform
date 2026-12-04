"""Repair envelopes retain exact decoded data and valid UTF-8 transport."""

import json

import pytest

from app.providers.ai.validation import MAX_REPAIR_CANDIDATE, repair_input


@pytest.fixture(autouse=True)
def database():
    yield


def previous_payload(source, candidate):
    data = {"source": source, "validation_categories": ["constraint"]}
    if len(candidate) <= MAX_REPAIR_CANDIDATE:
        data["invalid_candidate"] = candidate
    return json.dumps(data, ensure_ascii=True)


def repair(source, candidate):
    return repair_input(object, source, candidate, ValueError())


@pytest.mark.parametrize(
    ("source", "candidate"),
    [
        ("المبلغ 125.50 SAR للطلب 00123", '{"text":"مراجعة الطلب"}'),
        ("  line 1\n\tline 2  ", '"quoted" \\ backslash'),
        ("Arabic عَرَبِيّ emoji 😀", "日本語"),
        ("literal \\ud800", "isolated \ud800 and \udfff"),
        ("\ud800", "\ud83d\ude00"),
        ("control\x00", "line\r\nend"),
    ],
)
def test_repair_preserves_previous_decoded_json(source, candidate):
    old = previous_payload(source, candidate)
    new = repair(source, candidate)
    assert json.loads(new) == json.loads(old)
    assert new.encode("utf-8").decode("utf-8") == new
    assert len(new.encode("utf-8")) <= len(old.encode("utf-8"))


def test_arabic_payload_reduces_bytes_without_dropping_data():
    source = "الطلب 00123 والمبلغ 125.50 غير معتمد. " * 40
    candidate = json.dumps({"text": source}, ensure_ascii=False)
    old = previous_payload(source, candidate)
    new = repair(source, candidate)
    assert json.loads(new)["source"] == source
    assert json.loads(new)["invalid_candidate"] == candidate
    assert len(new.encode("utf-8")) < len(old.encode("utf-8")) * 0.6


@pytest.mark.parametrize("length", [MAX_REPAIR_CANDIDATE, MAX_REPAIR_CANDIDATE + 1])
def test_existing_candidate_limit_is_unchanged(length):
    candidate = "ع" * length
    decoded = json.loads(repair("source", candidate))
    assert decoded == json.loads(previous_payload("source", candidate))
    assert ("invalid_candidate" in decoded) == (length <= MAX_REPAIR_CANDIDATE)
