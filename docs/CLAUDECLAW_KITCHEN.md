# ClaudeClaw Kitchen Report
Date: 2026-05-09
Audit run by: `/silver-platter` skill

## TL;DR

Your **Pantry is rich** (5 agents, 7 cron missions, 5 skills, 7 tables, 13 hive entries, 43 memories, full schema for cost/audit/embeddings) but your **Prep Table is empty** — every cron mission re-aggregates raw rows on every fire. Today's ship adds the first two summary tables (`daily_agent_summary`, `weekly_finance_summary`), an aggregator cron, and Critical Path sections on Main + Comms as canonical examples. **Top recommendation**: enforce `## Critical Path` on the remaining three agents (Content, Ops, Research) within 7 days — without SOPs, your agents are improvising every fire.

---

## 🥫 Pantry — Data Sources

| Source | Access | Status | Notes |
|--------|--------|--------|-------|
| `hive_mind` (SQLite) | direct | ✅ | 13 rows, action column populated post-migration |
| `memories` (SQLite) | direct | ✅ | 43 rows, salience populated, blur mode wired |
| `usage` (SQLite) | direct | ✅ | per-turn cost/tokens, indexed by agent+ts |
| `tasks` / `scheduled_tasks` | direct | ✅ | mission control + dashboard editor |
| `audit` table | direct | ✅ | mirrors security/audit.log, indexed |
| `pinned` / `insights` / `embeddings` | direct | ✅ | Gemini 768-dim vectors stored as BLOB |
| Quicken / QuickBooks | manual export | ⚠️ | **Pantry → Plate without Prep Table.** Ops re-pulls every Monday. Silver-platter target. |
| Gmail (Comms) | MCP/API | ⚠️ | Read-live every triage. No daily summary cached. |
| Calendar | MCP/API | ⚠️ | Read-live in morning_brief. Acceptable (small payload, latency-sensitive). |
| Telegram | bridge :3142 | ✅ | bidirectional surface, ExfilGuard-gated |
| Slack | MCP | ✅ | read-only Hermes wrappers |
| Obsidian vault | mounted folder | ✅ | `/Users/jaywest/Library/Mobile Documents/iCloud~md~obsidian/...` (auto-injected for Comms + Content) |
| Meta Ads | `meta-ads` skill | ✅ | already a Plate (daily brief), no silver platter — direct API → narrative |
| Web search / Perplexity | MCP | ✅ | Research's primary tool |

Pantry verdict: **strong inventory, no missing connectors**. The gaps are in the next column.

---

## 🔪 Prep Table — Summaries & Pipelines

### Before today
**Empty.** Every cron mission did its own retrieval + aggregation + synthesis in one shot. That's the 80% retrieval problem in textbook form.

### After today's ship

| Platter | Refresh | Powered by | Consumed by |
|---------|---------|------------|-------------|
| `daily_agent_summary` | 23:55 daily | `scheduler/aggregator.py` (Python, deterministic) | `morning_brief`, Main CP-2, Main CP-3, future "did Comms ship today?" queries |
| `weekly_finance_summary` | Monday 08:00 | Ops weekly review writes back after computing | future weekly reports, board updates, anomaly alerts (no re-pull from Quicken needed) |

### Silver-platter opportunities still open

| Platter | What to summarize | Powered by | Saves |
|---------|-------------------|------------|-------|
| `top_salient_memories_by_agent` | Top-20 by salience, refreshed hourly | extension to `memory/decay.py` | Every session-start memory injection |
| `inbox_daily_state` | Per-day count of {urgent, needs-response, fyi} | Comms aggregator after each triage | Morning brief inbox bullet, weekly Comms report |
| `meta_ads_7d_rollup` | 7-day adset performance, deltas vs prior 7d | extension to `meta-ads` skill | Weekly ad strategy reviews, eliminates 7 daily API pulls |
| `content_calendar_state` | Drafts in flight, scheduled, published this week | extension to `content` agent | Friday content brief generation (currently re-scans Obsidian vault) |
| `youtube_recent_uploads` | Last 5 uploads + view trajectory | new YouTube MCP wrapper | Content's idea generation prompt enrichment |

These are the next 5 wins. Implement in priority order.

---

## 🍽 Plate — Agent Deliverables

| Deliverable | Cadence | Surface | Critical path defined? |
|-------------|---------|---------|------------------------|
| Morning brief | 07:00 daily | Telegram | ✅ Main CP-2 (today) |
| Inbox triage | 09:00 / 13:00 / 17:00 | Telegram | ✅ Comms CP-1 (today) |
| Weekly ops review | Mon 08:00 | Telegram | ❌ TODO — Ops CP-1 |
| Friday research digest | Fri 18:00 | Telegram | ❌ TODO — Research CP-1 |
| Content prompts | 10:30 daily | Telegram | ❌ TODO — Content CP-1 |
| Meta ads brief | 07:30 daily | Telegram | ✅ already detailed in `meta-ads` skill |
| Weekly insights digest | Sun 09:00 | Telegram | ❌ TODO — Research CP-2 |
| Agent suggestions sweep | Fri 17:00 | Telegram (silent if low confidence) | ✅ already detailed in `suggestions` skill |
| Nightly aggregator | 23:55 daily | none (silent unless failure) | ✅ procedurally defined in `scheduler/aggregator.py` |

Plate verdict: **9 active deliverables, 4 with explicit Critical Paths**. The 4 without (Ops, Research × 2, Content) are improvising every fire.

---

## Gaps

- **G1 — Critical Paths missing on Ops, Content, Research.** They have identity sections but no SOPs. Symptom: their cron-fired briefs vary in shape week to week. Recommendation: add `## Critical Path` to each within 7 days, copying the Main/Comms structure.

- **G2 — `weekly_ops_review` rebuilds from Quicken every Monday.** Wasted ~3-4k tokens of context on data pulls before any analysis. Today's `weekly_finance_summary` table is the destination; the cron mission now writes back. Next step: write a Quicken→summary aggregator (analogous to `scheduler/aggregator.py`) so the mission becomes pure narrative.

- **G3 — No session-start hook injecting today's silver platter.** When you open a War Room session, agents don't see today's `daily_agent_summary` row unless they query for it. Recommendation: add a SessionStart hook that pre-injects `SELECT * FROM daily_agent_summary WHERE date = date('now','localtime')` into every agent's first turn.

- **G4 — `content_prompt` mission re-scans the entire Obsidian vault every day at 10:30.** Wasteful and slow. Recommendation: add `content_calendar_state` summary (see Prep Table opportunities) so Content reads ~10 rows instead of grepping a vault.

- **G5 — `morning_brief` previously had no acknowledgment of failure modes.** What happens if Gmail MCP is down? Today's CP-2 spec adds "do not send if any bullet is empty — degrade to fewer bullets." Apply the same degrade-gracefully discipline to other missions in the next pass.

- **G6 — `meta-ads-cli` skill writes to `hive_mind` but not to a summary table.** Every weekly meta-ads strategy session re-pulls 7 days of API data. `meta_ads_7d_rollup` would fix.

- **G7 — Memory blur mode default is OFF, but `daily_agent_summary.sample_prompt` will appear in chat replies.** If you screen-share, you'll leak. Recommendation: wrap `sample_prompt` in `<span class="private">` everywhere it renders, OR turn blur mode default ON for the `#memories` view (already toggleable in the UI).

---

## 30-day plan

| Week | Ship | Why |
|------|------|-----|
| 1 (now) | ✅ silver-platter skill, daily_agent_summary, weekly_finance_summary, aggregator cron, Main+Comms Critical Paths, this kitchen doc | Foundation — gives us the pattern + the first two platters |
| 2 | Critical Paths on Ops, Content, Research; SessionStart hook injecting today's silver platter | Closes G1 + G3 |
| 3 | `top_salient_memories_by_agent` platter + `inbox_daily_state` platter + `content_calendar_state` platter | The next 3 highest-leverage Prep Table additions |
| 4 | Quicken → `weekly_finance_summary` aggregator + `meta_ads_7d_rollup` + privacy mode default-on for screen-share contexts | Closes G2 + G6 + G7 |

If even one of weeks 2–4 slips, the system is still healthier than it was: you have the principle codified in CLAUDE.md, you have the canonical Critical Path examples, and you have a working aggregator pattern to copy.

---

## Decisions to make

- **Should the SessionStart hook inject today's `daily_agent_summary` for ALL agents, or only Main?** Tradeoff: per-agent injection ~150 tokens per session × 5 agents × N sessions/day; Main-only is ~150 tokens × N. Recommend: Main-only first, expand to others if they end up asking "what did I do today?" frequently.
- **`weekly_finance_summary.narrative` — store the agent's full narrative or only the data?** Storing narrative makes it a "true" silver platter (next agent reads + cites without re-prompting Ops); storing data only keeps the table small but every consumer re-narrates. Recommend: store the narrative; truncate to 2000 chars; allow re-generation by deleting the row.
- **Should `/silver-platter` be a global skill (here) or move to your machine-wide `~/.claude/skills/`?** Project-local is faster to iterate; global means every project gets it. Recommend: keep here for now, promote to global when v2 is stable.

---

## How to run again

```bash
# Re-audit (no questions, just analyze the current tree):
# In Claude Code: /silver-platter "quick audit"

# Re-aggregate the silver platters manually:
python -m scheduler.aggregator --since 7d

# Apply the migration (idempotent):
python memory/migrations/2026-05-10-silver-platters.py
```

This document is the authoritative "what's our data foundation" reference for ClaudeClaw. Re-run the skill quarterly to catch drift.
