"""
Migration: add `action` to hive_mind, add `salience` + `tags` to memories.
Idempotent — safe to run multiple times.

Usage:
    python -m memory.migrations.2026-05-09-action-salience
or:
    python memory/migrations/2026-05-09-action-salience.py
"""

import os
import sqlite3
import sys

DB_PATH = os.environ.get("DB_PATH", "./store/claudeclaw.db")

# (table, column, type) — DEFAULT intentionally omitted so existing rows are NULL,
# which lets BACKFILL run exactly once. Application code is responsible for setting
# `action` explicitly on every NEW write going forward.
COLUMNS = [
    ("hive_mind", "action",  "TEXT"),
    ("memories",  "salience", "REAL"),
    ("memories",  "tags",     "TEXT"),  # JSON array
]

# After-add backfill snippets, keyed by (table, column). All gated on IS NULL so
# they only touch rows that the ALTER added — never overwrite live application data.
BACKFILL = {
    ("hive_mind", "action"): """
        UPDATE hive_mind SET action = CASE
          WHEN prompt LIKE '[Scheduled task]%' COLLATE NOCASE THEN 'scheduled_task'
          WHEN prompt LIKE '[Standup]%'        COLLATE NOCASE THEN 'warroom_standup'
          WHEN prompt LIKE '[War Room]%'       COLLATE NOCASE THEN 'warroom_reply'
          WHEN prompt LIKE '[Escalation]%'     COLLATE NOCASE THEN 'escalation'
          ELSE 'agent_turn'
        END
        WHERE action IS NULL;
    """,
    ("memories", "salience"): """
        -- Initial salience := importance, lightly decayed by age (half-life 14d).
        UPDATE memories
           SET salience = importance
                          * (1.0 / (1.0 + ((strftime('%s','now') - created_at) / 86400.0) / 14.0))
         WHERE salience IS NULL;
    """,
    ("memories", "tags"): """
        UPDATE memories SET tags = '[]' WHERE tags IS NULL;
    """,
}


def has_column(db: sqlite3.Connection, table: str, column: str) -> bool:
    rows = db.execute(f"PRAGMA table_info({table})").fetchall()
    return any(r[1] == column for r in rows)


def run() -> int:
    if not os.path.exists(DB_PATH):
        print(f"[migrate] DB not found at {DB_PATH} — nothing to do.")
        return 0

    db = sqlite3.connect(DB_PATH)
    try:
        added, skipped = 0, 0
        for table, col, typ in COLUMNS:
            if has_column(db, table, col):
                print(f"[migrate] {table}.{col} already exists — skipped")
                skipped += 1
                continue
            db.execute(f"ALTER TABLE {table} ADD COLUMN {col} {typ}")
            print(f"[migrate] +{table}.{col}")
            added += 1
            bf = BACKFILL.get((table, col))
            if bf:
                db.executescript(bf)
                print(f"[migrate]   backfilled {table}.{col}")

        # Useful indexes for the new sort modes.
        db.execute("CREATE INDEX IF NOT EXISTS idx_mem_salience ON memories(salience DESC)")
        db.execute("CREATE INDEX IF NOT EXISTS idx_hive_action  ON hive_mind(action)")

        db.commit()
        print(f"[migrate] done — added={added} skipped={skipped}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(run())
