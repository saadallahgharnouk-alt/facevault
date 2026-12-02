# Backend and API

Flask receives an HTTP request and maps a path/method to a view. GET retrieves a representation. POST submits work that can mutate state. Resource-oriented routes here include `GET /api/attendance` (read) and `POST /api/attendance` (create). The HTML form routes use redirects after enrollment and login so reloading does not resubmit the form. `POST /upload` renders analysis directly. Reloading that response can repeat an analysis.

| Route | Input | Output or status |
| --- | --- | --- |
| GET/POST /login | GET none. POST username, password, CSRF form token | HTML, 303 on login, 401 wrong account credentials |
| POST /logout | CSRF form token | 303 to login |
| GET /, /admin, /capture, /chat | Session | Role redirect, dashboard, attendance and chat panels |
| GET/POST /register | Admin session. Multipart `photo`, employee number and optional new account fields | Form, 303 on commit, validation error HTML |
| GET/POST /upload | Admin session and multipart `photo` | Form or server-rendered analysis |
| GET /api/attendance | `period`, optional ISO `date` and `employee` | Dates, list of events, explicit truncation and SQL totals |
| POST /api/attendance | Multipart `kind`, `photo` and CSRF token | 201 event, 409 duplicate/order, 422 invalid image or no verified face |
| POST /api/chat | JSON `question` and `X-CSRF-Token` | 200 typed response, 400 invalid input, 401/403 authorization, 503 unavailable local provider |
| GET /health | None | Liveness JSON |

JSON describes structured data as text using `Content-Type: application/json`. A multipart form pairs named fields with a byte stream and filename. `request.files["photo"]` carries a file; `request.form` carries text. User-controlled filename and browser `accept` are cosmetic. Pillow decides the decoded type and size, and Flask bounds the total body. JSON validates that the body is an object and that the question has a bounded length.

`create_app` registers Flask-Login user loading. The signed session stores account identity. Password hashes remain in SQLite. A CSRF token generated on GET and checked on POST limits cross-site submission with authenticated cookies. Authentication proves the account session. Authorization separately checks the role, scope or recognized subject. API responses use 401 for no session and 403 for insufficient access, while anonymous page requests redirect. This is same-origin Fetch with relative URLs. The legacy app used broad CORS; this app does not enable it. CORS controls browser response access across origins and cannot replace account authorization or CSRF.

Trace a capture: `facevault_dev.js` creates `FormData`, sends it to `api_attendance`, which validates CSRF and session, calls `image_faces` and `closest_face` over the authorized gallery, then calls `record_attendance`. Flask encodes the returned event to JSON. `jsonResponse` checks the status and the UI updates only after success. Expected domain failures have their own status. SQL errors use rollback and an opaque 503. The app deliberately returns no raw database exception to clients.
