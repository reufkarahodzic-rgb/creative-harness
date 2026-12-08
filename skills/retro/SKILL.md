---
name: retro
description: "Lessons for the next job: turn what went wrong into checks, house rules, model-card lines, skill edits or global rules. Use at every final review for the quick pass, and when the user asks for a retro on a job, a session or a week."
---

Suggest changes to the **environment** that make the next job go better: checks, rules, cards and skills, not the piece itself.

## Quick pass: every final review

Look at this job only: the user's notes, QC's FAILs and WARNs, the review findings, paid calls thrown away (`spend.jsonl`), anything that took a second try, and `feedback.md` to see whether a note came up before. End the final review message with **Next time**: at most three candidates from the list below, most severe first, lettered A, B, C, each with its evidence and where it would go. File each as a friction note (`python3 ~/creative-harness/skills/garden/scripts/friction.py add`; `--help` shows the fields), so the weekly gardener weighs it and the user's yes or no next to their notes is optional. With nothing worth changing, write "Next time: nothing to change." Keep the heading word for word: the weekly gardener finds the list and the answer after it by that heading.

Feedback becomes rules: one person approves each job; paste every reviewer note from this job into the project's `feedback.md`, verbatim and dated, before you look for repeats. A note that comes up twice there is a candidate (Repeats → a rule).

## Full pass: when the user asks

Read the job's `log.md`, `brief.md` and `spend.jsonl` (every paid call), the shortlists in `raw/`, the reviewer notes in the project's `feedback.md`, the QC and review reports, and this session, or the jobs, sessions or week the user names; for a week, start from `python3 ~/.claude/skills/garden/scripts/garden.py evidence`. List every candidate most severe first, each with its evidence (a log line, a note, a file).

## Candidates

- **Mechanical miss → a check.** A wrong size, a loudness miss, a banned word, a file name: anything a script could catch gets a check in the project's `qc.json` or QC script, not a sentence in a rules file.
- **Judgement miss → a house rule.** Something the review should have caught but no rule said so: a line in the project's `house-rules.md`, with the note it came from.
- **Holds everywhere → a global rule.** A rule that applies to every project: in `~/creative-harness/CLAUDE.md` when every kind of task needs it, otherwise in the flow skill or file where it's used.
- **Model lesson → the model's card.** What a model did that its card didn't predict: one dated line under "What we learned" in its card (`~/creative-harness/skills/models/cards/`).
- **Repeats → a rule.** A reviewer note that appears twice in `feedback.md` becomes a rule. One-off taste stays a note.
- **Skill trouble.** A skill sent the work the wrong way, or was skipped: the edit to that skill.
- **Waste.** Paid generations thrown away, slow loops, uploads that weren't needed: what would have prevented them.
- **Missing information.** Facts, specs or results that weren't there when needed, and where they should live.
- **Dead weight.** Lines in CLAUDE.md files or skills that changed nothing: cut them.

## Apply

Apply only the ones the user accepts, writing each with the `writing-for-agents` skill: one home per rule, stated as what to do. When a global rule or a skill in `~/creative-harness` changes, commit it there with the reason and the evidence. A change to `~/creative-harness/CLAUDE.md` also reaches every worker, so read it as a worker would before committing. When the user answers a candidate, close its note: `friction.py close "<title>" --reason "applied, commit <hash>"`, or with their no as the reason.
