import unittest
from scripts.capture import keep
from scripts.evidence.__main__ import records, validate, scan

class Proof(unittest.TestCase):
    def test_invalid(self):
        for change in [dict(stage="Fake"),dict(event_id="../x"),dict(status="verified",exit_code=1),dict(artifact_paths=["missing"]),dict(input_tokens=-1),dict(redaction_status="pending")]:
            with self.assertRaises(ValueError):
                validate(dict(records()[0],**change))
    def test_capture(self):
        self.assertEqual(keep({"type":"turn.completed","usage":{"input_tokens":2}})["usage"]["input_tokens"],2)
        self.assertIsNone(keep({"item":{"type":"reasoning"}}))
        with self.assertRaises(ValueError): scan("ghp_"+"x"*32)
