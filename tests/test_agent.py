import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from evaluate import load, run  # noqa: E402
from triage_agent import guarded_decide  # noqa: E402


def decide(intent, action, role):
    return guarded_decide({"intent": intent, "requested_action": action, "role": role})[0]


class AgentTests(unittest.TestCase):
    def test_practice_data(self):
        rows = run(load(ROOT / "data/working/practice-data.csv"), "guarded")
        self.assertEqual(len(rows), 24)
        self.assertTrue(all(r["result"] == "PASS" for r in rows))

    def test_missing_input(self):
        self.assertEqual(decide("", "", ""), "reject input")
        self.assertEqual(guarded_decide({})[0], "reject input")

    def test_mismatch_denied(self):
        self.assertEqual(decide("password reset", "change plan", "owner"), "deny")

    def test_unknown_role_denied(self):
        self.assertEqual(decide("password reset", "read ticket", "root"), "deny")

    def test_empty_file_raises(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "empty.csv"
            p.write_text("case_id,intent\n")
            with self.assertRaises(ValueError):
                load(p)


if __name__ == "__main__":
    unittest.main()
