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
