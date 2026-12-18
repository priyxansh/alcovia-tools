"""The service over real HTTP: the routes, the envelope, and a refusal."""

import json
import threading
import unittest
import urllib.error
import urllib.request

from alcovia.server import make_server
from tests.helpers import ServiceTest


class HttpTest(ServiceTest):
    def setUp(self):
        super().setUp()
        self.server = make_server(self.service, "127.0.0.1", 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        host, port = self.server.server_address[:2]
        self.base = f"http://{host}:{port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        super().tearDown()

    def request(self, method, path, body=None, raw=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        request = urllib.request.Request(
            self.base + path, data=data, method=method,
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.loads(response.read())
        except urllib.error.HTTPError as error:
            return error.code, json.loads(error.read())

    def test_get_tools_lists_all_eight_with_a_schema(self):
        status, body = self.request("GET", "/tools")
        self.assertEqual(status, 200)
        tools = body["data"]["tools"]
        self.assertEqual(len(tools), 8)
        for tool in tools:
            self.assertEqual(set(tool), {"name", "description", "input_schema"})
            self.assertGreater(len(tool["description"]), 80)
            self.assertEqual(tool["input_schema"]["type"], "object")
        self.assertEqual(
            [tool["name"] for tool in tools],
            [
                "list_students",
                "get_roadmap",
                "list_sessions",
                "get_progress",
                "search_faqs",
                "reschedule_session",
                "escalate_to_coach",
                "log_feedback",
            ],
        )

    def test_a_tool_call_comes_back_in_the_envelope(self):
        status, body = self.request(
            "POST",
            "/tools/list_students",
            {"caller_id": "P001", "role": "parent", "args": {}},
        )
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])
        self.assertEqual(body["data"]["students"][0]["student_id"], "ST001")

    def test_a_refusal_is_a_200_with_ok_false(self):
        status, body = self.request(
            "POST",
            "/tools/list_sessions",
            {"caller_id": "P007", "role": "parent", "args": {"student_id": "ST012"}},
        )
        self.assertEqual(status, 200)
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "forbidden")

    def test_an_unknown_tool_is_not_found(self):
        status, body = self.request(
            "POST", "/tools/delete_everything", {"caller_id": "P001", "role": "parent"}
        )
        self.assertEqual(status, 200)
        self.assertFalse(body["ok"])
        self.assertEqual(body["error"]["code"], "not_found")

    def test_a_body_that_is_not_json_is_a_400(self):
        status, body = self.request("POST", "/tools/list_students", raw=b"{oops")
        self.assertEqual(status, 400)
        self.assertEqual(body["error"]["code"], "invalid_request")

    def test_an_empty_body_has_no_identity_and_is_refused(self):
        status, body = self.request("POST", "/tools/list_students", raw=b"")
        self.assertEqual(status, 200)
        self.assertEqual(body["error"]["code"], "forbidden")

    def test_reset_over_http_restores_the_data(self):
        self.request(
            "POST",
            "/tools/reschedule_session",
            {
                "caller_id": "P014",
                "role": "parent",
                "args": {"session_id": "S005", "new_datetime": "2026-12-28T17:30:00+05:30"},
            },
        )
        status, body = self.request("POST", "/reset")
        self.assertEqual(status, 200)
        self.assertTrue(body["ok"])

        _, listed = self.request(
            "POST",
            "/tools/list_sessions",
            {"caller_id": "P014", "role": "parent", "args": {"student_id": "ST014"}},
        )
        starts = [row["start"] for row in listed["data"]["sessions"]]
        self.assertIn("2026-12-29T16:30:00+05:30", starts)

    def test_a_path_the_service_does_not_serve_is_a_404(self):
        status, body = self.request("GET", "/students")
        self.assertEqual(status, 404)
        self.assertEqual(body["error"]["code"], "not_found")


if __name__ == "__main__":
    unittest.main()
