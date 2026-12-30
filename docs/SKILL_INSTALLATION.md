# Install or build the portable skill

The archive contains one facevault-attendance folder. Extract it under the appropriate project directory. Ensure SKILL.md is exactly one level below the skills directory.

|Client|Project destination|
|---|---|
|[Claude Code](https://code.claude.com/docs/en/skills)|.claude/skills/facevault-attendance/|
|[Codex](https://developers.openai.com/codex/skills/)|.agents/skills/facevault-attendance/|
|[Cursor](https://cursor.com/docs/context/skills)|.cursor/skills/facevault-attendance/|

Use a trusted local checkout. For example, from the repository root with an active Python 3.12 virtual environment run the following for Codex.

```sh
python -m pip install PyYAML -r skills/facevault-attendance/requirements.txt
python package_skill.py
python -m zipfile -e dist/facevault-attendance.zip .agents/skills
python .agents/skills/facevault-attendance/scripts/attendance.py .agents/skills/facevault-attendance/examples/december.csv --end 2026-12-31
```

If installing an existing ZIP, extract it to the destination parent first and install the extracted requirements.txt in your isolated interpreter. Point the agent at this interpreter and reload its skills. Avoid overwriting an existing installation with local edits. Review the script before granting execution access. Analyses need no hosted account, MCP connection or Flask dependencies.

Try “Use facevault-attendance to analyze December 2026 in the fictional december.csv and make an Excel report in a fresh file.” For policies try “Look up vacation in the approved handbook directory. Cite the filename and line or say you lack evidence.”

## Packaging and Agensi

[Agent Skills](https://agentskills.io/specification) defines the required name and description. [Agensi packaging](https://www.agensi.io/docs/packaging) permits a wrapper folder. This text-only ZIP includes one SKILL.md, ten allowlisted files, no links or bundled dependencies and two individually runnable scripts. The builder normalizes timestamps and ordering, checks references and Python syntax and enforces a conservative 5 MB ceiling. The scripts require no neighboring data at runtime. Supply explicit user inputs. Excel support requires the Python packages in requirements.txt in the execution environment.

The package is a candidate for manual review. Neither Agensi ingestion and execution nor interactive discovery in each client has been verified. Read [what sellers can offer](https://www.agensi.io/docs/what-you-can-sell) and clear [ownership](SECURITY.md) before submitting. There is no automatic publication or marketplace API integration.
