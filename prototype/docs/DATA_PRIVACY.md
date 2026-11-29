# Data privacy
- **Minimisation:** the app needs only daily route-level aggregates. `sync_outputs.py` reads notebook *outputs*, never `Bookings.xlsx`/`Cancellations.xlsx`, and copies only allow-listed columns.
- **Never present anywhere (API, UI, logs, LLM prompts, docs):** passenger name/number, PNR, transaction ID, email, phone, address, seat numbers, coach numbers, booked-by fields.
- **Layers:** (1) column allow-list at ingestion; (2) `privacy.scrub` on every response drops blocked keys and redacts emails/phones/vehicle registrations; (3) `privacy.LLM_ALLOWED` allow-list for LLM evidence; (4) tests fail if identifiers appear in any endpoint.
- **LLM:** receives aggregated evidence only; free-text questions pass an input-safety filter (length cap, control-char strip, injection patterns) and are wrapped as untrusted data. Rule engine is the fallback and the source of truth.
- **Secrets:** environment only (`.env`, git-ignored). Nothing is hard-coded or logged.
- **Decisions:** Accept/Dismiss writes an analytical record to `data/decisions.json`; no operational system is called.
- **Finding in the source notebooks:** notebook 09 contains a string that looks like a Groq API key used as an environment-variable *name*. Treat it as exposed: revoke/rotate it in the Groq console and remove it from the notebook. It was not copied into this project.
