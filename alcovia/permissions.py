"""Who a caller is, and which students they may act for.

This is the only place that answers "may this caller touch this student". Every
tool asks it before it reads or writes anything about a student, so a new tool
cannot forget the check and a cross-family call cannot slip through.
"""

from . import errors, normalize

ROLES = ("teen", "parent", "coach")


class Caller:
    def __init__(self, role, caller_id, student_ids):
        self.role = role
        self.caller_id = caller_id
        self.student_ids = frozenset(student_ids)


def resolve(store, caller_id, role):
    """Build the caller from the identity the app says is logged in.

    A caller whose id does not belong to the table for their role is refused,
    so passing a parent id as a teen does not widen anyone's reach.
    """
    if role not in ROLES:
        raise errors.forbidden(
            f"role must be one of teen, parent or coach, got {role!r}. Nothing was done."
        )
    try:
        caller_key = normalize.clean_id(caller_id, "caller_id")
    except errors.ToolError:
        raise errors.forbidden("caller_id is required. Nothing was done.")

    if role == "teen":
        if caller_key not in store.students_by_id:
            raise errors.forbidden(
                f"{caller_id} is not a student in the programme. Nothing was done."
            )
        return Caller(role, caller_key, [caller_key])

    if role == "parent":
        parent = store.parents_by_id.get(caller_key)
        if parent is None:
            raise errors.forbidden(
                f"{caller_id} is not a parent on the programme. Nothing was done."
            )
        linked = set(parent.get("student_ids", []))
        # The link is recorded on both sides; honour either direction.
        for student in store.students:
            if caller_key in student.get("parent_ids", []):
                linked.add(student["student_id"])
        return Caller(role, caller_key, linked & set(store.students_by_id))

    coach = store.coaches_by_id.get(caller_key)
    if coach is None:
        raise errors.forbidden(
            f"{caller_id} is not a coach on the programme. Nothing was done."
        )
    assigned = set(coach.get("student_ids", []))
    for student in store.students:
        if student.get("coach_id") == caller_key:
            assigned.add(student["student_id"])
    return Caller(role, caller_key, assigned & set(store.students_by_id))


def require_student(caller, student_id):
    """Refuse unless this student is one the caller may act for.

    A student the caller has no link to gets `forbidden` whether or not that
    student exists, so the answer cannot be used to test which ids are real.
    """
    if student_id not in caller.student_ids:
        raise errors.forbidden(
            f"{caller.caller_id} cannot act for {student_id}. "
            "A caller can only reach their own student."
        )
    return student_id
