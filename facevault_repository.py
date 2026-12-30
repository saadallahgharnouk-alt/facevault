"""Read only event fields from an already authorized ORM selection."""

from datetime import UTC

from facevault_data import AttendanceEvent as Event
from facevault_data import db


def day_rows(query, zone):
    statement = (
        query.with_only_columns(Event.employee_number, Event.work_date, Event.kind, Event.occurred_at)
        .order_by(Event.work_date, Event.employee_number)
        .limit(20001)
    )
    days = {}
    for number, day, kind, stamp in db.session.execute(statement):
        row = days.setdefault(
            (number, day),
            {
                "employee_id": str(number),
                "date": day.isoformat(),
                "check_in": "",
                "check_out": "",
            },
        )
        if len(days) > 10000:
            raise OverflowError("Narrow the reporting interval.")
        row[kind.replace("-", "_")] = stamp.replace(tzinfo=UTC).astimezone(zone).strftime("%H:%M")
    return days.values()
