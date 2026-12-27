import unittest
import os
import tempfile
from cli import check_memory_db
from memory_store import OpenAgentMemoryStore

class TestMemguardCLI(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test_agent_memory.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_check_empty_or_nonexistent_db(self):
        report = check_memory_db("nonexistent_memory.db")
        self.assertFalse(report["ok"])
        self.assertIn("not found", report["error"])

    def test_check_valid_open_agent_memory_store(self):
        store = OpenAgentMemoryStore(self.db_path)
        store.set(session_id="sess_1", key="fact_1", value={"pref": "dark_mode"}, tags=["ui"])
        store.close()

        report = check_memory_db(self.db_path)
        self.assertTrue(report["ok"])
        self.assertEqual(report["integrity"], "ok")
        self.assertEqual(report["journal_mode"], "wal")
        self.assertEqual(report["record_counts"]["checkpoints"], 1)
        self.assertTrue(report["passed"])

if __name__ == "__main__":
    unittest.main()
