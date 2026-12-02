# Relational database and concurrency

SQLite is the database engine. SQLAlchemy translates ORM models and expressions into SQL and tracks pending writes. Flask-SQLAlchemy scopes and removes the session across app contexts. The canonical file is `instance/facevault_development_only.db`. Tests use in-memory SQLite. The legacy DBs are outside this schema.

| Table | Primary key | Important fields and constraints |
| --- | --- | --- |
| employee | number | name, nullable JSON descriptor. One current reference per row. |
| account | id | unique username, password hash, role, unique nullable employee number FK. Role/mapping check. |
| recognition_attempt | id | account FK, UTC created_at, detected and matched counts. No photo, matched IDs or vector. |
| attendance_event | id | employee FK, indexed work_date, kind, occurred_at UTC, late flag, origin. Unique employee/date/kind and kind check. |

A **primary key** identifies one row. A **foreign key** points to another table and prevents orphan references when enabled. `app_full.create_app` registers the SQLite connect listener for `PRAGMA foreign_keys=ON`. The account's `relationship(Employee)` lets code assign an ORM object and later navigate the association. It is backed by the employee number, not the employee name. A **unique constraint** enforces invariants in SQLite independently of which function creates the event. An index speeds filtering at the cost of storage and extra write work. Date is indexed for period browsing. The unique composite index starts with employee, useful for employee-specific period queries.

Representative SQL for `scoped_events` and `attendance_summary`. SQLAlchemy binds values as parameters. The aggregate actually runs over a subquery, and a separate query counts late events.

```sql
SELECT kind, COUNT(*)
FROM attendance_event
WHERE work_date >= :start AND work_date < :end
  AND employee_number = :authorized_employee
GROUP BY kind;
```

`db.session.add` stages a new row. **Flush** sends SQL within the transaction so an ID can be loaded or a constraint tested. **Commit** makes changes visible to other transactions. **Rollback** restores the previous state and clears the failed session transaction. The ORM inserts a new Employee before its linked Account in enrollment, using the mapped relationship. A duplicate insert raises `IntegrityError`; `record_attendance` rolls back then verifies the competing key before returning a conflict. A precheck alone is racy. If the DB is busy, the prototype returns a generic failure. Check-out requires prior same-day check-in at the service layer. There is no delete flow, overnight-shift policy or database trigger for cross-row ordering. Date bucketing uses `Africa/Casablanca` local time and ISO serialization uses UTC timestamps.

Practice: describe a future change to multiple shifts, why the uniqueness key would need a shift ID, and how a migration would preserve history. `create_all` initializes missing tables and does not migrate existing columns.
