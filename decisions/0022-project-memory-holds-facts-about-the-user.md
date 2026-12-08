# 0022: Project memory holds facts about the user only

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27 · **By:** the user, in "What does the entry file hold, and how big may it be?" (ticket #10) (section 6); built in ticket #35, where the user chose the sweep's scope (all eight indexes over the cap, not only the two #10 named) and approved every move on 2026-11-30

## Ruling
A project's memory (`~/.claude/projects/<project>/memory/`, the `MEMORY.md` index and one file per note) holds facts about the user. Everything else lives where the agents that need it read it: a project rule in the brand skill or the project's house rules, a tool tip in the worker or skill that uses the tool (Figma and Paper in `designer`), a correction in a friction note (0014), the state of a job in its `log.md`. Each index is capped at 1,500 characters in `caps.json` (0016); `check.py` warns above it.

- **The sweep:** on 2026-11-30 the user approved a move for each of the 214 lines in the eight indexes over the cap: 8 stayed, 86 moved to a home, 22 became friction notes, 63 were already said elsewhere and 35 were finished or stale (the table: `side-session-notes/…/ticket-35-move-table.md`). Where a line contradicted a law or a decision, the law or decision won; a newer approval went in scoped to its case; other contradictions became friction notes. The homes were committed first; the lines left memory only after the branch was merged, and each folder was backed up before (`side-session-notes/…/memory-sweep-backup-2026-11-30/`).
- **Afterwards:** Claude Code keeps writing notes to memory on its own. The gardener's evidence lists every index's size against the cap and the last pack; for each index over the cap or grown, the gardener's batch has one **move** item with a home for each line that isn't about the user. Lines leave memory only after the user's answer.
- No line about memory goes into the entry file; the flow reminder's correction line already says "a friction note, not a memory note".

## Why
- The index loads into the lead and every worker in its project (19 of the last 20 a creative project worker records carried it). On 2026-11-30 eight indexes were over 1,500 characters, the largest 6,408 (about 2.6k tokens each start).
- Rules in memory don't reach the agents that make the work in other folders, and the brand skills, house rules and workers miss them; memory also has no owner to merge or retire a line. One home per rule (`writing-for-agents`).
- A cap alone was turned down (the rules would stay out of the workers' brand skills), and so was turning memory off (Claude's notes about the user would be lost) (#10).

## Reopen if
Memory indexes keep coming back over the cap within weeks of a sweep while the garden's move items get Skip: then the cap or the rule isn't serving the user. Or Claude Code gets a project-rules file of its own that loads only into the lead.
