import json
from case_triage.models import CaseInput
from case_triage.chat import FakeChatModel
from case_triage.cli import run


def _brief_json():
    sec = {"body": "x", "confidence": {"level": "Medium", "why": "w"}}
    opt = {"option": "o", "tradeoffs": "t", "confidence": {"level": "Low", "why": "w"}}
    return json.dumps({"situation": sec, "risks": sec, "priorities": sec,
                       "options": [opt, opt], "open_questions": sec})


async def test_run_returns_markdown():
    ci = CaseInput(title="t", description="d", severity_status="A", environment="e", business_context="b")
    m = FakeChatModel({"technical": "x", "architecture": "y", "synthesize": _brief_json()})
    out = await run(ci, m)
    assert "# Situation" in out
