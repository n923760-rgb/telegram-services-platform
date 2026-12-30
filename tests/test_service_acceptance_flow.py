import hashlib
import json
from decimal import Decimal
from unittest.mock import AsyncMock

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import func, select

from app.core.db import sessions
from app.core.models import CostHold, CostUsage, Ledger, Order, Setting, User
from app.core.settings import config
from app.ops import service_acceptance as acceptance
from app.ops.acceptance_cases import OWNER, Case
from app.services.base import ServiceError


def configure(tmp_path, monkeypatch):
    cfg = config()
    for key, value in {
        "app_env": "test",
        "database_url": SecretStr(
            "postgresql+asyncpg://fixture@localhost/svc_abcdef123456_acceptance_test"
        ),
        "storage_root": tmp_path / "acceptance-abcdef123456",
        "admin_ids": [OWNER],
        "ai_enabled": True,
        "stars_enabled": False,
        "max_daily_cost_sar": Decimal("5"),
        "max_cost_per_user_per_day": Decimal("5"),
        "max_job_cost_sar": Decimal(".75"),
        "ai_api_key": SecretStr("test-only-key"),
        "ai_base_url": "https://api.deepseek.com",
        "ai_input_usd_per_million": Decimal(".30"),
        "ai_output_usd_per_million": Decimal("1.20"),
        "document_visual_review": False,
    }.items():
        monkeypatch.setattr(cfg, key, value)
    return cfg.storage_root / "results"


@pytest.mark.parametrize("native_only", [False, True])
async def test_direct_acceptance_native_outputs_and_single_capture_without_provider(
    tmp_path, monkeypatch, native_only
):
    path = configure(tmp_path, monkeypatch)
    monkeypatch.setattr(config(), "ai_enabled", not native_only)
    if native_only:
        monkeypatch.setattr(config(), "ai_api_key", SecretStr(""))
        monkeypatch.setattr(config(), "ai_input_usd_per_million", Decimal("0"))
        monkeypatch.setattr(config(), "ai_output_usd_per_million", Decimal("0"))
    call = AsyncMock(side_effect=AssertionError("no network"))
    monkeypatch.setattr(acceptance.AcceptanceProvider, "call", call)
    monkeypatch.setattr(
        acceptance,
        "cases",
        lambda assets: [
            Case("direct", "text_to_pdf", {"text": "Invoice 00123", "mode": "direct"}, ("00123",))
        ],
    )
    assert await acceptance.execute(["direct"], native_only=native_only) == 0
    result = json.loads((path / "report.json").read_text())
    assert result["native_only"] is native_only
    assert result["status"] == "PASS" and result["passed"] == 1 and result["provider_calls"] == 0
    assert result["active_orders"] == result["wallet_reserved_halala"] == 0
    assert result["selected_cases"] == ["direct"]
    assert result["calculated_usage_sar"] == "0"
    assert result["cases"][0]["diagnostics"] == []
    artifact = (path / "direct" / "result.pdf").read_bytes()
    evidence = result["cases"][0]["artifacts"][0]
    assert evidence["sha256"] == hashlib.sha256(artifact).hexdigest()
    assert evidence["size_bytes"] == len(artifact)
    call.assert_not_awaited()
    async with sessions() as db:
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1


async def test_latest_native_acceptance_cases_pass_without_provider_calls(tmp_path, monkeypatch):
    # The global test fixture exposes echo publicly for unrelated lifecycle tests;
    # these real-portfolio cases must use its production admin-only audience.
    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    call = AsyncMock(side_effect=AssertionError("no network"))
    monkeypatch.setattr(acceptance.AcceptanceProvider, "call", call)
    assert await acceptance.execute(["csv", "images_pdf", "pdf_rotate", "pdf_merge"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 4
    assert report["provider_calls"] == 0 and report["calculated_usage_sar"] == "0"
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    cases = {case["case"]: case for case in report["cases"]}
    assert all(case["status"] == "PASS" for case in cases.values())
    assert "Columns" in cases["csv"]["artifacts"][0]["sheets"]
    assert cases["images_pdf"]["artifacts"][0]["pages"] == 2
    assert cases["pdf_rotate"]["artifacts"][0]["rotations"] == [90]
    assert cases["pdf_merge"]["artifacts"][0]["pages"] == 2
    call.assert_not_awaited()
    async with sessions() as db:
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 4


async def test_long_bilingual_bundle_acceptance_uses_native_export_without_provider(
    tmp_path, monkeypatch
):
    from docx import Document
    from pypdf import PdfReader

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    case = next(c for c in acceptance.cases(acceptance.ASSETS) if c.name == "word_pdf_direct")
    call = AsyncMock(side_effect=AssertionError("no network"))
    monkeypatch.setattr(acceptance.AcceptanceProvider, "call", call)
    assert await acceptance.execute([case.name]) == 0
    report = json.loads((path / "report.json").read_text())
    record = report["cases"][0]
    assert report["provider_calls"] == 0 and report["calculated_usage_sar"] == "0"
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert record["manual_review_checks"] == list(case.review_checks)
    assert len(PdfReader(path / case.name / "result.pdf").pages) >= 2
    doc = Document(path / case.name / "result.docx")
    assert "\n".join(p.text for p in doc.paragraphs) == case.inputs["text"]
    call.assert_not_awaited()
    async with sessions() as db:
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1


@pytest.mark.parametrize(
    "failure", ["missing_sheet", "missing_file", "reordered_images", "reordered_pdf"]
)
async def test_failed_output_contract_never_counts_pass_or_captures_credit(
    tmp_path, monkeypatch, failure
):
    from dataclasses import replace

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    original = acceptance.cases

    def invalid_contract(assets):
        plan = {case.name: case for case in original(assets)}
        if failure == "missing_sheet":
            case = replace(plan["csv"], required_sheets=("Missing",))
        elif failure == "missing_file":
            case = replace(plan["csv"], expected_files=("review.xlsx", "missing.txt"))
        elif failure == "reordered_images":
            case = replace(plan["images_pdf"], pdf_image_sources=("image", "mixed"))
        else:
            case = replace(
                plan["pdf_merge"],
                pdf_page_tokens=tuple(reversed(plan["pdf_merge"].pdf_page_tokens)),
            )
        return [replace(case, name="invalid_contract")]

    monkeypatch.setattr(acceptance, "cases", invalid_contract)
    call = AsyncMock(side_effect=AssertionError("no network"))
    monkeypatch.setattr(acceptance.AcceptanceProvider, "call", call)
    assert await acceptance.execute(["invalid_contract"]) == 1
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "REVIEW_REQUIRED" and report["passed"] == 0
    assert report["failed"] == 1 and report["provider_calls"] == 0
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert not report["cases"][0]["artifacts"]
    call.assert_not_awaited()
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 0
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 1


@pytest.mark.parametrize("failure", ["cap", "transport", "echo", "none"])
async def test_live_adapter_fixtures_keep_failures_costs_and_direct_independent(
    tmp_path, monkeypatch, failure
):
    path = configure(tmp_path, monkeypatch)
    if failure == "cap":
        monkeypatch.setattr(config(), "ai_max_output_tokens", 8)
    templates = [
        Case(
            "translation",
            "text_translation",
            {"text": "Hello 00123", "language": "ar", "style": "formal"},
            ("00123",),
            changed_text_files=("translation.txt",),
            review_checks=("Translate the source into Arabic.",),
        ),
        Case("direct", "text_to_pdf", {"text": "Invoice 00123", "mode": "direct"}, ("00123",)),
    ]
    monkeypatch.setattr(acceptance, "cases", lambda assets: templates)
    calls = []

    def respond(request):
        calls.append(request)
        if failure == "transport":
            raise httpx.ReadTimeout("private body")
        review = "QualityReview" in request.content.decode()
        content = (
            '{"accepted":true,"issues":[]}'
            if review
            else json.dumps(
                {
                    "segments": [
                        {"id": 1, "text": "Hello 00123" if failure == "echo" else "مرحبا 00123"}
                    ]
                }
            )
        )
        return httpx.Response(
            200,
            json={
                "choices": [{"message": {"content": content}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 9 if failure == "cap" else 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        cls = acceptance.AcceptanceProvider
        adapter = cls()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        code = await acceptance.execute()
    report = json.loads((path / "report.json").read_text())
    assert code == (0 if failure == "none" else 1)
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert report["cases"][1]["status"] == "PASS"
    assert report["not_run"] == 0
    assert report["stop"] == (
        {"reason": "uncertain_provider_cost", "case": "translation"}
        if failure == "transport"
        else None
    )
    assert report["provider_calls"] == (2 if failure in {"none", "echo"} else 1)
    assert report["cases"][0]["manual_review_checks"] == ["Translate the source into Arabic."]
    if failure == "transport":
        assert report["cases"][0]["diagnostics"] == [
            {"call": 1, "stage": "generation", "outcome": "provider_failed", "category": "timeout"}
        ]
    if failure == "echo":
        assert report["cases"][0]["status"] == "FAIL"
        assert not report["cases"][0]["artifacts"]
    if failure == "none":
        assert [e["stage"] for e in report["cases"][0]["diagnostics"]] == ["generation", "review"]
        assert report["cases"][0]["diagnostics"][-1]["accepted"] is True
        assert Decimal(report["calculated_usage_sar"]) > 0
    async with sessions() as db:
        assert await db.scalar(select(func.count(User.id))) == 1
        assert await db.scalar(select(func.count(Order.id))) == 2
        if failure == "echo":
            failed = report["cases"][0]
            assert failed["error"] == "acceptance_text_unchanged"
            assert (
                await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
            )  # Only the independent direct case succeeds.
            assert (
                await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 1
            )
        holds = list((await db.scalars(select(CostHold))).all())
        assert all(
            h.status == ("uncertain" if failure == "transport" else "settled") for h in holds
        )
        assert await db.scalar(select(func.count(CostUsage.id))) == (
            0 if failure == "transport" else len(holds)
        )
        if failure == "cap":
            assert (await db.get(Setting, "PROVIDER_PAUSED")).value == {"value": True}
    assert "private body" not in str(report) and "test-only-key" not in str(report)


async def test_existing_test_subject_aborts_before_seed_or_provider(tmp_path, monkeypatch):
    configure(tmp_path, monkeypatch)
    monkeypatch.setattr(
        acceptance, "cases", lambda assets: pytest.fail("fixtures prepared before freshness guard")
    )
    async with sessions.begin() as db:
        db.add(User(id=123))
    with pytest.raises(ServiceError, match="acceptance_fresh_database_required"):
        await acceptance.execute()
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id))) == 0


async def test_complete_native_portfolio_acceptance_in_ci(tmp_path, monkeypatch):
    """Exercise every deterministic case through order, execution and delivery."""
    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    monkeypatch.setattr(config(), "ai_enabled", False)
    monkeypatch.setattr(config(), "ai_api_key", SecretStr(""))
    templates = acceptance.cases(acceptance.ASSETS)
    names = [
        case.name
        for case in templates
        if not acceptance.registry.types[case.slug].needs_ai(case.inputs)
    ]
    assert set(names) == {
        "csv",
        "images_pdf",
        "tables_direct",
        "pdf_extract",
        "pdf_rotate",
        "pdf_merge",
        "word_direct",
        "text_pdf_direct",
        "word_pdf_direct",
        "business_card",
        "qr_sheet",
        "business_quote",
        "business_proposal",
        "business_invoice",
    }
    assert await acceptance.execute(names, native_only=True) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS"
    assert report["passed"] == len(names)
    assert report["failed"] == report["not_run"] == report["provider_calls"] == 0
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert Decimal(report["calculated_usage_sar"]) == 0
    assert report["selected_cases"] == names
    assert report["service_readiness"]["launch_status"] == "NOT_ASSESSED"
    async with sessions() as db:
        assert await db.scalar(select(func.count(CostHold.id))) == 0
        assert await db.scalar(
            select(func.count(Ledger.id)).where(Ledger.kind == "capture")
        ) == len(names)


async def test_ai_portfolio_terminal_responses_never_deliver_or_capture(tmp_path, monkeypatch):
    """Run every AI acceptance case against a synthetic terminal provider result."""
    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    templates = acceptance.cases(acceptance.ASSETS)
    names = [
        case.name
        for case in templates
        if acceptance.registry.types[case.slug].needs_ai(case.inputs)
    ]
    assert len(names) == 24

    def respond(request):
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "content_filter", "message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(names) == 1
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "REVIEW_REQUIRED"
    assert report["selected_cases"] == names
    assert report["passed"] == report["not_run"] == 0
    assert report["failed"] == report["provider_calls"] == len(names)
    assert report["stop"] is None
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    for case in report["cases"]:
        assert case["status"] == "FAIL"
        assert case["provider_calls"] == 1
        assert case["error"] == "provider_invalid"
        assert not case["artifacts"]
        assert len(case["usage"]) == len(case["holds"]) == 1
        assert case["holds"][0]["status"] == "settled"
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 0
        assert await db.scalar(
            select(func.count(Ledger.id)).where(Ledger.kind == "release")
        ) == len(names)
        assert await db.scalar(select(func.count(CostUsage.id))) == len(names)


@pytest.mark.parametrize(
    ("name", "lines"),
    [
        (
            "editing_proofread",
            [
                "The report contains several errors and needs a careful review.",
                "Order 00123 has not been approved for payment of 125.50 SAR.",
                "Please send the corrected copy to demo@example.invalid before 2026-10-30.",
            ],
        ),
        (
            "editing_rewrite",
            [
                "يرجى تنظيم التقرير وتوضيح محتواه قبل إرساله إلى الإدارة.",
                "لم يعتمد الطلب 00123 بمبلغ 125.50 SAR، ولا يجوز إحالته إلى المحاسبة على أنه معتمد.",
                "يرجى ترتيب النسخة وإرسالها إلى demo@example.invalid قبل 2026-10-30 دون إضافة وعود جديدة.",
            ],
        ),
        (
            "translation_ar",
            ["الطلب 00123", "المبلغ 125.50 SAR", "لم تتم الموافقة على الدفع."],
        ),
        (
            "translation_en",
            [
                "The committee has not approved payment of 125.50 SAR for order 00123 and has not permanently rejected it.",
                "Send the missing document to demo@example.invalid before 2026-10-30.",
                "Execution requires written approval; the proposed date is not a delivery commitment.",
            ],
        ),
    ],
)
async def test_representative_text_success_delivers_exact_revision(
    tmp_path, monkeypatch, name, lines
):
    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    plan = {"segments": [{"id": i, "text": line} for i, line in enumerate(lines, 1)]}
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    filename = "revision.txt" if name.startswith("editing") else "translation.txt"
    assert (path / name / filename).read_text() == "\n".join(lines)
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    assert Decimal(report["calculated_usage_sar"]) > 0
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


SUMMARY_PLAN = {
    "points": [
        {
            "text": "Payment of 125.50 SAR for order 00123 remains unapproved; the receipt is missing.",
            "source_ids": [1, 2],
        },
        {
            "text": "Sam must send the receipt to demo@example.invalid before 2026-10-30.",
            "source_ids": [3],
        },
        {
            "text": "The proposed delivery date of 2026-11-02 is not confirmed.",
            "source_ids": [4],
        },
    ]
}
MINUTES_PLANS = {
    "minutes_en": {
        "assignments": [
            {"note_id": 1, "category": "discussion"},
            {"note_id": 2, "category": "decision"},
            {
                "note_id": 3,
                "category": "action",
                "assignee": "Sam",
                "deadline": "2026-10-20",
            },
        ]
    },
    "minutes_ar": {
        "assignments": [
            {"note_id": 1, "category": "discussion"},
            {"note_id": 2, "category": "decision"},
            {"note_id": 3, "category": "discussion"},
            {"note_id": 4, "category": "decision"},
            {
                "note_id": 5,
                "category": "action",
                "assignee": "سامي",
                "deadline": "2026-11-18",
            },
            {"note_id": 6, "category": "discussion"},
        ]
    },
}


@pytest.mark.parametrize("name", ["summary", "minutes_en", "minutes_ar"])
async def test_summary_and_minutes_success_delivery(tmp_path, monkeypatch, name):
    from docx import Document
    from pypdf import PdfReader

    from app.services.meeting_minutes.schema import Inputs as MinutesInputs
    from app.services.text_summary.schema import Inputs as SummaryInputs

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    case = next(case for case in acceptance.cases(acceptance.ASSETS) if case.name == name)
    plan = SUMMARY_PLAN if name == "summary" else MINUTES_PLANS[name]
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    assert Decimal(report["calculated_usage_sar"]) > 0
    output = path / name
    if name == "summary":
        values = SummaryInputs.parse(case.inputs)
        response = (output / "response.txt").read_text()
        source_report = (output / "summary-source.txt").read_text()
        assert values.text not in response and values.text in source_report
        for point in plan["points"]:
            assert response.count(point["text"]) == 1
            assert point["text"] in source_report
        assert report["cases"][0]["approvals"] == 0
    else:
        values = MinutesInputs.parse(case.inputs)
        native = Document(output / "minutes.docx")
        paragraphs = [p.text.replace("\u200e", "") for p in native.paragraphs]
        for number, note in enumerate(values.lines(), 1):
            assert paragraphs.count(f"[{number}] {note}") == 1
        action = next(item for item in plan["assignments"] if item["category"] == "action")
        assert len(native.tables) == 1 and len(native.tables[0].rows) == 2
        assert [cell.text.replace("\u200e", "") for cell in native.tables[0].rows[1].cells] == [
            f"[{action['note_id']}]",
            action["assignee"],
            action["deadline"],
        ]
        assert len(PdfReader(output / "minutes.pdf").pages) >= 1
        assert report["cases"][0]["approvals"] >= 1
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


@pytest.mark.parametrize("name", ["word_smart", "text_pdf_smart", "word_pdf_smart"])
async def test_smart_document_success_delivery(tmp_path, monkeypatch, name):
    from docx import Document
    from pypdf import PdfReader

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    case = next(case for case in acceptance.cases(acceptance.ASSETS) if case.name == name)
    lines = case.inputs["text"].splitlines()
    if name == "word_pdf_smart":
        plan = {
            "title": case.inputs["title"],
            "design": {"theme": "modern", "density": "comfortable"},
            "sections": [
                {"segments": [{"id": i, "text": line} for i, line in enumerate(lines, 1)]}
            ],
        }
    else:
        plan = {
            "document": {
                "title": "Order review",
                "sections": [{"paragraphs": lines}],
            }
        }
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    output = path / name
    if name != "text_pdf_smart":
        native = Document(output / "result.docx")
        paragraphs = [p.text.replace("\u200e", "") for p in native.paragraphs]
        for line in lines:
            assert paragraphs.count(line) == 1
    if name != "word_smart":
        reader = PdfReader(output / "result.pdf")
        assert len(reader.pages) >= 1
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_pdf_word_success_preserves_native_table(tmp_path, monkeypatch):
    from docx import Document

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    rows = [["00123", "125.50", "Example"], ["00017", "0", "Pending"]]
    columns = ["ID", "Amount", "Note"]
    plan = {
        "document": {
            "title": "Converted document",
            "sections": [{"tables": [{"columns": columns, "rows": rows}]}],
        }
    }
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["pdf_word"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    native = Document(path / "pdf_word" / "result.docx")
    assert len(native.tables) == 1
    assert [[cell.text for cell in row.cells] for row in native.tables[0].rows] == [
        columns,
        *rows,
    ]
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_excel_smart_success_preserves_typed_records(tmp_path, monkeypatch):
    from datetime import datetime

    from openpyxl import load_workbook

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    columns = ["رقم الطلب", "العميل", "المبلغ (رقم)", "التاريخ", "البريد"]
    rows = [
        ["00123", "سارة", 125.5, "2026-11-18", "2026-10-24@demo.invalid"],
        ["00017", "خالد", 0, "2026-11-20", None],
        ["00019", "ريم", None, "2026-11-21", "reem@demo.invalid"],
    ]
    quotes = [
        ["00123", "سارة", "125.50", "2026-11-18", "2026-10-24@demo.invalid"],
        ["00017", "خالد", "0", "2026-11-20", None],
        ["00019", "ريم", None, "2026-11-21", "reem@demo.invalid"],
    ]
    plan = {
        "table": {
            "title": "سجل الطلبات",
            "columns": columns,
            "rows": rows,
            "column_formats": [
                {"kind": kind} for kind in ("text", "text", "number", "date", "text")
            ],
        },
        "evidence": [{"source_id": i, "quotes": row} for i, row in enumerate(quotes, 2)],
        "context_ids": [1],
    }
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["excel_smart"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    workbook = load_workbook(path / "excel_smart" / "result.xlsx")
    try:
        assert workbook.sheetnames == ["Data", "Source"]
        sheet = workbook["Data"]
        records = [
            row
            for row in sheet.iter_rows(values_only=True)
            if row[0] in {"00123", "00017", "00019"}
        ]
        assert records == [
            ("00123", "سارة", 125.5, datetime(2026, 11, 18), "2026-10-24@demo.invalid", "L002"),
            ("00017", "خالد", 0, datetime(2026, 11, 20), None, "L003"),
            ("00019", "ريم", None, datetime(2026, 11, 21), "reem@demo.invalid", "L004"),
        ]
        assert all(cell.data_type != "f" for row in sheet.iter_rows() for cell in row)
    finally:
        workbook.close()
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_pptx_success_delivers_editable_slides_and_pdf(tmp_path, monkeypatch):
    from pptx import Presentation
    from pypdf import PdfReader

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    case = next(case for case in acceptance.cases(acceptance.ASSETS) if case.name == "pptx")
    slides = []
    for paragraph in case.inputs["text"].split("\n\n"):
        title, body = paragraph.split(": ", 1)
        bullets = [sentence.strip() + "." for sentence in body.rstrip(".").split(". ")]
        slides.append({"title": title, "bullets": bullets})
    plan = {"deck": {"slides": slides}}
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["pptx"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    output = path / "pptx"
    presentation = Presentation(output / "result.pptx")
    assert len(presentation.slides) == len(slides) == 7
    assert len(PdfReader(output / "result.pdf").pages) == 7
    for slide, expected in zip(presentation.slides, slides, strict=True):
        visible = "\n".join(shape.text for shape in slide.shapes if shape.has_text_frame)
        visible = visible.replace("\u200e", "").replace("\u200f", "")
        # PowerPoint uses vertical tabs for intentional soft line breaks.
        visible = visible.replace("\v", " ")
        assert expected["title"] in visible
        for bullet in expected["bullets"]:
            assert bullet in visible
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


@pytest.mark.parametrize("name", ["ocr_en", "ocr_mixed"])
async def test_ocr_success_preserves_literal_transcription(tmp_path, monkeypatch, name):
    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    expected = "Invoice 00123\nTotal 125.50\nDate 2026-10-15"
    if name == "ocr_mixed":
        expected = "مرحبا بكم\n" + expected
    plan = {"readable": True, "confidence": 0.98, "text": expected}
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    # A confident native OCR candidate requires only AI review.
    assert requests == ["review"]
    assert report["provider_calls"] == len(requests)
    assert (path / name / "result.txt").read_bytes() == expected.encode("utf-8")
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_image_enhancement_success_preserves_original(tmp_path, monkeypatch):
    from app.builders.document_image import build_candidates
    from app.ops.acceptance_cases import picture

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    source = picture(shaded=True)
    extension, _, contrast, comparison, _, _ = build_candidates(source)
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []}
                                if review
                                else {"choice": "contrast"}
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["enhance"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    output = path / "enhance"
    assert (output / ("received." + extension)).read_bytes() == source
    assert (output / "enhanced.png").read_bytes() == contrast
    assert (output / "comparison.png").read_bytes() == comparison
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_pdf_table_labels_success_preserves_source_rows(tmp_path, monkeypatch):
    from openpyxl import load_workbook

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    plan = {
        "tables": [
            {"table_id": 1, "title": "Order records", "columns": ["Identifier", "Value", "Note"]}
        ]
    }
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["tables_labels"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    workbook = load_workbook(path / "tables_labels" / "tables.xlsx")
    try:
        assert workbook.sheetnames == ["Data1", "Source1", "Review"]
        assert workbook["Data1"]["A1"].value == "Order records"
        assert [workbook["Data1"].cell(3, c).value for c in range(1, 4)] == [
            "Identifier",
            "Value",
            "Note",
        ]
        expected = [
            ("ID", "Amount", "Note", "T1:R1"),
            ("00123", "125.50", "Example", "T1:R2"),
            ("00017", "0", "Pending", "T1:R3"),
        ]
        for name in ("Data1", "Source1"):
            sheet = workbook[name]
            assert list(sheet.iter_rows(min_row=4, values_only=True)) == expected
            assert all(
                cell.data_type == "s" and cell.number_format == "@"
                for row in sheet.iter_rows(min_row=4)
                for cell in row
            )
    finally:
        workbook.close()
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


@pytest.mark.parametrize("name", ["cv_ar", "cv_en", "cv_bilingual", "cv_bilingual_split"])
async def test_cv_create_success_preserves_source_segments(tmp_path, monkeypatch, name):
    from docx import Document
    from pypdf import PdfReader

    from app.services.cv_formatting.schema import Inputs, revision_schema

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    case = next(case for case in acceptance.cases(acceptance.ASSETS) if case.name == name)
    values = Inputs.parse(case.inputs)
    english = {
        "headline:1": "Operations coordinator",
        "experience:1": "Coordinating operations at Example Company since 2024.",
        "experience:2": "Maintaining business records and organizing appointments.",
        "education:1": "Business administration diploma from Example Institute, 2023.",
        "skills:1": "Excel | Scheduling | Communication",
    }
    if name == "cv_bilingual_split":
        english.update(
            {
                "education:1": "Business administration diploma, 2025.",
                "skills:1": "Excel and records organization.",
                "projects:1": "Prepared an inventory records spreadsheet for the graduation project.",
                "certifications:1": "Inventory management fundamentals, certificate 00017.",
            }
        )
    source = values.segments()
    sections = {item["field"] for item in source.values()} - {"contact", "headline"}
    sections.add("summary")
    bodies = []
    for language in values.targets():
        segments = [
            {
                "id": key,
                "text": english.get(key, item["text"]) if language == "en" else item["text"],
                "presentation": "paragraph",
            }
            for key, item in source.items()
        ]
        bodies.append(
            {
                "language": language,
                "full_name": values.full_name if language == "ar" else "Sami Almithal",
                "segments": segments,
                "summary": {
                    "text": "مهارات في تنظيم السجلات."
                    if language == "ar"
                    else "Records organization skills.",
                    "source_ids": ["skills:1"],
                },
            }
        )
    plan = {
        "design": {"theme": "modern", "density": "compact"},
        "section_order": [field for field in values.ordered_names() if field in sections],
        "bodies": bodies,
    }
    revision_schema(values).model_validate(plan)
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    document = Document(path / name / "cv.docx")
    visible = "\n".join(p.text for p in document.paragraphs)
    visible = visible.replace("\u200e", "").replace("\u200f", "")
    for body in bodies:
        assert body["full_name"] in visible
        for segment in body["segments"]:
            assert segment["text"] in visible
    assert len(PdfReader(path / name / "cv.pdf").pages) >= 1
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


async def test_cv_import_success_preserves_numeric_claims(tmp_path, monkeypatch):
    from docx import Document

    from app.ops.acceptance_cases import source_cv_pdf
    from app.services.cv_formatting.import_cv import pdf_lines
    from app.services.cv_formatting.schema import ImportedInputs, revision_schema

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    lines = pdf_lines(source_cv_pdf())
    fields = ["full_name", "contact", "experience", "experience", "education", "certifications"]
    assert len(lines) == len(fields)
    values = ImportedInputs(
        language="en",
        full_name=lines[0],
        contact=lines[1],
        experience="\n".join(lines[2:4]),
        education=lines[4],
        certifications=lines[5],
    )
    revised = "Maintained meeting notes and updated 17 inventory records each week."
    plan = {
        "design": {"theme": "modern", "density": "comfortable"},
        "section_order": ["summary", "experience", "education", "certifications"],
        "bodies": [
            {
                "language": "en",
                "full_name": values.full_name,
                "segments": [
                    {
                        "id": key,
                        "text": revised if key == "experience:2" else item["text"],
                        "presentation": "paragraph",
                    }
                    for key, item in values.segments().items()
                ],
                "summary": {
                    "text": "Operations assistant with inventory record management experience.",
                    "source_ids": ["experience:1", "experience:2"],
                },
            }
        ],
    }
    revision_schema(values).model_validate(plan)
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        if review:
            requests.append("review")
            content = {"accepted": True, "issues": []}
        elif "classification" not in requests:
            requests.append("classification")
            content = {"fields": fields}
        else:
            requests.append("revision")
            content = plan
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": json.dumps(content)},
                    },
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute(["cv_edit_pdf"]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["classification", "review", "revision", "review"]
    assert report["provider_calls"] == len(requests)
    document = Document(path / "cv_edit_pdf" / "cv.docx")
    visible = "\n".join(p.text for p in document.paragraphs)
    visible = visible.replace("\u200e", "").replace("\u200f", "")
    assert revised in visible
    for line in (lines[0], lines[1], lines[2], lines[4], lines[5]):
        assert line in visible
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )


@pytest.mark.parametrize("language", ["ar", "en"])
async def test_smart_card_success_preserves_clickable_destinations(tmp_path, monkeypatch, language):
    from pypdf import PdfReader

    from app.services.interactive_card.schema import Inputs, presentation_schema

    monkeypatch.setattr(acceptance.registry.types["echo"], "admin_only", True)
    path = configure(tmp_path, monkeypatch)
    name = "business_card_smart_" + language
    case = next(case for case in acceptance.cases(acceptance.ASSETS) if case.name == name)
    values = Inputs.parse(case.inputs)
    plan = {
        "accent": "#452060" if language == "ar" else "#9A4100",
        "header": "panel" if language == "ar" else "plain",
        "alignment": "leading",
        "columns": 1 if language == "ar" else 2,
        "primary_wide": True,
        "corner_radius": 8,
        "frame": False,
        "tagline": "",
        "order": [2, 0, 1] if language == "ar" else [1, 0, 2],
    }
    presentation_schema(values).model_validate(plan)
    requests = []

    def respond(request):
        review = "QualityReview" in request.content.decode()
        requests.append("review" if review else "generation")
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {
                            "content": json.dumps(
                                {"accepted": True, "issues": []} if review else plan
                            )
                        },
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 4},
            },
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(respond)) as client:
        adapter = acceptance.AcceptanceProvider()
        adapter.client = client
        monkeypatch.setattr(acceptance, "AcceptanceProvider", lambda: adapter)
        assert await acceptance.execute([name]) == 0
    report = json.loads((path / "report.json").read_text())
    assert report["status"] == "PASS" and report["passed"] == 1
    assert report["active_orders"] == report["wallet_reserved_halala"] == 0
    assert requests == ["generation", "review"]
    assert report["provider_calls"] == len(requests)
    pdf = PdfReader(path / name / "business-card.pdf")
    assert len(pdf.pages) == 1
    page = pdf.pages[0]
    links = []
    for reference in page.get("/Annots", []):
        annotation = reference.get_object()
        if annotation.get("/Subtype") == "/Link":
            links.append(str(annotation["/A"]["/URI"]))
    assert sorted(links) == sorted(url for _, url in values.entries())
    async with sessions() as db:
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "capture")) == 1
        assert await db.scalar(select(func.count(Ledger.id)).where(Ledger.kind == "release")) == 0
        assert await db.scalar(select(func.count(CostUsage.id))) == len(requests)
        assert (
            await db.scalar(select(func.count(CostHold.id)).where(CostHold.status != "settled"))
            == 0
        )
