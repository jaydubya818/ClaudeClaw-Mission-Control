---
name: silver-platter
description: Audit your data foundation, identify silver-platter opportunities (pre-aggregated summaries that save 80% of agent context), and produce a Pantry/Prep Table/Plate kitchen report.
triggers: silver-platter, kitchen audit, data foundation, summary tables, pre-aggregate, critical path, agent SOP
---

# Silver-Platter

Inspired by Mark Kashef's "you can't put sparkly slop on top of foundation slop" methodology.

## The principle

**Agents waste 80% of their context on retrieval and only 20% on synthesis.** The fix is to pre-aggregate the data they always need into "silver platters" — summary tables, summary files, materialized views — so agents arrive at the analysis already holding the pre-chewed data.

Without silver platters, every cron-fired agent re-pulls from the API, re-aggregates the raw rows, then runs out of context before the actual reasoning step. With silver platters, the agent SELECTs three rows from a summary table and spends its full window on the part that needs intelligence.

The kitchen metaphor:
- **Pantry** — raw data sources (APIs, CLIs, files, databases). What ingredients you own.
- **Prep Table** — pre-aggregations, summary tables, materialized views, cron jobs that cook ingredients into platters. Where the work happens.
- **Plate** — the agent-consumable artifacts: morning briefs, weekly reports, drafts, alerts. What gets served.

The bug to hunt: data that lives in the Pantry but has no Prep Table step before it lands on a Plate.

## When to use

Invoke when:
- Setting up a new agentic system from scratch
- An existing system has agents that "feel slow" or "hallucinate often" on routine reports
- A cron mission re-pulls raw API data on every run instead of querying a summary
- An agent's CLAUDE.md describes identity but not its critical path (the SOP it runs every time)
- The user says "audit my data," "what should I summarize," "kitchen report," "silver platter," or asks for a 30-day plan

## Modes

Pick one based on user state:

### Quick audit (5–10 min, no questions)
When the project already has CLAUDE.md, skills, agents, and cron — just analyze what exists.
1. Read the root `CLAUDE.md`.
2. List all `agents/*/CLAUDE.md` and `skills/*/SKILL.md`.
3. Read `scheduler/cron.yaml` (or equivalent).
4. Inspect the database schema (look for `memory/schema.sql`, `db/schema.sql`, `prisma/schema.prisma`, etc.).
5. Produce the kitchen report (output format below).

### Fast-track interview (15 min)
When the user has SOME structure but no clear answers about data sources / consumption surface.
Ask the questions in §Interview, but only the ones marked `[fast]`.

### Thorough interview (~30 min)
When starting from scratch or doing a serious overhaul.
Ask all questions in §Interview.

## Interview

Ask one section at a time. Wait for the answer before moving on. Surface tradeoffs as they come up.

**§1 — How do you make money?** `[fast]`
- What's the business model? (consulting, SaaS, e-comm, services…)
- What are the 1–3 KPIs that, if they moved, would tell you the business is healthy?
- Where do you read those KPIs today? (dashboard, spreadsheet, gut feel?)

**§2 — Where does the data live?** `[fast]`
- For each KPI in §1, where is the source data? (API, CSV exports, a database, a vendor dashboard?)
- For each source, what's the access path: dedicated MCP, REST API, CLI, manual export?
- Any compliance constraints? (HIPAA, SOC2, GDPR, attorney-client privilege?)

**§3 — Where do you want to consume the output?** `[fast]`
- iMessage, Telegram, Slack, email, web dashboard, Obsidian vault, native app?
- Push (the system reaches out) or pull (you ask)?
- Voice or text?

**§4 — What does your day-to-day look like?**
- Walk through a typical Monday morning. What do you check, in what order, and how long does each step take?
- Which 2–3 of those steps would be highest leverage to delegate?

**§5 — What agents do you already have?**
- If none: do not propose 5 agents. Propose 1 or 2 to start. Hire agents like a bootstrapped company hires people.
- If some: list each agent's role, model, and one current weakness.

**§6 — What's your boundary?** `[fast]`
- What must the agents NEVER do? (send money, delete files, publish without approval, reply to unknown senders…)
- What must they ALWAYS do? (cite sources, log to hive_mind, ask before sending…)

## Audit logic — what to look for

When auditing an existing setup:

1. **Pantry inventory** — list every data source the system can already touch (MCPs, CLIs, mounted folders, APIs in env). Mark each: `direct` (queryable now), `imported` (CSVs land in a folder), or `manual` (user pastes).

2. **Cron mission scan** — for each scheduled mission:
   - Does it fetch raw data? (smell — should it read a pre-aggregated summary instead?)
   - Does it re-compute aggregations the same way every run? (silver-platter candidate)
   - How long does it take? (heuristic: if it takes >10s before producing tokens, it's a smell)

3. **Critical path scan** — for each agent's CLAUDE.md:
   - Does it have an explicit "When asked X, do Y, Z, W" SOP block? If not, flag.
   - Is the SOP measurable (verifiable success criteria) or vague (e.g. "be helpful")?

4. **Hook scan** — does the project use session-start, post-compact, or other hooks to inject memory? Most don't. Recommend the obvious ones based on the data sources in §1.

5. **Plate gap** — for every named consumption surface (Telegram, Slack, etc.), is there at least one Plate going there on a cron? If not, the surface is unused.

## Output format — Kitchen Report

Always produce a markdown file at `docs/<PROJECT>_KITCHEN.md` (or where the user wants). Structure:

```markdown
# <Project> Kitchen Report
Date: <iso>

## TL;DR
<3 sentences: state of the foundation, biggest gap, top recommendation.>

## 🥫 Pantry — Data Sources
| Source | Access | Status | Notes |
|--------|--------|--------|-------|
| ...    | ...    | ✅/⚠️/❌ | ... |

## 🔪 Prep Table — Summaries & Pipelines
| Platter | Refresh | Powered by | Consumed by |
|---------|---------|------------|-------------|
| ...     | ...     | ...        | ...         |

(If empty: list silver-platter opportunities — i.e. raw sources that go directly to agents without a prep step.)

## 🍽 Plate — Agent Deliverables
| Deliverable | Cadence | Surface | Critical path defined? |
|-------------|---------|---------|------------------------|
| ...         | ...     | ...     | yes/no                 |

## Gaps
- **G1** — <observation>. Recommend: <action>.
- **G2** — ...

## 30-day plan
| Week | Ship | Why |
|------|------|-----|
| 1    | ...  | ... |

## Decisions to make
- ...
```

Optionally also produce an HTML version (`docs/<PROJECT>_KITCHEN.html`) for visual presentation. Default to markdown unless the user explicitly asks for HTML.

## Anti-patterns to call out

- **Five agents on day one** — propose splits only when one agent is overloaded. Hire like a bootstrapped startup.
- **Skill that does retrieval AND synthesis in one step** — split into two: a Prep skill that writes a summary, and a Plate skill that reads it.
- **CLAUDE.md as a diary** — it's an air-traffic-control document. Identity, surface area, critical paths, hard NOs. Not "here's what I'm thinking today."
- **A "kitchen sink" agent that does everything** — the moment the agent's CLAUDE.md exceeds 200 lines, split.
- **No hooks** — at minimum a session-start hook injecting today's silver platters into context.

## Tools used

- `Read`, `Glob`, `Grep` — to inventory the project
- `Write` — to emit the kitchen report
- The user's existing connectors (read-only) for §2 source discovery if they're connected

## Cost notes

The audit step uses no paid API calls (filesystem reads only). The interview step uses Claude itself; expect ~5–15k tokens for fast-track, ~30–60k for thorough. The 30-day plan generation uses ~3–5k tokens.

## See also

- `cc-ops` — the existing ops skill
- `insights` — the existing memory-insights skill
- Mark Kashef's video that inspired this methodology (the YouTube transcript on agentic data foundations)
- Root `CLAUDE.md` — silver-platter principle is now a global rule; this skill is the tool that enforces it
