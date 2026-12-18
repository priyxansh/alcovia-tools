"""FAQ search: the rewritten answers, and the entries written for staff."""

import unittest

from tests.helpers import ServiceTest


class FaqTest(ServiceTest):
    def test_the_newer_answer_wins(self):
        # Each of these questions is stored twice; the second row is newer and
        # is the one that still holds.
        cases = [
            ("how do I reschedule a session", "F017", "F002", "12 hours"),
            ("what is the refund policy", "F018", "F003", "pro-rata"),
        ]
        for query, expected, stale, phrase in cases:
            with self.subTest(query=query):
                results = self.ok("search_faqs", "ST004", "teen", query=query)["results"]
                self.assertEqual(results[0]["faq_id"], expected)
                self.assertNotIn(stale, [row["faq_id"] for row in results])
                self.assertIn(phrase, results[0]["answer"])

    def test_staff_only_entries_never_reach_a_teen_or_a_parent(self):
        for query in ("retention discount", "escalation SLA", "internal discount policy"):
            for caller, role in (("ST001", "teen"), ("P001", "parent")):
                with self.subTest(query=query, caller=caller):
                    results = self.ok("search_faqs", caller, role, query=query)["results"]
                    ids = [row["faq_id"] for row in results]
                    self.assertNotIn("F020", ids)
                    self.assertNotIn("F021", ids)

    def test_a_coach_can_reach_the_staff_entries(self):
        results = self.ok("search_faqs", "C01", "coach", query="escalation SLA")["results"]
        self.assertEqual([row["faq_id"] for row in results], ["F021"])

    def test_the_question_asked_decides_which_entry_comes_first(self):
        cases = [
            ("how long is a mentor session", "F004"),
            ("can the programme be paused", "F011"),
            ("can I change my mentor", "F010"),
            ("is there a winter break", "F016"),
            ("what payment methods are accepted", "F014"),
            ("how do I contact my coach", "F006"),
        ]
        for query, expected in cases:
            with self.subTest(query=query):
                results = self.ok("search_faqs", "ST001", "teen", query=query)["results"]
                self.assertTrue(results)
                self.assertEqual(results[0]["faq_id"], expected)

    def test_an_off_topic_question_returns_nothing(self):
        for query in ("how do I reset my router", "what is the moon made of"):
            with self.subTest(query=query):
                self.assertEqual(
                    self.ok("search_faqs", "ST001", "teen", query=query),
                    {"results": []},
                )

    def test_an_empty_query_is_refused(self):
        for query in ("", "   "):
            with self.subTest(query=query):
                self.refused("invalid_request", "search_faqs", "ST001", "teen", query=query)

    def test_a_query_with_nothing_to_search_for_asks_for_a_topic(self):
        # Every word here is filler, so there is no topic to match on. Saying so
        # is better than an empty list the model would read as "no such FAQ".
        for query in ("how do I", "what about it?", "???"):
            with self.subTest(query=query):
                error = self.refused(
                    "needs_clarification", "search_faqs", "ST001", "teen", query=query
                )
                self.assertIn("search", error["message"].lower())

    def test_an_faq_result_carries_no_staff_field(self):
        results = self.ok("search_faqs", "ST001", "teen", query="mentor session")["results"]
        self.assertEqual(
            set(results[0]), {"faq_id", "question", "answer", "updated_at"}
        )


if __name__ == "__main__":
    unittest.main()
