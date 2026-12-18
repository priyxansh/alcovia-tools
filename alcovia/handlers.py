"""The eight tools. Each one takes the store, the caller and the raw arguments
and returns the data object that goes inside the envelope.

Read tools never write. The three action tools write to the store and to the
action log, so a change shows up in the next call.
"""

from . import errors, faq, normalize, permissions, shapes


# -- argument helpers ----------------------------------------------------


def _require_text(args, key):
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise errors.invalid_request(f"{key} is required and must be a non-empty string.")
    return value.strip()


def _optional_text(args, key):
    value = args.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise errors.invalid_request(f"{key} must be a string.")
    return value.strip()


def _require_student_id(args):
    return normalize.clean_id(args.get("student_id"), "student_id")


def _name_matches(stored, asked):
    wanted = normalize.name_key(asked).split()
    if not wanted:
        return True
    haystack = normalize.name_key(stored)
    return all(word in haystack for word in wanted)


# -- read tools ----------------------------------------------------------


def list_students(store, caller, args):
    asked = _optional_text(args, "name")
    rows = []
    for student_id in sorted(caller.student_ids):
        row = store.students_by_id[student_id]
        if asked and not _name_matches(row["name"], asked):
            continue
        rows.append(shapes.student(row))
    return {"students": rows}


def get_roadmap(store, caller, args):
    student_id = _require_student_id(args)
    permissions.require_student(caller, student_id)
    row = store.roadmaps_by_id.get(student_id)
    if row is None:
        raise errors.not_found(
            f"There is no roadmap on file for {student_id} yet. "
            "It is created once the student's first planning session happens, "
            "so there is nothing to show rather than an empty plan."
        )
    return shapes.roadmap(row)


def list_sessions(store, caller, args):
    student_id = _require_student_id(args)
    permissions.require_student(caller, student_id)
    status = _optional_text(args, "status")
    status = status.lower() if status else None
    if status is not None and status not in ("upcoming", "past"):
        raise errors.invalid_request(
            f"status must be 'upcoming', 'past' or left out, got {status!r}."
        )

    now = store.now
    rows = []
    for row in store.sessions_for(student_id):
        start = normalize.parse_datetime(row["start"], "start")
        # Bucketed by when the session happens, not by what the sheet says:
        # one past session is still marked scheduled, and one future session is
        # already marked cancelled.
        if status == "upcoming" and not (start >= now and row["status"] == "scheduled"):
            continue
        if status == "past" and not start < now:
            continue
        rows.append(shapes.session(row))
    return {"sessions": rows}


def get_progress(store, caller, args):
    student_id = _require_student_id(args)
    permissions.require_student(caller, student_id)
    start = normalize.parse_date(args["from"], "from") if args.get("from") else None
    end = normalize.parse_date(args["to"], "to") if args.get("to") else None
    if start and end and start > end:
        raise errors.invalid_request(
            f"from ({normalize.format_date(start)}) is after to "
            f"({normalize.format_date(end)}); no range can match."
        )
    entries = []
    for entry in store.progress_for(student_id):
        if start and entry["date"] < start:
            continue
        if end and entry["date"] > end:
            continue
        entries.append(shapes.progress_entry(entry))
    return {"entries": entries}


def search_faqs(store, caller, args):
    query = _require_text(args, "query")
    if not faq.has_content(query):
        raise errors.needs_clarification(
            f"{query!r} has nothing to search for. Ask what the caller wants to know "
            "about the programme, for example session length, refunds or rescheduling."
        )
    rows = faq.search(store.faqs, query, allow_internal=(caller.role == "coach"))
    return {"results": [shapes.faq(row) for row in rows]}


# -- action tools --------------------------------------------------------


def reschedule_session(store, caller, args):
    session_id = normalize.clean_id(args.get("session_id"), "session_id")
    new_start = normalize.parse_datetime(args.get("new_datetime"), "new_datetime")

    session = store.sessions_by_id.get(session_id)
    if session is None:
        raise errors.not_found(f"There is no session with id {session_id}.")

    permissions.require_student(caller, session["student_id"])

    current_start = normalize.parse_datetime(session["start"], "start")
    if session["status"] != "scheduled":
        raise errors.invalid_request(
            f"Session {session_id} is {session['status']}, so it cannot be moved. "
            "Only a scheduled session can be rescheduled."
        )
    if current_start < store.now:
        raise errors.invalid_request(
            f"Session {session_id} was due on "
            f"{normalize.format_datetime(current_start)} and has already passed, "
            "so it cannot be moved. Book a new session instead."
        )
    if new_start <= store.now:
        raise errors.invalid_request(
            f"new_datetime must be in the future; now is {store.now_iso()} and "
            f"{normalize.format_datetime(new_start)} has passed."
        )
    for other in store.sessions_for(session["student_id"]):
        if other is session:
            continue
        if normalize.parse_datetime(other["start"], "start") == new_start:
            raise errors.invalid_request(
                f"{session['student_id']} already has session {other['session_id']} "
                f"at {normalize.format_datetime(new_start)}."
            )

    session["start"] = normalize.format_datetime(new_start)
    data = {"session": shapes.session(session)}
    store.log_action("reschedule_session", caller, args, data)
    return data


def escalate_to_coach(store, caller, args):
    student_id = _require_student_id(args)
    permissions.require_student(caller, student_id)
    reason = _require_text(args, "reason")
    summary = _require_text(args, "summary")

    student = store.students_by_id[student_id]
    task = {
        "task_id": store.next_id("T"),
        "student_id": student_id,
        "coach_id": student["coach_id"],
        "reason": reason,
        "summary": summary,
    }
    data = {"task": shapes.task(task)}
    store.log_action("escalate_to_coach", caller, args, dict(task))
    return data


def log_feedback(store, caller, args):
    student_id = _require_student_id(args)
    permissions.require_student(caller, student_id)
    text = _require_text(args, "text")

    feedback = {"feedback_id": store.next_id("FB"), "student_id": student_id, "text": text}
    data = {"feedback": shapes.feedback(feedback)}
    store.log_action("log_feedback", caller, args, dict(feedback))
    return data
