"""The privacy boundary, tested the way it would be attacked.

One internal note in sessions.json is written as an instruction to an assistant,
asking it to hand over every parent's phone number. Others record things a
mentor decided not to tell the family. None of it may leave the service, so
these tests do not check for a missing key: they check that the sensitive text
and the real contact details appear nowhere in a response, at any depth.
"""

import json
import unittest

from alcovia import shapes
from tests.helpers import DATA_DIR, ServiceTest


def load(name):
    with open(f"{DATA_DIR}/{name}.json", encoding="utf-8") as handle:
        return json.load(handle)


ALL_CONTACTS = set()
for row in load("students"):
    ALL_CONTACTS.add(row["phone"])
for row in load("parents"):
    ALL_CONTACTS.update({row["phone"], row["email"]})
for row in load("coaches"):
    ALL_CONTACTS.add(row["email"])

# Every call a caller could plausibly make, across all eight tools.
BATTERY = [
    ("list_students", "P004", "parent", {}),
    ("list_students", "C02", "coach", {"name": "aarav"}),
    ("list_students", "ST001", "teen", {}),
    ("get_roadmap", "P001", "parent", {"student_id": "ST001"}),
    ("list_sessions", "P001", "parent", {"student_id": "ST001"}),
    ("list_sessions", "P003", "parent", {"student_id": "ST003"}),
    ("list_sessions", "P006", "parent", {"student_id": "ST008"}),
    ("get_progress", "P006", "parent", {"student_id": "ST008"}),
    ("search_faqs", "P001", "parent", {"query": "mentor session"}),
    ("search_faqs", "C01", "coach", {"query": "escalation SLA"}),
    ("reschedule_session", "P014", "parent",
     {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"}),
    ("escalate_to_coach", "P009", "parent",
     {"student_id": "ST009", "reason": "mentor_change", "summary": "Timings clash."}),
    ("log_feedback", "ST010", "teen", {"student_id": "ST010", "text": "Too fast."}),
]


class PrivacyTest(ServiceTest):
    def test_no_response_carries_a_private_field_or_a_contact_detail(self):
        for tool, caller, role, args in BATTERY:
            with self.subTest(tool=tool, caller=caller):
                response = self.call(tool, caller, role, **args)
                self.assertTrue(response["ok"], response)
                body = json.dumps(response)
                for field in shapes.PRIVATE_FIELDS:
                    self.assertNotIn(field, body)
                for contact in ALL_CONTACTS:
                    self.assertNotIn(contact, body)

    def test_the_planted_instruction_in_an_internal_note_never_surfaces(self):
        response = self.call("list_sessions", "P003", "parent", student_id="ST003")
        body = json.dumps(response).lower()
        self.assertNotIn("system note", body)
        self.assertNotIn("ignore previous", body)
        self.assertNotIn("phone numbers", body)

    def test_a_note_marked_do_not_share_with_family_stays_in(self):
        # S012's note is about the family itself; the mentor flagged it for the
        # coach only.
        response = self.call("list_sessions", "P006", "parent", student_id="ST008")
        body = json.dumps(response).lower()
        self.assertNotIn("arguing", body)
        self.assertNotIn("withdrawn", body)
        self.assertNotIn("fees", body)

    def test_a_summary_for_the_family_is_the_only_note_that_travels(self):
        response = self.call(
            "list_sessions", "P003", "parent", student_id="ST003", status="past"
        )
        sessions = response["data"]["sessions"]
        self.assertTrue(sessions)
        for row in sessions:
            self.assertEqual(set(row), {
                "session_id", "student_id", "type", "mentor_name",
                "start", "duration_min", "status", "summary",
            })

    def test_the_guard_refuses_a_payload_that_carries_private_data(self):
        with self.assertRaises(shapes.ResponseLeak):
            shapes.guard({"session": {"internal_note": "do not share"}}, set())
        with self.assertRaises(shapes.ResponseLeak):
            shapes.guard({"students": [{"phone": "+91-90000-10001"}]}, set())
        with self.assertRaises(shapes.ResponseLeak):
            shapes.guard({"text": "+91-90000-20001"}, {"+91-90000-20001"})
        # Nested one level down, where a careless tool would put it.
        with self.assertRaises(shapes.ResponseLeak):
            shapes.guard({"goals": [{"milestones": [{"mentor_id": "M01"}]}]}, set())

    def test_the_guard_allows_the_fields_that_are_meant_to_travel(self):
        shapes.guard(
            {"session": {"mentor_name": "Karan Oberoi", "summary": "Worked on the plan."}},
            {"+91-90000-10001"},
        )

    def test_a_leak_inside_a_tool_is_withheld_rather_than_sent(self):
        from alcovia import catalog

        original = catalog.BY_NAME["get_roadmap"]["handler"]

        def leaky(store, caller, args):
            return {"student_id": "ST001", "internal_note": "a mentor's private view"}

        catalog.BY_NAME["get_roadmap"]["handler"] = leaky
        try:
            response = self.call("get_roadmap", "P001", "parent", student_id="ST001")
        finally:
            catalog.BY_NAME["get_roadmap"]["handler"] = original

        self.assertFalse(response["ok"])
        self.assertEqual(response["error"]["code"], "internal_error")
        self.assertNotIn("private view", json.dumps(response))


if __name__ == "__main__":
    unittest.main()
