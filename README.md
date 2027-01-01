# FaceVault 2.0

[![FaceVault CI](https://github.com/saadallahgharnouk-alt/facevault/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/saadallahgharnouk-alt/facevault/actions/workflows/ci.yml?query=branch%3Amain)

FaceVault checks attendance exports before anyone relies on them. It distinguishes missing punches, repeated data and contradictory records, calculates complete hours and produces a workbook with an audit trail. Use it as a local Python skill, an MCP tool server or a Flask dashboard. The skill needs no camera, account or database.

**Use fictional or authorized data only.** This is a review build. The dashboard is a development system with optional face matching. It is unsuitable for staff surveillance, payroll, disciplinary actions or employment decisions. [Read the security and licensing notes](docs/SECURITY.md) before distribution.

## See it running

![FaceVault attendance dashboard with daily check-in, check-out and late-arrival totals, a 14-day trend chart and a list of today's activity. The page is marked as including sample data.](docs/images/dashboard.webp)

The admin overview counts today's events and late arrivals and charts the last two weeks.

![FaceVault assistant answering a vacation question with a quote from leave.md, then reporting 13 attendance events for today from the attendance records.](docs/images/assistant.webp)

The assistant shows where each of these answers came from: a quoted policy file, then a database count. Neither one used a language model.

Both screenshots show the local app with the fictional people and events created by `seed-demo` and `seed-showcase`. [Run the dashboard](#run-the-dashboard) to get the same views. The dates and totals depend on the day you seed it.

## Try the December demo

Use Python 3.12 from the repository root. Create an environment with `python -m venv .venv`. Activate with `source .venv/bin/activate` on Unix or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m pip install -r skills/facevault-attendance/requirements.txt
python skills/facevault-attendance/scripts/attendance.py skills/facevault-attendance/examples/december.csv --start 2026-12-01 --end 2026-12-31 --output december.xlsx --output december.json --output december.csv
```

> Analyze December 2026, identify missing entries, summarize department attendance and generate a formatted Excel report.

The CLI validates the file, prints JSON and writes three new files. Existing files are protected, so use fresh output names for another run. The [fictional sample](skills/facevault-attendance/examples/december.csv) contains 11 rows, one in January. December has six retained employee days. Four complete pairs contribute 1,935 minutes.

|Department|Employee days|Complete pairs|Hours|
|---|---:|---:|---:|
|Design|2|2|15.75|
|Operations|4|2|16.50|
|Total|6|4|32.25|

Rows 4 and 8 lack a check-out and check-in respectively. Row 7 is a repeat. Row 9 has reversed times. Rows 10 and 11 disagree, so both are excluded. Verify these entries with the record owner. Missing punches cannot establish absence. The workbook charts complete pairs and includes weekly, monthly and quality sheets. [Review the rules](skills/facevault-attendance/references/schema.md).

## Choose an interface

|Interface|Start here|
|---|---|
|Agent skill|Install PyYAML, run `python package_skill.py` and extract `dist/facevault-attendance.zip` into a [client skill directory](docs/SKILL_INSTALLATION.md).|
|Local MCP|Install `requirements-mcp.txt` and configure approved directories in [Claude Code, Codex or Cursor](docs/MCP_SETUP.md).|
|Dashboard|Initialize a synthetic database below. Admins can upload a CSV or XLSX from the overview. [HTTP API](docs/API.md)|
|Policy evidence|Try “When should I request annual vacation?” in the dashboard. Use `python skills/facevault-attendance/scripts/policies.py hr_policies vacation` for local Markdown excerpts.|

## Run the dashboard

```sh
python -m pip install -r requirements.txt
python -m flask --app app_full seed-demo
python -m flask --app app_full seed-showcase
python app.py
```

Open [localhost](http://127.0.0.1:5000). Choose a fresh demo password at the prompt. Use demo-admin, demo-104 or demo-105. Initialization retains existing rows in instance/facevault_development_only.db. The optional showcase adds labelled fictional events without replacing existing people. An unset FACEVAULT_DEV_SECRET generates an ephemeral session key.

Offline policy retrieval and SQL counts work without a model key. General conversation requires an offline Ollama instance on loopback port 11434 and an installed model named by FACEVAULT_OLLAMA_MODEL. The default is qwen2.5:1.5b. FACEVAULT_GENERATOR defaults to extractive, with ollama available for quote selection. FACEVAULT_EMBEDDINGS defaults to offline. The optional minilm path requires the dependencies in requirements-rag-model.txt and a locally cached all-MiniLM-L6-v2 model.

Recognition is optional. For authorized development only, install requirements-vision.txt in a compatible environment with a native dlib toolchain. The default install and container omit these models. Enrollment stores a descriptor even though it discards the photo. Never use actual staff records for a demo.

## Docker

Copy .env.example to .env. Fill both blank variables with different random strings, for example by running `python -c "import secrets; print(secrets.token_hex(32))"` twice. Keep .env private.

```sh
docker compose up --build --wait
```

The non-root Gunicorn service binds the host loopback interface on port 5000. Compose seeds a named SQLite volume and checks /health. Stop with `docker compose down`. The volume persists. Container loopback cannot reach a host Ollama service by default.

## Architecture

```mermaid
flowchart LR
    Browser --> Flask[Flask and Jinja]
    Flask --> Scope[Scoped SQLAlchemy queries]
    Scope --> SQLite
    Scope --> Reports
    Flask --> Reports[Attendance services]
    CLI[Agent skill CLI] --> Reports
    MCP[Python MCP over stdio] --> Reports
    Reports --> Formats[JSON, CSV, OpenPyXL]
    Flask --> Chat[Saad assistant]
    Chat --> Scope
    Chat --> RAG[LangChain and local policy evidence]
    RAG --> Markdown
    MCP --> Markdown
    Flask --> Vision[Optional local face recognition]
```

[Architecture](docs/ARCHITECTURE.md) explains event projection, trust boundaries and the distinction between retrieved quotes and generated conversation. There is no schedule, shift inference, overtime calculation, biometric encryption, liveness detection or hosted multi-tenant MCP support.

## Development

```sh
python -m pip install -r requirements-test.txt ruff==0.17.8 mypy==2.5.0
python -m pytest --cov --cov-report=term-missing --cov-report=xml
python evaluate_policies.py
ruff check .
mypy skills/facevault-attendance/scripts --ignore-missing-imports
python package_skill.py
```

CI checks formatting, tests, coverage, dependencies, secrets, the seeded container and the extracted package. The native blank-image smoke test requires the optional recognition stack. The tag workflow creates artifacts only. See [contributing](CONTRIBUTING.md), [the audit and roadmap](docs/ROADMAP.md) and [known security limitations](docs/SECURITY.md). Older audit and learning documents describe earlier development snapshots.
