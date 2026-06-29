from case_triage.models import Brief, Section, ActionOption, Confidence
from case_triage.render import render


def _s(b):
    return Section(body=b, confidence=Confidence(level="High", why="solid"))


def test_render_has_sections_and_confidence_and_options():
    o1 = ActionOption(option="wait", tradeoffs="risk slip", confidence=Confidence(level="Low", why="?"))
    o2 = ActionOption(option="escalate", tradeoffs="cost", confidence=Confidence(level="Medium", why="ok"))
    b = Brief(situation=_s("sit"), risks=_s("risk"), priorities=_s("prio"),
              options=[o1, o2], open_questions=_s("oq"))
    md = render(b)
    for h in ["# Situation", "# Top Risks", "# Priorities", "# Action Options", "# Open Questions"]:
        assert h in md
    assert "Confidence: High" in md and "escalate" in md and "cost" in md
