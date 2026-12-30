# Local MCP setup

Use Python 3.12 in a virtual environment at the checkout. Install `python -m pip install -r requirements-mcp.txt`. No dashboard, database, face models or API key are required. The [official Python SDK](https://py.sdk.modelcontextprotocol.io/run/) uses stdio by default.

Choose real absolute directories owned by the launching user. In these examples /fv is the checkout. Replace it everywhere. Create /private/out with restrictive permissions and put only approved source files in /private/data. For a smoke test copy skills/facevault-attendance/examples/december.csv into that directory. Set FACEVAULT_POLICIES only for a reviewed policy directory. Each variable grants access to the entire directory for that capability. Omit unneeded grants. Never point them at a home directory or a shared writable location.

## [Claude Code](https://code.claude.com/docs/en/mcp)

```sh
claude mcp add --transport stdio --env FACEVAULT_DATA=/private/data --env FACEVAULT_OUTPUT=/private/out --env FACEVAULT_POLICIES=/private/policies facevault -- /fv/.venv/bin/python /fv/facevault_mcp.py
```

## [Codex](https://developers.openai.com/codex/mcp/)

```sh
codex mcp add facevault --env FACEVAULT_DATA=/private/data --env FACEVAULT_OUTPUT=/private/out --env FACEVAULT_POLICIES=/private/policies -- /fv/.venv/bin/python /fv/facevault_mcp.py
```

## [Cursor](https://cursor.com/docs/context/mcp)

Add a local entry in .cursor/mcp.json. On Windows use paths such as C:/fv/.venv/Scripts/python.exe and C:/fv/facevault_mcp.py in any client.

```json
{
  "mcpServers": {
    "facevault": {
      "command": "/fv/.venv/bin/python",
      "args": ["/fv/facevault_mcp.py"],
      "env": {
        "FACEVAULT_DATA": "/private/data",
        "FACEVAULT_OUTPUT": "/private/out",
        "FACEVAULT_POLICIES": "/private/policies"
      }
    }
  }
}
```

## Tool contracts

Restart the client and inspect its tool list. Try “Use validate_attendance_data on december.csv. Then get_attendance_summary through 2026-12-31.” Use only a basename, never a full path. External agent hosts may send results to their own providers. Use synthetic files unless that processing is approved.

|Tool|Response|
|---|---|
|validate_attendance_data|scanned, total_findings and up to 250 findings, filename only|
|get_attendance_summary|summary counts, minutes and hours|
|get_department_statistics|groups by department|
|get_monthly_attendance|groups by YYYY-MM|
|find_missing_records|missing fields, up to 250 findings|
|detect_data_inconsistencies|other quality findings, up to 250|
|generate_excel_report|new randomized report basename in FACEVAULT_OUTPUT|
|search_hr_policies|question only, up to 500 characters, returns evidence with source, line and quote|

All attendance tools require filename. Except validation they accept optional inclusive start and end in YYYY-MM-DD. Grouped output stops above 250 groups. Check protocol isError and then the structured error field. Missing roots deny use. The host must restrict which users can launch the process and approve report writes. Never bridge this local server directly to HTTP or shared users. Connected deployments would require authenticated identities, independent per-user roots, authorization on every operation, rate limits and an audit policy.
