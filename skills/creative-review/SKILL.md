---
name: creative-review
description: Two-axis review of a finished video or visual, house rules versus brief, run as two separate reviewer agents on the same evidence. Use after QC passes and before a piece goes to the user, or when the user asks to review a cut, an ad or a version.
---

Review the piece on two axes kept apart, so a polished piece that misses the brief can't pass on polish, and an on-brief piece can't hide a broken rule:

- **House rules:** does it follow the global laws, the project's house rules, the platform specs and the craft baseline?
- **Brief:** does it do what the brief asked, and nothing it didn't?

## 1. Build the evidence pack

Gather in the job's `review/v<N>/` folder:
- the render and its QC report, contact sheet, safe-zone sheet and the frames after each cut (QC makes these);
- for speech, a transcript with word times, made locally:
  `~/.cache/watch/whisperx-venv/bin/python ~/.claude/skills/creative-review/scripts/transcribe.py <render> --out review/v<N> [--lang sl]`.
  It uses only Whisper models already on the Mac. If it can't run, say there is no transcript;
- the brief, the project's house rules, and this job's earlier notes from `log.md`.

Write the pack fresh for each version, from that version's own QC report and editor's notes: every WARN, cut and "agreed" item it states must be true of this render. A pack carried over from an earlier version tells the reviewers about faults and fixes this render doesn't have.

## 2. Run both reviewers in parallel

Start the `reviewer-rules` and `reviewer-brief` agents at once, each with the evidence pack's paths. Both are read-only: they reply with their report, and you save each one to `review/v<N>/<agent>.md`. Never brief them to write a file. Give `reviewer-rules` the path of the project's house rules too; where the project has none, the brand's house-rules SKILL.md from `brands.md` (neither reviewer has a skill list). The craft baseline lives in `reviewer-rules`.

## 3. Report

Show both reports under **House rules** and **Brief**, as written. Keep them separate and in their own order. End with one line per axis: how many findings, and the worst one. Then list what nobody checked, as `qc` says (Read it).
