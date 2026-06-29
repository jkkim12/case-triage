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
