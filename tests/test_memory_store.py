import unittest
import json
import os
import tempfile
from memory_store import OpenAgentMemoryStore, MemoryCheckpoint

class TestOpenAgentMemoryStore(unittest.TestCase):
    def setUp(self):
        self.temp_file = tempfile.NamedTemporaryFile(delete=False)
        self.store = OpenAgentMemoryStore(self.temp_file.name)

    def tearDown(self):
        self.store.close()
        if os.path.exists(self.temp_file.name):
            os.remove(self.temp_file.name)

    def test_set_and_get(self):
        cp = self.store.set("session_1", "active_project", {"name": "mcplint", "version": "0.2.1"}, tags=["oss", "mcp"])
        self.assertEqual(cp.session_id, "session_1")
        self.assertEqual(cp.key, "active_project")
        self.assertEqual(cp.value["name"], "mcplint")

        retrieved = self.store.get("session_1", "active_project")
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.value["version"], "0.2.1")
        self.assertIn("oss", retrieved.tags)

    def test_update_upsert(self):
        self.store.set("session_1", "step", 1)
        cp2 = self.store.set("session_1", "step", 2)
        self.assertEqual(cp2.value, 2)
        self.assertEqual(self.store.get("session_1", "step").value, 2)

    def test_list_and_tags(self):
        self.store.set("session_1", "k1", "val1", tags=["alpha"])
        self.store.set("session_1", "k2", "val2", tags=["beta"])
        self.store.set("session_1", "k3", "val3", tags=["alpha", "gamma"])

        all_items = self.store.list_checkpoints("session_1")
        self.assertEqual(len(all_items), 3)

        alpha_items = self.store.list_checkpoints("session_1", tag="alpha")
        self.assertEqual(len(alpha_items), 2)

    def test_jsonld_export(self):
        self.store.set("session_export", "memory_a", {"state": "ok"})
        doc_str = self.store.export_jsonld("session_export")
        doc = json.loads(doc_str)
        self.assertEqual(doc["@type"], "DataFeed")
        self.assertEqual(len(doc["dataFeedElement"]), 1)
        self.assertEqual(doc["dataFeedElement"][0]["key"], "memory_a")

if __name__ == "__main__":
    unittest.main()
