import json
from case_triage.models import CaseInput
from case_triage.chat import FakeChatModel
from case_triage.triage import triage

CI = CaseInput(title="t", description="d", severity_status="A",
               environment="e", business_context="b")


def _brief_json():
    sec = {"body": "x", "confidence": {"level": "Medium", "why": "w"}}
    opt = {"option": "o", "tradeoffs": "t", "confidence": {"level": "Low", "why": "w"}}
    return json.dumps({"situation": sec, "risks": sec, "priorities": sec,
                       "options": [opt, opt], "open_questions": sec})


async def test_triage_builds_brief_from_synthesis():
    m = FakeChatModel({"technical": "tech", "architecture": "arch", "synthesize": _brief_json()})
    b = await triage(CI, m)
    assert len(b.options) >= 2
    assert b.situation.confidence.level == "Medium"


async def test_triage_survives_one_agent_failure():
    m = FakeChatModel({"technical": "tech", "architecture": "__FAIL__", "synthesize": _brief_json()})
    b = await triage(CI, m)  # must not raise
    assert len(b.options) >= 2
