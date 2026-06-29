from .models import CaseInput
from .chat import ChatModel


def _ctx(ci: CaseInput) -> str:
    return (f"Case: {ci.title}\n{ci.description}\nSeverity/Status: {ci.severity_status}\n"
            f"Environment: {ci.environment}\nBusiness: {ci.business_context}")


async def assess_technical(ci: CaseInput, chat: ChatModel) -> str:
    sys = "You are a CSS support engineer. Give a concise technical assessment."
    user = _ctx(ci) + ("\nCSS seed: " + ci.css_seed if ci.css_seed else "")
    user += "\nProvide the technical view."
    try:
        return await chat.complete(sys, user)
    except Exception:
        return "GAP: technical assessment unavailable"


async def assess_architecture(ci: CaseInput, chat: ChatModel) -> str:
    sys = "You are a CSA. Give a concise architecture view."
    user = _ctx(ci) + ("\nCSA seed: " + ci.csa_seed if ci.csa_seed else "")
    user += "\nProvide the architecture view."
    try:
        return await chat.complete(sys, user)
    except Exception:
        return "GAP: architecture view unavailable"
