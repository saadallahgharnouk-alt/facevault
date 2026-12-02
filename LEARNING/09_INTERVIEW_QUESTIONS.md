# 80 FaceVault interview questions and answers

Answer aloud first. Use the cited modules and functions to support your explanation.

## Beginner

1. **What is FaceVault today?** A local Flask project that analyzes photos and can write attendance events after a match. It also answers fictional policy questions and scoped attendance questions. The genuine attendance and chat features were added after the original audit.
2. **Where does the app start?** `app_full.py` constructs `app = create_app()`. Its main guard launches localhost. `app.py` is a compatibility launcher.
3. **What is a Python module?** A file with a namespace. `app_full` imports `closest_face` from `facevault_vision`.
4. **What is a route?** A path and HTTP method bound to a handler. `api_attendance` handles GET and POST for the attendance resource.
5. **What is a type hint?** A contract for readers and checkers. `closest_face` hints at a tuple or None. Runtime checks separately validate numeric shape.
6. **Why use a list?** The matcher keeps references in order so each distance maps back to the corresponding employee.
7. **Why use a set?** `KINDS` constrains valid enum-like strings. A set also deduplicates repeated employee IDs in a question.
8. **Where are dictionaries useful?** API result keys map to structured fields. `attendance_summary` includes zero-valued defaults so clients see the same schema for empty periods.
9. **Where are tuples useful?** `period_bounds` returns a start and exclusive end. Vision couples each descriptor with its box.
10. **What is a class?** A definition of state and behavior. `Account` defines mapped columns and methods that hash and check passwords.
11. **What is a decorator?** A callable that wraps or registers a function. `@login_required` rejects an unauthenticated request before its view runs.
12. **Why catch exceptions?** Classify expected failures. `VisionError` becomes 422. SQL errors roll back and get an opaque 503.
13. **What is JSON?** A text format for structured values. Chat sends a question object, while file uploads use multipart fields.
14. **What is Jinja?** A server-side template engine. `dev_admin.html` turns attendance rows and totals into HTML.
15. **Does the project use React or Next.js?** No. Flask serves templates and vanilla JS. A future React page could call the same API.
16. **What does login prove?** The session identifies one account. Role and object-level authorization remain separate checks.
17. **What is the difference between an employee and an account?** An employee is a subject. An account stores credentials and role. Employee-role accounts have a unique FK to a subject.
18. **Where are passwords stored?** SQLite stores Werkzeug hashes. The seed CLI asks for a fictional password and does not ship defaults.
19. **How do recognition attempts differ from check-ins?** Attempt rows hold analysis counts and an actor. Event rows record a subject, kind and work date under attendance rules.
20. **Where do tests write?** Per-fixture in-memory SQLite. Test image stubs use fictional descriptors, and native dlib receives a blank synthetic image.

## Intermediate

21. **Trace check-in.** Browser multipart → session and CSRF → one face → role-scoped L2 match → event transaction → 201 JSON. Read `app_full.api_attendance`.
22. **Why is the file field named photo?** `image_faces` reads `request.files.get("photo")`. The shared key fixes the previous form/handler mismatch.
23. **Why check decoded format and dimensions?** The filename is client-controlled. Pillow checks the actual image format, while Flask bounds request bytes and the code bounds decoded pixels.
24. **What do 401 and 403 mean here?** 401 means no valid session for an API. 403 means a signed-in actor lacks privileges or requested object scope.
25. **Why use 303 after enrollment?** It directs the next navigation to GET so refresh does not repeat the original POST.
26. **What does CSRF protect?** The server checks a token bound to the signed session before a POST. This limits cross-site submissions that rely on cookies being attached automatically.
27. **Where did CORS go?** The new browser calls a same-origin Flask API and needs no CORS headers. CORS would remain separate from session and role checks if the UI moved to a different origin.
28. **Why check response.ok?** Fetch resolves for HTTP non-success. The JS helper reads the JSON and tells the UI which statuses are errors.
29. **How do you render model text safely in the chat?** `textContent` makes text nodes and avoids interpreting generated HTML.
30. **How does the optional camera post a photo?** `getUserMedia` → video → canvas → JPEG Blob → FormData. File input is the alternative. Hardware behavior is unverified.
31. **What key protects attendance uniqueness?** `(employee_number, work_date, kind)`. One employee can record one event of each kind per date.
32. **What does a foreign key do?** It prevents an event from referring to an absent employee. The canonical SQLite engine enables FK enforcement on connect.
33. **How do flush and commit differ?** Flush emits SQL inside the transaction. Commit finalizes it and makes the changes visible to other transactions.
34. **Why roll back after IntegrityError?** SQLAlchemy marks the failed transaction unusable. Rollback lets the service check whether the event key already exists and return 409.
35. **What sequence does check-out require?** `record_attendance` finds a check-in for the same employee and local date before trying the insert.
36. **Which timezone defines today?** `Africa/Casablanca`. Work date and lateness use local time. The serialized event instant is UTC.
37. **What counts as late?** A check-in strictly after 09:00 local time. Check-out never sets late.
38. **How do you query a month?** Use first of month inclusive and first of next month exclusive. SQL filters dates ahead of aggregation.
39. **How do you handle a duplicate account?** Unique username in SQLite backs `register`. IntegrityError rolls back and returns 409.
40. **Why is employee number an ID?** Names may change or repeat. A stable key links an account, the gallery and attendance history.

## Advanced

41. **Where is OpenCV used?** Legacy `utils.py` uses it for grayscale and Laplacian variance. The active vision module uses Pillow, NumPy and the pretrained dlib stack.
42. **How does HOG help detect faces?** Gradients summarize edge directions. dlib scores windows with a linear classifier across scales.
43. **What are landmarks?** Stable geometric points used to align the face. The library's default five-point model predicts them without manual coordinate calculation.
44. **What is a 128-dimensional face descriptor?** One learned vector used for metric comparison. It is sensitive biometric data.
45. **What is L2 distance?** The square root of summed squared component differences. NumPy reduces rows with `axis=1` in `closest_face`.
46. **What happens at exactly 0.6?** The match passes because the comparison uses `<=`. Lower threshold generally rejects more candidate pairs.
47. **What is the difference between no face, unknown and invalid?** No face means zero detections, unknown means a probe without a passing descriptor, and invalid means the image can't be accepted or decoded.
48. **Does enrollment train the model?** It computes and stores a new descriptor. dlib weights remain fixed.
49. **Why align a face?** An aligned crop makes positions and scale comparable before encoding. It reduces some geometric variation.
50. **What does broadcasting do?** Subtracting a length-128 probe from an N-by-128 matrix compares it against every row.
51. **What is the gallery time complexity?** `O(FND)` matching for F probes, N references and D dimensions. Model inference adds separate cost.
52. **What is memory complexity?** Gallery data and distance intermediates scale as `O(ND)`. Image decode uses memory proportional to pixels.
53. **What does a transformer do?** Layers apply attention and other learned operations to contextualize token positions. A generative decoder can use this to predict the next token.
54. **What is a token and a context window?** A token is one discrete unit of model input/output. Context window limits how many units a call can process.
55. **How do AI, ML and deep learning relate?** AI is broad. ML fits behavior from data. Deep learning uses multilayer neural models.
56. **Pretraining versus fine-tuning?** Pretraining learns general representations. Fine-tuning updates weights for narrower behavior. Indexing documents leaves weights alone.
57. **Embedding model versus generative model?** The embedding model produces comparison vectors. A generator predicts text. MiniLM and Ollama serve these separate roles.
58. **What is RAG?** Retrieve evidence and provide it to a generator when answering. The default app has an extractive evidence mode, with generation configured separately.
59. **What is a hallucination?** A fluent claim without adequate evidence. An exact quote gate rejects fabricated or unattributed text for this endpoint.
60. **What does temperature zero guarantee?** Lower sampling variability is the goal. Factual correctness and reproducibility across architectures still need measurement.

## Challenging

61. **How are policy documents indexed?** `build_index` loads fictional Markdown, creates LangChain Docs and metadata, splits into chunks, then embeds into an in-memory vector store.
62. **Why use overlap?** Preserve text across a boundary. Overlap increases storage/work and can duplicate top results.
63. **Why keep an offline baseline?** A normalized term-count model is interpretable and runs without weights. Cached MiniLM provides learned semantics when configured.
64. **How do cosine and L2 relate?** For unit vectors, squared L2 equals two minus twice cosine. The face and document spaces still use separate embeddings and settings.
65. **What happens with an all-zero query vector?** `retrieve` returns zero candidates before cosine. The library can reject NaN from division by a zero norm.
66. **How are sources attributed?** Returned metadata comes from the selected chunk. The generator must reference an index the server supplied.
67. **Can exact quoting guarantee a good response?** Topic filtering narrows the evidence and a JSON Schema enforces field names and types. The exact-quote check proves provenance of a selected substring. Relevance, omissions and interpretation still require evaluation.
68. **How did you check prompt injection resistance?** Tests feed injection-like text and forged generator responses. They verify the gate, not real-model behavior on adversarial inputs.
69. **Can the LLM run a database query?** No. Python routes supported shapes to fixed ORM statements. The loopback generator receives only a policy prompt and no callable tools.
70. **Why not count with vector similarity?** Ranking is approximate and gives incomplete result sets. SQL applies exact date/identity predicates then aggregates.
71. **How do you isolate retrieval evaluation?** Assert top-ranked sources on fixed fictional questions independently of the generator. Test quote validation using a synthetic callable.
72. **What if two face candidates tie?** The sorted gallery makes the first minimum deterministic. An ambiguity threshold needs separate evaluation and could reject near ties.
73. **What does the biometric prototype lack?** Liveness, replay defense, real-world accuracy/fairness validation, encryption, retention and appeal processes.
74. **What if two devices submit simultaneously?** SQLite protects the key even if both pass preliminary checks. The losing insert may get a constraint violation or storage contention. Load was outside testing.
75. **How are overnight shifts handled?** One local date per event means an overnight checkout can't use yesterday's check-in. A shift identity and new policy would be needed.
76. **What compatibility problem did you find?** Some scoped sessions lack `.scalars()`. `db.session.execute(stmt).scalars()` works with the tested ORM and is covered by routes.
77. **What if the model is absent?** Model mode reports unavailable through the API. Offline extraction and SQL queries remain usable when selected.
78. **Which patterns actually apply?** Flask app factory, decorators, SQLAlchemy Unit of Work, scoped session and a test injection seam. A generalized repository/Strategy hierarchy is absent.
79. **What would you scale first?** Measure image processing and SQLite contention first. Move to bounded workers or a managed database only if workload calls for them.
80. **What changed after the original project?** The audit exposed contract failures and no attendance or RAG. The extension repaired the canonical path and added those modules. No deployment or real employee evaluation was performed.
