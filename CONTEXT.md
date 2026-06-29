# Case Triage

The case-triage product: an advisory bot that synthesizes parallel expert assessments of a Microsoft enterprise support case into a one-page decision brief for a CSAM. It advises; it does not decide. (Harness/process glossary lives in [docs/harness/CONTEXT.md](./docs/harness/CONTEXT.md); see [CONTEXT-MAP.md](./CONTEXT-MAP.md).)

## Language

### Roles

**CSAM**:
The Customer Success Account Manager — the human who owns the customer relationship and makes the decision. The brief is written for the CSAM; the bot never decides on their behalf.
_Avoid_: Account manager, decider, manager

**CSS engineer**:
The Microsoft support engineer who provides the technical assessment of a case. May seed the bot or be simulated by the CSS agent.
_Avoid_: Support rep, tech, engineer

**CSA**:
The Cloud Solution Architect who provides the architecture view of a case. May seed the bot or be simulated by the CSA agent.
_Avoid_: Architect, solutions architect

### Workflow

**Case**:
An open Microsoft enterprise support case under consideration — the unit of work the bot reasons about. Carries title, description, and current severity/status.
_Avoid_: Ticket, issue, incident

**Technical assessment**:
The CSS view of the case: what is broken, root cause, technical risk. Produced by the CSS agent, optionally seeded by a human CSS engineer.
_Avoid_: Tech notes, diagnosis

**Architecture view**:
The CSA view of the case: design fit, scaling/resilience, architectural risk. Produced by the CSA agent, optionally seeded by a human CSA.
_Avoid_: Design notes, arch review

**Seed**:
Optional human-written input that primes an agent; the agent fills the gaps the seed leaves. Absence of a seed means the agent works from input alone.
_Avoid_: Draft, override, prompt

**Synthesis**:
Merging the technical assessment, architecture view, environment, and business context into one brief. Performed by the synthesizer after both assessments complete.
_Avoid_: Merge, summary, rollup

**Brief**:
The one-page advisory output for the CSAM: situation, risks, priorities, action options with trade-offs, open questions — each with a confidence note. Advisory only, never a single recommendation.
_Avoid_: Report, recommendation, decision

### Inputs

**Environment**:
The customer's technical footprint: products/services in use, scale, region.
_Avoid_: Setup, infra, tenant

**Business context**:
Commercial stakes: contract/ACR tier, renewal/deadline dates, sentiment, exec visibility.
_Avoid_: Account info, commercials
