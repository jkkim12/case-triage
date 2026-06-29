# Hybrid-seeded concurrent CSS/CSA agents, then synthesis

CSS technical assessment and CSA architecture view run as two concurrent agents (Microsoft Agent Framework concurrent workflow); a synthesizer merges them after both complete. Humans may optionally seed either agent; agents fill the gaps. We chose hybrid seeding over pure-human inputs (too slow, no leverage) and pure-agent generation (ignores expert input) so the bot is useful with zero or partial human input. Concurrency is intrinsic — the two views are independent until synthesis.
