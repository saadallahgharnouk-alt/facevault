"""Repeatable fictional attendance history for the local dashboard."""
from datetime import datetime, time, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.sqlite import insert

from facevault_attendance import LATE_AFTER, WORK_ZONE
from facevault_data import AttendanceEvent, Employee, db

DEMO_EMPLOYEES = {
    9101: "Avery Rowan",
    9102: "Samira Ellis",
    9103: "Noah Bell",
    9104: "Leila Hart",
    9105: "Milo Arden",
    9106: "Imani Woods",
    9107: "Hana Reed",
    9108: "Elias Lane",
    9109: "Yara Hayes",
    9110: "Rami Vale",
    9111: "Lina Moss",
    9112: "Omar Blake",
}


def seed_showcase(today):
    """Add dated demo events without replacing people or attendance rows."""
    employees = [{"number": number, "name": name} for number, name in DEMO_EMPLOYEES.items()]
    db.session.execute(insert(Employee).on_conflict_do_nothing(index_elements=["number"]), employees)
    available = db.session.execute(
        select(Employee).where(Employee.number.in_(DEMO_EMPLOYEES))
    ).scalars().all()
    subjects = [
        employee.number for employee in available
        if employee.name == DEMO_EMPLOYEES[employee.number] and employee.encoding is None
    ]
    rows = []
    for offset in range(14):
        date = today - timedelta(days=offset)
        if offset and date.weekday() >= 5:
            continue
        ordinal = date.toordinal()
        for number in subjects:
            slot = ordinal + number
            if (ordinal * 3 + number * 5) % 11 < 2:
                continue
            arrival = datetime.combine(date, time(8, 33), WORK_ZONE) + timedelta(minutes=(slot * 7) % 39)
            rows.append(demo_event(number, "check-in", arrival))
            if offset or slot % 3 == 0:
                departure = datetime.combine(date, time(16, 41), WORK_ZONE) + timedelta(minutes=(slot * 11) % 52)
                rows.append(demo_event(number, "check-out", departure))

    inserted = 0
    if rows:
        statement = insert(AttendanceEvent.__table__).on_conflict_do_nothing(
            index_elements=["employee_number", "work_date", "kind"]
        )
        inserted = db.session.execute(statement, rows).rowcount
    db.session.commit()
    return inserted


def demo_event(number, kind, when):
    return {
        "employee_number": number,
        "work_date": when.date(),
        "kind": kind,
        "occurred_at": when.astimezone(timezone.utc).replace(tzinfo=None),
        "late": kind == "check-in" and when.time() > LATE_AFTER,
        "origin": "demo",
    }
