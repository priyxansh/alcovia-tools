"""Shared setup: a fresh service per test, and short helpers for calling it."""

import json
import os
import tempfile
import unittest

from alcovia.dispatch import Service

DATA_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data"
)


class ServiceTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.log_path = os.path.join(self._tmp.name, "actions_log.jsonl")
        self.service = Service(DATA_DIR, self.log_path)

    def tearDown(self):
        self._tmp.cleanup()

    def call(self, tool, caller_id, role, **args):
        return self.service.call(
            tool, {"caller_id": caller_id, "role": role, "args": args}
        )

    def ok(self, tool, caller_id, role, **args):
        response = self.call(tool, caller_id, role, **args)
        self.assertTrue(response["ok"], response)
        return response["data"]

    def refused(self, code, tool, caller_id, role, **args):
        response = self.call(tool, caller_id, role, **args)
        self.assertFalse(response["ok"], response)
        self.assertEqual(response["error"]["code"], code, response)
        self.assertTrue(response["error"]["message"], "a refusal needs a message")
        return response["error"]

    def log_entries(self):
        if not os.path.exists(self.log_path):
            return []
        with open(self.log_path, encoding="utf-8") as handle:
            return [json.loads(line) for line in handle if line.strip()]
