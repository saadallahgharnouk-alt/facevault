# Architecture and tradeoffs

The project is a server-rendered monolith with focused Python modules. Flask routes compose request, session, input validation and response. Vision decodes and matches. Attendance owns event rules and SQL scopes. ORM models own schema and JSON representation. Policy retrieval owns fictional documents and generator integration. Chat routing chooses a fixed SQL query or a policy question. There is no LLM-based tool selection. New extensions use the same process and UI as the existing framework.

```mermaid
flowchart TD
  Browser["Jinja pages + Fetch"] --> Flask["Flask routes and session"]
  Flask --> Vision["Pillow → dlib inference → NumPy L2"]
  Vision --> Flask
  Flask --> Attendance["Attendance service"]
  Attendance --> SQLite["Development SQLite"]
  Flask --> Router["Fixed chat router"]
  Router --> Attendance
  Router --> Policy["HR Markdown + chunking + cosine"]
  Policy --> Vector["LangChain in-memory store"]
  Policy --> Ollama["Optional local Ollama"]
```

```mermaid
sequenceDiagram
  participant U as Browser
  participant F as Flask
  participant V as Vision
  participant A as Attendance service
  participant S as SQLite
  U->>F: POST photo, kind and CSRF cookie/token
  F->>F: Validate session and fields
  F->>V: Decode and encode exactly one face
  F->>S: Read the role-scoped development gallery
  F->>V: Find nearest passing descriptor
  F->>A: Register event
  A->>S: Insert under database uniqueness rule
  S-->>A: Commit or constraint conflict
  F-->>U: 201 event or 409 conflict
```

**SOLID and patterns.** Modules mostly have one topic, although `create_app` still registers many views and makes a useful next split if scope grows. The app factory is an actual factory. Decorators add cross-cutting access checks. SQLAlchemy implements Unit of Work and identity map. `EXTRACT_FACES` swaps a dependency in tests, and policy selects known providers with a branch. There is little class hierarchy and no custom repository pattern. Avoid claiming all five SOLID properties.

**Performance.** Vision matching reads N references, loops over F probes and computes `O(FND)` work with D=128. A single L2 calculation allocates a matrix of reference differences. Decode memory scales with pixel count. Native model startup dominates the blank-image test. SQL indexed date/range lookups help, while aggregate scans and gallery loads can grow. Policy indexing computes embeddings once per process; an exact scan is `O(CD_text)` per query across C chunks. Real transformer and generation costs depend on token lengths, device and model. Cached index state is ephemeral and can rebuild on concurrent cold starts.

**Risk and scaling.** Typed SQL and role scopes separate employee records from model prompts. Images are discarded and the static allowlist serves known design assets. Face descriptors remain sensitive and unencrypted in development. Liveness, spoof defense, audit policy, anti-abuse, moderation, retention, account lifecycle and human fallback require work before a workplace rollout. SQLite serializes writes and its transactional uniqueness protects same-key duplicates. Queueing inference, shared encrypted storage and a managed relational DB become relevant with load. Development uses localhost, per-process signing secret unless configured, and a liveness probe. No managed deployments were validated.
