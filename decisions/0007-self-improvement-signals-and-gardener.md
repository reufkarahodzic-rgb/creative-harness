# 0007: Self-improvement: signals and a weekly gardener, the user approves each change

- **Status:** accepted, built 2026-11-27 (pass 2); friction notes added 2026-11-30 (0014)
- **Date:** 2026-11-27 · **By:** the user, choosing option B of three; signals from session records, also the user's choice the same day

## Ruling
The signals come from the session records Claude Code already keeps on each Mac: once a week `skills/garden/scripts/garden.py` reads the last 7 days (usage over 30) for the user's corrections and numbered notes, gate and guard blocks, rejected calls, QC FAILs, budget refunds, the retro's answers and which skills, cards and workers were used, and beside them the open friction notes the lead filed on purpose (0014). Friction notes, tool calls, blocks, rejected calls, QC FAIL lines, refunds, file reads and spend logs count as they stand. An excerpt found by matching words (a correction, numbered notes, a retro answer) carries its session and line, and counts only after the gardener has read that part of the session (`garden.py context <session:line>`) and confirmed it says what the item claims. No hook records anything on every message for this, and the money and Influee gates stay as they are (a blocked call fires no logging event). The retro proposes at most three lessons per job, as before, and files each as a friction note. Every Monday at 9:00 the `garden` skill starts the `gardener` worker in its own context; it writes one batch of at most ten items to `~/.claude/garden/` and the guard lets it write nothing else. The user answers each item; the lead applies the accepted ones as small edits, one commit each.

Turned down for now: retro only (option A, learns too slowly) and test-gated changes for every skill (option C, kept for the five busiest skills later).

## Why
Research of 2026-11-27 (12 comparable setups and papers): full rewrites collapse a rule set (ACE: 18,282 tokens to 122, accuracy below having no rules), unverified lessons get amplified, and self-editing agents game their own tests (DGM). The setups that hold up capture automatically, promote through a person, keep a small index with hard caps, garden on a schedule, and version everything.

## Reopen if
The weekly batch is regularly empty (learn less often) or regularly over ten items (learn per job instead).
