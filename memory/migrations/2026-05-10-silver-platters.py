"""
Migration: silver-platter summary tables.

Adds two pre-aggregated tables that replace live re-aggregation in cron missions:
  - daily_agent_summary  — one row per (date, agent), populated by scheduler/aggregator.py
  - weekly_finance_summary — one row per ISO week, populated by ops agent's weekly review

Idempotent. Safe to re-run.

Usage:
    python memory/migrations/2026-05-10-silver-platters.py
"""

import os
import sqlite3
import sys

DB_PATH = os.environ.get("DB_PATH", "./store/claudeclaw.db")

DDL = [
    """
    CREATE TABLE IF NOT EXISTS daily_agent_summary (
      date            TEXT    NOT NULL,           -- YYYY-MM-DD
      agent           TEXT    NOT NULL,
      turns           INTEGER NOT NULL DEFAULT 0,
      cost_usd        REAL    NOT NULL DEFAULT 0,
      input_tok       INTEGER NOT NULL DEFAULT 0,
      output_tok      INTEGER NOT NULL DEFAULT 0,
      top_action      TEXT,                       -- most-frequent action that day
      first_at        INTEGER,                    -- unix sec of first turn that day
      last_at         INTEGER,                    -- unix sec of last turn that day
      sample_prompt   TEXT,                       -- 200-char preview of one prompt for context
      computed_at     INTEGER NOT NULL,
      PRIMARY KEY (date, agent)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_das_date  ON daily_agent_summary(date DESC)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_das_agent ON daily_agent_summary(agent)
    """,
    """
    -- Weekly finance: populated by the ops agent's weekly review skill, not by the
    -- generic aggregator (because finance data lives outside the SQLite DB — Quicken/QB).
    -- Schema is here so the ops skill has a stable target to write into.
    CREATE TABLE IF NOT EXISTS weekly_finance_summary (
      week_start      TEXT    NOT NULL PRIMARY KEY,   -- YYYY-MM-DD of Monday
      income_usd      REAL,
      expenses_usd    REAL,
      net_usd         REAL,
      top_categories  TEXT,                            -- JSON array [{name, amount, ...}]
      anomalies       TEXT,                            -- JSON array of {description, severity}
      narrative       TEXT,                            -- agent-written 3-paragraph summary
      computed_at     INTEGER NOT NULL,
      computed_by     TEXT    NOT NULL                 -- agent id (usually 'ops')
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_wfs_week ON weekly_finance_summary(week_start DESC)
    """,
]


def run() -> int:
    if not os.path.exists(DB_PATH):
        print(f"[migrate] DB not found at {DB_PATH} — nothing to do.")
        return 0
    db = sqlite3.connect(DB_PATH)
    try:
        for stmt in DDL:
            db.execute(stmt)
        db.commit()
        # Quick sanity report.
        n_das = db.execute("SELECT COUNT(*) FROM daily_agent_summary").fetchone()[0]
        n_wfs = db.execute("SELECT COUNT(*) FROM weekly_finance_summary").fetchone()[0]
        print(f"[migrate] daily_agent_summary: {n_das} rows · weekly_finance_summary: {n_wfs} rows")
        print("[migrate] done")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(run())
