import asyncio
from .models import CaseInput, Brief
from .chat import ChatModel
from .agents import assess_technical, assess_architecture


async def triage(ci: CaseInput, chat: ChatModel) -> Brief:
    technical, architecture = await asyncio.gather(
        assess_technical(ci, chat), assess_architecture(ci, chat)
    )
    sys = ("You are an advisor to a CSAM. Synthesize the two assessments into a brief. "
           "Output ONLY JSON for: situation, risks, priorities, open_questions "
           "(each {body, confidence{level,why}}) and options (>=2, each {option,tradeoffs,"
           "confidence{level,why}}). Never give a single recommendation. Lower confidence "
           "for any view marked GAP.")
    user = (f"Technical: {technical}\nArchitecture: {architecture}\n"
            f"Environment: {ci.environment}\nBusiness: {ci.business_context}\nsynthesize.")
    raw = await chat.complete(sys, user)
    return Brief.model_validate_json(raw)
