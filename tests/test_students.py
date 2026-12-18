"""The students list: name matching across the two Aaravs, and what a row carries."""

import unittest

from tests.helpers import ServiceTest


class StudentsTest(ServiceTest):
    def test_the_two_aaravs_both_come_back(self):
        # ST011 is stored as ' aarav khanna', lower case and with a leading
        # space. A filter on the name has to find both boys.
        roster = self.ok("list_students", "C02", "coach", name="aarav")["students"]
        self.assertEqual([row["student_id"] for row in roster], ["ST003", "ST011"])
        self.assertEqual([row["name"] for row in roster], ["Aarav Mehta", "Aarav Khanna"])

    def test_name_matching_ignores_case_and_spacing(self):
        cases = ["Aarav", "AARAV", " aarav ", "aarav khanna", " Khanna", "khanna"]
        for asked in cases:
            with self.subTest(name=asked):
                roster = self.ok("list_students", "C02", "coach", name=asked)["students"]
                self.assertTrue(roster)
                for row in roster:
                    self.assertIn("aarav", row["name"].lower())

    def test_a_name_nobody_has_returns_an_empty_list(self):
        data = self.ok("list_students", "C02", "coach", name="Zoya")
        self.assertEqual(data, {"students": []})

    def test_a_row_carries_no_contact_details(self):
        rows = self.ok("list_students", "P004", "parent")["students"]
        self.assertEqual(
            rows,
            [
                {
                    "student_id": "ST005",
                    "name": "Kabir Sethi",
                    "grade": 7,
                    "coach_id": "C01",
                    "status": "active",
                },
                {
                    "student_id": "ST006",
                    "name": "Anaya Sethi",
                    "grade": 10,
                    "coach_id": "C02",
                    "status": "active",
                },
            ],
        )

    def test_a_paused_student_is_marked_as_paused(self):
        row = self.ok("list_students", "P013", "parent")["students"][0]
        self.assertEqual(row["status"], "paused")

    def test_a_teen_sees_their_own_row(self):
        rows = self.ok("list_students", "ST011", "teen")["students"]
        self.assertEqual([row["student_id"] for row in rows], ["ST011"])
        self.assertEqual(rows[0]["name"], "Aarav Khanna")


if __name__ == "__main__":
    unittest.main()
