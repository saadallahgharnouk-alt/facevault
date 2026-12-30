# Dashboard HTTP API

All endpoints use same-origin Flask sessions except public health and the sign-in page. Fetch GET /login, retain the session cookie, then POST username, password and the hidden csrf value to /login. After the 303, fetch /capture for a fresh csrf value. Send it as a form field or X-CSRF-Token header on each POST. Cookies are HTTP-only and SameSite=Lax. POST /logout ends the session.

|Route|Who|Contract|
|---|---|---|
|GET /health|Public|Liveness only, returns status alive.|
|GET /api/attendance|Signed in|Optional date YYYY-MM-DD, period day/week/month and employee number. Returns start, end_exclusive, summary, up to 100 events and truncated. Employees can only read themselves.|
|POST /api/attendance|Signed in|Multipart kind check-in or check-out and photo. Returns 201 event on verification. Requires the optional vision runtime.|
|POST /api/chat|Signed in|JSON question of 1–500 characters, optional history of up to six user/assistant turns of up to 1,200 characters. Returns mode, answer, sources and optional generator. Only general chat uses history.|
|GET /api/reports|Signed in|Required start and end inclusive, 1–366 days. Same row scope as attendance. Optional format json or xlsx. No departments in the database.|
|POST /api/analytics|Admin|Multipart file, optional start, end and format json or xlsx. No import into SQLite. See [file contract](../skills/facevault-attendance/references/schema.md).|

GET / routes to /admin or /capture. Admins can enroll through /register and analyze images through /upload. /chat is the assistant view. The entire request is limited to 8 MiB, with a separate 4 MB file analysis limit. Excel downloads use the standard Open XML workbook MIME type.

For example, after signing in run this from the dashboard browser console.

```js
const res = await fetch("/api/reports?start=2026-12-01&end=2026-12-31")
console.log(await res.json())
```

A report includes scanned, outside_range, summary, departments, weekly, monthly and issues. Summary fields are days, complete, check_ins, check_outs, minutes and hours. Database report row numbers refer to day groups ordered by work date and employee number. No identifiers are returned by the report endpoints.

Handled API errors carry a JSON error string. Expect 400 for validation or missing CSRF, 401 for no session, 403 for scope violations, 409 for conflicting events, 413 for body size, 422 for image validation and 503 for unavailable dependencies. Correct input before retrying a write.
