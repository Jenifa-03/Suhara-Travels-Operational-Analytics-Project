# Architecture
```
Raw exports (never in repo) ─► Notebooks 01-09 ─► outputs/*.xlsx
                                                     │  scripts/sync_outputs.py  (column allow-list, aggregates only)
                                                     ▼
                                              data/outputs/*.csv|json   (git-ignored)
                                                     ▼
 React UI ◄── JSON ◄── FastAPI ◄── Store (pandas, read-only) + rules.py + privacy.scrub()
                          └── RecommendationProvider (rules | Groq | Anthropic) ── fallback → rules
```
**Data flow per request:** route → Store lookup → payload built from allow-listed columns → `privacy.scrub` (blocked keys, identifier regexes) → JSON.
**Scenario flow:** `POST /api/scenario` → `rules.simulate_action` (port of notebook 08) → base vs scenario incl. business state and diagnosis re-evaluated with the notebook rules.
**LLM flow:** evidence package (LLM allow-list only) → provider → JSON schema check → number check (`unsupported_numbers`) → consistency check (notebook 09) → else fallback to rule explanation.
**Frontend:** pages are lazy-loaded; `useApi` hook manages loading/error; demo mode reads `public/demo/bundle.json` (synthetic).
