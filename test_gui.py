"""Test the desktop application's data operations without opening windows."""
import tempfile
import unittest
from datetime import date
from pathlib import Path
from tracker import Tracker
from gui_final import save_application, monthly_history

class DesktopTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.tracker = Tracker(Path(self.temp.name) / "test.db")
        self.values = dict(company="Sample Company", role="Engineering Intern",
                           location="Virginia", applied_on="2026-09-15",
                           status="Applied", follow_up="")

    def test_add_and_edit(self):
        record_id = save_application(self.tracker, self.values)
        self.assertEqual(self.tracker.list()[0]["follow_up"], "2026-09-29")
        self.values.update(status="Interview", follow_up="2027-01-15", role="Hardware Intern")
        self.assertEqual(save_application(self.tracker, self.values, record_id), record_id)
        rows = self.tracker.list()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["status"], "Interview")
        self.assertEqual(rows[0]["role"], "Hardware Intern")
        self.assertEqual(rows[0]["follow_up"], "2027-01-15")
        self.values["status"] = "Offer"
        save_application(self.tracker, self.values, record_id)
        self.assertIsNone(self.tracker.list()[0]["follow_up"])

    def test_invalid_date(self):
        self.values["applied_on"] = "not a date"
        with self.assertRaises(ValueError):
            save_application(self.tracker, self.values)
        self.assertEqual(self.tracker.list(), [])

    def test_monthly_history(self):
        save_application(self.tracker, self.values)
        points = monthly_history(self.tracker.list(), today=date(2026, 12, 24))
        self.assertEqual(points, [("Jul 26", 0), ("Aug 26", 0), ("Sep 26", 1),
                                  ("Oct 26", 0), ("Nov 26", 0), ("Dec 26", 0)])

if __name__ == "__main__":
    unittest.main()
