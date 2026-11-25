# Mark's Lab — Gap Audit & Enhancement Roadmap

Date: 2026-05-09
Source: 7 screenshots of Mark's Lab compared against ClaudeClaw `apps/`, `memory/`, `scheduler/`, `security/`.

## TL;DR

Your **data layer already matches or exceeds Mark's Lab** — the SQLite schema has `hive_mind`, `memories.importance`, `pinned`, `insights`, `embeddings` (768-dim Gemini), `audit`, `usage`, `scheduled_tasks`. Mark's Lab's wins are almost entirely in the **presentation layer**: the 3D brain, the agent-color system, the chime-in choreography in War Room, and a polished Memories sort UX.

You also have things they don't: ExfilGuard, importance audit trail, FTS5 keyword fallback, kill-switch architecture, and a real cron scheduler with YAML source-of-truth.

This document covers each screen, what you have, what's missing, what differs, and a prioritized enhancement roadmap.

---

## Screen 1 — Hive Mind (3D brain visualization)

What Mark's Lab shows: a 3D brain with colored regions per agent (purple/blue/green/orange clusters), surrounded by a glowing purple sphere. Agent activity is rendered as colored dots/orbs landing on the corresponding region. Tabs: All / main / meta / comms / content / ops / research. Side card showing region label ("Parietal — Sensing & Int…") with a small pie chart.

What ClaudeClaw has:
- `apps/dashboard/src/routes/hive.ts` returns `nodes` + `edges` + `list` from `hive_mind`. Data shape is graph-ready (agent supernodes + task nodes with `assigned` and `next` edges).
- `apps/dashboard/public/index.html` has a `data-route="hive"` nav link, but the live view (per the existing 2094-line bundle) renders a 2D list, not a 3D brain.

Gap:
- **3D brain WebGL visualization** — missing entirely. Mark's framing is metaphorical (brain regions ≈ agent cognitive specializations), not anatomically accurate. We can replicate cheaply with Three.js: an icosphere with 5–6 regions tinted by agent color, plus particle dots for recent tasks.
- **Agent tab filter** — needs UI; data already supports it.
- **Side stats card** — easy add: aggregate hive entries per agent, show share-of-activity pie.

Verdict: **Largest visible gap, highest demo value, lowest backend lift.** Built in Task #2 below.

---

## Screen 2 — Hive Mind (activity log table)

What Mark's Lab shows: same Hive Mind page, scrolled past the brain — table with columns When | Agent | Action | Summary. Shows entries like "29m ago • research • warroom_reply", "1d ago • meta • session_end". Agent names have a colored dot prefix.

What ClaudeClaw has:
- `hive_mind` table stores prompt + reply but **no `action` field** — Mark's "warroom_reply" / "session_end" are first-class action types in his schema. You currently lose this granularity; everything is implicitly "agent_turn".

Gap:
- Add an `action TEXT` column to `hive_mind` with the action verb (see roadmap §1).
- Build the table view alongside the 3D brain (combined into Task #2).
- Add agent color dot helper from `theme.css`.

---

## Screen 3 — War Room (text mode, /standup)

What Mark's Lab shows: left sidebar = team list (Main, Meta, Comms, Content, Ops, Research) with each agent showing the latest 1-line snippet under its name. Top-left: "TEAM" header with S/M/L size toggle (compact / medium / large layout). Bottom: command palette popup matching `/standup`, hint "Each agent reports — add @-mentions to pick who runs". Empty state in main pane: "Start with a specific question. Mention an agent with @ to talk to them directly."

What ClaudeClaw has:
- `apps/warroom/public/text-mode.html` (313 lines) and `app.js` (199 lines) — exists.
- `apps/warroom/standup.py` and `standup_runner.py` — backend logic for /standup.
- `apps/warroom/delegate.py` — looks like agent routing.

Likely gaps (need to diff against your text-mode.html):
- Per-agent "latest snippet" subtitle in sidebar.
- S/M/L size toggle (probably missing — Mark uses this to fit more agents on a phone screen).
- Slash-command autocomplete popup with description hint.
- Empty-state copy and @-mention onboarding hint.

Verdict: Existing skeleton is right. Apply theme.css + add the three UI deltas above.

---

## Screen 4 — War Room (chime-in conversation)

What Mark's Lab shows: agents post sequential messages, each tagged with a "CHIMING IN" badge (small chip next to timestamp). Active typing indicator: avatar + "synthesizing" placeholder (animated dots). Layout is roomy — wide message bubbles, lots of breathing room, agent avatars on the left.

What ClaudeClaw has:
- `apps/warroom/standup_runner.py` — orchestrates rounds.
- `apps/warroom/pipeline.py` — likely streams agent responses.

Gap:
- "CHIMING IN" status chip — visual only, attach to in-flight messages.
- "synthesizing" placeholder — needs a streaming-state indicator distinct from "typing".
- Roomier message layout (margins, line-height, max-width on bubbles).
- Latest speaker highlight in sidebar (Mark's screenshot shows Meta highlighted green = currently speaking).

Verdict: Backend already does the work. Mostly CSS + a status field on the streaming token frame.

---

## Screen 5 — New Agent wizard (3-step modal)

What Mark's Lab shows: modal overlay on the Agents page. Steps: ① BASICS → ② BOT TOKEN → ③ ACTIVATE. Step 1 fields: Agent ID (slug, "Lowercase letters, numbers, dash/underscore. 30 chars max."), Display Name, Description ("What this agent is responsible for. Used by Gemini auto-assign."), Model dropdown (Sonnet 4.6), Template dropdown (Blank). Right column = "2 suggestions" tab, suggesting agents Gemini thinks Mark should add (the lightbulb icon).

What ClaudeClaw has:
- `apps/dashboard/src/routes/agents.ts` and `apps/dashboard/src/routes/suggestions.ts` already exist — backend has both agents CRUD and Gemini-driven suggestions.
- Agent folders are filesystem-managed (`agents/<name>/CLAUDE.md`) per V3 spec.

Gap:
- A real wizard UI doesn't appear in your 2094-line index.html (it has a `data-route="agents"` link but I'd bet it's a list view, not a creation wizard).
- "Bot token" step is Telegram-specific in Mark's screenshot — yours is the bridge token from `apps/bridge`. Same shape, different label.
- "Template: Blank" implies an agent template gallery. You have `agents/_template/` per CLAUDE.md so the concept exists; needs UI exposure.
- Suggestions chip at top right ("2 suggestions") — backend already in `suggestions.ts`; just needs the chip + drawer.

Verdict: Wire-up job. Consider building this AFTER the Hive view because it touches more files.

---

## Screen 6 — Chat (scheduled task report)

What Mark's Lab shows: chat view of one agent (Comms-style ad reporting). The user prompt has a `[Scheduled task]:` chip prefix, indicating it was fired by cron. The agent reply is mobile-formatted: emoji bullets (🔗 🛒 📺 👀 🏆 ⚠️), no markdown tables, inline per-ad stats with preview links. Bottom row: quick-action buttons "Status update | What's next | Plan today | Recent wins" plus a "[Scheduled task]" chip-tagged input box. Top stats: CTX 16% TURNS TODAY 13.

What ClaudeClaw has:
- `apps/dashboard/src/routes/scheduled.ts` and `scheduler/cron.yaml` — full scheduler.
- `bridge/src/task-runner.ts` — runs the work.
- The Chat view in your index.html (data-route="chat") — likely exists but I haven't audited the prompt-suggestion chip row or the scheduled-task badge.

Gap:
- **Scheduled-task provenance chip** — when a turn was triggered by cron, the message bubble should display where it came from (which scheduled mission, last run, next run).
- **Prompt suggestion chips** — quick replies under the input. These are Mark's defaults; you can make yours dynamic per-agent based on the last reply.
- **CTX / TURNS HUD** at the top — show context-window percentage and turns-today as a thin status bar. You have `usage` table, so this is just a `/api/usage/today?agent=X` aggregate.
- **Mobile-friendly format guidance** — your skill files (`agents/comms/CLAUDE.md`) should include this directive. Add to roadmap.

Verdict: All backend present; UI polish.

---

## Screen 7 — Memories (Importance / Salience / Recent + Pinned/Insights/Blurred)

What Mark's Lab shows: left = nav (you have this). Main = sortable memory list. Top toolbar: filter input on the left, three sort tabs in the middle (Importance / Salience / Recent), right toolbar (Pinned / Insights / Blurred). Each row: collapse arrow, blurred memory text (privacy mode!), tag chips beneath, importance score badge (e.g., 10.00 / 0.95 / 0.90 / 0.80), thin salience bar with numeric value (8.85, 4.55, 0.05…), time-ago.

What ClaudeClaw has:
- `memories` table with `importance REAL`, `kind`, `created_at`, `last_seen_at`, indexed.
- `pinned` table for never-decay items.
- `insights` table for higher-order observations.
- `importance_audit` trail (Mark doesn't show one; you have it — you should expose it).
- `embeddings` for semantic search.
- `memory/decay.py` — handles salience decay (Mark calls this Salience).

Gap:
- **Salience ≠ Importance.** Mark distinguishes them: Importance is the static long-term score (0–10), Salience is the recency-decayed score that drives in-context injection. Your schema only has `importance`. Add a derived/cached `salience` column updated by `memory/decay.py` (it probably computes this in-flight today).
- **Sort tabs** — easy UI add. Backend route `memory.ts` already returns importance; add `sort=importance|salience|recent`.
- **Pinned / Insights / Blurred toolbar** — 3 filters that already map to existing tables (`pinned`, `insights`) or a UI mode (`blurred` = privacy mode that masks content unless hovered).
- **Privacy/blur mode** — net-new. Useful for screen-shares and screenshots. Default OFF, persist in localStorage.
- **Tag chips** — your memories don't currently have explicit tags. Mark probably extracts them via Gemini. Add an optional `tags JSON` column or derive from `kind`.

Verdict: Roughly half a day of work to bring Memories to parity + ship privacy mode.

---

## Cross-cutting differences (Mark's Lab vs ClaudeClaw)

What Mark's Lab does that you don't:
1. **Per-agent color system** applied consistently across all views (sidebar dot, log row, brain region, chat avatar). Yours has the colors in `:root` but no agent→color mapping convention.
2. **Glanceable "latest activity" subtitle** under every agent name in War Room sidebar.
3. **3D brain metaphor** — frames agents as parts of a single cognitive system, not silos.
4. **Action vocabulary** — every hive entry has a typed action (warroom_reply, session_end, etc.), not just freeform prompt/reply.
5. **Privacy/blur mode** for screenshots and demos.
6. **Suggestion chips** under chat input — opinionated next-step prompts.

What ClaudeClaw does that Mark's Lab doesn't (visible in screenshots):
1. **ExfilGuard** — outbound secret scanning before send.
2. **Allowlist gating** — silent zero-response for non-allowed chat IDs.
3. **Importance audit trail** — `importance_audit` table tracks every score change with reason.
4. **FTS5 keyword fallback** — when embeddings miss, full-text matches still find the memory.
5. **Cron YAML as source of truth** — coexists with editable `scheduled_tasks` table; ops people can `git diff` mission changes.
6. **Kill switches** — `MISSION_AUTO_ASSIGN_ENABLED`, `SCHEDULER_ENABLED`, kill phrase.
7. **Real cost footer per reply** — `[$0.0X · 1.2k tokens]`. Mark's screenshots don't show one.

These are differentiators. Don't drop them when copying his look.

---

## Enhancement roadmap (prioritized)

### P0 — ship in the next 1-2 days
1. **3D Hive Mind brain** — `apps/dashboard/public/hive.html`. Three.js icosphere + agent-tinted regions + activity orbs + agent tabs + bottom log table. *Built in Task #2.*
2. **Theme tokens + agent color system** — `apps/dashboard/public/theme.css`. Centralize the per-agent color map so every view inherits. *Built in Task #3.*
3. **Add `action TEXT` column to `hive_mind`** — small migration so log rows show "warroom_reply" / "scheduled_task" / "session_end" instead of inferring.
4. **Memories sort tabs** — `?sort=importance|salience|recent` on `memory.ts`; UI tabs in Memories view.
5. **Salience as a column** — extend `memory/decay.py` to write `salience REAL` back to `memories`. Avoids recomputing on every read.

### P1 — next week
6. **Privacy/blur mode** — toggle in top-right of dashboard, persists in localStorage, applies a CSS `filter: blur(4px)` to `.private` content with hover-to-reveal.
7. **Per-agent latest-activity subtitle** in War Room sidebar — pull last `hive_mind.reply` truncated to ~40 chars.
8. **War Room "CHIMING IN" badge + "synthesizing" indicator** — CSS chips wired to streaming state.
9. **New Agent wizard** — 3-step modal on Agents page. Bot token step writes to `agents/<id>/.env`, Activate step calls `bridge` to hot-reload.
10. **Suggestion chips under chat input** — render last-3 default actions per agent (e.g., Comms gets "Inbox triage / Draft reply / Schedule follow-up").

### P2 — strategic, not just parity
11. **Voice mode for War Room** — you already have `pcm-worklet.js`. Add WebRTC duplex so Mark's "audio standup" is live.
12. **Hive Mind replay** — given a date range, animate the activity orbs landing on the brain in time-lapse. Useful for retros.
13. **Salience decay tuner** — UI slider that previews how a half-life change reorders the Memories list before commit.
14. **Embedding-backed memory search box** — top-of-app search that uses `embeddings` table for semantic, with FTS5 as fallback. Show both ranks side by side.
15. **Importance audit drawer** — click any memory's importance badge → see history (old → new, reason, ts) from `importance_audit`.
16. **Cost footer + cost forecast widget** — small chart in sidebar showing today's spend per agent against a 7-day average. You have `usage`; Mark's screenshots have nothing comparable.
17. **Allowlist + ExfilGuard status pills** in the sidebar service section, alongside Bridge/War Room/Meetings — show count of blocked attempts so the user feels the security layer working.
18. **Kill-switch panel** in Settings — toggle the env vars from UI, with audit trail entry on flip.
19. **Mission template gallery** — `agents/_template/` already exists. Surface as a New Agent wizard step 3 with cards (Reactive bot / Daily reporter / Inbox triage / Research crawler).
20. **Cross-agent context preview** — when one agent escalates to another (Main → Research), show the bridge note in War Room as a system-style line. Makes the hive metaphor real.

### P3 — speculative, only if time
21. **Generative agent avatars** — let users drop a photo, generate a stylized avatar matching the agent's color region.
22. **Public-facing mission status page** — expose a single read-only URL (with PIN) you can share with a co-founder so they see the agent fleet without a Cowork session.
23. **Mobile PWA wrapper** — install the dashboard as a phone app; quick-action chips become the home screen.

---

## Screen 8 — War Room hub (6-tile selector)

What Mark's Lab shows: clean tile grid on the War Room landing page. Six tiles, two columns: Voice (mic icon, "Live voice meeting with all agents in the same Gemini Live session…"), Text ("Threaded text meeting with full transcript, agent intervener routing, SSE streaming…"), Live Meetings (camera, "Send an agent into a Google Meet via Pika, or create a Daily.co room…"), Voice config ("Per-agent Gemini Live voice picker…"), Standup roster (people, "Pick which agents run /standup and /discuss, in what order, and how many speak per turn"), Open in classic ("Voice and text War Room pages from the legacy dashboard, served by the same backend").

What ClaudeClaw has: previously you went straight from the dashboard nav to `text-mode.html`. No hub.

Built today: `apps/warroom/public/hub.html` — same 6 tiles, ⌘1-6 keyboard shortcuts, health-check pill that turns amber when the warroom server isn't running, stub-detection that auto-disables tiles whose target route 404s and surfaces a TODO note inline. Wired:
- **Text** → existing `/text-mode.html`
- **Open in classic** → existing `/index.html`
- Voice / Live Meetings / Voice config / Standup roster → stubs that gracefully degrade until you add the routes to `apps/warroom/server.py`

## Screen 9 — War Room slash-command palette (full set)

What Mark's Lab shows: typing `/` in the composer pops a floating panel above the input listing all available commands. Six commands visible: `/standup [@agent ...]`, `/discuss [@agent ...] <topic>`, `/pin <agent>`, `/unpin`, `/clear`, `/end`. Each row: command name (mono purple), args grammar (mono gray), description (text gray). The currently-selected row is highlighted purple.

What ClaudeClaw had: `text-mode.html` already implemented `/standup` and `/discuss` with `runSlash()` but with no autocomplete UI — discoverability was a one-line hint at the bottom.

Built today (extended `text-mode.html`):
- `COMMANDS` registry (single source of truth, used by both palette and runner).
- Floating `.cmd-pop` palette: shows on `/`, filters live as you type, ↑↓ navigate, Tab/Enter inserts, Esc closes.
- Tab on a no-args command runs it; Tab on a `<arg>`-bearing command inserts a template with cursor positioned at args.
- Implemented all 6 commands. `/standup`+`/discuss` keep existing stub behavior. `/pin`+`/unpin` are fully functional and reuse the existing pinnedAgent state. `/clear` confirms then logs (TODO: POST `/api/clear` to warroom server). `/end` confirms then bounces to the new hub.

---

## Open questions for you

- Do you want **action vocab on hive_mind** (P0 #3) standardized? Suggested set: `agent_turn`, `warroom_reply`, `scheduled_task`, `escalation`, `session_end`, `kill_switch_flip`. Easy to extend later but worth fixing the seed list now.
- For the **3D brain**, do you want region positions to be **stable per agent** (Main always top-front, Research always back) or **organic** (clustering by current activity)? Stable is more readable; organic is more impressive.
- Privacy/blur mode — **on by default** or **off**? On by default protects screenshares but adds friction every time you open the app.
- War Room hub — should `Voice` route to a brand-new Pipecat+Gemini Live page, or extend the existing `apps/warroom/server.py` (which already has the PCM worklet)? The PCM worklet suggests you have most of the audio plumbing already.
- `/clear` semantics — Mark resets the per-agent session context. ClaudeClaw's equivalent is dropping the in-memory turn history; should it ALSO clear pinned memories injected for that session, or leave them?

---

## Screen 10 — Memories (Importance / Salience / Recent + Pinned/Insights/Blurred)

Shipped today: `apps/dashboard/public/memories.html`.

What's there now:
- **Sort tabs**: Importance | Salience | Recent (persists in localStorage).
- **Filter pills**: Pinned (only memories matching a `pinned` row), Insights (rows from `insights` table — different shape, salience always 0), Blurred (toggles privacy mode on `<body>` — uses `theme.css` `.private` blur with hover-to-reveal).
- **Each row**: collapse arrow, content (blur-eligible), tag chips beneath, importance score (0-10 scale to match Mark's screenshot — internally still 0-1), salience bar with numeric, time-ago. Click a row to expand its full content.
- **Filter input** (top-left) — debounced 180ms substring match on content.
- **Pin marker** on rows whose agent has a global or matching pinned entry.

Wired to a new `/api/memory/list` endpoint (added to `memory.ts`):
- `?sort=importance|salience|recent` — controls ORDER BY.
- `?filter=pinned|insights|all` — joins `pinned` or queries `insights`.
- `?agent=<id>` and `?q=<text>` — optional narrowing.
- **Tolerant of missing columns** — if the migration hasn't run yet, salience is computed inline as `importance * (1 / (1 + age_days/14))`. Once you run the migration, the route reads the cached column instead.

## Round 2 — files shipped

```
docs/MARKS_LAB_AUDIT.md                                ← this doc (now covers 10 screens)
apps/dashboard/public/theme.css                        ← shared tokens + agent color system + privacy/blur mode
apps/dashboard/public/hive.html                        ← 3D brain + activity log + breakdown sidebar
apps/dashboard/public/memories.html                    ← Importance/Salience/Recent + Pinned/Insights/Blurred (NEW)
apps/dashboard/src/routes/memory.ts                    ← +/list endpoint with sort/filter (modified)
apps/dashboard/public/index.html                       ← hive + memories routes now iframe new pages (modified)
apps/warroom/public/hub.html                           ← 6-tile War Room selector
apps/warroom/public/text-mode.html                     ← extended with full slash-command palette
memory/migrations/2026-05-09-action-salience.py        ← adds hive_mind.action + memories.salience + memories.tags (NEW)
```

## To activate the round-2 changes

1. **Apply the migration** (idempotent — re-run safe):
   ```
   python memory/migrations/2026-05-09-action-salience.py
   ```
   This adds `hive_mind.action`, `memories.salience`, `memories.tags`, backfills all three from existing data, and creates two indexes. Verified in tests: backfills `[Scheduled task]` → `scheduled_task`, `[War Room]` → `warroom_reply`, etc.

2. **Restart the dashboard** so `memory.ts` picks up the new `/list` route:
   ```
   cd apps/dashboard && npm run dev
   ```

3. **Update bridge writes** to set `action` on every new `hive_mind` row (otherwise new rows will be NULL — which the inferAction() helper still handles, but losing the typed action defeats the column's purpose). Suggested patch sites: `apps/bridge/src/task-runner.ts`, `apps/bridge/src/standup.ts`, `apps/warroom/standup_runner.py`.

4. **Visit** `http://localhost:3141/#hive` and `#memories` — both now render the polished views inside an iframe of the existing nav. To restore the legacy views, comment out the `iframe`/`return` block at the top of `renderHive()` and `renderMemories()` in `index.html` (legacy code is preserved underneath).

5. **Visit** `http://localhost:7860/hub.html` for the War Room hub. To make it the warroom landing page, change the `/` handler in `apps/warroom/server.py` to serve `hub.html` instead of `index.html`.
