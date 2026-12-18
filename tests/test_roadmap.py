"""Roadmaps, including the student who has none yet."""

import unittest

from tests.helpers import ServiceTest


class RoadmapTest(ServiceTest):
    def test_a_roadmap_comes_back_whole(self):
        data = self.ok("get_roadmap", "ST001", "teen", student_id="ST001")
        self.assertEqual(data["student_id"], "ST001")
        self.assertEqual(data["updated_at"], "2026-12-01")
        self.assertEqual([goal["goal_id"] for goal in data["goals"]], ["ST001-G1", "ST001-G2"])
        first = data["goals"][0]
        self.assertEqual(first["title"], "Career exploration")
        self.assertEqual(
            first["milestones"][0],
            {
                "milestone_id": "ST001-G1-M1",
                "title": "Shortlist three career paths",
                "status": "done",
                "due_date": "2026-10-24",
            },
        )

    def test_a_student_who_joined_last_week_has_no_roadmap(self):
        # ST015 joined on 14 December and has no row in roadmaps.json.
        error = self.refused(
            "not_found", "get_roadmap", "P015", "parent", student_id="ST015"
        )
        self.assertIn("no roadmap", error["message"].lower())
        self.assertIn("ST015", error["message"])

    def test_a_paused_student_still_has_their_roadmap(self):
        data = self.ok("get_roadmap", "P013", "parent", student_id="ST013")
        self.assertTrue(data["goals"])

    def test_a_milestone_status_is_one_of_the_three_used_in_the_data(self):
        statuses = set()
        for student, coach in (
            ("ST001", "C01"),
            ("ST002", "C01"),
            ("ST003", "C02"),
            ("ST004", "C03"),
            ("ST005", "C01"),
        ):
            data = self.ok("get_roadmap", coach, "coach", student_id=student)
            for goal in data["goals"]:
                for milestone in goal["milestones"]:
                    statuses.add(milestone["status"])
        self.assertTrue(statuses <= {"done", "in_progress", "not_started"})


if __name__ == "__main__":
    unittest.main()
