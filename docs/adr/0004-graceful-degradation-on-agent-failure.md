# Graceful degradation when an assessor agent fails

If the CSS or CSA agent fails (timeout, error), the synthesizer still produces the brief from the surviving assessment, marks the missing view as an explicit gap, and lowers that section's confidence. We do not abort. Rationale: a partial brief with a flagged gap is more useful to the CSAM than no brief, and the confidence note plus open-question section preserve trust. Recorded because a future reader might expect fail-fast instead.
