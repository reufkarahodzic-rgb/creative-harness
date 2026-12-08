# 0014: The lead files friction notes on purpose; the gardener reads them beside the session records

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27 · **By:** the user, on Claude's proposal (all eight recommendations of the harness v2 map's evidence question accepted)

## Ruling
The lead files a friction note with one shell call (`skills/garden/scripts/friction.py add`) when the user corrects a fault the harness caused, when paid work is thrown away or a step redone for a reason the harness could have prevented, when the user says "note this", and for each retro "Next time" candidate. Workers name the trouble in their reply and the lead decides; taste notes stay word for word in the project's `feedback.md`. A note holds what happened, what was wanted, how to reproduce it and what was already checked, plus the date, project, session and harness file: one file per note in `~/.claude/garden/friction/` on this Mac, nothing to claude.ai or the repo (0008), and the same title again adds a dated "+1" line. The flow reminder adds one line only to a message that looks like a correction or asks for a note; `CLAUDE.md` gains nothing. The gardener reads the open notes beside the session records (0007); a note closes when the user answers a garden item that cites it, or a retro candidate in chat, and a later "+1" opens it again.

## Why
a reference harness files friction on purpose, with a reproduction and a first look, and declined mining sessions; the harness had only the mining half. In the first garden batch (2026-11-27, 9 items, all applied), 6 rested on memory notes Claude wrote after a correction: notes written on purpose carry the weight, but those were unstructured and load into every session of their project. Word matches are the weak part: in 5 of that week's 6 retro lists the captured "answer" was the user's next message on another subject. Cost: a `CLAUDE.md` line would load into the lead and every worker (~55 tokens each); the reminder line costs ~40 tokens per session on average (1.12 correction-looking messages per session of 3+ messages, context audit M4), and a note ~200 tokens when filed.

## Reopen if
The notes stay empty while garden batches keep finding harness faults behind corrections (the lead isn't filing), or the reminder line shows on most messages (the match is too wide).
