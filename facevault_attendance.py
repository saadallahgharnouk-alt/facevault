"""Write, scope, and aggregate attendance independently from face inference."""
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from facevault_data import AttendanceEvent, db

WORK_ZONE = ZoneInfo("Africa/Casablanca")
LATE_AFTER = time(9)
KINDS = {"check-in", "check-out"}


class AttendanceError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def local_today():
    return datetime.now(WORK_ZONE).date()


def period_bounds(day: date, period: str) -> tuple[date, date]:
    if period == "day":
        return day, day + timedelta(days=1)
    if period == "week":
        start = day - timedelta(days=day.weekday())
        return start, start + timedelta(days=7)
    if period == "month":
        start = day.replace(day=1)
        return start, (start + timedelta(days=32)).replace(day=1)
    raise AttendanceError("Select day, week, or month.")


def scoped_events(account, start: date, end: date, employee_number=None):
    if account.role != "admin":
        if employee_number is not None and employee_number != account.employee_number:
            raise AttendanceError("You can only access your own attendance.", 403)
        employee_number = account.employee_number
    query = select(AttendanceEvent).where(
        AttendanceEvent.work_date >= start, AttendanceEvent.work_date < end
    )
    if employee_number is not None:
        query = query.where(AttendanceEvent.employee_number == employee_number)
    return query


def attendance_summary(query):
    filtered = query.subquery()
    by_kind = db.session.execute(
        select(filtered.c.kind, func.count()).group_by(filtered.c.kind)
    ).all()
    counts = {"check-in": 0, "check-out": 0}
    counts.update(dict(by_kind))
    late = db.session.scalar(select(func.count()).select_from(filtered).where(filtered.c.late))
    return {"check_ins": counts["check-in"], "check_outs": counts["check-out"],
            "total_events": sum(counts.values()), "late_check_ins": late}


def attendance_trend(account, today, days=14):
    start = today - timedelta(days=days - 1)
    filtered = scoped_events(account, start, today + timedelta(days=1)).subquery()
    rows = db.session.execute(
        select(filtered.c.work_date, filtered.c.kind, func.count())
        .group_by(filtered.c.work_date, filtered.c.kind)
    )
    counts = {(day, kind): total for day, kind, total in rows}
    dates = (start + timedelta(days=offset) for offset in range(days))
    return [
        {"date": day, "check_ins": counts.get((day, "check-in"), 0),
         "check_outs": counts.get((day, "check-out"), 0)}
        for day in dates
    ]


def record_attendance(employee_number, kind, when=None):
    if kind not in KINDS:
        raise AttendanceError("Choose check-in or check-out.")
    when = when or datetime.now(timezone.utc)
    local = when.astimezone(WORK_ZONE)
    day = local.date()
    same_day = select(AttendanceEvent).where(
        AttendanceEvent.employee_number == employee_number, AttendanceEvent.work_date == day
    )
    if kind == "check-out":
        first = db.session.scalar(same_day.where(AttendanceEvent.kind == "check-in"))
        if first is None:
            raise AttendanceError("Check in before checking out.", 409)
    event = AttendanceEvent(
        employee_number=employee_number, work_date=day, kind=kind,
        occurred_at=when.astimezone(timezone.utc).replace(tzinfo=None),
        late=kind == "check-in" and local.time() > LATE_AFTER,
    )
    db.session.add(event)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        # Inspect after rollback so unrelated integrity errors stay visible.
        if db.session.scalar(same_day.where(AttendanceEvent.kind == kind)) is not None:
            raise AttendanceError("This event already exists for the work date.", 409) from None
        raise
    return event
