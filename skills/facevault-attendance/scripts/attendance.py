"""Read-only attendance analysis. One employee, work date and pair per row."""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, time
from pathlib import Path

LIMIT = 4_000_000
MAX_ROWS = 10000
FIELDS = ("employee_id", "date", "check_in", "check_out", "department")


class InvalidData(ValueError):
    """Safe validation message without cell contents or local paths."""


@dataclass
class Totals:
    days: int = 0
    complete: int = 0
    check_ins: int = 0
    check_outs: int = 0
    minutes: int = 0

    @property
    def hours(self) -> float:
        return round(self.minutes / 60, 2)


@dataclass
class Issue:
    row: int
    code: str


@dataclass
class Analysis:
    scanned: int = 0
    outside_range: int = 0
    summary: Totals = field(default_factory=Totals)
    departments: dict[str, Totals] = field(default_factory=dict)
    weekly: dict[str, Totals] = field(default_factory=dict)
    monthly: dict[str, Totals] = field(default_factory=dict)
    issues: list[Issue] = field(default_factory=list)

    def public(self) -> dict:
        data = asdict(self)
        data["summary"]["hours"] = self.summary.hours
        for group in ("departments", "weekly", "monthly"):
            for name, totals in getattr(self, group).items():
                data[group][name]["hours"] = totals.hours
        return data


def cell_text(value: object) -> str:
    if isinstance(value, datetime):
        if value.time() != time.min:
            raise InvalidData("Use separate date and time cells.")
        return value.date().isoformat()
    if isinstance(value, time):
        if value.second or value.microsecond:
            raise InvalidData("Times require minute precision.")
        return value.strftime("%H:%M")
    text = "" if value is None else str(value).strip()
    if len(text) > 100 or not text.isprintable() and text:
        raise InvalidData("Invalid cell length or control character.")
    return text


def excel_rows(raw: bytes) -> Iterator[list[str]]:
    import openpyxl

    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        entries = archive.infolist()
        if len(entries) > 100 or sum(e.file_size for e in entries) > 16_000_000:
            raise InvalidData("Workbook exceeds expanded size limit.")
        if any(e.filename.lower().endswith(".bin") for e in entries):
            raise InvalidData("Embedded binaries are unsupported.")
    book = openpyxl.load_workbook(io.BytesIO(raw), read_only=True, keep_links=False)
    try:
        if len(book.worksheets) != 1:
            raise InvalidData("Supply a single worksheet.")
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        for cells in sheet.iter_rows():
            if len(cells) > len(FIELDS) or any(c.data_type in {"f", "e"} for c in cells):
                raise InvalidData("Unexpected columns, formulas or error cells.")
            yield [cell_text(c.value) for c in cells]
    finally:
        book.close()


def read_rows(raw: bytes, suffix: str) -> list[dict[str, str]]:
    if not raw or len(raw) > LIMIT:
        raise InvalidData("Supply a nonempty file up to 4 MB.")
    try:
        rows: Iterator[list[str]]
        if suffix.lower() == ".csv":
            rows = csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline=""), strict=True)
        elif suffix.lower() == ".xlsx":
            rows = excel_rows(raw)
        else:
            raise InvalidData("Use CSV or XLSX.")
        header = [cell_text(v).lower() for v in next(rows, [])]
        if len(set(header)) != len(header) or set(header) not in (set(FIELDS), set(FIELDS[:-1])):
            raise InvalidData("Require employee_id,date,check_in,check_out and optional department.")
        result = []
        for index, row in enumerate(rows, 1):
            if index > MAX_ROWS:
                raise InvalidData("At most 10000 rows.")
            if suffix.lower() == ".xlsx" and len(row) < len(header):
                row += [""] * (len(header) - len(row))
            if len(row) != len(header):
                raise InvalidData("Each row must match the header width.")
            result.append(dict(zip(header, map(cell_text, row))))
        if not result:
            raise InvalidData("No data rows.")
        return result
    except InvalidData:
        raise
    except Exception as exc:
        raise InvalidData("Unreadable attendance file.") from exc


def parse_date(value: str) -> date:
    try:
        day = date.fromisoformat(value)
        if day.isoformat() == value:
            return day
    except ValueError:
        pass
    raise InvalidData("Use YYYY-MM-DD.")


def minute(value: str) -> int | None:
    if not value:
        return None
    if not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", value, re.ASCII):
        raise InvalidData("Use HH:MM.")
    return int(value[:2]) * 60 + int(value[3:])


def analyze(rows: Iterable[dict[str, str]], start: str | None = None, end: str | None = None) -> Analysis:
    low = parse_date(start) if start is not None else date.min
    high = parse_date(end) if end is not None else date.max
    if low > high:
        raise InvalidData("Start follows end.")
    result = Analysis()
    groups: dict[tuple[str, date], list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for number, row in enumerate(rows, 2):
        result.scanned += 1
        try:
            day = parse_date(row["date"])
        except InvalidData:
            result.issues.append(Issue(number, "invalid_date" if row["date"] else "missing_date"))
            continue
        if not low <= day <= high:
            result.outside_range += 1
        elif not row["employee_id"]:
            result.issues.append(Issue(number, "missing_employee_id"))
        else:
            groups[row["employee_id"], day].append((number, row))

    for (_, day), group in groups.items():
        number, row = group[0]
        if any(other != row for _, other in group[1:]):
            result.issues.extend(Issue(n, "conflict") for n, _ in group)
            continue
        result.issues.extend(Issue(n, "duplicate") for n, _ in group[1:])
        try:
            arrival, departure = minute(row["check_in"]), minute(row["check_out"])
        except InvalidData:
            result.issues.append(Issue(number, "invalid_time"))
            continue
        if arrival is None:
            result.issues.append(Issue(number, "missing_check_in"))
        if departure is None:
            result.issues.append(Issue(number, "missing_check_out"))
        if arrival is not None and departure is not None and departure <= arrival:
            result.issues.append(Issue(number, "invalid_order"))
            continue
        year, week, _ = day.isocalendar()
        for target in (
            result.summary,
            result.departments.setdefault(row.get("department") or "Unassigned", Totals()),
            result.weekly.setdefault(f"{year:04}-W{week:02}", Totals()),
            result.monthly.setdefault(day.isoformat()[:7], Totals()),
        ):
            target.days += 1
            target.check_ins += int(arrival is not None)
            target.check_outs += int(departure is not None)
            if arrival is not None and departure is not None:
                target.complete += 1
                target.minutes += departure - arrival
    result.issues.sort(key=lambda issue: issue.row)
    return result


def load(path: Path, start: str | None = None, end: str | None = None) -> Analysis:
    if not path.is_file() or path.is_symlink():
        raise InvalidData("Expected a regular file.")
    with path.open("rb") as stream:
        return analyze(read_rows(stream.read(LIMIT + 1), path.suffix), start, end)


def safe_label(text: str) -> str:
    return "'" + text if text.lstrip().startswith(("=", "+", "-", "@")) else text


def tables(result: Analysis) -> Iterator[tuple[str, list[list]]]:
    headers = ["Group", "Employee days", "Check-ins", "Check-outs", "Complete", "Minutes", "Hours"]
    for title, groups in (
        ("Summary", {"All departments": result.summary}),
        ("Departments", result.departments),
        ("Weeks", result.weekly),
        ("Months", result.monthly),
    ):
        yield (
            title,
            [headers]
            + [
                [safe_label(name), t.days, t.check_ins, t.check_outs, t.complete, t.minutes, t.hours]
                for name, t in sorted(groups.items())
            ],
        )
    yield "Quality", [["Source row", "Finding"]] + [[i.row, i.code] for i in result.issues]


def workbook(result: Analysis) -> bytes:
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)
    for title, rows in tables(result):
        sheet = book.create_sheet(title)
        sheet.freeze_panes = "B2"
        sheet.sheet_view.showGridLines = False
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.sheet_properties.tabColor = "007F79" if title != "Quality" else "CA642E"
        for values in rows:
            sheet.append(values)
        sheet.auto_filter.ref = sheet.dimensions
        for col, cell in enumerate(sheet[1], 1):
            width = max(len(str(row[col - 1])) for row in rows)
            sheet.column_dimensions[get_column_letter(col)].width = min(52, max(width + 6, 15))
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill("solid", fgColor="15324B")
        sheet.row_dimensions[1].height = 25
        for row in sheet.iter_rows(min_row=2):
            if len(row) == 7:
                row[-1].number_format = "0.00"
            if row[0].row % 2 == 0:
                for cell in row:
                    cell.fill = PatternFill("solid", fgColor="E1F4F1")
    overview = book["Summary"]
    for label, value in (
        ("Rows scanned", result.scanned),
        ("Outside range", result.outside_range),
        ("Findings", len(result.issues)),
        ("Incomplete days", result.summary.days - result.summary.complete),
    ):
        overview.append([label, value])
    overview["A8"] = "Hours include complete same-day pairs only. Missing punches do not establish absence."
    if result.departments:
        sheet = book["Departments"]
        chart = BarChart()
        chart.title = "Complete pairs by department (first 20 alphabetically)"
        chart.legend = None
        last = min(21, sheet.max_row)
        chart.add_data(Reference(sheet, min_col=5, min_row=1, max_row=last), titles_from_data=True)
        chart.set_categories(Reference(sheet, min_col=1, min_row=2, max_row=last))
        chart.width = 22
        overview.add_chart(chart, "A10")
    target = io.BytesIO()
    book.save(target)
    return target.getvalue()


def export(result: Analysis, path: Path) -> None:
    if path.suffix == ".xlsx":
        payload = workbook(result)
    elif path.suffix == ".json":
        payload = (json.dumps(result.public(), indent=2) + "\n").encode()
    elif path.suffix == ".csv":
        buffer = io.StringIO(newline="")
        writer = csv.writer(buffer)
        for title, rows in tables(result):
            if title == "Quality":
                break
            if title == "Summary":
                writer.writerow(["Scope", *rows[0]])
            writer.writerows([title, *row] for row in rows[1:])
        payload = buffer.getvalue().encode("utf-8-sig")
    else:
        raise InvalidData("Choose .xlsx, .csv or .json for output.")
    with path.open("xb") as stream:
        stream.write(payload)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--output", type=Path, action="append", default=[])
    args = parser.parse_args()
    try:
        result = load(args.file, args.start, args.end)
        for path in args.output:
            export(result, path)
        print(json.dumps(result.public()))
    except InvalidData as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    except OSError:
        print('{"error":"Cannot read input or create new output."}', file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
