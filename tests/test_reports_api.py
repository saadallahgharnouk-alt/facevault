import io
from datetime import UTC, datetime

from conftest import csrf, sign_in
from openpyxl import load_workbook

from facevault_attendance import record_attendance
from facevault_data import AttendanceEvent

URL = "/api/reports?start=2026-12-01&end=2026-12-31"


def test_roles_and_projection(client, app):
    assert client.get(URL).status_code == 401
    with app.app_context():
        for number in (104, 105):
            record_attendance(number, "check-in", datetime(2026, 12, 2, 9, tzinfo=UTC))
    sign_in(client, "one")
    assert client.get(URL).json["summary"]["days"] == 1
    assert client.get(URL + "&format=bad").status_code == 400
    assert client.get("/api/reports").status_code == 400
    assert client.post("/api/analytics", data={"csrf": csrf(client, "/capture")}).status_code == 403


def test_upload(client, app):
    sign_in(client, "admin")
    assert client.post("/api/analytics").status_code == 400
    token = csrf(client, "/admin")

    def upload(data, filename):
        return client.post(
            "/api/analytics",
            data={
                "csrf": token,
                "format": "xlsx",
                "file": (io.BytesIO(data), filename),
            },
        )

    assert upload(b"not a workbook", "report.xlsx").status_code == 400
    assert upload(b"bad", "payload.exe").status_code == 400
    response = upload(b"employee_id,date,check_in,check_out\nA,2026-01-01,08:00,09:15", "in.csv")
    assert response.headers["Cache-Control"] == "no-store"
    assert load_workbook(io.BytesIO(response.data))["Summary"]["F2"].value == 75
    with app.app_context():
        assert AttendanceEvent.query.count() == 0
