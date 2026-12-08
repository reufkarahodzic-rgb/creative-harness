---
name: garden
description: The harness's weekly gardener. Runs the gardener worker on the week's sessions to propose small, evidence-backed improvements, then applies the ones the user accepts. Use when the user says garden, run the gardener, review the garden, set up the weekly gardener, or a garden batch is waiting.
---

The learning loop of the harness (decisions 0007, 0014): the evidence comes from this Mac's session records and the friction notes the lead files, the `gardener` worker proposes, the user answers each item, and the lead applies what was accepted. Weekly the evidence also sets each agent's start cost against its cap and counts the gates' own events; once every four weeks the gardener runs the rule-following counter (`scripts/replay.py`, through `garden.py rates`) and reads about 20 sessions itself for the grill (decision 0028). Every script here writes only into `~/.claude/garden/`. Three branches: set up the weekly task, run it, or review a batch.

## Set up the weekly gardener

On a Mac without the task (`install.sh` lists it as missing), create the scheduled task with the values in [`scheduled-task.md`](scheduled-task.md), word for word. Tell the user it runs while the app is open, or at the next launch.

## Run the gardener

The weekly scheduled task and "run the gardener" start here.

1. Start the `gardener` worker with: "Write this week's garden proposal." It reads the evidence itself and writes `~/.claude/garden/proposal-<today>.md`; the guard lets it write nothing else.
2. When it replies, tell the user in two lines: how many items wait and the file's path. Leave the items for the review. In a scheduled run, that summary is the whole result.

## Review the garden

"Review the garden" and the session-start notice start here.

1. Open the newest `~/.claude/garden/proposal-*.md`. Show the items still marked `_waiting_` as one numbered list in plain words: what changes, the evidence in one line, and the context cost. Ask the user to answer each with Apply, Edit (with their change) or Skip.
2. For each Apply or Edit, in order:
   - make the change as a small edit with the `writing-for-agents` skill; a locked file first takes the user's yes through `python3 ~/creative-harness/harness.py approve <path> --reason '<G-number and why>'`;
   - run `python3 ~/creative-harness/check.py` and fix what it fails;
   - commit that item alone, with the G-number, the change and its evidence in the message, then `git push`.
3. Write each answer into the proposal file: `**Answer:** Apply (commit <hash>)`, `**Answer:** Edit, <what changed> (commit <hash>)` or `**Answer:** Skip (<the user's reason>)`. The next batch reads these, so a skipped item stays out for eight weeks unless new evidence comes, and each answer closes the friction notes its item cites (`friction/<slug>`) by itself.

Done when no item is `_waiting_`, every applied item is pushed, and the user has a one-line summary per item.

## Gotchas

- 2026-11-27, first run: helper sessions hold the lead's briefs as "user" messages, and the app writes summaries and handoffs that look typed. `garden.py` counts only the user's own messages in main sessions; when the pack says "Check the reader", fix `garden.py` before trusting it.
- 2026-12-01: a start-cost reading less its brief is an estimate (3.3 characters a token), so a run a few dozen tokens over its cap may be the estimate. The pack sets each run over its cap against the week's lowest run part by part and leaves out one whose only difference is its brief; `garden.py parts <record> <record>` shows two runs side by side.
