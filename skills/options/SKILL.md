---
name: options
description: Make 3–5 genuinely different options for a new video, ad or visual and show them side by side before a brief is written. Use when new creative work starts, or when the user asks for concepts, directions, ideas or options to choose from.
---

Show the user 3–5 genuinely different options side by side, so they pick by seeing rather than imagining. The first idea rarely wins, and people judge more honestly when they can compare.

Work in the job folder (`jobs/<slug>/` unless the project names another place). For a new job, create it as `~/creative-harness/job-folder.md` lays it out.

## 1. Pick the directions

Options differ in **concept**: angle, hook, story, format or look. A change of words, colour or CTA on the same idea is one option, not two. Write 3–5 directions, one line each, with at least one safe and one bold.

## 2. Develop them in parallel

Start one `concept-maker` agent per direction, all at once. Give each the job folder, where the grill answers are, the project's CLAUDE.md and house rules, its direction, its file name (`options/<NN>-<slug>.md`, numbered from 01) and the kind of proof. It has no skill list, so also name by path each SKILL.md it reads: the brand's skills from `brands.md` and its account skills for copy and look (in `~/.claude/skills/synced/*/<name>/`), the engine's for a local test (`~/.claude/skills/hyperframes/SKILL.md` or `~/.claude/skills/remotion-best-practices/SKILL.md`), and for a generated still `~/.claude/skills/models/SKILL.md` and the model's card. For a motion piece, add 2–3 references per direction from `motion-references`. Every option gets the same kind of proof, so none wins on polish:
1. **Text storyboard:** 3–4 frames, one line each. Free.
2. **Local test:** a style frame or a 3-second motion test made with free tools (HyperFrames, Remotion, ffmpeg, existing footage or stills). The concept-makers build their tests and check single frames; once every sheet is in, you render the motion tests one at a time.
3. **Generated still:** paid. Its budget is settled at the grill, so the options come back without another stop. The concept-makers write the prompts; have the stills made within that budget and add them to the sheets.

## 3. Show them together

Open every sheet and proof yourself. Put all the options on one board, `options/board.md`, with each one's frames or test linked, and build one contact image when there are visuals. Show the whole board in one message (the second stop), then ask which to keep: one for a single piece, 3–5 different concepts for an ad set, or one option per piece for a set of several pieces (e.g. 10 ads).

## Done

The user has picked. For a set of several pieces, a reply that names no single option ("remix it", "mix them") is a per-piece pick: give each piece the whole option that fits it best, show the assignment as a table with a one-line reason per piece, and build from that. Record the pick, the reason and the options not picked in the job's `log.md`. Keep every option's files. Go straight on: call the Skill tool with "to-brief".
