"""The three action tools: what they change, what they refuse, and what they log.

An action here moves a real family's week, so the refusals matter as much as
the successes: a session that has already happened, one that was cancelled, a
time in the past, and a slot the student is already busy in.
"""

import unittest

from tests.helpers import ServiceTest


class RescheduleTest(ServiceTest):
    def test_a_session_moves_and_later_calls_see_the_new_time(self):
        data = self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        self.assertEqual(
            data["session"],
            {
                "session_id": "S005",
                "student_id": "ST014",
                "type": "mentor_1on1",
                "mentor_name": "Nikhil Desai",
                "start": "2026-12-28T17:30:00+05:30",
                "duration_min": 45,
                "status": "scheduled",
                "summary": None,
            },
        )
        listed = self.ok(
            "list_sessions", "P014", "parent", student_id="ST014", status="upcoming"
        )["sessions"]
        self.assertIn("2026-12-28T17:30:00+05:30", [row["start"] for row in listed])

    def test_a_time_without_an_offset_is_read_as_india_time(self):
        data = self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2026-12-28T17:30:00",
        )
        self.assertEqual(data["session"]["start"], "2026-12-28T17:30:00+05:30")

    def test_a_time_given_in_utc_is_stored_in_india_time(self):
        data = self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2026-12-28T12:00:00Z",
        )
        self.assertEqual(data["session"]["start"], "2026-12-28T17:30:00+05:30")

    def test_the_session_keeps_its_other_details(self):
        before = self.ok("list_sessions", "P014", "parent", student_id="ST014")["sessions"]
        original = [row for row in before if row["session_id"] == "S005"][0]
        after = self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2027-01-02T16:30:00+05:30",
        )["session"]
        for field in ("student_id", "type", "mentor_name", "duration_min", "status"):
            with self.subTest(field=field):
                self.assertEqual(after[field], original[field])
        self.assertEqual(after["start"], "2027-01-02T16:30:00+05:30")

    def test_sessions_that_should_not_move_are_refused(self):
        cases = [
            # completed, in the past
            ("P001", "S013", "2026-12-28T17:30:00+05:30"),
            # dated 15 December but still marked scheduled: it has happened
            ("P002", "S006", "2026-12-28T17:30:00+05:30"),
            # already cancelled
            ("P005", "S009", "2026-12-28T17:30:00+05:30"),
        ]
        for caller, session_id, when in cases:
            with self.subTest(session=session_id):
                self.refused(
                    "invalid_request",
                    "reschedule_session",
                    caller,
                    "parent",
                    session_id=session_id,
                    new_datetime=when,
                )

    def test_a_time_in_the_past_is_refused(self):
        for when in ("2026-12-01T17:30:00+05:30", "2026-12-21T09:00:00+05:30"):
            with self.subTest(when=when):
                self.refused(
                    "invalid_request",
                    "reschedule_session",
                    "P014",
                    "parent",
                    session_id="S005",
                    new_datetime=when,
                )

    def test_a_slot_the_student_is_already_busy_in_is_refused(self):
        # ST001 already has S016 on 5 January at 17:30.
        self.refused(
            "invalid_request",
            "reschedule_session",
            "P001",
            "parent",
            session_id="S001",
            new_datetime="2027-01-05T17:30:00+05:30",
        )

    def test_an_unreadable_time_is_refused(self):
        for when in ("next tuesday", "28-12-2026", "", "2026-12-28T25:00:00+05:30"):
            with self.subTest(when=when):
                self.refused(
                    "invalid_request",
                    "reschedule_session",
                    "P014",
                    "parent",
                    session_id="S005",
                    new_datetime=when,
                )

    def test_an_unknown_session_is_not_found(self):
        self.refused(
            "not_found",
            "reschedule_session",
            "P014",
            "parent",
            session_id="S999",
            new_datetime="2026-12-28T17:30:00+05:30",
        )

    def test_a_refused_reschedule_leaves_no_trace(self):
        self.refused(
            "invalid_request",
            "reschedule_session",
            "P005",
            "parent",
            session_id="S009",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        self.assertEqual(self.log_entries(), [])


class EscalateTest(ServiceTest):
    def test_a_task_goes_to_the_students_own_coach(self):
        data = self.ok(
            "escalate_to_coach",
            "P009",
            "parent",
            student_id="ST009",
            reason="mentor_change",
            summary="Parent asked to change Vivaan's mentor; weekday evenings after 6 PM suit.",
        )
        self.assertEqual(data["task"]["student_id"], "ST009")
        self.assertEqual(data["task"]["coach_id"], "C02")
        self.assertEqual(data["task"]["reason"], "mentor_change")
        self.assertTrue(data["task"]["task_id"].startswith("T-"))
        self.assertEqual(
            set(data["task"]), {"task_id", "student_id", "coach_id", "reason"}
        )

    def test_each_task_gets_its_own_id(self):
        ids = [
            self.ok(
                "escalate_to_coach",
                "P009",
                "parent",
                student_id="ST009",
                reason="fees",
                summary="Asked for the fee schedule.",
            )["task"]["task_id"]
            for _ in range(3)
        ]
        self.assertEqual(len(set(ids)), 3)

    def test_a_teen_can_raise_something_about_themselves(self):
        data = self.ok(
            "escalate_to_coach",
            "ST003",
            "teen",
            student_id="ST003",
            reason="scheduling",
            summary="Wants sessions moved later in the evening.",
        )
        self.assertEqual(data["task"]["coach_id"], "C02")

    def test_an_empty_reason_or_summary_is_refused(self):
        for args in (
            {"reason": "", "summary": "Something happened."},
            {"reason": "fees", "summary": "   "},
        ):
            with self.subTest(args=args):
                self.refused(
                    "invalid_request", "escalate_to_coach", "P009", "parent",
                    student_id="ST009", **args
                )


class FeedbackTest(ServiceTest):
    def test_feedback_is_recorded_with_an_id(self):
        data = self.ok(
            "log_feedback",
            "ST010",
            "teen",
            student_id="ST010",
            text="The last workshop was too fast. I could not finish the exercise.",
        )
        self.assertEqual(data["feedback"]["student_id"], "ST010")
        self.assertTrue(data["feedback"]["feedback_id"].startswith("FB-"))
        self.assertEqual(set(data["feedback"]), {"feedback_id", "student_id"})

    def test_empty_feedback_is_refused(self):
        self.refused(
            "invalid_request", "log_feedback", "ST010", "teen", student_id="ST010", text="  "
        )


class ActionLogTest(ServiceTest):
    def test_each_successful_action_is_appended_once(self):
        self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        self.ok(
            "escalate_to_coach",
            "P009",
            "parent",
            student_id="ST009",
            reason="mentor_change",
            summary="Timings clash with football practice.",
        )
        self.ok("log_feedback", "ST010", "teen", student_id="ST010", text="Too fast.")

        entries = self.log_entries()
        self.assertEqual(
            [entry["tool"] for entry in entries],
            ["reschedule_session", "escalate_to_coach", "log_feedback"],
        )
        self.assertEqual([entry["caller_id"] for entry in entries], ["P014", "P009", "ST010"])
        self.assertEqual(entries[0]["result"]["session"]["session_id"], "S005")
        self.assertEqual(entries[1]["result"]["task_id"], "T-0001")
        self.assertEqual(entries[2]["result"]["feedback_id"], "FB-0001")

    def test_a_read_does_not_write_to_the_log(self):
        self.ok("list_sessions", "P001", "parent", student_id="ST001")
        self.ok("search_faqs", "ST001", "teen", query="mentor session")
        self.assertEqual(self.log_entries(), [])

    def test_reset_puts_the_data_back_and_empties_the_log(self):
        before = self.ok("list_sessions", "P014", "parent", student_id="ST014")["sessions"]
        self.ok(
            "reschedule_session",
            "P014",
            "parent",
            session_id="S005",
            new_datetime="2026-12-28T17:30:00+05:30",
        )
        self.assertEqual(len(self.log_entries()), 1)

        self.assertEqual(self.service.reset(), {"ok": True, "data": {"reset": True}})

        after = self.ok("list_sessions", "P014", "parent", student_id="ST014")["sessions"]
        self.assertEqual(before, after)
        self.assertEqual(self.log_entries(), [])

    def test_ids_start_again_after_a_reset(self):
        first = self.ok(
            "escalate_to_coach",
            "P009",
            "parent",
            student_id="ST009",
            reason="fees",
            summary="Asked for the fee schedule.",
        )["task"]["task_id"]
        self.service.reset()
        second = self.ok(
            "escalate_to_coach",
            "P009",
            "parent",
            student_id="ST009",
            reason="fees",
            summary="Asked for the fee schedule.",
        )["task"]["task_id"]
        self.assertEqual(first, second)
        self.assertEqual(len(self.log_entries()), 1)


if __name__ == "__main__":
    unittest.main()
