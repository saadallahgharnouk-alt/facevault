# FaceVault development changelog

## Interview development version · 2026-11-26

- Preserved 45 original source, design and documentation files in an ignored local archive. The original audit remains historical. Existing environment data, uploads and databases were excluded.
- Rebuilt `app_full.py` around its real inference workflow. `app.py` and `app_production.py` now delegate to it. Legacy model, utility and app variants remain for study. Existing deployment manifests were not exercised.
- Matched all new enrollment/analysis/attendance inputs to `photo`. Analysis now renders returned data directly. Reused the professional styling with new Jinja panels and an optional camera snapshot workflow.
- Added decoded-format, pixel and body bounds; finite 128-value descriptor validation; single-face enrollment and attendance; deterministic nearest neighbor; explicit unknown and no-face states. Source images are discarded. Analysis history retains only actor, timestamp and counts.
- Added dedicated fictional SQLite schema, FK enforcement, account-to-employee mapping and explicit seeding. Session login/roles, CSRF and allowlisted static assets guard canonical routes. Employee matching only loads that account's reference. Demo password is chosen at the CLI.
- Added Date bucketing in Africa/Casablanca, daily uniqueness, a same-day order rule, exact scoped SQL counts, dashboard and JSON endpoints. SQLite commits the record or reports a conflict.
- Added fictional HR documents, LangChain splitting, metadata and cosine vector store, default offline embeddings, cached MiniLM support and optional loopback Ollama quote selection. SQL and policy question branches are separate.
- Added regression tests for authorization, native and synthetic vision behavior, writes, duplicates, aggregation, retrieval and quote validation. Fixed an all-zero cosine vector edge case and a SQLAlchemy scoped-session compatibility failure surfaced by testing.
- Added Windows setup, 12 learning chapters, 80 interview questions and 15 live-coding exercises. Marked model, webcam and deployment verification boundaries separately.
