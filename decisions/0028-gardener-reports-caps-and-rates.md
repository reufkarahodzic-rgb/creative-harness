# 0028: The gardener sets start costs against their caps weekly and reports the rule-following rates monthly

- **Status:** accepted, built 2026-12-01
- **Date:** 2026-11-27 · **By:** the user, in "What do the hooks and check.py enforce in v2, at the time a rule is broken?" (ticket #17) (sections 5 and 7), on the targets of "How often do sessions follow the money law, the flow and QC, measured by the order of tool calls?" (ticket #14); built in ticket #37

## Ruling

**Weekly**, the garden evidence (`skills/garden/scripts/garden.py evidence`, its start-cost part in `start_cost.py`):
- **Start cost against its cap.** It reads each agent's start cost from the week's session records: the first turn's input, cache-creation and cache-read tokens. A worker is a `subagents/agent-<id>.jsonl`, and the lead is a main session that starts as the `lead` agent. Each reading has its brief taken out, less the cap's own one-line brief (99 characters for a worker, 289 for the lead), at 3.3 characters a token. It is then set against the agent's cap in `caps.json` (decision 0027).
- **Which runs are judged.** Only runs after the commit that set the agent's current cap are judged. A lead opened by another session is listed apart, and so is a run whose first message carries a file.
- **Over the cap:** a garden item naming the piece that grew: tools, the harness's files, project memory, or the app.
  - The piece is found by setting the run's first-turn parts against the week's lowest run under the cap, or the last pack's when the week has none. Each part is kept as characters and a hash, never its text.
  - A part grew when it is 40 or more characters larger.
  - A run whose only larger part is its brief is "over by the brief's estimate only", and is no item.
- **The week's lowest reading 10% or more under its cap:** it proposes the lower cap, rounded up to the next 1,000 and only when that is below the cap. The new cap is set from three runs with the one-line brief, as decision 0027 sets caps.
- **The gates' own events,** counted from `~/.claude/harness/gate-events.jsonl` as they stand:
  - card blocks (`no-card-read`, `no-card`, and a `no-model` that blocked);
  - grill asks;
  - QC give-ups.
  - It also lists the paid calls the money gate passed without reading a model, for a new reader in `card_check.py`.

**Monthly**, once 28 days have passed since the last rates file, the pack says the rates are due. The gardener then runs `garden.py rates`, which is the rule-following counter (`replay.py` and `records.py`, moved into the garden skill from the research behind #14). It reads 30 days of main sessions with their workers' records and reports three rates against their targets:
- **card:** 100%, counted per agent and model;
- **QC:** 100%, per session;
- **grill:** 95%, from the gardener's own reading. The rates file lists about 20 sessions: every one the counter called broke or can't decide, then its newest follows. The gardener reads each with `garden.py timeline <session>` and labels it followed, broke or not a job. `garden.py grill-rate` scores the labels; the counter's verdict stands for the follows left unread.

A rate under its target is a garden item. The counter writes only the rates file in `~/.claude/garden/`. The gardener writes only its proposal and, in a rates week, the labels in that file.

## Why

- **The ruling is #17's**, sections 5 and 7, with #14's targets. The tool order can't tell a new job from a continuation or a question, so the grill is measured by reading sessions.
- **Taking the brief out.** The caps were measured with a one-line brief, so without this almost every real run reads over (#36). The estimate is rough: on 2026-12-01 a shot-maker run read 12,041 against its 12,000 cap. Its parts matched an 11,971 run except for the brief, so it shows as "over by the brief's estimate only".
- **Who opened the lead.** A lead opened by another session loads different blocks. #36 measured 691 tokens between such a session and its twin the user opened, so it is not comparable.
- **Judged from the cap's commit.** That morning's leads read 67.3k and 67.9k, before decision 0026's deny rules were in place. Set part by part against a lead the user opened later, the 67.3k run shows +11,098 characters of tool schemas: `SearchPlugins`, `SuggestPluginInstall`, `SuggestSkills` and the browser's preview tools. That is exactly what 0026 hid. Those runs come from before the cap, so they aren't judged, and that comparison is the check that the piece is named right.
- **What changed in the counter** from the research, which was validated on 14 of 15 card, 26 of 34 grill and 14 of 14 QC hand labels:
  - **Cards.** A card counts only in the calling agent's own record (decision 0011). The call's model is matched to the cards' `Model ids:` lines, falling back to the family when no card lists it. A Bash command that reads several cards counts each one.
  - **Making workers.** helper no longer starts making (decision 0018); designer does (decision 0013, the grill check's own list).
  - **Populations.** Harness, test and walled-folder sessions are found by their folder, not by a fixed list.
  - **Window.** It is the last 30 days, not fixed dates.
  - **Dropped.** The research's looser readings (any card, the gate's old check, the lead only) are gone.
- **The first runs, 2026-12-01, on this Mac's records:**
  - **Weekly.** Since their caps, the lead, editor, helper, researcher and shot-maker ran under their caps (lead 63,293; helper 16,046–16,691). Seven agents hadn't run since. The gates' log had 3 card blocks, 8 grill asks and 16 QC give-ups.
  - **Monthly.** Card 138 of 161 (85.7%), QC 25 of 31 (80.6%), and grill 40 of 44 by the counter (90.9%, with 8 it can't decide), before any labels.
  - **Where the breaks come from.** They are the research's own hand-confirmed breaks, from before v2: the lead's paid calls (before decision 0026), the shot-maker's card switch (before 0011), and an editor's last render (before 0012). One QC break is from 12-01, in the painted-route project.
- **Cost.**
  - **Per session:** none. The gardener's start cost grows by about 300 tokens (8,297 measured, under its 9,000 cap).
  - **The weekly pack** grows by about 2,600 characters. This week's full pack on this Mac is 27,814 characters (45 memory indexes and 41 open friction notes), already over the old 20,000 cut, so the cut moves to 30,000.
  - **The monthly rates run** takes about two minutes.

## Reopen if

- **The brief's estimate** leaves real growth hidden, or brings false overs. Then measure briefs in tokens.
- **The record format changes.** The parts come from the record's `attachment` lines and its first `api-request-shape`; when a part goes missing, the pack's numbers drop. Fix `start_cost.py` first.
- **The labels and the counter disagree.** If the gardener's labels often contradict the counter's "followed", the counter's follows can no longer stand for the unread ones.
- **A cap is measured again.** The judging starts over from that commit.
