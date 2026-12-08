# 0013: The lead is asked before a job's first making step when the grill left no handoff

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27 · **By:** the user, in "What do the hooks and check.py enforce in v2, at the time a rule is broken?" (ticket #17) (section 3), on the evidence of "How often do sessions follow the money law, the flow and QC, measured by the order of tool calls?" (ticket #14); built in ticket #23

## Ruling
`hooks/grill-check.py`, a PreToolUse hook on Agent, Write, Edit, MultiEdit, NotebookEdit and Bash, asks the user before the lead's first making step for a job, unless `jobs/<slug>/log.md` holds the grill's handoff (`## Handoff: <date> <time>, grill`, as `job-folder.md` describes). A making step is one of two things. The first is starting a concept-maker, shot-maker, editor or designer, where the job comes from the `jobs/<slug>/` paths in the worker brief; a maker whose brief names no job folder is asked about too. The second is a write into `jobs/<slug>/out/`, by a file tool or by a shell command (a redirect, `cp`, `mv`, `rsync`, `tee`, an ffmpeg or render output, an `-o`/`--out`/`--output` value, or inline code that saves there).

It asks; it never blocks, so a continuation or a round of notes goes ahead with the user's yes. A job is clear for the rest of a session once one making step for it has gone through with that yes, which the session record holds as the call's `permissionDecision`. A refused step is asked again. When several steps for the same job start together and none has gone through yet, each one is asked, so no worker starts unconfirmed. Without a readable session record it asks once per job per session.

It checks the lead only (a call without an `agent_id`), and only under a folder with `jobs/`. It stays out of a folder marked `.claude/own-setup`. Each question appends a line to `~/.claude/harness/gate-events.jsonl`, the gates' shared log (`"gate": "grill", "event": "ask"`), with the session, the call, the jobs, the step and what was missing, for the gardener to count (ticket #37). The flow reminder stays on every message.

## Why
- Before the hook, the grill was followed in 27 of 30 hand-labelled job sessions since 2026-11-09, against a target of at least 95%. Only 36 of the 74 job folders made since then carry a grill handoff (#14). The two confirmed breaks were four workers started before the grill's question (11-18) and a paid voice call made straight away (11-12). A reminder on every message stopped neither.
- An ask leaves room for a continuation or a round of notes, which rightly skip the grill. Order of tool calls alone can't tell a new job from a continuation (#14), so the user decides each case.
- Probed 2026-11-30 in the desktop app, in auto mode, Claude Code 2.1.331. A hook's "ask" on an Agent call reached the user: the record holds `"source":"user_temporary"`, while every other call in that session was settled by the auto-mode classifier. An "ask" on a Write into `jobs/…/out/` reached the user too, although the allow rule `Edit(**/jobs/**)` matches that path.
- "Asked until one step has gone through" rather than "once, at the first step": if three of four workers started together could pass while the first waited for the answer, the 11-18 break would go through untouched.

## Reopen if
The question doesn't reach the user under the lead setting (`"agent": "lead"`, not probed yet). Or the gardener's count shows the asks are mostly yeses on continuations of old folders, so the question has become noise.
