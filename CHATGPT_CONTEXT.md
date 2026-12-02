# FaceVault tutor context · development extension

Use this file to teach the user their exact project without repository access. The user is preparing for a BCG X technical interview on 1 December 2026, knows basic programming and relied heavily on AI assistance. Ask them to trace a request, predict an error and write a small change. Distinguish the original portfolio project and the later extensions.

## Historical baseline and current implementation

The original ran one of several Flask variants. It had role pages, some real still-image recognition code in `app_full.py` / `app_original.py`, and simulated default/hosted flows. Registration fields did not match Flask, and upload result DTOs broke the shared template. It stored recognition attempts, with no attendance events or RAG. See the preserved `PROJECT_AUDIT.md` and the local source archive for that revision.

Current `app_full.py` is the canonical local module. It keeps the Flask/Jinja monolith and professional layout, implements the original real face inference concept, repairs the forms/rendering, and uses the separate local SQLite file `instance/facevault_development_only.db`. `app.py` and `app_production.py` delegate to it. Untouched historical files remain outside the canonical import graph. `seed-demo` initializes only the new schema and asks for a fictional demo password. Old databases, biometric data, environment files and credentials were outside the work. No deployment occurred.

## Stack and boundaries

- Python 3.10.11 verification host, Flask 2.3.3, Flask-Login 0.6.3, Flask-SQLAlchemy 3.0.5, SQLAlchemy 1.4.24, SQLite and Werkzeug. Jinja, Tailwind/Lucide-based inherited visual style and vanilla Fetch/Canvas/MediaDevices JS. No React or Next.js application.
- Pillow validates pixel dimensions and real media format, corrects orientation and loads RGB. face_recognition 1.3.0 wraps pretrained native dlib. NumPy handles L2. Legacy `utils.py` contains unused OpenCV just for quality scoring, and legacy MediaPipe UI is outside canonical execution.
- LangChain Core 1.7.7 and text splitters 1.1.3 for Documents, chunking and vector search. Default local term-count embedding and extractive answer run without model weights. Optional CPU MiniLM learned embeddings and a local Ollama generator are separately configurable.
- Canonical app reads a signed session via `load_user`, checks route role and row scope, and verifies CSRF on POST. Static allows explicit design assets plus the new JS. Photo bytes are not persisted. The enrolled descriptor stays in SQLite, separate from chat. No biometrics or SQL results enter the model prompt.

## Request maps and code anchors

| Path | Actual flow |
| --- | --- |
| `GET, POST /login` | `app_full.py:148` reads form, validates lengths, compares hash, sets account session, returns 303 or typed errors. |
| `GET, POST /register` | `app_full.py:192` receives numeric employee number and multipart `photo`. Admin only. Existing employee can re-enroll. New employee needs name/account/password. Exactly one face is required. A transaction stores its 128-number JSON descriptor and the new account mapping if needed. |
| `GET, POST /upload` | `app_full.py:225` handles admin analysis, list of boxes and nearest identities/unknowns, count-only `RecognitionAttempt`, and returned Jinja HTML. This is separate from attendance. |
| `GET /admin` | `app_full.py:178` computes day/month totals, shows up to 100 recent events and an analysis count. Admin only. |
| `POST /api/attendance` | `app_full.py:253` validates `kind` and exactly one face, searches only the signed-in employee's reference or the administrator's gallery, then calls `record_attendance`. Returns 201 event, 409 duplicate/order, 422 no verified face or 401 no session. |
| `GET /api/attendance` | Same endpoint SQL filtered by `period`, optional `date`, optional employee. Up to 100 sorted rows and summary across full scope. Employee can only read their own rows. |
| `POST /api/chat` | `app_full.py:292` validates a message and bounded general-turn history. `facevault_chat.answer_question` routes to scoped SQL, grounded HR evidence, or ordinary local Qwen conversation. The policy index is cached per worker. |
| `GET /capture` and `/chat` | Render responsive pages using `templates/dev_*.html` and local CSS. Browser JavaScript handles camera input, attendance history, the conversation transcript, and policy citations. The browser sends only general conversation turns as dialogue context. |

## Recognition, database and RAG foundations

**Face path** (`facevault_vision.py:17–65`). The library finds HOG boxes, uses small five-point landmarks for alignment and predicts a 128-number dlib ResNet-style descriptor. Enrollment stores output and does not train weights. Inputs are arrays and tracked IDs. Matching can be explained with this condensed excerpt:

```python
references = np.asarray(reference_list)  # N x 128
distances = np.linalg.norm(references - probe, axis=1)
best = int(np.argmin(distances))
return (employee_numbers[best], float(distances[best])) if distances[best] <= 0.6 else None
```

The real function rejects malformed probes, skips malformed gallery rows and returns None on an empty gallery. Exact equal distances choose the first reference. `O(FND)` matching time plus dlib detection and inference. No calibrated identity probability, liveness, spoof resistance or accuracy claim.

**Relational path** (`facevault_data.py` and `facevault_attendance.py`). `Employee.number` links `Account.employee_number` to the subject and `AttendanceEvent.employee_number` to the history. Account constraints distinguish admin and employee. Count-only `RecognitionAttempt.account_id` refers to the analyzing actor. Each attendance event has local work date, UTC instant, kind, late and origin. Casablanca local day determines `work_date`. Check-in after 09:00 is late, same-day check-in precedes checkout, and unique `(employee_number, work_date, kind)` prevents duplicates. Query operators bind values. An insert commits or rolls back after a conflict. Master `scoped_events` before adding a query.

**Policy path.** `facevault_rag.py` loads fictional Markdown with source metadata, chunks with 420 characters and target overlap 60, and ranks stored vectors by cosine. It keeps at most three chunks at cosine >=0.20, then requires all normalized question topic terms together in one paragraph. Extractive mode returns the first eligible paragraph. Ollama mode sends that evidence and a JSON Schema with integer source and string quote, then independently checks fields, source index and exact substring of at least 25 characters. No eligible paragraph, an invalid quote or source 0 returns insufficient evidence. The policy path has no model tools and receives no biometric or SQL data.

**SQL chat facts** (`facevault_chat.py:14–72`). A deterministic router supports a small grammar, such as “How many check-ins did employee 104 record this month?” It parses ID and period, calls `period_bounds` and `scoped_events` then performs exact SQL counts or late-ID list. Policy questions take the retrieval branch. SQL counts require exact row membership. Similarity orders a few relevant passages and cannot determine exact attendance totals.

## What the tutor should emphasize

- Reproduce one guarded JSON endpoint, then debug multipart names and server-rendered upload output.
- Draw the schema, explain ORM commit/rollback, and reason about concurrent check-in retries.
- Compute L2 by hand, distinguish HOG detection from embedding-based recognition, and contrast the face and text embedding spaces.
- Explain transformer attention, tokens and inference, then trace one policy question and one SQL facts question.
- Describe separate retrieval and generation evaluation. Tests verified five offline top-1 source examples plus quote validation with a fake generator. Final verification passed 25 tests in 30.75 s. Cached CPU MiniLM found all three expected top sources and abstained on one unrelated question. See `PROGRESS.md` for timing and fixtures. Real face accuracy, webcam behavior, and production remain outside verification.
- A React or Next.js UI could call the same application API if same-origin session/CSRF semantics were preserved. No rewrite was requested.
- Explain security and limits honestly. Prototype retains unencrypted biometric descriptors, lacks liveness/retention/workplace controls, uses a narrow date policy and local DB, and carries historic manifests outside the tested local workflow.

Read `LEARNING/00_START_HERE.md` for the complete study order, `LEARNING/09_INTERVIEW_QUESTIONS.md` for 80 Q&A, and `LEARNING/10_LIVE_CODING_EXERCISES.md` for 15 drills and solutions.

## Live local RAG verification

The original 0.5B and 1.5B runs both generated proper JSON syntax containing text where the app required quote. Also, MiniLM scored the vacation-and-sick-leave chunk 0.3471 for paid parental leave. The prior extractor returned the sick-leave paragraph based on the shared word leave. A chunk may be close without containing the requested policy.

The repaired application uses the same evidence JSON Schema in the prompt and Ollama format, changes input text to passage, and validates provenance and shape independently. Its topic filter excluded parental leave before generation even though the vector rank stayed above 0.20.

- Real Ollama 0.40.18 with cached qwen2.5:1.5b and CPU MiniLM returned 7/7 correct supported answers, 0 incorrect accepted answers, 5/5 correct abstentions and 0 missed supported cases. There were 7 actual model responses.
- The extractive path returned 7/7 correct supported answers and 5/5 correct abstentions. The test set was the original eight questions plus four held-out cases. Regression suite: 34 passed in 15.58 s on the final run.

[PROGRESS.md](PROGRESS.md#live-rag-verification-after-the-fix) preserves rankings, raw model outputs, accepted answers and timings. Teach the difference between retrieval, schema validity, exact quote provenance and completeness. Conservative topic matching may miss paraphrases or evidence spread across paragraphs. Exact quotes do not guarantee a complete answer.
