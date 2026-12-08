# 0016: One locked caps file; skills capped by characters

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27 · **By:** the user, in "What do the hooks and check.py enforce in v2, at the time a rule is broken?" (ticket #17) (section 6) and "What does the entry file hold, and how big may it be?" (ticket #10) (sections 5–6); built in ticket #26, where the user settled three details on 2026-11-30 (the file's name, characters rather than bytes, a shrunk pin warns)

## Ruling
`caps.json`, in the locked zone, holds every cap `check.py` enforces. Each cap carries its value, the date it was set and why (`cap`, `set`, `reason`); `check.py` fails a cap that lacks one. A cap rises only by editing that file, so only with the user's yes through `harness.py approve`.

- **Our skills:** a SKILL.md in `skills/` over 15,000 characters fails the commit; one in `vendor/` warns. Larger skills were pinned at their size on 2026-11-30; the pins of skills not in this public copy (two brands' banner makers, a weekend-deal template, paper and storybook animation) were removed. A pinned skill past its pin fails. One that shrank is named so its pin is lowered, and one under 15,000 so its pin comes out; both are warnings. Against the last committed `caps.json`, a new pin name fails (the list can't grow) and a raised pin fails (a pin only goes down).
- **Project memory:** each index (`~/.claude/projects/*/memory/MEMORY.md`) over 1,500 characters warns. The files live on this Mac, not in the repo.
- The 500-line SKILL.md limit is gone. The description limits (`DESC_MAX`, `DESC_WARN`, `LISTING_WARN`) stay in `check.py`. The entry file's cap (2,500 characters, #34) and each agent's start-cost cap (#36) join `caps.json` in their own tickets.

## Why
- Characters track tokens; lines and words don't. A table row is one line at any length, and a backticked path is one word but many tokens (#10).
- A cap in a locked file can't be raised by the change that needs the room (a reference harness's "a change can't raise its own cap"), and one file keeps every cap with its history in one place (#17).
- Pins, not an exception list: the five skills over 15,000 can't be cut in this ticket, and a pin that only goes down keeps them from growing (a reference harness's file-size ratchet).
- Characters, not bytes: the ticket's sizes (25,067, 21,245, 20,135, 17,973, 16,237) came from byte counts. Slovenian letters such as č are two bytes each, so bytes overcount the skills written in Slovenian. Each pin is the skill's character count on 2026-11-30.
- A shrunk pin warns rather than fails: lowering a pin edits a locked file, and failing would make every trim of a pinned skill wait for the user's yes. The gardener reads the warning.
- `caps.json`, not the `budgets.json` the decision first wrote: in the glossary a budget is a job's approved paid calls, and job folders already hold a `budget.json`.
- On 2026-11-30, eight memory indexes were over 1,500 characters, where #10 counted two: two copies of one project's index (6,408 and 4,989), a creative project (6,081), studio and its ugc-studio (3,244 and 3,265), the static-ads project (2,882), Example Series (1,848) and one scratch workspace (1,928).

## Reopen if
A skill needs more than 15,000 characters for a reason no `references/` file can hold: then the cap rises with the user's yes, and the pin list stays closed. Or the gardener's start-cost readings show that skill size no longer tracks what a session loads.
