from case_triage.models import CaseInput


def test_caseinput_requires_core_fields_and_seeds_optional():
    ci = CaseInput(
        title="VM won't boot",
        description="Customer VMs fail after patch",
        severity_status="A / open",
        environment="Azure VMs, 200 hosts, West Europe",
        business_context="ACR high, renewal in 30d, exec visible",
    )
    assert ci.css_seed is None
    assert ci.csa_seed is None
    assert ci.title == "VM won't boot"


import pytest
from pydantic import ValidationError
from case_triage.models import Brief, Section, ActionOption, Confidence


def _sec(t):
    return Section(body=t, confidence=Confidence(level="Low", why="no seed"))


def test_brief_requires_at_least_two_options():
    with pytest.raises(ValidationError):
        Brief(situation=_sec("s"), risks=_sec("r"), priorities=_sec("p"),
              options=[ActionOption(option="only one", tradeoffs="x",
                                    confidence=Confidence(level="Low", why="w"))],
              open_questions=_sec("q"))


def test_brief_accepts_two_options():
    o = ActionOption(option="a", tradeoffs="t", confidence=Confidence(level="Medium", why="w"))
    b = Brief(situation=_sec("s"), risks=_sec("r"), priorities=_sec("p"),
              options=[o, o], open_questions=_sec("q"))
    assert len(b.options) == 2
