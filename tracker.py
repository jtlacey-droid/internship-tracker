"""Store and manage internship applications using SQLite."""
import csv
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

STATUSES = ("Applied", "Interview", "Offer", "Rejected", "Withdrawn")
DEFAULT_DB = Path(__file__).parent / "applications.db"


class Tracker:
    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = db_path
        with closing(self.connect()) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS applications (
                    id INTEGER PRIMARY KEY,
                    company TEXT NOT NULL,
                    role TEXT NOT NULL,
                    location TEXT NOT NULL,
                    applied_on TEXT NOT NULL,
                    status TEXT NOT NULL,
                    follow_up TEXT
                )
            """)
            db.commit()

    def connect(self):
        db = sqlite3.connect(self.db_path)
        db.row_factory = sqlite3.Row
        return db

    def add(self, company, role, location, applied_on=None):
        company, role, location = (value.strip() for value in (company, role, location))
        if not all((company, role, location)):
            raise ValueError("Company, role and location cannot be empty.")
        applied_on = date.fromisoformat(applied_on) if applied_on else date.today()
        follow_up = applied_on + timedelta(days=14)
        with closing(self.connect()) as db:
            cursor = db.execute(
                """INSERT INTO applications
                   (company, role, location, applied_on, status, follow_up)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (company, role, location, applied_on.isoformat(),
                 "Applied", follow_up.isoformat()),
            )
            db.commit()
            return cursor.lastrowid

    def list(self, status="", search=""):
        # SQL parameters keep user input separate from database commands.
        query = "SELECT * FROM applications WHERE 1=1"
        params = []
        if status:
            if status not in STATUSES:
                raise ValueError("Invalid status.")
            query += " AND status = ?"
            params.append(status)
        if search:
            query += " AND (company LIKE ? OR role LIKE ? OR location LIKE ?)"
            params.extend([f"%{search}%"] * 3)
        query += " ORDER BY applied_on DESC, id DESC"
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(query, params)]

    def update_status(self, application_id, status):
        if status not in STATUSES:
            raise ValueError("Invalid status.")
        with closing(self.connect()) as db:
            cursor = db.execute(
                "UPDATE applications SET status = ?, follow_up = ? WHERE id = ?",
                (status, (date.today() + timedelta(days=14)).isoformat()
                 if status in ("Applied", "Interview") else None, application_id),
            )
            db.commit()
            return cursor.rowcount == 1

    def reschedule(self, application_id, follow_up):
        follow_up = date.fromisoformat(follow_up).isoformat()
        with closing(self.connect()) as db:
            cursor = db.execute(
                """UPDATE applications SET follow_up = ?
                   WHERE id = ? AND status IN ('Applied', 'Interview')""",
                (follow_up, application_id),
            )
            db.commit()
            return cursor.rowcount == 1

    def due(self, today=None):
        today = date.fromisoformat(today) if today else date.today()
        with closing(self.connect()) as db:
            return [dict(row) for row in db.execute(
                """SELECT * FROM applications WHERE follow_up <= ?
                   AND status IN ('Applied', 'Interview')
                   ORDER BY follow_up, id""", (today.isoformat(),)
            )]

    def stats(self):
        results = {status: 0 for status in STATUSES}
        with closing(self.connect()) as db:
            for row in db.execute("SELECT status, COUNT(*) AS total FROM applications GROUP BY status"):
                results[row["status"]] = row["total"]
        return results

    def delete(self, application_id):
        with closing(self.connect()) as db:
            cursor = db.execute("DELETE FROM applications WHERE id = ?", (application_id,))
            db.commit()
            return cursor.rowcount == 1

    def export_csv(self, path):
        fields = ["id", "company", "role", "location", "applied_on", "status", "follow_up"]
        with open(path, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=fields)
            writer.writeheader()
            for row in self.list():
                # Prevent Excel from treating text entered by a user as a formula.
                for field in ("company", "role", "location"):
                    if row[field].lstrip().startswith(("=", "+", "-", "@")):
                        row[field] = "'" + row[field]
                writer.writerow(row)
