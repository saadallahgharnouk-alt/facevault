# FaceVault technical audit

**Scope.** Local repository snapshot, reviewed 26 November 2026. Repository references use path and line numbers from that snapshot. “Implemented” means code exists in the stated entry point. “Verified” means an isolated check ran successfully. “Partial” covers simulated or disconnected flows. “Broken” identifies a concrete contract or runtime failure. “Proposed” describes future design. These distinctions matter because the deployment files select different Flask apps.

## 1. What the project does

FaceVault is a prototype for enrolling people from photos, analyzing uploaded images, and previewing camera detections. The authenticated variants also provide administrator and employee views. The strongest interview framing is: “I audited a Flask face-recognition prototype with multiple execution paths. I can explain the real inference variant, where the browser contract fails, and what would make attendance reliable.”

| Capability | Evidence and status |
| --- | --- |
| Account login, session and role-specific routing | Implemented in `app.py:97–144` and `app_full.py:98–145`. Isolated login-page and anonymous-redirect checks passed. Credential validation and database-backed login were inspected statically. |
| Admin dashboard and user creation | Implemented in the authenticated variants. Real counts, user listing, recent attempt logs and an account-create form. Default app mixes counts with mock rates. Settings controls and user editing are partial. |
| Person enrollment and reference storage | Both authenticated variants contain a write path. The default stores a constant mock vector. The full variant computes a real encoding. The normal form is broken because the file key differs from every handler. |
| Still-image recognition | Real library inference in `app_full.py` and `app_original.py`. Fixed demo result in `app.py`. Random simulation in `app_production.py` and `test_app.py`. The shared upload result template fails with both response shapes. |
| Live camera detection | Browser preview and MediaPipe detection code in professional capture pages. Random fallback can show boxes. Admin snapshot action downloads locally. Static inspection only. |
| Recognition history | ORM writes and dashboard reads of **attempts**. The original app also updates `Person.last_seen` per passing template. |
| Attendance event, check-in/out, policy, duplicate suppression, timesheets or reporting | Absent from the application schema, routes and browser flow. The closest existing pieces are a recognition attempt and an original-variant last-seen mutation. |
| Chatbot, LLM, LangChain, document embeddings or RAG | Absent. Extension design in section 6 is proposed. |

### Runtime variants and repository map

| File or group | Responsibility and wiring |
| --- | --- |
| `app.py` | Documented local entry point (README.md:50–55) and Procfile WSGI target. Flask-Login, roles, admin UI, demo upload, mock enrollment and hybrid stats. |
| `app_full.py` | Alternate authenticated variant with real still-image recognition at `process_face_recognition` (358), real enrollment (307–336), aggregate recognition stats (427–429). No checked-in deployment manifest selects it. |
| `app_original.py` | Earlier standalone real-recognition app. Defines its own three models (40–83), no login, matches every passing template and updates last seen (113–149). Own DB initialization (410). |
| `app_production.py` | Render and Vercel target. Loads dotenv, binds a separate SQLAlchemy instance, and attempts to import three nonexistent module-level utilities (50–57). The catch supplies reduced models and simulated recognition (59–114). |
| `test_app.py` | Standalone simulated Flask app (10–29, 79–278), with a separate configured SQLite filename. Contains routes and models, zero discovered test functions/classes. |
| `models.py` | Shared authenticated ORM. `User`, `Person`, `FaceEncoding`, `RecognitionLog`, `SystemSettings`, initialization and cleanup functions. |
| `models_original.py` | Standalone earlier ORM module with four models and settings/cleanup. Omits `User` and actor/creator relationships. The checked-in `app_original.py` defines its own models instead. |
| `utils.py` | Standalone image checking/storage, Pillow enhancement, OpenCV scoring, comparison/quality helpers, name/input validation, file maintenance and timing/system metrics. No effective Flask route integration. `psutil` is imported optionally at 434 and is absent from the manifests. |
| `templates/login.html`, `admin_dashboard.html`, `employee_capture.html`, `capture.html`, `error.html` | Login, admin list/settings/logs, employee camera, admin/legacy camera, and error views. Professional base is `layout.html`. |
| `templates/index.html`, `upload.html`, `register.html`, `layout_gaming.html` | Public-style landing/dashboard view in legacy variants, shared upload and enrollment views, and their gaming theme base. |
| `templates/index_gaming.html`, `upload_gaming.html`, `register_gaming.html`, `capture_gaming.html` | Additional gaming pages. Checked-in routes choose the unsuffixed variants. Gaming capture uses randomized detection (414–441). |
| `templates/index_premium.html`, `upload_premium.html`, `layout_premium.html` | Alternate dashboard/upload/base. Premium dashboard has a stats fetch (368). No checked-in route selects the premium pages. |
| `static/images/*`, `static/*.png`, `static/uploads/.gitkeep` | Static artwork and upload-directory placeholder. The application joins relative paths under `static/uploads` for saved images. |
| `requirements.txt`, `requirements_full.txt`, `requirements_simple.txt` | First two pin the same direct packages. Simple drops `face-recognition` and still includes OpenCV, Pillow and NumPy. |
| `Procfile`, `render.yaml`, `vercel.json`, `runtime.txt` | Manifest wiring differs by host. Runtime declaration is Python 3.11.0. |
| `README.md`, `INSTALLATION_GUIDE.md`, `DEPLOYMENT_GUIDE.md` | Usage and deployment intentions. README recognition, batch analysis, and security claims require comparison with the routes. Guides document manual initialization and possible databases. |
| `.env.example`, `.gitignore`, local `.env`, `instance/*.db`, `app.log`, `__pycache__/` | Example config names and ignore patterns reviewed. Sensitive runtime contents, database rows and binary cache contents were excluded. Snapshot provides no usable Git metadata for history or tracked-status verification. |

**Stack.** Server-rendered Python 3 Flask monolith. Flask 2.3.3 handles HTTP and Jinja2 rendering. Flask-Login 0.6.3 handles session identity, Werkzeug 2.3.7 password hashing and filename normalization, Flask-CORS 4.0.0 cross-origin headers, Flask-SQLAlchemy 3.0.5 / SQLAlchemy ORM database queries, and SQLite by default. The manifests pin psycopg2-binary 2.9.7 for a possible PostgreSQL connection, python-dotenv 1.0.0, and Gunicorn 21.2.0. Vision dependencies are face-recognition 1.3.0, transitively dlib and its model data, Pillow 10.0.1, NumPy 1.24.3 and opencv-python-headless 4.8.1.78. Browser stack is Jinja-rendered HTML, CSS, vanilla JavaScript, Tailwind CDN, Lucide icons, Google Fonts, FileReader, Fetch, Canvas and MediaDevices. Two camera pages load MediaPipe Face Detection 0.4 from a CDN. No React, Next.js, Node build, client router or SPA state layer is wired. See `requirements.txt:1–13`, `templates/layout.html:9–17` and `templates/capture.html:207–259`.

**Architecture.** Flask route functions act as controllers, ORM classes hold persistence and query logic, Jinja templates are server-rendered views. This is MVC-like organization inside a monolith. Browser camera detection is a client-side branch. The Flask variants are separate alternative applications with duplicated code and shared templates. No app factory, Blueprint split, job queue, service boundary, or database migration project appears in the snapshot.

## 2. Execution and data flow

### Startup and access

1. `app.py:13–50` imports model definitions, constructs Flask, loads class config, binds SQLAlchemy, adds CORS and Flask-Login, registers the user loader, and ensures the upload directory exists. `app_full.py:14–51` does the same with an additional `face_recognition` import at 6.
2. Direct execution calls `init_db()` and then Flask's development server on all interfaces, port 5000, debug enabled (`app.py:391–401`, `app_full.py:456–466`). The initializer creates mapped tables in an app context, then seeds settings and default accounts. WSGI imports register routes without invoking that initializer. The production variant calls `load_dotenv()` on import and initializes its fallback tables only when its explicit initializer runs (`app_production.py:12,297–306`).
3. `login()` reads form fields, looks up `User` by username, checks the Werkzeug hash and active flag, calls `login_user` with optional remember-me, updates `last_login`, commits and redirects according to `is_admin()`. On later requests, Flask-Login uses the session/remember identity and the registered `load_user` to load the row. Protected routes redirect anonymous requests to login. Admin authorization adds a separate role check (`app.py:35–43,68–76,97–138`).

### Enrollment

1. The browser form sends multipart HTML form data. `register.html:22–87` names the image `photo` and sends `name`, `email`, `department` and `role`. `app.py:282–294` and `app_full.py:283–295` expect the image as `file` and read `name` and optional `details`. Earlier/test/production handlers expect `image`. The normal form therefore fails before file saving across all variants. Department and role fields on that form have no persistence mapping there.
2. Assuming a valid request matches the selected handler, the authenticated apps save under `static/uploads` using a sanitized UUID-prefixed filename. Default `register()` creates a `Person` linked to the admin creator and a primary mock `FaceEncoding` with constant quality (`app.py:300–320`). Full `register()` decodes the image to RGB, computes encodings, removes the saved file and redirects if there are zero faces, warns but still enrolls the first encoding if several are present, then assigns quality 1.0 and writes both rows (`app_full.py:301–336`).
3. `flush()` sends the pending Person INSERT inside the transaction and provides its generated ID. `commit()` persists the Person and FaceEncoding database changes. The image is written outside that transaction. `User` is a login account and `Person` is the photographic subject. `Person.created_by` links to the staff account that enrolled the subject. There is no login-account-to-subject mapping.

### Upload, attempts and display

1. `upload.html:22–51` uses multipart field `file`, which matches the upload handlers. JavaScript intercepts the submit, builds `FormData` and POSTs; the UI uses a timer-driven progress bar (`upload.html:405–452`).
2. Admin `app.py:232–268` validates the extension, saves the uploaded file and builds a fixed result with a fabricated bounding box and score. The separately selected `app_full.py:233–269` runs the real matcher. That matcher decodes the file to an RGB NumPy image, obtains boxes and 128-value encodings, loads the stored gallery, evaluates each probe face, and returns a dict containing `faces`, `total_faces` and `image_path`; each face has `name`, percentage-shaped `confidence`, and a `location` dict with top/right/bottom/left (`app_full.py:358–413`).
3. `log_recognition_attempt` builds a `RecognitionLog` using result JSON, timing, path, request IP, User-Agent, detected/matched counts and current actor ID. It commits before rendering. Admin `GET /admin` fetches the newest ten rows sorted by timestamp and Jinja renders activity (`app.py:78–94,141–170`, `templates/admin_dashboard.html:157–185`).
4. The shared results template compares `results.faces_found > 0` and reads `filename`, `face_locations`, `matches`, `unknown_faces` and fractional scores. The new variants send a different dict, the old variants pass a list plus separate `image_url` and `faces_detected`. This comparison raises Jinja `UndefinedError` with both shapes. The route catches the render error and redirects after the log commit. A refresh or a retry can see a changed attempt count even though the result screen failed. Separately the JS reloads on HTTP success without using the returned HTML body, discarding POST-rendered results even with a repaired schema (`upload.html:127–247,429–452`).
5. Original `find_matching_faces` loads the gallery per detected face, returns all passing templates sorted by descending score, and commits `last_seen` per matching template. Original logs use a list and do not record the authenticated actor. Production/test instead create simulated results and reduced-schema attempts (`app_original.py:113–167,235–263`, `app_production.py:97–114,159–176`, `test_app.py:121–155`).

### Browser camera and attendance gap

`GET /employee` and non-admin `GET /capture` render a JavaScript camera page. `getUserMedia` supplies a video stream. The page attaches it to a video element, schedules frames for MediaPipe, and maps detections to a canvas and list. It performs no server request with camera frames and has no attendance action. In admin `capture.html:453–474`, a frame is drawn into an offscreen canvas and downloaded as a PNG using `toBlob` and an object URL. This produces a browser download. The actual server trace terminates at a recognition attempt or an original-variant last-seen update. No personnel attendance event is registered, queried or rendered.

## 3. Recognition and AI from first principles

| Stage | What the checked-in code delegates or implements |
| --- | --- |
| Decode | `face_recognition.load_image_file` uses Pillow to decode and convert to RGB, returning a NumPy array of shape roughly `height × width × 3`. Full/original routes do not call OpenCV, apply explicit resize/contrast adjustment, or normalize EXIF orientation. Full upload passes detected boxes into the encodings call, avoiding a second round of detection. Original upload and both real enrollment paths let `face_encodings` find locations internally. |
| Detection | Default server detector is dlib's frontal HOG pipeline: gradients summarize edges; a linear classifier scans windows across an image pyramid for face-like regions. Default upsampling is one. This stage says where a face appears. The alternative CNN detector is exposed by the dependency but these calls choose HOG explicitly or by default. |
| Landmarks/alignment | `face_encodings` defaults to the small pretrained dlib five-point landmark predictor and one jitter. Landmarks locate stable geometry around eyes and nose. dlib aligns the detected region into a standardized face chip, then computes the descriptor. The routes expose no landmark data and call neither the larger 68-point predictor explicitly nor a landmarks endpoint. |
| Embedding | The pretrained dlib ResNet-style metric-learning model `dlib_face_recognition_resnet_model_v1` maps the aligned face to a 128-dimensional descriptor. A vector captures comparison features. It is not a name, password hash or probability. The repository stores a vector and person association per enrollment. It does not train, fine-tune or update model weights. |
| Matching | `face_distance` calculates Euclidean L2 distance, `sqrt(sum((known[i] - probe[i])²))`. `compare_faces` applies `distance <= tolerance`. With lower distance, the library considers the vectors more similar. The actual tolerance is the Flask config constant 0.6 in `app_full.py:27` and `app_original.py:24`. The dashboard setting is a distinct value. |
| Identity policy | Full chooses the global minimum if any template passes, else returns the literal sentinel `Unknown` and score 0. No detection yields an empty list, a separate case. Original returns every template passing the cutoff and a list item with `error` and zero score if none pass. `round((1-distance)*100, 2)` is a display heuristic and requires validation before anyone interprets it as certainty. A stored name equal to the full sentinel can confuse statistics (`app_full.py:79–94,380–407`). |
| OpenCV and alternate preprocessing | Unwired `FaceRecognitionUtils.enhance_image_quality` opens with Pillow, converts to RGB, raises contrast (1.2) and sharpness (1.1), then returns a NumPy array. `calculate_face_quality` extracts the box crop, converts RGB to gray via OpenCV, and combines Laplacian variance (0.3 weight), brightness near mid-gray (0.2), intensity standard deviation (0.2), and capped face size (0.3). It returns 0.5 on exceptions. `extract_face_encodings` combines HOG boxes, vectors and scores. `compare_faces_advanced` repeats distance computation and reports match/distance/heuristic scores. These functions are defined in `utils.py:85–268`. The active real matching paths use their own code. |
| Browser detection | MediaPipe's pretrained BlazeFace-based detector returns boxes, six keypoints and detection scores. Professional capture pages configure short range and minimum detection score 0.5. Those scores concern the presence of a face. There is no browser identity gallery. The fallback simulates detections (`templates/employee_capture.html:235–283,436–528`, `templates/capture.html:249–297,477–570`). |

Library references for the HOG detector, pose/encoding defaults, metric network and browser detector. [dlib detector example](https://dlib.net/face_detector.py.html), [face_recognition API source](https://face-recognition.readthedocs.io/en/latest/_modules/face_recognition/api.html), [dlib recognition model example](https://dlib.net/dnn_face_recognition_ex.cpp.html), [MediaPipe Face Detection](https://chuoling.github.io/mediapipe/solutions/face_detection.html).

**Duplicate prevention.** The authenticated schema has a unique person name (`models.py:81`), an enrollment constraint that can also reject unrelated people with equal names. Original/production/test check for an existing name on creation. None links identical portraits across accounts or prevents repeat recognition attempts. There is no attendance uniqueness constraint, cooldown, event identity or idempotency key. Overwriting `last_seen` loses prior events and cannot implement this policy.

```python
# Condensed from app_full.py:362-406. gallery and probe are in memory.
locations = face_recognition.face_locations(image)
probes = face_recognition.face_encodings(image, locations)
matches = face_recognition.compare_faces(gallery, probe, tolerance=0.6)
if any(matches):
    distances = face_recognition.face_distance(gallery, probe)
    best = distances.argmin()
    if matches[best]:
        score = round((1 - distances[best]) * 100, 2)
```

## 4. Backend contracts and storage

### Endpoint summary

`app.py` and `app_full.py` expose the same 13 declared application routes. Numbers in the Handler column refer to the decorator or function in each file. Flask also normally supplies HEAD for GET routes, automatic OPTIONS and the framework static route. API auth failures redirect to HTML login, so a Fetch caller that follows redirects may receive HTTP 200 with login HTML.

| Method / path | Access | Request and response | Handler in app.py / app_full.py |
| --- | --- | --- | --- |
| GET / | Signed in | 302 to admin or employee view by role. | 216 / 217 |
| GET /dashboard | Signed in | Same role-based redirect. | 224 / 225 |
| GET, POST /login | Public | GET renders HTML. Form POST accepts `username`, `password` and optional `remember-me`. Success redirects by role and records the last login. Missing/invalid credentials render the login page with a flash. An already signed-in user redirects. | 97 / 98 |
| GET /logout | Signed in | Clears Flask-Login state, flashes, redirects to login. State change on a GET. | 133 / 134 |
| GET /admin | Admin | HTML dashboard with user/person/attempt counts, success display, all users, settings and ten latest logs. Default success is hard-coded, full success is aggregate. | 141 / 142 |
| POST /admin/create_user | Admin | JSON object with `username`, `email`, `password`, `role`. Creates an account with a hash. Returns `{success, message}` JSON. Duplicate, missing-field and caught exceptions normally use HTTP 200 alongside `success: false`. | 172 / 173 |
| GET /employee | Signed in | Admin redirects to admin view. Other authenticated roles receive employee camera HTML. | 208 / 209 |
| GET, POST /upload | Admin | GET renders form. Multipart POST expects `file`. Intended POST response is HTML with results. Validation errors and caught processing/render failures flash and redirect. Default builds fixed result, full calls real inference. | 232 / 233 |
| GET, POST /register | Admin | GET renders form. Multipart POST expects `name`, optional `details`, `file`. Success flashes and redirects to register. The browser actually submits `photo`. | 277 / 278 |
| GET /capture | Signed in | Admin camera or employee camera HTML depending on role. | 334 / 350 |
| GET /api/people | Admin | JSON array of `id, name, details, created_at, last_seen, face_count, created_by`. ISO timestamp strings or null. Creator is represented by username or null. No pagination. | 343 / 416 |
| GET /api/stats | Admin | JSON keys `total_attempts`, `successful_recognitions`, `success_rate`, `avg_processing_time`, `total_faces_detected`, `total_faces_recognized`, `recognition_rate`. Only attempt count is dynamic in default. Full computes count/average/sums and ratios from logs. | 351 / 424 |
| GET /health | Public | JSON `{status, timestamp}`. Returns a fixed healthy state and naive UTC ISO timestamp. | 366 / 431 |
| GET /static/<path> | Public by default | Flask file serving, including existing images under the uploads subdirectory when addressable. | Flask instance setup at 16 / 17 |

| Legacy route | `app_original.py` / `app_production.py` / `test_app.py` | Contract differences |
| --- | --- | --- |
| GET / | 190 / 117 / 79 | Public rendered `index.html` with stats and recent logs as context. The gaming index uses decorative counters and does not bind those values. |
| GET, POST /upload | 216 / 138 / 100 | Public. Multipart `file`. POST sends a list with separate `image_url` and face count to shared template. Matching is real/all passing in original, random in production and test. |
| GET, POST /register | 280 / 185 / 164 | Public. Multipart `name`, optional `details` and `image`. Original stores first real encoding. Others create only a Person DB row and save the photo to disk. |
| GET /capture | 363 / 231 / 210 | Public HTML for the professional capture page. |
| GET /api/people | 368 / 236 / 215 | Public list with ID, name, details, created and last-seen times. Caught query errors return JSON 500. |
| GET /api/stats | 378 / 246 / 225 | Public JSON `person_count, total_recognitions, successful_recognitions, success_rate`. Original counts non-null result fields as successful, so unknown-only attempts can count. Simulation variants derive count with `max(0, total - 2)`. |
| GET /health | 400 / 266 / 245 | Public JSON status/time/version. Production adds `face_recognition_available`, which stays false through the checked-in import path. |

### ORM model and queries

| Model | Schema and relationship | Query and lifecycle details |
| --- | --- | --- |
| `User` (`models.py:9–74`) | Integer PK, unique username/email, password hash, role, activity, creation and last-login fields. Role defaults to employee. User role and identities indexed. | `filter_by(username=...).first()` for login. Duplicate username/email checks for account create. Password hash generated and checked through Werkzeug. `to_dict` excludes hash. Default accounts are created by role existence checks. |
| `Person` (`models.py:76–121`) | Integer PK, unique name, details text, created time, nullable last seen and optional creator User FK. Creator and related faces are ORM relationships. Indexes include name, last seen and creator. | `query.all()` for people list. `to_dict` uses related faces and creator. Unrouted `search_by_name` uses case-insensitive `ilike('%...%')`. |
| `FaceEncoding` (`models.py:123–168`) | Integer PK, required Person FK, `PickleType` descriptor, image path, created time, primary flag and quality float. Backref has delete-orphan cascade at ORM level. Indexes on FK, created time and primary. No DB constraint on vector size or number of primary faces. | Full matcher queries all encodings, regardless of primary/quality. `get_primary_faces` and `get_by_person` exist as helpers. `to_dict` omits the vector. File lifecycle is separate from ORM cascade. |
| `RecognitionLog` (`models.py:170–257`) | Integer PK, image path, UTC timestamp, JSON results, IP, User-Agent, processing seconds, detected and recognized counts, optional actor User FK. Timestamp, IP, detected count and user indexed. | Latest rows via descending timestamp and limit. Date-range helper uses inclusive endpoints. `get_statistics` runs five aggregate queries: total, count of attempts with matched faces, average time, and two sums. Successful attempt rate and per-face match rate are distinct. |
| `SystemSettings` (`models.py:259–324`) | Integer PK, unique key, text value/description and timestamps. | `get_setting` reads one key with fallback. `set_setting` inserts or updates then commits. Seeding iterates keys and commits missing settings via helper. Controls in the admin view have no persistence request, and configuration values in the matcher remain separate. |

CRUD surfaces are limited. The authenticated variants create accounts, people, encodings and attempt logs, read accounts/people/settings and stats, and update last-login. The original updates last-seen. Settings writes and cleanup deletion exist as helpers, with no public UI or scheduled invocation found. No API for editing/deleting users or people, browsing individual logs, revoking enrollment, or attendance CRUD. Session commit paths can fail after a file is saved. The shared log helper catches errors without explicit rollback, and authenticated enrollment/user-create catch paths also lack one. Flask-SQLAlchemy removes the scoped session on app-context teardown, but an in-request failed SQLAlchemy session still requires rollback before reuse. No application-written raw SQL was found in the Python routes. SQLite engines are selected via SQLAlchemy. Default relative SQLite locations resolve under Flask's instance folder. Production rewrites a legacy `postgres://` scheme before binding (`app_production.py:18–37`). Source configuration support does not verify any live database connection.

**Validation and error behavior.** The authenticated paths use a 16 MB HTTP body limit, filename extension allowlist (PNG/JPG/JPEG/GIF/WebP), `secure_filename` and UUID prefix. The 16 MB limit includes multipart overhead. These controls leave media bytes, decoded dimensions, type consistency, string lengths, whitespace-only names and quality largely unchecked. Full vision decoding may reject invalid bytes later. `create_user` checks that keys exist and queries for collisions, while accepting the supplied role and relying on the frontend for email/form constraints. Invalid JSON or wrong types can be caught as a generic failure response. ORM uniqueness protects applicable fields across races, but the response does not classify integrity failures reliably. Several original error flashes include exception text (`app_original.py:265–271,346–353`). Both auth variants render HTML 404/500 with rollback in the 500 handler, and redirect after flash for 413 if the exception reaches that handler (`app.py:371–388`, `app_full.py:437–453`). Legacy original and production have HTML 413; test only customizes 404/500. Broad catches in some POSTs can intercept the 413. Full inference catches processing exceptions and returns empty faces with an error field. Upload uses the empty list to display “No faces detected,” losing the distinction between ordinary absence and a failed detector or gallery query.

**Key Python structures.** The app uses sets for extension membership, dicts for config/results/JSON, lists of encodings and names in aligned order, tuples for boxes, NumPy arrays for images and 128-value descriptors, Flask context-local proxies for request and user, decorators for route and authorization concerns, and ORM objects plus a scoped Unit of Work for staged changes. `FaceEncoding.query.all()` materializes rows in Python before matching. JSON logs and pickled descriptors have different serialization/security properties.

## 5. Frontend behavior and connection points

- **Login and layout.** `login.html:183–243` is a normal form with a remember control and client-side UI affordances. Professional `layout.html:311–326,389–410,441–525` and the gaming base provide Jinja navigation, flashed messages, inline scripts, loading overlays and shared styling. The main layout shows upload/register links even to employee users who lack access. No shared browser state store exists. The server owns account/session state, while local JavaScript values track UI state.
- **Admin.** `admin_dashboard.html:72–85,104–124,157–185` loops over users/recent logs and displays status; tolerance/API/logging controls are presentational. `editUser` is a placeholder (251). `createUserForm` captures input using FormData, turns pairs into an object, POSTs JSON and parses `response.json()` (257–286). It alerts and reloads on success. If the API redirects to HTML after session expiry, the JSON parse rejects. No edit/delete flow exists.
- **Enroll/upload.** `register.html:202–323` manages drag-and-drop, a FileReader preview, and loading before form submission. `register.html:162` expects a success context the routes never pass. `upload.html:325–452` handles drag-and-drop, preview, client-side size/type checks, timer-based loading and Fetch. The UI uses browser alerts for request errors, and route errors often use flashed messages and redirects. Both forms have contract defects described in section 2.
- **Capture.** `employee_capture.html:194–283,353–482,638–653` and `capture.html:207–297,368–521,679–695` keep stream, detector state, timers, camera controls and overlay state in vanilla JavaScript. MediaDevices APIs need an appropriate browser context and permission. Init/camera errors are handled locally, and site exit stops tracks. The update list can show randomized scores, even though MediaPipe boxes and their detector scores are available separately (`employee_capture.html:283–345,590–613`, `capture.html:297–360,631–654`). Client timing should not be read as attendance telemetry. Async `setInterval` can queue another inference before the previous promise resolves. Canvas coordinates can require correction if CSS crop/aspect differs from video geometry.
- **Alternate themes.** Public-style `index.html` animates decorative counters (`277–352`). Premium dashboard consumes stats fetched from `/api/stats`, and the premium upload markup expects the earlier list-shaped context. These templates are unselected. Mobile layout and browser permissions/CDN behavior remain untested.

## 6. Future RAG without rewriting the app

**Current state.** Search across Python variants, templates, manifests and dependency lists found no LLM client, chat route/page, LangChain dependency, document loaders, chunking/index job, text embedding model, vector database or retrieval pipeline. A face vector stored in a relational row is a biometric descriptor. Its similarity operation says nothing about HR document meaning.

| Question | Structured attendance read, proposed | HR policy retrieval, proposed |
| --- | --- | --- |
| Example | “Which check-ins for my account occurred last week?” | “How do I correct a missed check-in?” |
| System of record | Future AttendanceEvent rows with an authorized subject ID, timestamp and event type. Use scoped parameterized filters, indexed ranges and deterministic counts. | Versioned policy documents split into chunks. Embed the query, retrieve relevant authorized chunks using semantic similarity/metadata and cite the source passages. |
| Semantics | IDs, joins, date range and exact answers. Define policy timezone and daylight-saving behavior. | Approximate relevance and natural language. Retrieve supporting policy text before generating an answer, and show insufficient evidence when appropriate. |
| Current gap | `RecognitionLog` has attempts and actor ID, with no authentic attendance events. Keep tool unavailable until the schema, identity and permission model exist. | No approved document corpus, indexing service or permission-aware retrieval exists. |

A future Flask Blueprint can provide a chat page and authenticated chat endpoint using the existing session. Keep two server-side services: a typed, allowlisted attendance query interface with row-level authorization, and a read-only, permission-filtered retriever for approved HR documents. Index documents separately from request handling, with source IDs, versions and access metadata. A model can synthesize a response with citations after retrieval. LangChain could orchestrate retriever and model calls, with authorization imposed in Python before facts reach the model. Treat returned documents as untrusted data, apply access rules before retrieval or generation, and limit tool inputs/outputs. Exclude raw camera images, face vectors, and unnecessary identifiers from prompts, logs and embeddings. Evaluate retrieval recall, citation correctness, unsupported responses, cross-user access and deterministic SQL results. A React or Next.js UI could later consume stable JSON contracts. The current Flask/Jinja frontend is enough to introduce a chat UI and exercise the boundaries.

## 7. Engineering quality and readiness

Let `P` be decoded pixels, `F` detected/probe faces, `N` stored face encodings, `D = 128` descriptor width, `K` passing templates per probe, and `L` recognition attempts.

| Area | Complexity and practical behavior |
| --- | --- |
| Decode and detection | RGB decode uses `O(P)` output memory. HOG scans windows over a pyramid, so the compute cost depends on scale count and upsampling as well as pixels. A larger image increases memory and detection cost even before inference. Encoding invokes the fixed-size face network once per detected face. Threshold matching does not limit detector or encoder work. |
| Full gallery matching | Loads `N` blobs once per request with at least one probe. Distance per probe is `O(ND)` time plus vectorization temporaries and outputs. Successful probes compute distances twice, once inside `compare_faces` and again for the minimum. Total matching `O(FND)` time, approximately `O(ND + FD + P)` working space excluding library internals, image-size variations and ORM overhead. Lazy `face.person` can issue extra queries per distinct Person. |
| Original matcher | Reloads the gallery inside each probe loop, compares each entry in Python, commits once per passing entry, and sorts `K` matches per probe. Matching work is `O(FND + F K log K)` using a worst-case per-probe `K`, plus redundant ORM loads, I/O and up to `F K` commits. Results can accumulate `O(F K)` entries. |
| People and stats | People list materializes the full collection, then accesses face and creator relationships with potential N+1 queries. Counts/averages/sums can scan many of `L` rows. Timestamp index helps newest-N and range queries. Whole-table aggregates, one-row-per-upload growth and file retention remain scalability constraints. |
| Browser and deployment | Client MediaPipe, base64 previews and canvas copies consume browser resources. Server matching is synchronous on a worker. Slow decodes, native inference, concurrent uploads and broad scans reduce throughput. SQLite serializes writers, and worker-local disk complicates replicas and restarts. |

### Findings and next engineering decisions

| Priority | Finding | Remediation to discuss in the interview |
| --- | --- | --- |
| Critical for attendance correctness | No attendance domain model or subject link. No liveness/replay protection. Original can mark multiple different people as last seen from one probe. A face called `Unknown` can collide with the sentinel. | Decide event types, subject/account mapping and business timezone. Persist typed match status and stable subject identity. Adopt an explicit human-review or fallback flow for low-quality/ambiguous evidence, and add assessed spoof/replay safeguards before using the system for employment outcomes. |
| Critical for identity/privacy | Original and production expose people and registration/upload routes publicly. Images are saved under Flask static with guess-resistant filenames only. Retained JSON, biometrics, image paths, actor and IP are sensitive. No repository evidence of at-rest biometric encryption, automatic retention or deletion. | Restrict old entry points, put media in private storage, authorize each read and document purpose, retention and deletion. Use data minimization and scoped access. Keep credentials out of source/config artifacts and audit how legal/organizational consent and human review would be handled before rollout. |
| High for account security | Fallback signing secret and seeded accounts with source-defined credentials. Broad CORS, missing explicit CSRF controls, logout mutation on GET, no rate limiting or app-level secure-cookie overrides. Role creation accepts arbitrary input. | Require a deployment secret, remove automatic demo credentials for shared environments, scope browser origins and harden cookie/session policy, use CSRF protection where cookie authentication applies, enforce server-side role validation and login throttling. |
| High for functioning UI | `photo/file/image` registration mismatch, upload result DTO/template mismatch, Fetch discards results, dashboard success metrics can be mock or count simulated/failed attempts. | Choose one backend entry point and define form fields, result schema, format and HTTP codes. Add contract tests for success, unknown, zero faces, malformed input and access control. Define metrics using genuine attempts with explicit status/version. |
| High for coherent persistence | Files are outside DB transactions. Some caught errors leave stale images or no immediate database rollback. `PickleType` reconstructs Python objects from persisted blobs, which requires trusted database integrity and complicates migration. | Validate before permanent storage, use structured fixed-length numeric serialization, design cleanup/compensation and version embeddings and model provenance. Do not carry existing mock descriptors into a real gallery without a migration decision. |
| High for deployment | Render/Vercel target a fallback-only API. Procfile selects the mock auth app. WSGI omits table creation. Production/original share a default SQLite basename with differing tables, and app/full share an authenticated DB that can contain mock and real vectors. | Select canonical production wiring, migrate schema explicitly, validate environment and dependencies, and run smoke/readiness checks with disposable fixtures. Set shared/private media storage and a database appropriate to expected write load. |
| Medium for model reliability | First face enrollment after warning, unrestricted gallery quality, fixed tolerance, no cache/evaluation/calibration, brittle and misleading score. Corporate conditions and demographic groups can have different false-match and false-reject rates. | Require exactly one quality-checked face at enrollment, reject ambiguous closest candidates, calibrate on representative authorized data, record model/version thresholds, monitor behavior and preserve a non-biometric fallback. Avoid claiming benchmark accuracy as project accuracy. |
| Medium for performance | Gallery scans, repeat normative calculations, lazy rows and repeated commits dominate as data grows. Native model loads and RAM per worker matter. | Measure first. Reuse one distance vector, eager-load only needed metadata, use a versioned cache/invalidation strategy if needed, paginate results and use bounded workers. Large galleries may warrant an evaluated vector index as a separate change. |

For future duplicate handling, use a unique constraint or idempotency key scoped to the **chosen business rule**, such as one check-in per person per schedule date only if that policy is intended. Write atomically and return the existing event on a retry. A “SELECT then INSERT” precheck alone races. Distinguish repeated camera frames, transport retries, two devices and legitimate check-out events. Keep a timestamp history and link each event to an authorized subject. The report proposes this design only.

**SOLID and patterns.** Responsibility is partially separated into Flask, SQLAlchemy and Jinja, but routes still combine validation, storage, inference, ORM writes and rendering. The same logic is copied between variants, so changes have to be applied in several places. SQLAlchemy provides an identity map and Unit of Work. Flask route/guard decorators wrap callable behavior, and template inheritance composes shared layout. A replaceable recognition interface or injected repository is absent. Full and production use incompatible contracts, so variants are not substitutable implementations of one interface. Utility classes group functions with static methods. This repository does not demonstrate enough interface structure or subtype polymorphism to credit interface segregation, Liskov substitution, Strategy, or Factory patterns.

**Deployment.** `Procfile:1` targets `app:app`. `render.yaml:4–15` installs the full `requirements.txt` yet launches `app_production:app`. `vercel.json:4–18` routes all paths to the production module. Production imports `allowed_file`, `save_uploaded_file` and `recognize_faces_in_image` from `utils.py` as module-level functions, but the first two are class methods and the third does not exist there. Import failure triggers the random adapter and reduced models. If the imports were merely renamed, the separate SQLAlchemy registries would still need reconciliation because the imported models belong to `models.db` and the app binds its own `db`. The production configuration reads `DATABASE_URL` and adjusts a legacy PostgreSQL scheme. The authenticated and original modules read env configuration without explicit `load_dotenv` at import, so WSGI cannot rely on those files loading dotenv. The Flask CLI may have its own environment-loading behavior. `create_all()` creates missing tables, never migrates existing columns. Hosting files describe deployment intent only. The audit made no platform or live readiness check. `/health` asserts liveness and skips DB, file-storage and model-runtime readiness. Mutable serverless file storage and the native dlib dependency are packaging and durability risks.

## 8. BCG X interview practice

### Fundamentals

1. **What can you honestly demonstrate today?** Role-based Flask views, browser detection code and separate real still-image matching code. The local default simulates recognition, and the shared forms block a complete enrollment-to-display flow. (`app.py:232–332`, `app_full.py:358–413`)
2. **Where does a browser request enter your code?** Flask maps an HTTP method and URL to a decorated handler. The handler reads inputs, calls models or helpers, then renders HTML, redirects, or returns JSON. (`app.py:97–138,343–369`)
3. **Which frontend framework do you use?** Jinja generates HTML on the server. Tailwind, CSS and vanilla JavaScript handle the UI. React and Next.js are interview topics that are outside this codebase. (`templates/layout.html:9–17`)
4. **What is the distinction between User and Person?** User authenticates. Person represents the face subject. The creator foreign key records who enrolled that subject. (`models.py:9–20,76–88`)
5. **What makes a recognition log different from an attendance event?** The log describes an inference attempt with results and actor metadata. Attendance needs a verified subject, event type and policy-scoped timestamp or shift, which are absent. (`models.py:170–194`)
6. **Why have SQLite and SQLAlchemy together?** SQLite is the underlying database, while SQLAlchemy lets Python map models, define relationships, stage transactions and produce queries. (`app.py:19–31`, `models.py:7–28`)

### Implementation details

7. **How does login persist between requests?** `login_user` stores identity in the Flask-Login session and can set remember-me state. The user loader resolves it into a row for later requests. (`app.py:34–43,105–119`)
8. **What happens if an employee calls the admin API?** Authentication passes but `admin_required` checks `is_admin` and redirects to login; for an existing employee session, login itself redirects to the employee route. (`app.py:68–76,97–103,343–354`)
9. **Why does real enrollment fail from the page before the model runs?** The input is named `photo`, while the full handler requires `file`. Routes in the legacy variants require `image`. (`templates/register.html:87`, `app_full.py:290–295`, `app_original.py:299–305`)
10. **Why use `db.session.flush()` before creating a face row?** The Person insert produces the PK needed for `person_id` within the current transaction. The eventual commit persists both. (`app_full.py:323–336`)
11. **What HTTP status does duplicate account creation return?** The handler builds a failure JSON payload without an explicit error status, so Flask sends 200. (`app.py:183–205`)
12. **How is a recognition attempt written and read?** The helper builds a log from result fields, path, caller metadata and timing and commits. Admin reads the latest ten sorted by timestamp. (`app_full.py:79–95,164–170,256–269`)
13. **Why is nothing displayed after upload?** Backend data lacks the template's numeric `faces_found`, causing a render error. Even with corrected rendering, the Fetch handler ignores the response HTML and reloads. (`templates/upload.html:146,429–452`)
14. **Why can an attempt exist even when the browser shows failure?** Saving and the log commit precede Jinja rendering. A later render error cannot roll back the committed row. (`app_full.py:250–274`)

### Architectural decisions

15. **Which module do you get on Render, and why does that matter?** Render starts `app_production:app`. Its utility import fails with the current source, so it uses reduced models and randomized demo results. (`render.yaml:6–7`, `app_production.py:50–114`)
16. **How would you describe the design without overstating it?** A server-rendered monolith with MVC-like routes, models and views. Multiple entry points duplicate code; there is no service mesh or dependency-injected recognizer. (`app.py:13–50`, `models.py:7–20`)
17. **What does `create_all()` do under Gunicorn?** Nothing by itself. The call sits inside explicit initialization, which direct execution calls under the main guard. A WSGI import skips it. (`app.py:390–401`)
18. **How would you add React or Next.js without rewriting recognition?** Stabilize versioned JSON contracts and keep server authorization and inference in Flask. Port one view at a time. The response mismatch in `upload.html:146` demonstrates the need for an explicit contract.
19. **How are settings connected to recognition?** The admin route reads settings rows and the UI renders controls, but the full matcher uses its own Flask config tolerance. No browser save request is wired. (`app_full.py:27,156–162,382`, `templates/admin_dashboard.html:104–124`)
20. **Where would RAG fit?** Add authenticated chat to Flask with a scoped structured-data tool and a permission-filtered document retriever. The current requirements provide no LangChain or LLM SDK, and `RecognitionLog` is insufficient for attendance answers. (`requirements.txt:1–13`, `models.py:170–194`)
21. **Why keep SQL and document retrieval separate?** Exact subject/date filters and aggregates belong in SQL once events exist. A vector retriever finds passages by semantic similarity and yields evidence for policy answers. The current vector column stores facial descriptors. (`models.py:123–133`)

### AI and computer vision

22. **What is detection versus recognition here?** Detection returns boxes. Recognition encodes detected faces and compares them with stored references. The browser only implements detection. (`app_full.py:358–407`, `templates/employee_capture.html:235–283`)
23. **Which detector runs in the full server app?** `face_locations` defaults to dlib's frontal HOG detector. The repo uses neither the dependency's optional CNN detector nor OpenCV for active matching. (`app_full.py:362–364`, `utils.py:193`)
24. **What do landmarks contribute?** The library's default five-point predictor locates geometry used to align the face before the network maps it to a descriptor. The application asks for descriptors rather than manually calculating landmarks. (`app_full.py:364`)
25. **What is a 128-dimensional embedding?** One descriptor with 128 numeric features in learned metric space. The model can produce one per detected face and the database stores one per enrollment reference. (`app_full.py:308–330`, `models.py:129`)
26. **Do you train or fine-tune a model?** No. Enrollment stores an inference result. dlib uses pretrained weights, and the default app fabricates a vector. (`app_full.py:307–336`, `app.py:311–318`)
27. **How does the matching cutoff work?** L2 distance at or below 0.6 passes. Full takes the closest passing vector and then assigns its name. (`app_full.py:27,380–407`)
28. **Is the displayed score a probability?** No. Full converts `1-distance` to a percentage-shaped number. It is a heuristic with no calibration in the repo. (`app_full.py:388–400`)
29. **Where does OpenCV actually appear?** The isolated quality helper computes grayscale and Laplacian variance. Routes call face_recognition directly. (`utils.py:119–169`, `app_full.py:362–364`)
30. **How do no face and unknown face differ?** No face yields no encodings. A detected face with no passing reference gets an Unknown item. Processing failure can currently look like no face to the route. (`app_full.py:366–374,380–413`)

### Security and scalability

31. **What sensitive data crosses persistence boundaries?** Photos go to disk; descriptor objects, identities and attempt metadata go into DB rows. Logs include IP, User-Agent, path, actor and potentially matched names. (`app_full.py:79–94,301–336`, `models.py:123–194`)
32. **What do UUID and `secure_filename` protect?** They reduce collisions and normalize filename syntax. Access control, valid image content, retention and privacy need independent controls. (`app.py:58–66,249–253`)
33. **Does Flask-Login protect the uploaded originals?** The role decorators apply to feature routes. Flask static serves existing files under `static/uploads` separately. (`app.py:16,23,232–235`)
34. **What is the complexity of matching?** `O(FND)` with `F` probes, `N` references, `D=128`. Full can recompute distances for a passing probe and load related Person rows lazily. (`app_full.py:375–389`)
35. **How would you prevent duplicate attendance in two concurrent requests?** Define event identity first and enforce it in the DB with a unique constraint or idempotency key. Use one atomic transaction and handle its conflict. Current attempt logger always adds a row. (`app_full.py:79–95`)

### Challenging senior-engineer follow-ups

36. **If two candidates both pass and are nearly tied, what happens?** Full uses `argmin` and has no ambiguity margin or deliberate tie rule. Original updates last-seen for both passing entries. A real attendance system should route near ties through policy or review. (`app_full.py:382–393`, `app_original.py:119–148`)
37. **How would you prove a face pipeline change improved the system?** Separate detection recall, false match/reject rates, confusion by conditions, end-to-end latency and operational failures. Use approved representative evaluation data and calibrate the threshold, since the repo's displayed score is a distance transform. (`app_full.py:382–400`)
38. **What could happen when switching a previously run default app to the full variant?** They share the default database filename and encoding column. Constant demo vectors may be read beside real ones. Plan provenance-aware migration or re-enrollment and validate formats before enabling matching. (`app.py:21,311–320`, `app_full.py:22,375–393`)
39. **What happens when the decoded gallery contains mixed-length encodings or a missing related person?** Batch comparison or name lookup can raise. The broad catch returns an empty result with an error. Validate galleries and separate infrastructure errors from no faces. (`app_full.py:375–413`)
40. **What would you test first after unifying the entry points?** Anonymous/role responses, enrollment field contracts and zero/one/multiple-face cases, upload schema and display, atomic retry behavior using disposable fixtures, and deployed health with DB/model readiness. Existing `test_app.py` is a simulation server. (`test_app.py:79–278`)

### Ten code sections to reproduce or modify independently

| # | Section | Practice target |
| --- | --- | --- |
| 1 | `app.py:13–50,391–401` | Recreate app/extension initialization and explain direct, Flask CLI and WSGI execution. |
| 2 | `app.py:34–43,68–76,97–138` | Explain the request lifecycle of login, session user loading, role checking and logout. |
| 3 | `app.py:172–205` and `templates/admin_dashboard.html:257–286` | Map JSON from form to handler, validate role and set meaningful HTTP response behavior. |
| 4 | `templates/register.html:22–87,238–312` and `app_full.py:281–346` | Align fields and write an exactly-one-face, transaction-aware enrollment flow on paper. |
| 5 | `app_full.py:236–274` and `templates/upload.html:127–247,429–452` | Choose one canonical response shape and trace from multipart request to visible result. |
| 6 | `app_full.py:358–413` | Implement a synthetic nearest-neighbor exercise with a cutoff, explicit unknown and single distance calculation. |
| 7 | `app_full.py:79–95` and `models.py:170–254` | Build one attempt entry, query latest records, and compute attempt/face rates with correct denominators. |
| 8 | `models.py:9–168` | Draw User–Person–FaceEncoding relationships and explain the transaction, lazy loading and subject mapping gap. |
| 9 | `templates/employee_capture.html:194–283,353–482` and `templates/capture.html:453–474` | Explain the MediaStream, detector callback, overlay, and difference between a local Blob and a network upload. |
| 10 | `app_production.py:18–114,297–306` and `render.yaml:6–7` | Debug the import fallback and express startup/readiness requirements for the canonical deployment. |

## 9. Verification record

| Evidence | What was checked | Boundary |
| --- | --- | --- |
| Python static parse | All eight root Python files parsed. Declared routes per app were 13, 13, 7, 7 and 7 for default, full, original, production and test. No test functions/classes in snapshot. | No application started. No import of `test_app.py`, pytest writes, model seeding or migrations. |
| Installed runtime | Windows Python 3.10.11 could import face-recognition 1.3.0 and dlib 19.22.99. Flask 2.3.3, Flask-SQLAlchemy 3.0.5, NumPy 1.26.4 and Jinja2 3.1.6 reported. | This is an existing runtime, with Python and NumPy differing from the declared runtime/pin. The native library emitted a `pkg_resources` deprecation warning. Clean dependency install and deployment remain unverified. |
| Real library, synthetic inputs | A blank RGB array produced zero face boxes and encodings. Synthetic arrays verified Euclidean distance, inclusive tolerance at 0.6, rejection at 0.59 and empty-gallery behavior. | No human images/encodings, actual-match model evaluation or production data. |
| Isolated Flask smoke | `app.py` and `app_full.py` executed in memory with DB binding and directory creation omitted and synthetic config values. Test client confirmed health JSON, login template HTTP 200 and anonymous redirects from root, capture and people API. | Database-backed login, authenticated requests, writes, and HTTP traffic to a running server were outside these checks. |
| Matcher orchestration | Full function used fake gallery rows and fake detection/encoding, with actual library distance. Checked nearest passing candidate, unknown face and JSON serialization. | Detection and enrollment of a real face remain static/unmeasured. |
| Template result contract | All 17 Jinja templates parsed. Shared upload template rendered with no results, then raised `UndefinedError` on `faces_found` when tested with either the actual dict shape or the legacy list shape. Registration form field names confirmed from source. | No browser navigation, webcam permissions, CDN loads or Fetch results were exercised. |
| Sensitive artifacts | Filenames and ignore rules only for local environment/log/database/cache artifacts. No production endpoints, stored images, account rows or serialized face vectors were opened. | Actual on-disk schema revision, data provenance, data volume and deployed behavior remain unknown. |

No files were changed by the checks. No dependencies installed. Only the two requested Markdown reports were created.
