"""Who may reach which student.

The brief's own example request is P007 asking about ST012, which is another
family's child, so a permission check calibrated on that example has to refuse
it. These cases hold that line for every tool that takes a student_id.
"""

import unittest

from tests.helpers import ServiceTest

READ_TOOLS = ("get_roadmap", "list_sessions", "get_progress")


class AccessTest(ServiceTest):
    def test_a_parent_reaches_only_their_own_children(self):
        cases = [
            ("P001", "ST001", True),
            ("P004", "ST005", True),
            ("P004", "ST006", True),
            ("P001", "ST002", False),
            ("P007", "ST012", False),  # the brief's example request
            ("P006", "ST012", False),
        ]
        for caller, student, allowed in cases:
            for tool in READ_TOOLS:
                with self.subTest(tool=tool, caller=caller, student=student):
                    if allowed:
                        self.ok(tool, caller, "parent", student_id=student)
                    else:
                        self.refused("forbidden", tool, caller, "parent", student_id=student)

    def test_two_parents_of_the_same_child_both_get_in(self):
        for caller in ("P006", "P007"):
            with self.subTest(caller=caller):
                names = [
                    row["student_id"]
                    for row in self.ok("list_students", caller, "parent")["students"]
                ]
                self.assertEqual(names, ["ST008"])

    def test_a_teen_reaches_only_themselves(self):
        self.ok("get_roadmap", "ST001", "teen", student_id="ST001")
        # ST005 and ST006 are siblings; being in the same family is not the
        # same as being the logged-in student.
        self.refused("forbidden", "get_roadmap", "ST005", "teen", student_id="ST006")
        self.refused("forbidden", "list_sessions", "ST001", "teen", student_id="ST002")

    def test_a_coach_reaches_only_their_caseload(self):
        self.ok("get_roadmap", "C01", "coach", student_id="ST012")
        self.refused("forbidden", "get_roadmap", "C02", "coach", student_id="ST012")
        roster = self.ok("list_students", "C01", "coach")["students"]
        self.assertEqual(
            [row["student_id"] for row in roster],
            ["ST001", "ST002", "ST005", "ST008", "ST012"],
        )

    def test_an_id_from_another_role_is_not_an_identity(self):
        cases = [
            ("P001", "teen"),  # a parent id used as a teen
            ("ST001", "parent"),  # a student id used as a parent
            ("C01", "parent"),
            ("P001", "coach"),
            ("P999", "parent"),
            ("ST999", "teen"),
            ("C99", "coach"),
        ]
        for caller, role in cases:
            with self.subTest(caller=caller, role=role):
                self.refused("forbidden", "list_students", caller, role)

    def test_an_unknown_role_is_refused(self):
        self.refused("forbidden", "list_students", "P001", "admin")

    def test_a_student_that_does_not_exist_is_refused_the_same_way(self):
        # forbidden, not not_found: the answer cannot be used to discover which
        # student ids are real.
        self.refused("forbidden", "get_roadmap", "P001", "parent", student_id="ST999")

    def test_actions_are_refused_across_families(self):
        self.refused(
            "forbidden",
            "reschedule_session",
            "P014",
            "parent",
            session_id="S001",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        self.refused(
            "forbidden",
            "escalate_to_coach",
            "P009",
            "parent",
            student_id="ST012",
            reason="fees",
            summary="Asked about the fee schedule.",
        )
        self.refused(
            "forbidden",
            "log_feedback",
            "ST010",
            "teen",
            student_id="ST011",
            text="Tried to write on another student's record.",
        )

    def test_a_refused_call_changes_nothing(self):
        before = self.ok("list_sessions", "P001", "parent", student_id="ST001")["sessions"]
        self.refused(
            "forbidden",
            "reschedule_session",
            "P007",
            "parent",
            session_id="S001",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        after = self.ok("list_sessions", "P001", "parent", student_id="ST001")["sessions"]
        self.assertEqual(before, after)
        self.assertEqual(self.log_entries(), [])

    def test_a_missing_identity_is_refused(self):
        response = self.service.call("list_students", {"args": {}})
        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "forbidden")


if __name__ == "__main__":
    unittest.main()
