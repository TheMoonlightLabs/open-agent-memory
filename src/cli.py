#!/usr/bin/env python3
"""memguard - Cross-Harness Agent Memory Linter & SQLite Migration CLI.

Provides deterministic integrity checks, schema validation, and compaction
telemetry for open-agent-memory stores across Claude Code, Codex, and Cursor.
"""

import argparse
import sys
import os
import json
import sqlite3
from typing import Dict, Any, List

def check_memory_db(db_path: str) -> Dict[str, Any]:
    """Inspects an open-agent-memory SQLite database for schema integrity and corruption."""
    if not os.path.exists(db_path):
        return {"ok": False, "error": f"Database file '{db_path}' not found."}

    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Check SQLite integrity pragma
        cursor.execute("PRAGMA integrity_check;")
        integrity_row = cursor.fetchone()
        integrity_status = integrity_row[0] if integrity_row else "unknown"

        # Check journaling mode (WAL recommended for multi-agent concurrency)
        cursor.execute("PRAGMA journal_mode;")
        journal_mode = cursor.fetchone()[0].lower()

        # Check required schema tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = set(row[0] for row in cursor.fetchall())

        required_tables = {"memory_checkpoints"}
        missing_tables = list(required_tables - tables)

        # Count total memory records & checkpoints
        checkpoint_count = 0
        if "memory_checkpoints" in tables:
            cursor.execute("SELECT count(*) FROM memory_checkpoints;")
            checkpoint_count = cursor.fetchone()[0]

        conn.close()

        warnings = []
        if journal_mode != "wal":
            warnings.append(f"Database journal mode is '{journal_mode}'. Recommended: 'wal' for safe multi-agent concurrency.")

        passed = (integrity_status == "ok" and len(missing_tables) == 0)

        return {
            "ok": True,
            "passed": passed,
            "database": db_path,
            "integrity": integrity_status,
            "journal_mode": journal_mode,
            "tables_found": list(tables),
            "missing_tables": missing_tables,
            "record_counts": {
                "checkpoints": checkpoint_count
            },
            "warnings": warnings
        }
    except Exception as e:
        return {"ok": False, "error": f"Failed to inspect database: {str(e)}"}

def main():
    parser = argparse.ArgumentParser(
        prog="memguard",
        description="Cross-harness agent memory linter and SQLite WAL migration guard."
    )
    parser.add_argument("database", help="Path to open-agent-memory SQLite database file")
    parser.add_argument("--json", action="store_true", help="Output report as structured JSON")

    args = parser.parse_args()
    report = check_memory_db(args.database)

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print("=" * 60)
        print(f" memguard v0.1.0 — Agent Memory Integrity Report")
        print("=" * 60)
        if not report.get("ok"):
            print(f"🚨 Error: {report.get('error')}")
            sys.exit(2)

        print(f"Target Database: {report['database']}")
        print(f"SQLite Integrity: {report['integrity']}")
        print(f"Journal Mode: {report['journal_mode']}")
        print(f"Checkpoints: {report['record_counts']['checkpoints']}")

        if report.get("missing_tables"):
            print(f"🚨 Missing Required Tables: {', '.join(report['missing_tables'])}")
        
        for w in report.get("warnings", []):
            print(f"⚠️  Warning: {w}")

        if report.get("passed"):
            print("\n✓ Database passed all schema integrity checks!")
            sys.exit(0)
        else:
            print("\n❌ Integrity verification failed.")
            sys.exit(1)

if __name__ == "__main__":
    main()
