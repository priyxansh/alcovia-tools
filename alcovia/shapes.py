"""The only place a response body is built.

Every tool returns a dict made by one of these builders, and every builder lists
the fields it allows. A field added to the source files later cannot reach a
caller unless someone adds it here on purpose, which is the opposite of deleting
private keys from a copy of the raw row.

`guard()` is the second net: it walks a finished payload and refuses to send it
if a private field name or a real phone or email appears anywhere.
"""

from . import normalize

# Field names that must never appear in a response, at any depth.
PRIVATE_FIELDS = frozenset(
    {
        "internal_note",
        "internal_notes",
        "mentor_id",
        "phone",
        "phone_number",
        "email",
        "parent_ids",
        "logged_by",
        "coach_email",
        "parent_email",
        "student_phone",
    }
)


class ResponseLeak(RuntimeError):
    """Raised instead of sending a payload that carries private data."""


def student(row):
    return {
        "student_id": row["student_id"],
        "name": normalize.display_name(row["name"]),
        "grade": row["grade"],
        "coach_id": row["coach_id"],
        "status": row["status"],
    }


def session(row):
    return {
        "session_id": row["session_id"],
        "student_id": row["student_id"],
        "type": row["type"],
        "mentor_name": row["mentor_name"],
        "start": normalize.format_datetime(normalize.parse_datetime(row["start"], "start")),
        "duration_min": row["duration_min"],
        "status": row["status"],
        "summary": row.get("summary_for_family") or None,
    }


def roadmap(row):
    return {
        "student_id": row["student_id"],
        "updated_at": row["updated_at"],
        "goals": [
            {
                "goal_id": goal["goal_id"],
                "title": goal["title"],
                "milestones": [
                    {
                        "milestone_id": milestone["milestone_id"],
                        "title": milestone["title"],
                        "status": milestone["status"],
                        "due_date": milestone["due_date"],
                    }
                    for milestone in goal.get("milestones", [])
                ],
            }
            for goal in row.get("goals", [])
        ],
    }


def progress_entry(entry):
    return {
        "log_id": entry["log_id"],
        "student_id": entry["student_id"],
        "date": normalize.format_date(entry["date"]),
        "text": entry["text"],
    }


def faq(row):
    return {
        "faq_id": row["faq_id"],
        "question": row["question"],
        "answer": row["answer"],
        "updated_at": row["updated_at"],
    }


def task(row):
    return {
        "task_id": row["task_id"],
        "student_id": row["student_id"],
        "coach_id": row["coach_id"],
        "reason": row["reason"],
    }


def feedback(row):
    return {
        "feedback_id": row["feedback_id"],
        "student_id": row["student_id"],
    }


def guard(payload, private_values):
    """Fail closed. A payload that carries a private field or value is a bug in
    this service, and the caller gets an error rather than the data."""
    _walk(payload, private_values, path="data")


def _walk(node, private_values, path):
    if isinstance(node, dict):
        for key, value in node.items():
            if key in PRIVATE_FIELDS:
                raise ResponseLeak(f"private field {key!r} at {path}")
            _walk(value, private_values, f"{path}.{key}")
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _walk(value, private_values, f"{path}[{index}]")
    elif isinstance(node, str):
        if node in private_values:
            raise ResponseLeak(f"private value at {path}")
