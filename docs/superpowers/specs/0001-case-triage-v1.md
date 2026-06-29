# Case Triage v1 — Decision-support brief for CSAMs

Status: aligned (3 grilling passes). Stack, glossary, brief shape, and failure behavior fixed; minor sizing details remain.

## Problem

When a Microsoft enterprise support case is open, a CSAM must decide what to do, but the technical and architecture pictures live with different experts (CSS, CSA) and the commercial stakes live elsewhere. Assembling a coherent view is slow and manual.

## Solution (v1)

A Python CLI on Microsoft Agent Framework + Azure OpenAI that turns one structured input into a one-page advisory brief. The bot advises; the CSAM decides.

### Flow

1. User supplies one structured input (paste/file): case, environment, business context, optional CSS/CSA seeds.
2. Two concurrent agents run: CSS agent → technical assessment; CSA agent → architecture view. Seeds prime them; agents fill gaps. LLM knowledge only (no retrieval).
3. Synthesizer merges both + environment + business context into a markdown brief.

### Input fields

- Case: title, description, current severity/status
- Environment: products/services, scale, region
- Business context: contract/ACR tier, renewal/deadline dates, sentiment, exec visibility
- Optional: CSS seed, CSA seed

### Output brief (markdown, one page)

1. Situation summary (2–3 lines)
2. Top risks (ranked)
3. Priorities
4. Action options — each with trade-offs, no single recommendation
5. Open questions / unknowns
- Each section carries a confidence note: High/Medium/Low label + one-line why (a missing seed or failed agent lowers it)

## Decisions

See ADRs: 0001 advisory-only, 0002 hybrid concurrent agents, 0003 v1 stack/CLI/LLM-only, 0004 graceful degradation on agent failure, 0005 deep triage module + chat-model port.

## Module design

One deep module behind a tiny interface; the lone external dependency is ported.

| Module | Interface | Hides |
|--------|-----------|-------|
| `triage` | `triage(CaseInput, ChatModel) -> Brief` | concurrent CSS+CSA agents, synthesizer, degradation |
| `chat` | `ChatModel` port + `AzureChatModel`, `FakeChatModel` | Azure OpenAI calls / test stubbing |
| `agents` | `assess_technical`, `assess_architecture` (internal) | per-role prompts, seeding, gap-on-failure |
| `models` | `CaseInput`, `Brief` (sections, options[], confidence) | — |
| `render` | `render(Brief) -> str` | markdown one-pager layout |
| `cli` | reads input file/stdin, prints/saves brief | wiring Azure adapter |

- Seam: `ChatModel` port (2 adapters justify it). Agents are internal seams, not public.
- `triage` never raises on single-agent failure — returns a `Brief` with the gap flagged.
- Layout: `src/case_triage/{models,chat,agents,triage,render,cli}.py`, tests in `tests/`.

## Resolved details

- Confidence: High/Medium/Low + one-line why
- Severity/status/ACR: free-text in v1, normalize later
- Config: AZURE_OPENAI_ENDPOINT / _API_KEY / _DEPLOYMENT via gitignored .env
- One agent fails → brief from surviving view, gap flagged, low confidence

## Out of scope (v1)

Routing/priority assignment, live integrations (MSX/DfM/ICM), retrieval grounding, web UI.

## Open questions for next pass

- Exact brief length budget and token limits per agent
- Whether action options should be capped (e.g. 2–4)
