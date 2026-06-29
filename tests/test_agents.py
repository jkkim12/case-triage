from case_triage.models import CaseInput
from case_triage.chat import FakeChatModel
from case_triage.agents import assess_technical, assess_architecture

CI = CaseInput(title="t", description="d", severity_status="A",
               environment="e", business_context="b")


async def test_technical_returns_answer():
    m = FakeChatModel({"technical": "root cause X"})
    assert await assess_technical(CI, m) == "root cause X"


async def test_architecture_gap_on_failure():
    m = FakeChatModel({"architecture": "__FAIL__"})
    assert await assess_architecture(CI, m) == "GAP: architecture view unavailable"


async def test_seed_included_in_prompt():
    m = FakeChatModel({"technical": "ok"})
    seeded = CI.model_copy(update={"css_seed": "disk full"})
    await assess_technical(seeded, m)
    assert "disk full" in m.calls[0][1]
