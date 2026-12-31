import unittest

from scripts.capture import keep
from scripts.evidence.__main__ import records, scan, validate


class Proof(unittest.TestCase):
    def test_invalid(self):
        for change in [
            {"stage": "Fake"},
            {"event_id": "../x"},
            {"status": "verified", "exit_code": 1},
            {"artifact_paths": ["missing"]},
            {"input_tokens": -1},
            {"redaction_status": "pending"},
        ]:
            with self.assertRaises(ValueError):
                validate(dict(records()[0], **change))

    def test_capture(self):
        self.assertEqual(
            keep({"type": "turn.completed", "usage": {"input_tokens": 2}})["usage"]["input_tokens"], 2
        )
        self.assertIsNone(keep({"item": {"type": "reasoning"}}))
        with self.assertRaises(ValueError):
            scan("ghp_" + "x" * 32)
