import asyncio
import re
from .models import CaseInput, Brief
from pydantic import ValidationError
from .chat import ChatModel
from .agents import assess_technical, assess_architecture


async def triage(ci: CaseInput, chat: ChatModel) -> Brief:
    technical, architecture = await asyncio.gather(
        assess_technical(ci, chat), assess_architecture(ci, chat)
    )
    sys = ("You are an advisor to a CSAM. Synthesize the two assessments into a brief. "
           "Output ONLY a JSON object with keys situation, risks, priorities, open_questions "
           "(each a single object {body, confidence{level,why}}) and options (>=2, each "
           "{option,tradeoffs,confidence{level,why}}). level must be exactly High, Medium, or "
           "Low. Never give a single recommendation. Lower confidence for any view marked GAP. "
           "Write all body, why, option, and tradeoffs text in Korean; keep technical terms "
           "(e.g., AKS, CNI, Kubernetes, NotReady, VMSS) in original English.")
    user = (f"Technical: {technical}\nArchitecture: {architecture}\n"
            f"Environment: {ci.environment}\nBusiness: {ci.business_context}\nsynthesize.")
    raw = await chat.complete(sys, user)
    text = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", raw.strip()).strip()
    try:
        return Brief.model_validate_json(text)
    except ValidationError as e:
        raise ValueError(f"synthesizer returned unparseable brief ({len(raw)} chars): {e}") from e
