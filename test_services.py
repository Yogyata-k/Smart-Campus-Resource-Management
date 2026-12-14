"""Basic automated tests. Uses a temporary database path."""
import tempfile
import unittest
from pathlib import Path
from datetime import date, timedelta
from src import database
from src.auth import register_user
from src.services import add_resource, create_booking, cancel_booking, list_bookings

class CampusServiceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(cls.temp_dir.name) / "test.db"
        database.initialize_database()
        cls.user = register_user("Test Student", "student@example.com", "TestPass123")
        cls.resource_id = add_resource("TEST-1", "Test Room", "Classroom", 25, "Block T")

    def test_duplicate_resource_code_rejected(self):
        with self.assertRaises(ValueError):
            add_resource("test-1", "Duplicate", "Classroom", 20, "Block T")

    def test_booking_and_conflict_detection(self):
        day = (date.today() + timedelta(days=2)).isoformat()
        booking_id = create_booking(self.resource_id, self.user["user_id"], day, "09:00", "10:00", "Project meeting")
        self.assertGreater(booking_id, 0)
        with self.assertRaises(ValueError):
            create_booking(self.resource_id, self.user["user_id"], day, "09:30", "10:30", "Overlapping meeting")

    def test_end_before_start_rejected(self):
        day = (date.today() + timedelta(days=3)).isoformat()
        with self.assertRaises(ValueError):
            create_booking(self.resource_id, self.user["user_id"], day, "11:00", "10:00", "Invalid")

    def test_cancel_preserves_history(self):
        day = (date.today() + timedelta(days=4)).isoformat()
        booking_id = create_booking(self.resource_id, self.user["user_id"], day, "12:00", "13:00", "Review")
        cancel_booking(booking_id, user_id=self.user["user_id"])
        rows = [b for b in list_bookings(user_id=self.user["user_id"]) if b["booking_id"] == booking_id]
        self.assertEqual(rows[0]["status"], "cancelled")

    @classmethod
    def tearDownClass(cls):
        cls.temp_dir.cleanup()

if __name__ == "__main__":
    unittest.main()
