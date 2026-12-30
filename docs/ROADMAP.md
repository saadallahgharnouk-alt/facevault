# FaceVault 2.0 implementation roadmap

## Baseline audit at 2291037

GitHub main had a single import commit, 46 tracked files, no branch conventions beyond main, no CI, containers, release tooling or license grant. This review covers the published tree. PROJECT_AUDIT, PROGRESS and learning notes also describe older variants and local experiments outside that tree.

- app.py forwards to app_full.create_app. The factory owns configuration, login, CSRF, error handling, view functions and two seed commands. Seven Jinja templates use local CSS and JS for the dashboard, forms, capture and chat. Static allowlisting also mentions absent art. Keep current forms and response contracts.
- SQLAlchemy/SQLite maps Account, Employee, AttendanceEvent and RecognitionAttempt. Role constraints, per-day uniqueness and parameterized row scoping already exist. Employee has no department or roster. Reuse scoped queries and work dates. Never join descriptors into exports. Separate read queries from event writes.
- Login/logout, admin, registration, upload, capture, attendance GET/POST, chat and health are implemented. Existing pytest covers simulated matching, authorization, database, seeds, retrieval and mocked loopback transport. Native inference, live models and browser behavior require separate verification.
- Flask and Werkzeug pins predate current security fixes. Native recognition and test dependencies are mixed into the web install. Keep vision optional. Descriptors remain unencrypted JSON with no liveness, lifecycle or deployment controls. No workplace rollout.
- Saad routes predefined SQL counts, policy evidence and general dialogue. LangChain builds a cached index from Markdown, offline vocabulary or cached MiniLM. Ollama can select a literal quote. Bound file ingestion, exclude links, strengthen provenance and test abstention. Avoid a second policy engine.
- No obvious live tokens, private keys, employee exports, photos, templates of faces or personal email addresses found in the published snapshot by filename and text inspection. Test credentials and fictional fixtures are deliberate. Author attribution, personal learning notes and local references are public. Review history and third-party licenses before release. Ownership of internship-related material cannot be established from Git. Exclude historical materials, models, dashboard and policy files from skill distribution.

## Delivery order

1. Establish an automated baseline with separated dependencies and CI evidence.
2. Build deterministic file import, validation, work-date analysis, safe reports and synthetic fixtures. Exercise corrupt inputs and ambiguous events.
3. Integrate scoped database reads and guarded Flask file analysis. Improve local evidence handling and run a small repeatable evaluation.
4. Package the independent skill and test its extracted entry point. Add typed stdio MCP adapters with separate administrator-controlled directories.
5. Validate container startup, packaging, release artifacts and developer instructions. Review CI and submit a feature PR without merging.

## After review

Resolve rights and licensing before redistribution. Before any real-data pilot require a privacy review, deletion and retention procedures, encryption and key management, access auditing, and an alternative to biometrics. Future work includes explicit schedules, split/overnight shifts, migrations and a larger retrieval benchmark.
