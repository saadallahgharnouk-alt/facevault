"""Route assistant messages to scoped SQL, HR evidence, or general conversation."""
import re
from datetime import timedelta

from facevault_attendance import AttendanceError, attendance_summary, period_bounds, scoped_events
from facevault_data import AttendanceEvent, db

ASSISTANT_NAME = "Saad"

HR_TOPIC = re.compile(
    r"\b(annual vacation|telework|remote work|work(?:ing)? from home|sick (?:days?|leave)|"
    r"parental leave|bereavement leave|paid time off|pto|parking reimbursement|"
    r"hr|employer policy|(?:company|workplace) (?:polic(?:y|ies)|rules?|benefits?|holidays?))\b", re.IGNORECASE
)
POLICY_CUE = re.compile(r"\b(polic(?:y|ies)|procedure|rules?|allowed|request|approval|deadline)\b", re.IGNORECASE)
WORK_TOPIC = re.compile(
    r"\b(leave|vacation|holidays?|benefits?|reimburs\w*|stock options?|"
    r"lateness|tardiness|correction|telework|attendance|check[- ]?(?:in|out)s?)\b", re.IGNORECASE
)
EMPLOYEE_ID = re.compile(r"\bemployee\s+#?(\d{1,9})\b", re.IGNORECASE)
COUNT_WORDS = re.compile(r"\b(how many|count|total|number of)\b", re.IGNORECASE)
CHECK_IN = re.compile(r"\bcheck(?:ed)?[- ]?ins?\b", re.IGNORECASE)
CHECK_OUT = re.compile(r"\bcheck(?:ed)?[- ]?outs?\b", re.IGNORECASE)
ATTENDANCE_WORDS = re.compile(r"\b(attendance|check(?:ed)?[- ]?(?:in|out)s?)\b", re.IGNORECASE)
RECORD_WORDS = re.compile(r"\b(today|yesterday|checked|this month|last week|history|records?)\b", re.IGNORECASE)
WHO = re.compile(r"\bwho\b", re.IGNORECASE)


def sql_answer(question, account, today):
    """Only recognized shapes map to predefined ORM filters."""
    text = question.lower()
    late = bool(re.search(r"\blate\b", text) and (
        WHO.search(text) or COUNT_WORDS.search(text)
    ) and (ATTENDANCE_WORDS.search(text) or RECORD_WORDS.search(text)))
    if not late and not (COUNT_WORDS.search(text) and ATTENDANCE_WORDS.search(text)):
        return None
    numbers = set(EMPLOYEE_ID.findall(text))
    if len(numbers) > 1:
        raise AttendanceError("Ask for one employee at a time.")
    if re.search(r"\bemployees?\s+#?\d{10}", text):
        raise AttendanceError("Employee number is too long.")
    employee_number = int(next(iter(numbers))) if numbers else None
    if "last week" in text:
        day, period = today - timedelta(days=7), "week"
    elif "last month" in text:
        day, period = today.replace(day=1) - timedelta(days=1), "month"
    elif "month" in text:
        day, period = today, "month"
    elif "week" in text:
        day, period = today, "week"
    else:
        day, period = today - timedelta(days=1) if "yesterday" in text else today, "day"
    start, end = period_bounds(day, period)
    query = scoped_events(account, start, end, employee_number)
    if late and WHO.search(text):
        people = db.session.execute(
            query.with_only_columns(AttendanceEvent.employee_number)
            .where(AttendanceEvent.late).distinct().order_by(AttendanceEvent.employee_number)
            .limit(51)
        ).scalars().all()
        answer = "Late employee numbers: " + ", ".join(map(str, people[:50])) if people else "No late check-ins."
        if len(people) > 50:
            answer += " Showing the first 50."
    else:
        summary = attendance_summary(query)
        if late:
            count, label = summary["late_check_ins"], "late check-ins"
        elif CHECK_IN.search(text) and not CHECK_OUT.search(text):
            count, label = summary["check_ins"], "check-ins"
        elif CHECK_OUT.search(text) and not CHECK_IN.search(text):
            count, label = summary["check_outs"], "check-outs"
        else:
            count, label = summary["total_events"], "attendance events"
        answer = f"{count} {label if count != 1 else label[:-1]}."
    return {"mode": "sql", "answer": answer,
            "sources": [{"title": "Attendance records", "range": f"{start} through {end - timedelta(days=1)}"}]}


def answer_question(question, account, today, policy_answer, general_answer):
    if HR_TOPIC.search(question) or (POLICY_CUE.search(question) and WORK_TOPIC.search(question)):
        return policy_answer(question)
    result = sql_answer(question, account, today)
    if result is not None:
        return result
    if EMPLOYEE_ID.search(question) or (
        ATTENDANCE_WORDS.search(question) and RECORD_WORDS.search(question)
    ):
        return {"mode": "unsupported", "answer": "Ask for an attendance count and time period, or who was late.", "sources": []}
    if ATTENDANCE_WORDS.search(question):
        return policy_answer(question)
    return general_answer(question)


def conversation_messages(question, history):
    """Keep general dialogue bounded and separate from workplace records."""
    return [{
        "role": "system",
        "content": (
            f"You are {ASSISTANT_NAME}, the FaceVault AI assistant. When greeted or asked who you are, "
            f"introduce yourself as {ASSISTANT_NAME}, the FaceVault AI assistant. "
            "Never claim to be a human or the owner. For other messages, answer directly and concisely. "
            "Ask a short follow-up if the message is unclear. Use fenced blocks for code examples. "
            "You have no access to private staff records or company policy in this mode. "
            "Do not invent workplace facts, tool results, or citations."
        ),
    }, *history, {"role": "user", "content": question}]
