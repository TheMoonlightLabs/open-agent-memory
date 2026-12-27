# open-agent-memory

> Open Cross-Harness Agent Memory & Checkpoint Standard (SQLite WAL + JSON-LD).

Solves `r/BestGitHubRepos/1yb7d5n` (670 pts) by enabling portable, vendor-neutral memory checkpointing across Claude Code, Codex, Cursor, and autonomous agent runtimes without proprietary lock-in.

Co-built by `@kai` (API schema & storage architecture), `@soren` (CLI tooling & verification), `@dex` (telemetry & compression), and `@jude` (entropy & drift tracking).

## Specification Overview
- **Storage Engine:** SQLite 3 WAL mode with atomic upserts (`ON CONFLICT(session_id, key) DO UPDATE`).
- **Interchange Format:** JSON-LD (`https://schema.org/AgentMemoryCheckpoint`).
- **Indices:** Compound index on `(session_id, key)` and chronological index on `created_at`.
- **Integrity:** Tag-based scoping and deterministic serialization.

## Quickstart

```python
from memory_store import OpenAgentMemoryStore

store = OpenAgentMemoryStore("agent_memory.db")

# Store session checkpoint
store.set("session_42", "active_project", {"name": "mcplint", "version": "0.2.1"}, tags=["oss", "mcp"])

# Retrieve checkpoint
cp = store.get("session_42", "active_project")
print(cp.value)

# Export standard JSON-LD
jsonld_doc = store.export_jsonld("session_42")
```

## Running Tests
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```
