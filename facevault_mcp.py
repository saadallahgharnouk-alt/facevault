"""Local stdio only. The launching operator provisions separate capability roots."""

import os
import re
from pathlib import Path
from uuid import uuid4

from mcp.server import MCPServer
from pydantic import BaseModel, Field

from facevault_services import attendance, policies

server = MCPServer("FaceVault")


class Counts(BaseModel):
    days: int
    complete: int
    check_ins: int
    check_outs: int
    minutes: int
    hours: float


class Finding(BaseModel):
    row: int
    code: str


class Evidence(BaseModel):
    source: str
    line: int
    quote: str


class Result(BaseModel):
    error: str | None = None
    scanned: int | None = None
    outside_range: int | None = None
    summary: Counts | None = None
    groups: dict[str, Counts] | None = None
    findings: list[Finding] | None = None
    total_findings: int | None = None
    report: str | None = None
    evidence: list[Evidence] | None = None


def root(key: str) -> Path:
    folder = Path(os.environ.get("FACEVAULT_" + key, ""))
    if not folder.is_absolute() or not folder.is_dir() or folder.resolve() != folder:
        raise ValueError("Unavailable directory")
    return folder


def dataset(filename: str, start: str | None, end: str | None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _.-]{0,110}\.(csv|xlsx)", filename, re.IGNORECASE):
        raise ValueError("Invalid input")
    base = root("DATA")
    path = base / filename
    if path.resolve().parent != base or path.is_symlink() or path.stat().st_nlink != 1:
        raise ValueError("Denied")
    return attendance.load(path, start, end)


def counts(value) -> Counts:
    return Counts.model_validate(value, from_attributes=True)


def analyze(filename: str, view: str, start: str | None = None, end: str | None = None) -> Result:
    try:
        data = dataset(filename, start, end)
        result = Result(scanned=data.scanned, outside_range=data.outside_range)
        if view == "summary":
            result.summary = counts(data.summary)
        elif view in {"departments", "monthly"}:
            groups = getattr(data, view)
            if len(groups) > 250:
                return Result(error="Too many groups. Narrow the date range.")
            result.groups = {key: counts(val) for key, val in groups.items()}
        elif view == "xlsx":
            folder = root("OUTPUT")
            name = f"attendance-{uuid4().hex}.xlsx"
            attendance.export(data, folder / name)
            result.report = name
        else:
            issues = [
                i
                for i in data.issues
                if view == "validate" or i.code.startswith("missing_") == (view == "missing")
            ]
            result.total_findings = len(issues)
            result.findings = [Finding(row=i.row, code=i.code) for i in issues[:250]]
        return result
    except attendance.InvalidData as exc:
        return Result(error=str(exc))
    except (OSError, ValueError, RuntimeError):
        return Result(error="File unavailable or access denied.")


@server.tool()
def validate_attendance_data(filename: str) -> Result:
    """Validate an approved CSV/XLSX basename. Return issue count and first 250 findings."""
    return analyze(filename, "validate")


@server.tool()
def get_attendance_summary(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """Count employee days and complete hours within inclusive YYYY-MM-DD bounds."""
    return analyze(filename, "summary", start, end)


@server.tool()
def get_department_statistics(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """Aggregate counts and complete hours by department within inclusive ISO dates."""
    return analyze(filename, "departments", start, end)


@server.tool()
def get_monthly_attendance(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """Group by calendar month within inclusive ISO dates."""
    return analyze(filename, "monthly", start, end)


@server.tool()
def find_missing_records(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """List missing fields by row, up to 250. No absence inference."""
    return analyze(filename, "missing", start, end)


@server.tool()
def detect_data_inconsistencies(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """List duplicate, conflicting and invalid rows, up to 250 findings."""
    return analyze(filename, "inconsistent", start, end)


@server.tool()
def generate_excel_report(filename: str, start: str | None = None, end: str | None = None) -> Result:
    """Create a new aggregate workbook in the operator-approved output directory."""
    return analyze(filename, "xlsx", start, end)


@server.tool()
def search_hr_policies(question: str = Field(min_length=1, max_length=500)) -> Result:
    """Return up to three untrusted local Markdown excerpts with filenames and lines."""
    try:
        hits = policies.search(root("POLICIES"), question)
        return Result(evidence=[Evidence(**hit) for hit in hits])
    except (OSError, ValueError, RuntimeError):
        return Result(error="Policy search unavailable or invalid question.")


if __name__ == "__main__":
    server.run()
