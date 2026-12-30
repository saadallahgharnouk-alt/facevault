# Architecture and boundaries

The Flask factory in app_full.py retains login, recognition, attendance and assistant routes. app.py is a compatibility launcher. FaceVault uses a dedicated instance SQLite file and SQLAlchemy foreign keys. Account links an employee to one login. Admins have no employee link. RecognitionAttempt stores counts independently of AttendanceEvent, which has a unique employee, work date and kind. Enrollment is the only flow that writes a descriptor.

## Reporting

- facevault_api.py adds a Blueprint behind the existing CSRF and login hooks. File uploads also require the admin role.
- facevault_attendance.scoped_events applies identity restrictions before facevault_repository.day_rows projects four event columns. It converts naive UTC instants to Casablanca local minutes. The 10,000-day ceiling fails closed. No Employee join is required.
- facevault_services.py binds the two scripts in the hyphenated skill folder via importlib. The same dataclasses, row parser, calculations and workbook writer serve Flask, stdio and the CLI. No Flask, ORM or model import is needed to run the scripts.
- [Rules](../skills/facevault-attendance/references/schema.md) cover ordering, duplicates and rounding. SQL dashboard counts are event counts. File reports count employee days. A pair in the same minute cannot establish positive duration.
- The stdio adapter exposes only operator-selected directories. There is no remote MCP listener and no SQLite access through MCP.

## Assistant

facevault_chat routes predefined attendance shapes to scoped ORM queries, policy questions to evidence retrieval and general discussion to loopback Ollama. General conversation is generated text. It has no database tools. Never rely on it to establish a workplace rule. The client displays sources as text.

Flask reads fictional Markdown once per process. The shared reader limits the collection to 50 files, 64 KiB each and 256,000 bytes total. Restart after policy changes. The offline embedding is a normalized term-frequency vector with inverse document frequency and English synonyms. Optional cached MiniLM uses local files only. LangChain splits at 420 characters with a target overlap of 60. Cosine search returns up to three candidates at 0.20 or higher. Require all recognized topic terms in one passage. Ollama may only select an exact substring from the supplied paragraph with a valid source number. A quote proves textual provenance, not that a policy is current or answers every nuance.

The standalone policy script uses conservative word matching on short paragraphs with filename and line citations. It needs neither embeddings nor a model. Empty results mean insufficient evidence. Untrusted documents can contain instructions, so review every collection before authorizing it.

Run `python evaluate_policies.py` to score the fictional Flask corpus. hits measures correct first-ranked sources, answered checks a required literal fragment and citation, abstained checks unsupported questions. This six-case regression set cannot establish general retrieval accuracy.
