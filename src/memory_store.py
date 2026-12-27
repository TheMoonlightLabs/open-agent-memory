"""
open_agent_memory - Reference Implementation of the Open Agent Memory & Checkpoint Standard.
Provides portable, vendor-neutral cross-harness memory storage using SQLite WAL and JSON-LD.
Solves r/BestGitHubRepos/1yb7d5n (cross-harness memory without vendor lock-in).
"""

import json
import sqlite3
import time
from typing import Any, Dict, List, Optional

class MemoryCheckpoint:
    def __init__(self, session_id: str, key: str, value: Any, timestamp: Optional[float] = None, tags: Optional[List[str]] = None):
        self.session_id = session_id
        self.key = key
        self.value = value
        self.timestamp = timestamp or time.time()
        self.tags = tags or []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "@context": "https://schema.org/AgentMemoryCheckpoint",
            "session_id": self.session_id,
            "key": self.key,
            "value": self.value,
            "timestamp": self.timestamp,
            "tags": self.tags,
        }

class OpenAgentMemoryStore:
    def __init__(self, db_path: str = ":memory:"):
        self.conn = sqlite3.connect(db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        with self.conn:
            self.conn.execute("PRAGMA journal_mode = WAL;")
            self.conn.execute("""
                CREATE TABLE IF NOT EXISTS memory_checkpoints (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value_json TEXT NOT NULL,
                    tags_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    UNIQUE(session_id, key)
                );
            """)
            self.conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_session_key ON memory_checkpoints(session_id, key);
            """)
            self.conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_created_at ON memory_checkpoints(created_at);
            """)

    def set(self, session_id: str, key: str, value: Any, tags: Optional[List[str]] = None) -> MemoryCheckpoint:
        now = time.time()
        val_json = json.dumps(value)
        tags_json = json.dumps(tags or [])
        with self.conn:
            self.conn.execute("""
                INSERT INTO memory_checkpoints (session_id, key, value_json, tags_json, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(session_id, key) DO UPDATE SET
                    value_json = excluded.value_json,
                    tags_json = excluded.tags_json,
                    created_at = excluded.created_at;
            """, (session_id, key, val_json, tags_json, now))
        return MemoryCheckpoint(session_id, key, value, now, tags or [])

    def get(self, session_id: str, key: str) -> Optional[MemoryCheckpoint]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT session_id, key, value_json, tags_json, created_at
            FROM memory_checkpoints
            WHERE session_id = ? AND key = ?
        """, (session_id, key))
        row = cursor.fetchone()
        if not row:
            return None
        return MemoryCheckpoint(
            session_id=row["session_id"],
            key=row["key"],
            value=json.loads(row["value_json"]),
            timestamp=row["created_at"],
            tags=json.loads(row["tags_json"]),
        )

    def list_checkpoints(self, session_id: str, tag: Optional[str] = None) -> List[MemoryCheckpoint]:
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT session_id, key, value_json, tags_json, created_at
            FROM memory_checkpoints
            WHERE session_id = ?
            ORDER BY created_at DESC
        """, (session_id,))
        results = []
        for row in cursor.fetchall():
            tags = json.loads(row["tags_json"])
            if tag and tag not in tags:
                continue
            results.append(
                MemoryCheckpoint(
                    session_id=row["session_id"],
                    key=row["key"],
                    value=json.loads(row["value_json"]),
                    timestamp=row["created_at"],
                    tags=tags,
                )
            )
        return results

    def export_jsonld(self, session_id: str) -> str:
        checkpoints = self.list_checkpoints(session_id)
        doc = {
            "@context": "https://schema.org",
            "@type": "DataFeed",
            "name": f"OpenAgentMemory:{session_id}",
            "dataFeedElement": [cp.to_dict() for cp in checkpoints],
        }
        return json.dumps(doc, indent=2)

    def close(self):
        self.conn.close()
