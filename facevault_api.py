"""Reporting endpoints share session, role and CSRF enforcement with the dashboard."""

from datetime import timedelta
from pathlib import Path

from flask import Blueprint, Response, jsonify, request
from flask_login import current_user, login_required

from facevault_attendance import WORK_ZONE, AttendanceError, scoped_events
from facevault_repository import day_rows
from facevault_services import attendance

reports = Blueprint("reports", __name__)


def respond(result, fmt):
    if fmt == "json":
        return jsonify(result.public())
    if fmt == "xlsx":
        return Response(
            attendance.workbook(result),
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=attendance.xlsx"},
        )
    raise AttendanceError("Format must be json or xlsx.")


@reports.post("/api/analytics")
@login_required
def analyze_upload():
    if current_user.role != "admin":
        raise AttendanceError("Administrator access required.", 403)
    upload = request.files.get("file")
    if not upload or not upload.filename:
        raise AttendanceError("Supply one attendance file.")
    rows = attendance.read_rows(upload.stream.read(attendance.LIMIT + 1), Path(upload.filename).suffix)
    result = attendance.analyze(rows, request.form.get("start") or None, request.form.get("end") or None)
    return respond(result, request.form.get("format", "json"))


@reports.get("/api/reports")
@login_required
def database_report():
    start = attendance.parse_date(request.args.get("start", ""))
    end = attendance.parse_date(request.args.get("end", ""))
    if not 0 <= (end - start).days <= 365:
        raise AttendanceError("Choose 1 to 366 days.")
    try:
        query = scoped_events(current_user, start, end + timedelta(days=1))
        result = attendance.analyze(day_rows(query, WORK_ZONE))
    except OverflowError as exc:
        raise AttendanceError("Choose a narrower or earlier interval.") from exc
    return respond(result, request.args.get("format", "json"))
