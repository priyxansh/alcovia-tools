"""The brief ships one worked example per tool. These are those examples,
run as written, so a change that quietly breaks the documented shape fails here.
"""

import json
import unittest

from tests.helpers import DATA_DIR, ServiceTest


class SampleCallsTest(ServiceTest):
    def test_every_documented_example_returns_the_documented_response(self):
        with open(f"{DATA_DIR}/sample_calls.json", encoding="utf-8") as handle:
            samples = json.load(handle)
        self.assertEqual(len(samples), 8)
        for sample in samples:
            with self.subTest(tool=sample["tool"]):
                self.service.reset()
                self.assertEqual(
                    self.service.call(sample["tool"], sample["request"]),
                    sample["response"],
                )


if __name__ == "__main__":
    unittest.main()
