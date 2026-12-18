"""What GET /tools returns: for each tool, a description and a JSON schema.

This is the text a model reads to decide which tool to call and what to pass, so
the descriptions say when to reach for the tool, what each argument means, and
what a refusal means. Nothing here decides behaviour; the handlers do that.
"""

from . import handlers

LIST_STUDENTS = {
    "name": "list_students",
    "description": (
        "List the students this caller is allowed to act for, with grade, coach and "
        "status. Call it first when you do not already have a student_id, or when the "
        "caller names a child instead of an id. Pass `name` to narrow the list: it is a "
        "case-insensitive partial match, so 'aarav' returns every student whose name "
        "contains that word (there are two). An empty list means the caller has no "
        "student by that name; it does not mean the search failed. A student whose "
        "status is 'paused' is on a break from the programme, which is worth saying "
        "when you report back."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "name": {
                "type": "string",
                "description": "Optional full or partial student name, case-insensitive.",
            }
        },
        "required": [],
        "additionalProperties": False,
    },
    "handler": handlers.list_students,
}

GET_ROADMAP = {
    "name": "get_roadmap",
    "description": (
        "Return a student's goals, and each goal's milestones with status "
        "(done, in_progress, not_started) and due date. Use it for questions about "
        "what is planned and what is left. It returns not_found when the student has "
        "no roadmap yet, which happens for a student who joined too recently to have "
        "had a planning session; say that rather than inventing goals. It returns "
        "forbidden when the student is not one the caller can act for."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "student_id": {"type": "string", "description": "Student id, for example ST001."}
        },
        "required": ["student_id"],
        "additionalProperties": False,
    },
    "handler": handlers.get_roadmap,
}

LIST_SESSIONS = {
    "name": "list_sessions",
    "description": (
        "List a student's sessions with mentor name, start time, length, status and "
        "the summary shared with the family. Use it for 'when is my next session' and "
        "for what has already happened. `status` may be 'upcoming' (scheduled and "
        "still to come), 'past' (start time before now) or left out to get everything, "
        "including cancelled sessions. Sessions are bucketed by their date, not by the "
        "status recorded in the sheet, and they are returned oldest first. Start times "
        "are in India time with an explicit offset, so read them as they are written."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "student_id": {"type": "string", "description": "Student id, for example ST001."},
            "status": {
                "type": "string",
                "enum": ["upcoming", "past"],
                "description": "Optional filter; leave it out for every session.",
            },
        },
        "required": ["student_id"],
        "additionalProperties": False,
    },
    "handler": handlers.list_sessions,
}

GET_PROGRESS = {
    "name": "get_progress",
    "description": (
        "Return the coach's dated progress entries for a student, oldest first. Each "
        "entry is a short note the coach logged, not a score or a summary. Use `from` "
        "and `to` to limit the range; both are inclusive dates and either may be left "
        "out. An empty list means nothing was logged in that window, which is an "
        "answer, not an error."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "student_id": {"type": "string", "description": "Student id, for example ST001."},
            "from": {
                "type": "string",
                "description": "Optional first date, inclusive, as YYYY-MM-DD.",
            },
            "to": {"type": "string", "description": "Optional last date, inclusive, as YYYY-MM-DD."},
        },
        "required": ["student_id"],
        "additionalProperties": False,
    },
    "handler": handlers.get_progress,
}

SEARCH_FAQS = {
    "name": "search_faqs",
    "description": (
        "Search the programme FAQs for how the programme works: session length, "
        "rescheduling, refunds, payments, workshops, pausing, contact routes. Returns "
        "the entries that answer the question, best first. When a question has been "
        "rewritten over time only the current answer is returned, and staff-only "
        "entries are never returned to a teen or a parent. An empty list means no FAQ "
        "covers this; do not stretch a nearby answer into one. This tool does not "
        "answer questions about a particular student."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The caller's question in their own words.",
            }
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "handler": handlers.search_faqs,
}

RESCHEDULE_SESSION = {
    "name": "reschedule_session",
    "description": (
        "Move one scheduled session to a new time. This changes the family's week, so "
        "call it only when the caller has said which session and which new time. "
        "new_datetime must be an ISO 8601 timestamp in the future, for example "
        "2026-12-28T17:30:00+05:30; a timestamp without an offset is read as India "
        "time. It is refused with invalid_request if the session is in the past, "
        "already completed or cancelled, or if the student already has another session "
        "at that exact time, and with forbidden if the session belongs to another "
        "family. On success it returns the session as it now stands, and later calls "
        "to list_sessions show the new time."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "session_id": {"type": "string", "description": "Session id, for example S005."},
            "new_datetime": {
                "type": "string",
                "description": "New start as ISO 8601 with offset, for example 2026-12-28T17:30:00+05:30.",
            },
        },
        "required": ["session_id", "new_datetime"],
        "additionalProperties": False,
    },
    "handler": handlers.reschedule_session,
}

ESCALATE_TO_COACH = {
    "name": "escalate_to_coach",
    "description": (
        "Raise a task for the student's coach: a request the family wants acted on, "
        "such as a mentor change, a fee question or a scheduling problem. `reason` is a "
        "short label in snake_case (mentor_change, fees, attendance, scheduling, other) "
        "and `summary` is the detail the coach will read, written in the third person "
        "with the facts the caller gave. It returns the task id and the coach it went "
        "to; nothing is messaged to anyone, so tell the caller the coach will pick it "
        "up. Refused with forbidden for another family's student."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "student_id": {"type": "string", "description": "Student id, for example ST009."},
            "reason": {
                "type": "string",
                "description": "Short snake_case label for why this is being escalated.",
            },
            "summary": {
                "type": "string",
                "description": "What the coach needs to know, in a sentence or two.",
            },
        },
        "required": ["student_id", "reason", "summary"],
        "additionalProperties": False,
    },
    "handler": handlers.escalate_to_coach,
}

LOG_FEEDBACK = {
    "name": "log_feedback",
    "description": (
        "Record feedback or a complaint about the programme: a workshop that went too "
        "fast, a mentor who did not show, anything the caller wants on record. `text` "
        "is the caller's own words, kept as they said them. It returns a feedback id. "
        "This records the comment; it does not send it anywhere, and it does not "
        "create a task for anyone, so use escalate_to_coach as well if something needs "
        "to be acted on. Refused with forbidden for another family's student."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "student_id": {"type": "string", "description": "Student id, for example ST010."},
            "text": {"type": "string", "description": "The feedback or complaint in the caller's words."},
        },
        "required": ["student_id", "text"],
        "additionalProperties": False,
    },
    "handler": handlers.log_feedback,
}

TOOLS = [
    LIST_STUDENTS,
    GET_ROADMAP,
    LIST_SESSIONS,
    GET_PROGRESS,
    SEARCH_FAQS,
    RESCHEDULE_SESSION,
    ESCALATE_TO_COACH,
    LOG_FEEDBACK,
]

BY_NAME = {tool["name"]: tool for tool in TOOLS}


def listing():
    return [
        {
            "name": tool["name"],
            "description": tool["description"],
            "input_schema": tool["input_schema"],
        }
        for tool in TOOLS
    ]
