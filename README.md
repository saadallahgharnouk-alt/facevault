# FaceVault development prototype

FaceVault is a Flask attendance workspace with a local conversational assistant and fictional HR policies. It uses real pretrained face inference in the canonical application. Attendance records and assistant features are extensions added after the original project. Run the prototype locally with fictional data.

## Windows PowerShell setup

Open PowerShell in the extracted project root. Use 64-bit Python 3.10 or 3.11. The development runtime used Python 3.10.11. Installing dlib from source may need CMake and Visual Studio Build Tools with Desktop development with C++. The original audit runtime already had a working native dlib install.

```powershell
python -m venv .venv
$env:PIP_USER = 'false'
$env:FLASK_SKIP_DOTENV = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
.\.venv\Scripts\python.exe -m pip install -r requirements-dev-project.txt
.\.venv\Scripts\python.exe -m flask --app app_full seed-demo
.\.venv\Scripts\python.exe -m flask --app app_full seed-showcase
.\.venv\Scripts\python.exe app_full.py
```

If a known-working environment already has native dlib, you can instead run the commands with that environment's Python after installing the default LangChain and timezone dependencies. The fresh-venv installation path itself was not verified here.

Visit `http://127.0.0.1:5000`. The seed asks for a demo-only password at the terminal and creates `demo-admin`, `demo-104` and `demo-105`. It writes only `instance/facevault_development_only.db`, has no face references, and skips seeding when accounts already exist. Sign in as the administrator to see fictional history. The employee accounts can see only their own events. Use images you have permission to process and the dedicated development database if you elect to demonstrate enrollment. Use synthetic test cases for a successful match without processing real personnel data. Photo bytes are discarded after analysis. Enrollment retains the descriptor in the development database.

### Try the demo

- Admin dashboard shows today and this month's totals plus a switchable 7- or 14-day chart. The optional seed-showcase command adds labeled fictional attendance for 12 demo employees and keeps existing records.
- Select **Assistant** in the navigation or **Open chatbot** on the dashboard. Try ?Hello,? then ask “How many check-ins did employee 104 record this month?”, “Who checked in late today?”, “What is the company policy regarding lateness?” or “How many attendance events were registered last week?”
- One check-in and one check-out are allowed per employee per Casablanca work date. Check-in comes first. A check-in **after** 09:00 is late. Check-out across midnight is outside the business rule.
- `POST /api/attendance` accepts multipart `photo`, `kind` and CSRF. `GET /api/attendance` accepts `period=day|week|month`, ISO `date` and optional `employee`. `POST /api/chat` accepts JSON `{"question": "..."}` with optional bounded general conversation history and `X-CSRF-Token`. Authenticated page views expose the token in their forms. See [backend guide](LEARNING/02_BACKEND_AND_API.md).

### Test

```powershell
$env:FLASK_SKIP_DOTENV = '1'
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
.\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider --durations=8
```

The default test suite needs no model download and never uses the development file or old databases. Policy extraction uses true LangChain chunking and vector search with the offline term-count embedding. The generation contract is checked with a synthetic model response. Separate optional model checks are described in [progress](PROGRESS.md).

### Optional MiniLM embeddings and Ollama

General chat uses the configured local Ollama model, with `qwen2.5:1.5b` as the default model name. Start Ollama and make that model available for greetings and other general questions. HR policy answers default to local cosine retrieval and paragraph extraction, independently of general chat. The direct local launcher starts loading the MiniLM policy index in the background when MiniLM is enabled. For learned embeddings, choose MiniLM as an optional installation. This may install Torch and other CPU libraries. Reuse an existing compatible environment and cached public checkpoint when practical. Only warm the public cache if you want to use this feature.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-rag-model.txt
$env:HF_HOME = Join-Path (Get-Location) '.facevault-models'
$env:HF_HUB_DISABLE_IMPLICIT_TOKEN = '1'
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:USE_TF = '0'
$env:USE_TORCH = '1'
# Optional one-time cache warmup. Skip when the model is already cached.
.\.venv\Scripts\python.exe -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2', device='cpu', token=False)"
$env:HF_HUB_OFFLINE = '1'
$env:FACEVAULT_EMBEDDINGS = 'minilm'
.\.venv\Scripts\python.exe app_full.py
```

Optional generation uses an Ollama server on this machine. In a new PowerShell window, inspect `ollama list` if the command is available and choose a small already-installed model. Run `ollama serve` only if it is installed and the server is not already running. No paid API is needed. In the app shell set:

```powershell
$env:FACEVAULT_GENERATOR = 'ollama'
$env:FACEVAULT_OLLAMA_MODEL = '<exact-name-from-ollama-list>'
.\.venv\Scripts\python.exe app_full.py
```

The app sends the question and fictional policy passages to a fixed loopback endpoint at port 11434. It returns an exact quote with a checked source or abstains. With `FACEVAULT_GENERATOR=extractive`, HR evidence extraction and scoped attendance queries can answer without calling the generator. Ordinary conversation still uses Ollama. Unset optional environment flags to return to the defaults. No tracing service is needed. [LangChain Hugging Face integration](https://docs.langchain.com/oss/python/integrations/embeddings/sentence_transformers), [Ollama chat API](https://docs.ollama.com/api/chat).

## Scope and limitations

- **Original** had several Flask variants and existing visual assets, real face inference in alternate code, a simulated default, mismatched UI contracts, and a recognition-attempt schema.
- **Repaired** canonical `app_full.py` uses matching multipart contracts, parameter validation, restricted static assets, server-rendered results, real inference, and safe error paths. Compatibility modules route to the same application.
- **New** fictional identity mapping, exact attendance queries/history and conflict handling, role dashboard, separate policy retrieval, optional model integration, and an educational test suite.
- **Verified** in-memory integration, synthetic matcher, native blank-image detection, seeded attendance, policy retrieval and evidence gate. **Unverified** webcam/hardware UI, real-person matching accuracy, actual Ollama generation, clean venv setup, production and multi-user performance.
- No liveness or spoof defense, overnight shift support, automatic migrations, biometric encryption or formal lifecycle/compliance features. The Flask development server is local only. Historical deployment configuration does not imply deployment readiness. The app has not been published or deployed.

Study using [start here](LEARNING/00_START_HERE.md), the [interview cheatsheet](INTERVIEW_CHEATSHEET.md), and [tutor context](CHATGPT_CONTEXT.md). The [original audit](PROJECT_AUDIT.md) remains historical. The ignored local source backup contains original code/config examples only. Keep it local.
