from pydantic import BaseModel
from typing import Literal
from pydantic import field_validator


class CaseInput(BaseModel):
    title: str
    description: str
    severity_status: str
    environment: str
    business_context: str
    css_seed: str | None = None
    csa_seed: str | None = None


class Confidence(BaseModel):
    level: Literal["High", "Medium", "Low"]
    why: str


class Section(BaseModel):
    body: str
    confidence: Confidence


class ActionOption(BaseModel):
    option: str
    tradeoffs: str
    confidence: Confidence


class Brief(BaseModel):
    situation: Section
    risks: Section
    priorities: Section
    options: list[ActionOption]
    open_questions: Section

    @field_validator("options")
    @classmethod
    def at_least_two(cls, v: list[ActionOption]) -> list[ActionOption]:
        if len(v) < 2:
            raise ValueError("advisory brief requires >=2 options, never a single recommendation")
        return v
