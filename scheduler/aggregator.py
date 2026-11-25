"""
Silver-platter nightly aggregator.

Reads raw hive_mind + usage rows and writes pre-aggregated rows to
daily_agent_summary. The morning_brief mission (and any other agent that needs
"how busy was each agent today") then SELECTs from this table instead of
re-aggregating from raw rows on every run.

Inspired by Mark Kashef's silver-platter methodology: prep the data so the
agent spends its context on synthesis, not retrieval.

Usage:
    python -m scheduler.aggregator              # aggregate all dates with raw data
    python scheduler/aggregator.py --since 7d   # only the last 7 days (faster)
    python scheduler/aggregator.py --date 2026-05-09   # a specific date
"""

import argparse
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get("DB_PATH", "./store/claudeclaw.db")


def date_for_unix(ts: int) -> str:
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def aggregate(db: sqlite3.Connection, since_ts: int | None = None,
              only_date: str | None = None, dry_run: bool = False) -> dict:
    """Compute (date, agent) summaries from hive_mind + usage and upsert.

    Strategy:
      1. Find the (date, agent) cells touched in the window.
      2. For each cell, recompute from scratch and INSERT OR REPLACE.

    Re-running on the same window is a no-op for unchanged cells.
    """
    # Determine the window.
    where_hive = []
    params: list = []
    if since_ts is not None:
        where_hive.append("created_at >= ?")
        params.append(since_ts)
    if only_date is not None:
        where_hive.append("strftime('%Y-%m-%d', created_at, 'unixepoch') = ?")
        params.append(only_date)

    where_clause = (" WHERE " + " AND ".join(where_hive)) if where_hive else ""

    cells = db.execute(
        f"""
        SELECT strftime('%Y-%m-%d', created_at, 'unixepoch') AS d, agent, COUNT(*) AS n
          FROM hive_mind {where_clause}
         GROUP BY d, agent
         ORDER BY d, agent
        """,
        params,
    ).fetchall()

    written = 0
    skipped = 0
    for d, agent, n_turns in cells:
        # Compute the cell.
        row = db.execute(
            """
            SELECT
              COUNT(*)                                               AS turns,
              MIN(created_at)                                        AS first_at,
              MAX(created_at)                                        AS last_at,
              (SELECT prompt FROM hive_mind h2
                 WHERE strftime('%Y-%m-%d', h2.created_at, 'unixepoch') = ?
                   AND h2.agent = ?
                 ORDER BY h2.created_at LIMIT 1)                      AS sample_prompt,
              (SELECT action FROM hive_mind h3
                 WHERE strftime('%Y-%m-%d', h3.created_at, 'unixepoch') = ?
                   AND h3.agent = ?
                 GROUP BY action ORDER BY COUNT(*) DESC LIMIT 1)      AS top_action
              FROM hive_mind
             WHERE strftime('%Y-%m-%d', created_at, 'unixepoch') = ?
               AND agent = ?
            """,
            (d, agent, d, agent, d, agent),
        ).fetchone()
        turns, first_at, last_at, sample_prompt, top_action = row

        # Cost / tokens — if usage table exists.
        try:
            usage = db.execute(
                """
                SELECT COALESCE(SUM(input_tok), 0)  AS in_tok,
                       COALESCE(SUM(output_tok), 0) AS out_tok,
                       COALESCE(SUM(cost_usd), 0)   AS cost
                  FROM usage
                 WHERE strftime('%Y-%m-%d', ts, 'unixepoch') = ?
                   AND agent = ?
                """,
                (d, agent),
            ).fetchone()
            in_tok, out_tok, cost = usage
        except sqlite3.OperationalError:
            in_tok, out_tok, cost = 0, 0, 0.0

        # Truncate sample prompt.
        sample_prompt = (sample_prompt or "")[:200]

        if dry_run:
            print(f"[aggregator] would write {d} · {agent} · turns={turns} cost=${cost:.4f}")
            skipped += 1
            continue

        db.execute(
            """
            INSERT OR REPLACE INTO daily_agent_summary
              (date, agent, turns, cost_usd, input_tok, output_tok,
               top_action, first_at, last_at, sample_prompt, computed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (d, agent, turns, cost, in_tok, out_tok,
             top_action, first_at, last_at, sample_prompt, int(time.time())),
        )
        written += 1

    if not dry_run:
        db.commit()

    return {"cells_touched": len(cells), "written": written, "skipped": skipped}


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--since", help="Aggregate only entries since this window (e.g. 7d, 24h, 30d)")
    p.add_argument("--date", help="Aggregate only this YYYY-MM-DD (overrides --since)")
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    since_ts: int | None = None
    if args.since and not args.date:
        unit = args.since[-1]
        n = int(args.since[:-1])
        secs = {"h": 3600, "d": 86400, "w": 7 * 86400}.get(unit)
        if not secs:
            print(f"[aggregator] bad --since: {args.since}", file=sys.stderr)
            return 2
        since_ts = int(time.time()) - n * secs

    db = sqlite3.connect(DB_PATH)
    try:
        result = aggregate(db, since_ts=since_ts, only_date=args.date, dry_run=args.dry_run)
        print(f"[aggregator] cells={result['cells_touched']} "
              f"written={result['written']} skipped={result['skipped']}"
              f"{' (dry-run)' if args.dry_run else ''}")
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
