"""Session lists, which is where the data is at its messiest.

Three things are checked over and over here: a session is placed by the time it
happens and not by the status in the sheet, a timestamp in UTC is read as the
instant it names, and a session that is in the file twice is still one session.
"""

import unittest

from tests.helpers import ServiceTest

# student -> parent, so each case can be read without the parents table open.
PARENT_OF = {
    "ST001": "P001",
    "ST002": "P002",
    "ST004": "P005",
    "ST006": "P004",
    "ST007": "P008",
    "ST010": "P010",
    "ST012": "P012",
    "ST013": "P013",
    "ST015": "P015",
}

# now in the data is 2026-12-21T10:00+05:30.
BUCKETS = [
    ("ST001", "upcoming", ["S001", "S016"]),
    ("ST001", "past", ["S015", "S014", "S013"]),
    ("ST001", None, ["S015", "S014", "S013", "S001", "S016"]),
    ("ST002", "upcoming", ["S020"]),
    # S006 is dated 15 December but still marked scheduled: it is past.
    ("ST002", "past", ["S019", "S006", "S017", "S018"]),
    # S009 is dated 23 December but already marked cancelled: not upcoming.
    ("ST004", "upcoming", ["S028"]),
    ("ST004", "past", ["S025", "S026", "S027"]),
    ("ST004", None, ["S025", "S026", "S027", "S009", "S028"]),
    # S007 is stored as 2026-12-21T06:00:00Z, which is 11:30 in India, so it
    # has not happened yet even though its date reads as today.
    ("ST007", "upcoming", ["S007", "S040"]),
    ("ST007", "past", ["S037", "S038", "S039"]),
    # S008 is 2026-12-20T12:30:00Z, which is 18:00 IST the same evening: past.
    ("ST010", "past", ["S049", "S050", "S051", "S008"]),
    ("ST010", "upcoming", ["S052"]),
    # S057 is in the file twice and is one session.
    ("ST012", "past", ["S058", "S059", "S057"]),
    ("ST012", None, ["S058", "S059", "S057", "S060"]),
    ("ST013", "upcoming", []),
    ("ST013", "past", ["S062", "S061", "S063"]),
    ("ST015", "upcoming", ["S068"]),
    ("ST015", "past", []),
]


class SessionsTest(ServiceTest):
    def test_sessions_are_bucketed_by_date_not_by_recorded_status(self):
        for student, status, expected in BUCKETS:
            with self.subTest(student=student, status=status):
                args = {"student_id": student}
                if status:
                    args["status"] = status
                rows = self.ok("list_sessions", PARENT_OF[student], "parent", **args)["sessions"]
                self.assertEqual([row["session_id"] for row in rows], expected)

    def test_a_utc_timestamp_is_reported_in_india_time(self):
        rows = self.ok(
            "list_sessions", "P008", "parent", student_id="ST007", status="upcoming"
        )["sessions"]
        self.assertEqual(rows[0]["start"], "2026-12-21T11:30:00+05:30")

        past = self.ok("list_sessions", "P010", "parent", student_id="ST010", status="past")
        self.assertEqual(past["sessions"][-1]["start"], "2026-12-20T18:00:00+05:30")

    def test_a_session_row_carries_the_family_facing_fields_only(self):
        rows = self.ok(
            "list_sessions", "P001", "parent", student_id="ST001", status="upcoming"
        )["sessions"]
        self.assertEqual(
            rows[0],
            {
                "session_id": "S001",
                "student_id": "ST001",
                "type": "mentor_1on1",
                "mentor_name": "Karan Oberoi",
                "start": "2026-12-22T18:00:00+05:30",
                "duration_min": 45,
                "status": "scheduled",
                "summary": None,
            },
        )

    def test_a_past_session_carries_its_summary(self):
        rows = self.ok(
            "list_sessions", "P001", "parent", student_id="ST001", status="past"
        )["sessions"]
        summaries = [row["summary"] for row in rows]
        self.assertIn("Worked on the project plan and next milestones.", summaries)
        self.assertTrue(all(summary for summary in summaries))

    def test_an_unknown_status_filter_is_refused(self):
        for status in ("previous", "all", "cancelled"):
            with self.subTest(status=status):
                self.refused(
                    "invalid_request",
                    "list_sessions",
                    "P001",
                    "parent",
                    student_id="ST001",
                    status=status,
                )


if __name__ == "__main__":
    unittest.main()
