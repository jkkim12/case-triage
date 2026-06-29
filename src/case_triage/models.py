from pydantic import BaseModel


class CaseInput(BaseModel):
    title: str
    description: str
    severity_status: str
    environment: str
    business_context: str
    css_seed: str | None = None
    csa_seed: str | None = None
