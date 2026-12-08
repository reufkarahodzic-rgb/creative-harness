# The weekly gardener task

The schedule lives in each Mac's Claude app, not in this repo, and each Mac's gardener reads only that Mac's sessions. `install.sh` says when a Mac doesn't have it. To set it up, create a scheduled task with these values (the `garden` skill does it on "set up the weekly gardener"):

- **taskId:** `harness-garden`
- **title:** Harness gardener (weekly)
- **description:** Weekly gardener: proposes small, evidence-backed harness improvements from this Mac's sessions
- **cronExpression:** `0 9 * * 1` (Mondays 9:00 local time; the app adds a few minutes)
- **notifyOnCompletion:** false
- **prompt:** everything between the lines below.

---

Run the harness gardener for this week. Use the `garden` skill, branch "Run the gardener": start the `gardener` worker with exactly this brief: "Write this week's garden proposal." The gardener reads the evidence itself and writes `~/.claude/garden/proposal-<today>.md`; the guard hook lets it write nothing else.

Rules for this run:
- Propose only. Change no file yourself, commit nothing, push nothing, and run no `harness.py approve`: the user answers the proposals later in an interactive session ("review the garden").
- Make no paid calls and no changes at claude.ai: the account is shared with colleagues.
- If the `gardener` worker or the `garden` skill isn't available, or `garden.py` fails, say so in one line with the error and stop.

When the gardener replies, answer with two lines only: how many proposals are waiting, and the proposal file's path.

---
