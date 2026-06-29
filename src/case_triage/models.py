from pydantic import BaseModel
from typing import Literal
from pydantic import field_validator, model_validator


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

    @field_validator("level", mode="before")
    @classmethod
    def normalize_level(cls, v: object) -> object:
        return v.strip().capitalize() if isinstance(v, str) else v


class Section(BaseModel):
    body: str
    confidence: Confidence

    @model_validator(mode="before")
    @classmethod
    def coerce_list(cls, data: object) -> object:
        if isinstance(data, list) and data:
            rank = {"High": 3, "Medium": 2, "Low": 1}
            items = [d for d in data if isinstance(d, dict)]
            if not items:
                return data
            body = "; ".join(str(d.get("body", "")) for d in items)
            confs = [d["confidence"] for d in items if isinstance(d.get("confidence"), dict)]
            confidence = min(
                confs, key=lambda c: rank.get(str(c.get("level", "")).strip().capitalize(), 2)
            ) if confs else {"level": "Low", "why": ""}
            return {"body": body, "confidence": confidence}
        return data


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
    css_view: str = ""
    csa_view: str = ""

    @field_validator("options")
    @classmethod
    def at_least_two(cls, v: list[ActionOption]) -> list[ActionOption]:
        if len(v) < 2:
            raise ValueError("advisory brief requires >=2 options, never a single recommendation")
        return v
