import csv
import tempfile
import unittest
from pathlib import Path

from tracker import Tracker


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name)
        self.tracker = Tracker(self.path / "test.db")

    def tearDown(self):
        self.temp.cleanup()

    def test_add_and_persistence(self):
        app_id = self.tracker.add("Example Tech", "IT Intern", "Norfolk", "2026-12-01")
        row = Tracker(self.path / "test.db").list()[0]
        self.assertEqual(row["id"], app_id)
        self.assertEqual(row["follow_up"], "2026-12-15")

    def test_search_and_filter(self):
        self.tracker.add("Example Tech", "IT Intern", "Norfolk")
        self.tracker.add("Sample Labs", "Research Intern", "Raleigh")
        self.assertEqual(len(self.tracker.list(search="Raleigh")), 1)
        self.assertEqual(len(self.tracker.list(status="Offer")), 0)

    def test_update_and_stats(self):
        app_id = self.tracker.add("Example Tech", "IT Intern", "Norfolk")
        self.assertTrue(self.tracker.update_status(app_id, "Offer"))
        self.assertEqual(self.tracker.stats()["Offer"], 1)
        self.assertIsNone(self.tracker.list()[0]["follow_up"])

    def test_follow_up(self):
        app_id = self.tracker.add("Example Tech", "IT Intern", "Norfolk", "2026-12-01")
        self.assertEqual(len(self.tracker.due("2026-12-14")), 0)
        self.assertEqual(len(self.tracker.due("2026-12-15")), 1)
        self.assertTrue(self.tracker.reschedule(app_id, "2026-12-30"))
        self.assertEqual(len(self.tracker.due("2026-12-15")), 0)

    def test_export_and_delete(self):
        app_id = self.tracker.add("Example Tech", "IT Intern", "Norfolk")
        self.tracker.export_csv(self.path / "export.csv")
        with open(self.path / "export.csv", encoding="utf-8-sig") as file:
            self.assertEqual(list(csv.DictReader(file))[0]["company"], "Example Tech")
        self.assertTrue(self.tracker.delete(app_id))
        self.assertEqual(self.tracker.list(), [])

    def test_validation(self):
        with self.assertRaises(ValueError):
            self.tracker.add("", "IT Intern", "Norfolk")
        with self.assertRaises(ValueError):
            self.tracker.update_status(1, "Unknown")


if __name__ == "__main__":
    unittest.main()
