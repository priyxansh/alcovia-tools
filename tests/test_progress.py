"""Progress entries: the date formats, the mis-cased student id, and the range."""

import unittest

from tests.helpers import ServiceTest


class ProgressTest(ServiceTest):
    def test_an_entry_filed_under_a_lower_case_id_is_still_that_student(self):
        # L010 is stored with student_id 'st003'.
        entries = self.ok("get_progress", "P003", "parent", student_id="ST003")["entries"]
        self.assertIn("L010", [entry["log_id"] for entry in entries])
        self.assertEqual(
            [entry["student_id"] for entry in entries], ["ST003"] * len(entries)
        )

    def test_a_dd_mm_yyyy_date_is_read_as_a_day_first(self):
        # L006 is stored as '17/12/2026'.
        entries = self.ok(
            "get_progress",
            "P002",
            "parent",
            student_id="ST002",
            **{"from": "2026-12-17", "to": "2026-12-17"},
        )["entries"]
        self.assertEqual([entry["log_id"] for entry in entries], ["L006"])
        self.assertEqual(entries[0]["date"], "2026-12-17")

        # L042 is '09/11/2026' and L023 is '07/12/2026'.
        november = self.ok(
            "get_progress",
            "P011",
            "parent",
            student_id="ST011",
            **{"from": "2026-11-01", "to": "2026-11-30"},
        )["entries"]
        self.assertIn("L042", [entry["log_id"] for entry in november])
        december = self.ok(
            "get_progress",
            "P004",
            "parent",
            student_id="ST006",
            **{"from": "2026-12-01", "to": "2026-12-31"},
        )["entries"]
        self.assertIn("L023", [entry["log_id"] for entry in december])

    def test_a_range_is_inclusive_and_ordered_oldest_first(self):
        entries = self.ok(
            "get_progress",
            "P002",
            "parent",
            student_id="ST002",
            **{"from": "2026-12-15", "to": "2026-12-20"},
        )["entries"]
        self.assertEqual([entry["log_id"] for entry in entries], ["L006", "L057"])
        self.assertEqual([entry["date"] for entry in entries], ["2026-12-17", "2026-12-18"])

    def test_the_whole_history_comes_back_when_no_range_is_given(self):
        entries = self.ok("get_progress", "P012", "parent", student_id="ST012")["entries"]
        self.assertEqual(
            [entry["log_id"] for entry in entries], ["L045", "L046", "L047", "L048"]
        )
        self.assertEqual(
            entries[0],
            {
                "log_id": "L045",
                "student_id": "ST012",
                "date": "2026-11-06",
                "text": "Missed the weekly task; rescheduled for next week.",
            },
        )

    def test_an_entry_does_not_say_who_wrote_it(self):
        entries = self.ok("get_progress", "P001", "parent", student_id="ST001")["entries"]
        self.assertEqual(set(entries[0]), {"log_id", "student_id", "date", "text"})

    def test_an_empty_window_is_an_empty_list_not_an_error(self):
        data = self.ok(
            "get_progress",
            "P001",
            "parent",
            student_id="ST001",
            **{"from": "2027-01-01", "to": "2027-02-01"},
        )
        self.assertEqual(data, {"entries": []})

    def test_a_backwards_range_is_refused(self):
        self.refused(
            "invalid_request",
            "get_progress",
            "P001",
            "parent",
            student_id="ST001",
            **{"from": "2026-12-01", "to": "2026-11-01"},
        )

    def test_an_unreadable_date_is_refused(self):
        for bad in ("last week", "2026-13-01", "31/02/2026"):
            with self.subTest(date=bad):
                self.refused(
                    "invalid_request",
                    "get_progress",
                    "P001",
                    "parent",
                    student_id="ST001",
                    **{"from": bad},
                )


if __name__ == "__main__":
    unittest.main()
