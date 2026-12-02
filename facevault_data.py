"""Development-only schema. Legacy database mappings stay untouched."""
from datetime import datetime, timezone

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


def utc_now():
    # SQLite does not preserve timezone offsets in its datetime column.
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Employee(db.Model):
    number = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    encoding = db.Column(db.JSON)  # One reference per employee. Store no reference photos.


class Account(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    employee_number = db.Column(db.ForeignKey("employee.number"), unique=True)
    employee = db.relationship(Employee)
    __table_args__ = (
        CheckConstraint(
            "(role = 'admin' AND employee_number IS NULL) OR "
            "(role = 'employee' AND employee_number IS NOT NULL)"
        ),
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class RecognitionAttempt(db.Model):
    """Minimal analysis history, distinct from event registration."""
    id = db.Column(db.Integer, primary_key=True)
    account_id = db.Column(db.ForeignKey("account.id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    detected_faces = db.Column(db.Integer, nullable=False)
    matched_faces = db.Column(db.Integer, nullable=False)


class AttendanceEvent(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    employee_number = db.Column(db.ForeignKey("employee.number"), nullable=False)
    work_date = db.Column(db.Date, nullable=False, index=True)
    kind = db.Column(db.String(12), nullable=False)
    occurred_at = db.Column(db.DateTime, nullable=False, default=utc_now)
    late = db.Column(db.Boolean, nullable=False, default=False)
    origin = db.Column(db.String(20), nullable=False, default="face")
    employee = db.relationship(Employee)
    __table_args__ = (
        UniqueConstraint("employee_number", "work_date", "kind", name="uq_employee_date_kind"),
        CheckConstraint("kind IN ('check-in', 'check-out')", name="valid_attendance_kind"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "employee_number": self.employee_number,
            "work_date": self.work_date.isoformat(),
            "kind": self.kind,
            "occurred_at": self.occurred_at.replace(tzinfo=timezone.utc).isoformat(),
            "late": self.late,
            "origin": self.origin,
        }
