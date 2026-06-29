# Case Triage v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A Python CLI that synthesizes parallel CSS/CSA assessments of a Microsoft support case into a one-page advisory markdown brief for a CSAM.

**Architecture:** One deep module `triage(CaseInput, ChatModel) -> Brief` hides two concurrent assessor agents (CSS technical, CSA architecture) and a synthesizer. The lone external dependency, Azure OpenAI, sits behind a `ChatModel` port (Azure adapter for prod, fake for tests). The synthesizer returns a structured `Brief`; a renderer turns it into markdown. The bot advises, never decides.

**Tech Stack:** Python 3.12, pydantic v2, `openai` (AsyncAzureOpenAI), asyncio, pytest + pytest-asyncio. Microsoft Agent Framework is installed; v1 keeps the LLM behind a port so MAF clients can swap in later.

## Global Constraints

- Advisory only: a `Brief` MUST have ≥2 action options and never a single recommendation (ADR 0001).
- Every brief section carries a confidence: `High|Medium|Low` + one-line why (spec, ADR 0001).
- Graceful degradation: if one assessor fails, still produce a brief, flag the gap, lower that section's confidence; `triage` never raises on single-agent failure (ADR 0004).
- v1 is LLM-only — no retrieval. Inputs are free-text; no fixed enums (ADR 0003).
- Layout: `src/case_triage/{models,chat,agents,triage,render,cli}.py`, tests in `tests/`. Use `src/` layout, package importable as `case_triage`.
- Secrets via env vars `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT` (gitignored `.env`).
- All tests use `FakeChatModel`; no test touches network.
- Run tooling with the repo venv: `.venv/bin/pytest`, `.venv/bin/python`.

---

### Task 1: Scaffold project + CaseInput model

**Files:**
- Create: `pyproject.toml`
- Create: `src/case_triage/__init__.py`
- Create: `src/case_triage/models.py`
- Create: `tests/__init__.py`
- Create: `tests/test_models.py`

**Interfaces:**
- Consumes: nothing
- Produces: `CaseInput` (pydantic model) with fields `title:str, description:str, severity_status:str, environment:str, business_context:str, css_seed:str|None=None, csa_seed:str|None=None`

- [ ] **Step 1: Create pyproject and install test deps**

`pyproject.toml`:

```toml
[project]
name = "case-triage"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pydantic>=2.10", "openai>=2.0"]

[project.scripts]
case-triage = "case_triage.cli:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/case_triage"]

[tool.pytest.ini_options]
pythonpath = ["src"]
asyncio_mode = "auto"
```

Run: `.venv/bin/pip install -e . pytest pytest-asyncio`
Expected: installs successfully.

- [ ] **Step 2: Write the failing test**

`tests/test_models.py`:

```python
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
```

- [ ] **Step 3: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_models.py -v`
Expected: FAIL — `ModuleNotFoundError: No module named 'case_triage'` or import error.

- [ ] **Step 4: Write minimal implementation**

`src/case_triage/__init__.py`: empty. `tests/__init__.py`: empty. `src/case_triage/models.py`:

```python
from pydantic import BaseModel

class CaseInput(BaseModel):
    title: str
    description: str
    severity_status: str
    environment: str
    business_context: str
    css_seed: str | None = None
    csa_seed: str | None = None
```

- [ ] **Step 5: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_models.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add pyproject.toml src/case_triage/__init__.py src/case_triage/models.py tests/__init__.py tests/test_models.py
git commit -m "feat: scaffold case-triage with CaseInput model"
```

---

### Task 2: Brief model with advisory invariants

**Files:**
- Modify: `src/case_triage/models.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Consumes: `CaseInput`
- Produces:
  - `Confidence(level: Literal["High","Medium","Low"], why: str)`
  - `Section(body: str, confidence: Confidence)`
  - `ActionOption(option: str, tradeoffs: str, confidence: Confidence)`
  - `Brief(situation: Section, risks: Section, priorities: Section, options: list[ActionOption], open_questions: Section)` — validator enforces `len(options) >= 2`

- [ ] **Step 1: Write the failing test**

Append to `tests/test_models.py`:

```python
import pytest
from pydantic import ValidationError
from case_triage.models import Brief, Section, ActionOption, Confidence

def _sec(t): return Section(body=t, confidence=Confidence(level="Low", why="no seed"))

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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_models.py -v`
Expected: FAIL — `ImportError: cannot import name 'Brief'`.

- [ ] **Step 3: Write minimal implementation**

Append to `src/case_triage/models.py`:

```python
from typing import Literal
from pydantic import field_validator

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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_models.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/models.py tests/test_models.py
git commit -m "feat: Brief model enforcing advisory >=2 options + per-section confidence"
```

---

### Task 3: ChatModel port + FakeChatModel

**Files:**
- Create: `src/case_triage/chat.py`
- Test: `tests/test_chat.py`

**Interfaces:**
- Consumes: nothing
- Produces:
  - `ChatModel` Protocol: `async complete(system: str, user: str) -> str`
  - `FakeChatModel(replies: dict[str, str], default: str = "{}")` — matches by substring in the user prompt; tracks `.calls: list[tuple[str,str]]`; raises `RuntimeError` if a reply value is the sentinel `"__FAIL__"`

- [ ] **Step 1: Write the failing test**

`tests/test_chat.py`:

```python
import pytest
from case_triage.chat import FakeChatModel

async def test_fake_matches_by_substring_and_records_calls():
    m = FakeChatModel({"technical": "tech-ans", "architecture": "arch-ans"})
    assert await m.complete("sys", "give technical view") == "tech-ans"
    assert await m.complete("sys", "give architecture view") == "arch-ans"
    assert len(m.calls) == 2

async def test_fake_fail_sentinel_raises():
    m = FakeChatModel({"architecture": "__FAIL__"})
    with pytest.raises(RuntimeError):
        await m.complete("sys", "architecture")
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_chat.py -v`
Expected: FAIL — `ModuleNotFoundError: case_triage.chat`.

- [ ] **Step 3: Write minimal implementation**

`src/case_triage/chat.py`:

```python
from typing import Protocol

class ChatModel(Protocol):
    async def complete(self, system: str, user: str) -> str: ...

class FakeChatModel:
    def __init__(self, replies: dict[str, str], default: str = "{}"):
        self.replies = replies
        self.default = default
        self.calls: list[tuple[str, str]] = []

    async def complete(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        for key, val in self.replies.items():
            if key in user:
                if val == "__FAIL__":
                    raise RuntimeError(f"fake failure for {key}")
                return val
        return self.default
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_chat.py -v`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/chat.py tests/test_chat.py
git commit -m "feat: ChatModel port + FakeChatModel for tests"
```

---

### Task 4: Assessor agents with seeding + gap-on-failure

**Files:**
- Create: `src/case_triage/agents.py`
- Test: `tests/test_agents.py`

**Interfaces:**
- Consumes: `CaseInput`, `ChatModel`, `FakeChatModel`
- Produces:
  - `async assess_technical(ci: CaseInput, chat: ChatModel) -> str` — prompt contains the word "technical"; if `chat` raises, returns `"GAP: technical assessment unavailable"`. If `ci.css_seed` set, prompt includes it.
  - `async assess_architecture(ci: CaseInput, chat: ChatModel) -> str` — prompt contains "architecture"; if `chat` raises, returns `"GAP: architecture view unavailable"`. Uses `ci.csa_seed` if set.

- [ ] **Step 1: Write the failing test**

`tests/test_agents.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_agents.py -v`
Expected: FAIL — import error.

- [ ] **Step 3: Write minimal implementation**

`src/case_triage/agents.py`:

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_agents.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/agents.py tests/test_agents.py
git commit -m "feat: CSS/CSA assessors with seeding and gap-on-failure"
```

---

### Task 5: triage — concurrent orchestration + synthesizer + degradation

**Files:**
- Create: `src/case_triage/triage.py`
- Test: `tests/test_triage.py`

**Interfaces:**
- Consumes: `CaseInput`, `ChatModel`, `assess_technical`, `assess_architecture`, `Brief`
- Produces: `async triage(ci: CaseInput, chat: ChatModel) -> Brief`. Runs both assessors via `asyncio.gather`, then calls `chat.complete` once for synthesis; synthesizer prompt asks for JSON matching `Brief`; parses JSON into `Brief`. The synthesis user-prompt contains the substring `"synthesize"`.

- [ ] **Step 1: Write the failing test**

`tests/test_triage.py`:

```python
import json
from case_triage.models import CaseInput
from case_triage.chat import FakeChatModel
from case_triage.triage import triage

CI = CaseInput(title="t", description="d", severity_status="A",
               environment="e", business_context="b")

def _brief_json():
    sec = {"body": "x", "confidence": {"level": "Medium", "why": "w"}}
    opt = {"option": "o", "tradeoffs": "t", "confidence": {"level": "Low", "why": "w"}}
    return json.dumps({"situation": sec, "risks": sec, "priorities": sec,
                       "options": [opt, opt], "open_questions": sec})

async def test_triage_builds_brief_from_synthesis():
    m = FakeChatModel({"technical": "tech", "architecture": "arch", "synthesize": _brief_json()})
    b = await triage(CI, m)
    assert len(b.options) >= 2
    assert b.situation.confidence.level == "Medium"

async def test_triage_survives_one_agent_failure():
    m = FakeChatModel({"technical": "tech", "architecture": "__FAIL__", "synthesize": _brief_json()})
    b = await triage(CI, m)  # must not raise
    assert len(b.options) >= 2
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_triage.py -v`
Expected: FAIL — import error.

- [ ] **Step 3: Write minimal implementation**

`src/case_triage/triage.py`:

```python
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
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_triage.py -v`
Expected: PASS (2 tests).

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/triage.py tests/test_triage.py
git commit -m "feat: concurrent triage with synthesizer and graceful degradation"
```

---

### Task 6: render Brief to markdown one-pager

**Files:**
- Create: `src/case_triage/render.py`
- Test: `tests/test_render.py`

**Interfaces:**
- Consumes: `Brief`, `Section`, `ActionOption`, `Confidence`
- Produces: `render(brief: Brief) -> str` — markdown with `# Situation`, `# Top Risks`, `# Priorities`, `# Action Options`, `# Open Questions`; each section shows confidence; each option numbered with trade-offs.

- [ ] **Step 1: Write the failing test**

`tests/test_render.py`:

```python
from case_triage.models import Brief, Section, ActionOption, Confidence
from case_triage.render import render

def _s(b): return Section(body=b, confidence=Confidence(level="High", why="solid"))

def test_render_has_sections_and_confidence_and_options():
    o1 = ActionOption(option="wait", tradeoffs="risk slip", confidence=Confidence(level="Low", why="?"))
    o2 = ActionOption(option="escalate", tradeoffs="cost", confidence=Confidence(level="Medium", why="ok"))
    b = Brief(situation=_s("sit"), risks=_s("risk"), priorities=_s("prio"),
              options=[o1, o2], open_questions=_s("oq"))
    md = render(b)
    for h in ["# Situation", "# Top Risks", "# Priorities", "# Action Options", "# Open Questions"]:
        assert h in md
    assert "Confidence: High" in md and "escalate" in md and "cost" in md
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_render.py -v`
Expected: FAIL — import error.

- [ ] **Step 3: Write minimal implementation**

`src/case_triage/render.py`:

```python
from .models import Brief, Section

def _sec(title: str, s: Section) -> str:
    return f"# {title}\n{s.body}\n_Confidence: {s.confidence.level} — {s.confidence.why}_\n"

def render(brief: Brief) -> str:
    parts = [_sec("Situation", brief.situation), _sec("Top Risks", brief.risks),
             _sec("Priorities", brief.priorities), "# Action Options"]
    for i, o in enumerate(brief.options, 1):
        parts.append(f"{i}. **{o.option}** — {o.tradeoffs}\n   _Confidence: {o.confidence.level} — {o.confidence.why}_")
    parts.append(_sec("Open Questions", brief.open_questions))
    return "\n".join(parts)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_render.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/render.py tests/test_render.py
git commit -m "feat: render Brief to markdown one-pager"
```

---

### Task 7: Azure adapter (AzureChatModel)

**Files:**
- Modify: `src/case_triage/chat.py`
- Create: `.env.example`
- Test: `tests/test_chat.py`

**Interfaces:**
- Consumes: env vars `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`
- Produces: `AzureChatModel(endpoint, api_key, deployment, api_version="2024-10-21")` satisfying `ChatModel`; `from_env() -> AzureChatModel` classmethod. Not unit-tested against network; only construction-from-env tested.

- [ ] **Step 1: Write the failing test**

Append to `tests/test_chat.py`:

```python
from case_triage.chat import AzureChatModel

def test_azure_from_env_reads_vars(monkeypatch):
    monkeypatch.setenv("AZURE_OPENAI_ENDPOINT", "https://x.openai.azure.com")
    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "k")
    monkeypatch.setenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
    m = AzureChatModel.from_env()
    assert m.deployment == "gpt-4o"
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_chat.py -v`
Expected: FAIL — `ImportError: cannot import name 'AzureChatModel'`.

- [ ] **Step 3: Write minimal implementation**

Append to `src/case_triage/chat.py`:

```python
import os

class AzureChatModel:
    def __init__(self, endpoint, api_key, deployment, api_version="2024-10-21"):
        self.deployment = deployment
        from openai import AsyncAzureOpenAI
        self._client = AsyncAzureOpenAI(azure_endpoint=endpoint, api_key=api_key, api_version=api_version)

    @classmethod
    def from_env(cls) -> "AzureChatModel":
        return cls(os.environ["AZURE_OPENAI_ENDPOINT"], os.environ["AZURE_OPENAI_API_KEY"],
                   os.environ["AZURE_OPENAI_DEPLOYMENT"])

    async def complete(self, system: str, user: str) -> str:
        r = await self._client.chat.completions.create(
            model=self.deployment,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
        return r.choices[0].message.content or ""
```

`.env.example`:

```
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com
AZURE_OPENAI_API_KEY=your-key
AZURE_OPENAI_DEPLOYMENT=gpt-4o
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_chat.py -v`
Expected: PASS (3 tests).

- [ ] **Step 5: Commit**

```bash
git add src/case_triage/chat.py tests/test_chat.py .env.example
git commit -m "feat: AzureChatModel adapter behind ChatModel port"
```

---

### Task 8: CLI

**Files:**
- Create: `src/case_triage/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `CaseInput`, `triage`, `render`, `AzureChatModel`, `ChatModel`
- Produces: `async run(ci: CaseInput, chat: ChatModel) -> str` (returns markdown); `main()` reads JSON path from `argv[1]`, builds `CaseInput`, uses `AzureChatModel.from_env()`, prints brief.

- [ ] **Step 1: Write the failing test**

`tests/test_cli.py`:

```python
import json
from case_triage.models import CaseInput
from case_triage.chat import FakeChatModel
from case_triage.cli import run

def _brief_json():
    sec = {"body": "x", "confidence": {"level": "Medium", "why": "w"}}
    opt = {"option": "o", "tradeoffs": "t", "confidence": {"level": "Low", "why": "w"}}
    return json.dumps({"situation": sec, "risks": sec, "priorities": sec,
                       "options": [opt, opt], "open_questions": sec})

async def test_run_returns_markdown():
    ci = CaseInput(title="t", description="d", severity_status="A", environment="e", business_context="b")
    m = FakeChatModel({"technical": "x", "architecture": "y", "synthesize": _brief_json()})
    out = await run(ci, m)
    assert "# Situation" in out
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/pytest tests/test_cli.py -v`
Expected: FAIL — import error.

- [ ] **Step 3: Write minimal implementation**

`src/case_triage/cli.py`:

```python
import asyncio, json, sys
from .models import CaseInput
from .chat import ChatModel, AzureChatModel
from .triage import triage
from .render import render

async def run(ci: CaseInput, chat: ChatModel) -> str:
    return render(await triage(ci, chat))

def main() -> None:
    ci = CaseInput(**json.loads(open(sys.argv[1]).read()))
    print(asyncio.run(run(ci, AzureChatModel.from_env())))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `.venv/bin/pytest tests/test_cli.py -v`
Expected: PASS.

- [ ] **Step 5: Run full suite + commit**

Run: `.venv/bin/pytest -v`
Expected: all tasks' tests PASS.

```bash
git add src/case_triage/cli.py tests/test_cli.py
git commit -m "feat: CLI to read case JSON and print advisory brief"
```

---

## Self-Review notes

- Spec coverage: roles/inputs (Task 1), advisory Brief + confidence (Tasks 2,5,6), hybrid seeding (Task 4), concurrent agents + synthesis (Task 5), degradation (Tasks 4,5), Azure/env config (Task 7), CLI markdown output (Task 8). LLM-only honored (no retrieval anywhere).
- Types consistent: `CaseInput`, `Brief`, `Section`, `ActionOption`, `Confidence`, `ChatModel.complete(system,user)->str`, `triage`, `render` used identically across tasks.
- Open spec items deferred: action-option cap, length budget — out of v1 scope.
