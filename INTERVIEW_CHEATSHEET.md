# FaceVault interview cheatsheet

## Two-minute explanation

The original was a Flask face-recognition prototype with a real still-image variant and several simulated execution paths. I audited it and found two form/rendering mismatches, no true attendance model, and no RAG. The later local extension makes the real path canonical and adds attendance and fictional HR chat. I can trace and test both paths. I would present it as a prototype with known biometric and operational limitations.

## Three traces to draw

1. **Recognize.** Multipart photo → Pillow RGB → dlib HOG boxes → five-point alignment → pretrained 128-D descriptor → NumPy Euclidean nearest neighbor ≤ 0.6 → identity or unknown. Enrollment stores a descriptor. No training occurs.
2. **Register attendance.** Auth + CSRF + exactly one detected face → match against role-scoped references → Casablanca work date and UTC instant → same-day order and employee/date/kind uniqueness → commit or 409. Recognition analysis writes a separate count-only attempt, while attendance stores a business event.
3. **Answer a question.** Typed router → scoped SQL counts for exact facts; otherwise fictional Markdown → LangChain documents/chunks → embeddings → cosine top-k → quote or optional local LLM passage selection → verify source/quote → JSON and safe text display.

## Memorize these boundaries

| Concept | One sentence |
| --- | --- |
| Detection vs recognition | A detector returns location, while recognition decides whether an encoding matches a gallery reference. |
| Face vs policy vectors | Both are numeric embeddings in different model spaces. Face vectors are 128-D and MiniLM text vectors are 384-D. |
| Runtime credentials | Seed asks for fictional passwords. Legacy credentials, DB contents and photos were excluded. |
| Unit of Work | Autoflush sends pending SQL, commit makes it durable, rollback frees a failed transaction. |
| 401/403/409/422 | No session, forbidden scope, valid request conflicting with state, unusable image. |
| SQL vs vector | Complete predicate/count versus ranked approximate relevance. The model has no SQL capability. |
| RAG vs fine-tuning | RAG changes evidence supplied at inference. Fine-tuning updates weights. |
| Grounding | Exact quote/source gate catches invented text. It cannot prove relevance or complete reasoning. |
| Sessions and UI | Browser JS uses same-origin cookies and CSRF. Jinja renders initial views, Fetch updates attendance/chat and safe text nodes show results. |
| Scalability | Matching `O(FND)`. Policy scan `O(CD_text)`. SQLite favors small local writes. Native inference and DB contention deserve measurement. |

## Say when asked about verification

- Flask test-client/SQLite, fictional seeds, synthetic matcher, native dlib blank-image check, dual retrieval, reference/quote validation. Look at `PROGRESS.md` for the actual runs.
- The initial failures were useful to debug: zero-vocabulary query → cosine NaN, and SQLAlchemy 1.4 scoped session → use `execute(stmt).scalars()`. Distinguish targeted tests from end-to-end hardware.
- No actual workplace deployment, real face-match evaluation, biometric encryption, liveness, overnight shifts, concurrency load tests or measured real Ollama generation. The new attendance/RAG work is a later extension.
