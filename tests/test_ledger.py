import tempfile
import unittest
from pathlib import Path

from lifeos.ledger import LedgerError, append_event, read_events, verify


class LedgerTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "events.jsonl"
        append_event(self.path, "decision_created", {"option": "a"})
        append_event(self.path, "baseline_recorded", {"option": "b"})

    def test_append_and_read(self):
        first, second = read_events(self.path)
        self.assertEqual(second["prev_hash"], first["hash"])
        self.assertEqual(verify(self.path), {
            "ok": True, "records": 2, "last_hash": second["hash"], "last_seq": 2,
        })

    def test_edited_payload_is_rejected(self):
        original = self.path.read_text()
        self.path.write_text(original.replace('"option":"a"', '"option":"b"', 1))
        with self.assertRaises(LedgerError) as error:
            verify(self.path)
        self.assertEqual(error.exception.code, "ledger_hash_mismatch")
