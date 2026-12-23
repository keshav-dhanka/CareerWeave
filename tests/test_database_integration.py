"""Integration tests against a REAL MySQL-compatible database.

Skipped unless TEST_DB_HOST is set (CI provides a MySQL service container). It never touches the
database in your .env: it needs its own TEST_DB_* settings, and refuses a database whose name does not
start with "test" because the tests DROP and recreate the tables.

Run locally, for example:
    TEST_DB_HOST=127.0.0.1 TEST_DB_USER=root TEST_DB_PASSWORD=secret TEST_DB_NAME=test_career_weave \
        python -m unittest tests.test_database_integration
"""
import os
import unittest
import uuid
from pathlib import Path

TEST_HOST = os.getenv("TEST_DB_HOST")
SCHEMA = Path(__file__).parent / "fixtures" / "schema.sql"


@unittest.skipUnless(TEST_HOST, "TEST_DB_HOST is not set (no MySQL available)")
class TestDatabaseIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        name = os.getenv("TEST_DB_NAME", "")
        if not name.lower().startswith("test"):
            raise RuntimeError("TEST_DB_NAME must start with 'test': these tests drop and recreate the tables.")
        os.environ.update({
            "DB_HOST": TEST_HOST,
            "DB_PORT": os.getenv("TEST_DB_PORT", "3306"),
            "DB_USER": os.getenv("TEST_DB_USER", "root"),
            "DB_PASSWORD": os.getenv("TEST_DB_PASSWORD", ""),
            "DB_NAME": name,
            "DB_SSL": "false",
        })
        from backend import database_manager as db
        cls.db = db
        db._pool = None  # rebuild the pool from the TEST_* settings above

        conn = db.get_db_connection()
        if conn is None:
            raise RuntimeError("Could not connect to the test database.")
        cursor = conn.cursor()
        for table in ("milestones", "roadmaps", "users"):
            cursor.execute(f"DROP TABLE IF EXISTS {table}")
        for statement in SCHEMA.read_text(encoding="utf-8").split(";"):
            lines = [ln for ln in statement.splitlines() if not ln.strip().startswith("--")]
            if "".join(lines).strip():
                cursor.execute("\n".join(lines))
        conn.commit()
        cursor.close()
        conn.close()

    def setUp(self):
        self.email = f"{uuid.uuid4().hex[:10]}@example.com"
        self.user_id = self.db.create_user("Test User", self.email, "correct horse battery")

    def _roadmap(self, weeks=2):
        from backend.schemas import CareerRoadmap, MilestoneResource, RoadmapNode
        resource = MilestoneResource(title="Docs", type="Article", url_or_query="https://example.com")
        nodes = [
            RoadmapNode(week_number=i, topic=f"Topic {i}", key_objective="o", task="t", difficulty="Beginner",
                        estimated_hours=5, resources=[resource])
            for i in range(1, weeks + 1)
        ]
        return CareerRoadmap(
            target_name="Test User", target_degree="B.Sc", career_goal="Data Analyst", is_feasible=True, domain="Tech",
            feasibility_reasoning="ok", current_skill_level="Beginner", skill_gap_summary="s", total_weeks=weeks, curriculum=nodes,
        )

    def test_create_user_and_lookup(self):
        self.assertIsInstance(self.user_id, int)
        user = self.db.get_user_by_email(self.email)
        self.assertEqual(user["full_name"], "Test User")
        self.assertNotEqual(user["password_hash"], "correct horse battery")
        self.assertTrue(self.db.verify_password("correct horse battery", user["password_hash"]))

    def test_duplicate_email_is_rejected(self):
        self.assertIsNone(self.db.create_user("Other", self.email, "another password"))

    def test_roadmap_round_trip_and_week_locking(self):
        roadmap_id = self.db.save_complete_roadmap(self.user_id, self._roadmap(2))
        self.assertTrue(roadmap_id)

        saved = self.db.get_roadmap_with_progress(self.user_id, roadmap_id)
        self.assertEqual(saved["career_goal"], "Data Analyst")
        first, second = saved["milestones"]
        self.assertFalse(first["is_locked"])
        self.assertTrue(second["is_locked"])  # week 2 stays locked until week 1 is done
        self.assertEqual(first["resources"][0]["title"], "Docs")

        self.assertTrue(self.db.update_milestone_progress(self.user_id, first["id"], True))
        after = self.db.get_roadmap_with_progress(self.user_id, roadmap_id)["milestones"]
        self.assertTrue(after[0]["is_completed"])
        self.assertFalse(after[1]["is_locked"])

    def test_other_users_cannot_read_or_change_a_roadmap(self):
        roadmap_id = self.db.save_complete_roadmap(self.user_id, self._roadmap(1))
        milestone_id = self.db.get_roadmap_with_progress(self.user_id, roadmap_id)["milestones"][0]["id"]
        stranger = self.db.create_user("Stranger", f"x{self.email}", "another password")

        self.assertIsNone(self.db.get_roadmap_with_progress(stranger, roadmap_id))
        self.assertFalse(self.db.update_milestone_progress(stranger, milestone_id, True))
        self.assertFalse(self.db.delete_roadmap(roadmap_id, stranger))

    def test_deleting_a_roadmap_removes_its_milestones(self):
        roadmap_id = self.db.save_complete_roadmap(self.user_id, self._roadmap(2))
        self.assertTrue(self.db.delete_roadmap(roadmap_id, self.user_id))
        conn = self.db.get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM milestones WHERE roadmap_id = %s", (roadmap_id,))
        self.assertEqual(cursor.fetchone()[0], 0)
        cursor.close()
        conn.close()

    def test_deleting_a_user_removes_their_roadmaps(self):
        roadmap_id = self.db.save_complete_roadmap(self.user_id, self._roadmap(1))
        self.assertTrue(self.db.delete_user(self.user_id))
        self.assertIsNone(self.db.get_roadmap_with_progress(self.user_id, roadmap_id))


if __name__ == "__main__":
    unittest.main()
