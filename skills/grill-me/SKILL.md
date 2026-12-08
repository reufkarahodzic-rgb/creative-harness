---
name: grill-me
description: "The first stop of every job: one round of numbered questions, each with a recommended answer, before anything is made. Use whenever the user asks for work to be made or changed: new creative work (a video, ad, film, campaign, banner, email or visual) or a small job (one fix, a variant, one asset, or a set in a format a brand skill defines, such as banners or statics)."
---

Interview the user until the job is clear enough to start, and no further. Look, pacing, tone and hook wording get settled by seeing options and drafts, not by questions. New work gets the full grill below; a small job gets one short round. A small job is one fix, a variant or one asset, or a set made in a format a brand skill already defines (slider banners, a weekend-deal deal, statics or an email from its template, re-cuts, sizes, language versions): the skill is the plan, so it gets no options and no rough cut.

**The flow.** Every job runs through four stops: this grill, the option pick (`options`), the green light with brief, rough cut and budget in one message (`to-brief`, then `produce`), and the final review (`produce`). New work gets all four. A small job gets the short flow: one round here, then the brand skill makes it, then the final review, checked with `qc`. Its budget is in this round; the option pick joins only when the user asks for directions or no format fits. Strategy work (angles, guidelines, audits, competitor research) takes the short flow too and delivers the analysis itself; ad concepts, hooks and scripts wait until the user asks for ads. Brand and project skills say how to make the piece between the stops, and every choice for the user waits for the next stop.

**A reference to copy.** When the user points at a reference (someone's posts, an ad, a page) and asks for it "with our X", make the first question: the reference's own format, made in our brand, or a new idea drawn from it? Recommend the reference's own format. That answer makes it a small job: one round, then make it in that format. Only a new idea goes to `options`.

## What to settle

Work the job's **frontier**: the questions you can ask now without guessing at answers you haven't heard yet. For new work it usually covers:

- who it's for, and the one thing it must make them do or feel
- what we may say: claims, offers and prices, and the source of each
- formats and platforms, length, language, deadline
- budget for paid generation, and the one person who approves
- the proof the options get: a text storyboard or a local test (free), or a generated still (paid: give the quote, and a yes approves that budget)
- what must or must not appear: product, people, brand assets, AI-made people

When a question can only be answered by seeing something (which look, which hook, how fast), don't ask it. List it under "For the options" instead.

Before asking, read the project's CLAUDE.md, house rules, earlier briefs and `feedback.md`, and search the team's folders (cloud drive, Desktop, earlier jobs) for an existing version of the piece and for source footage beyond the folders the user pasted. Recommended answers make the piece from what exists (the user's footage and photos, the team's folders, stock); recommend generation only when the task asks for it or nothing existing does the job. We make every piece: never recommend that the user or the team (not hired creators) shoots, films, draws or makes any part of it. When an idea only works if a person made it, recommend changing the idea, and say when the existing footage is thin. For a fact that takes digging (vendor docs, specs, past jobs), start the `researcher` agent and ask the rest of the round meanwhile; only the questions that depend on it wait.

## Rounds

Facts are yours to find; the round asks only the decisions, which are the user's.

Start with one line saying what you understood the job to be, then ask the whole frontier in one round, in this shape:

```
**Q1. <title>** <the question, with choices if they help>
→ Recommended: <your answer>
```

Each round of answers moves the frontier. Ask the next round only for what is newly open; a question that depends on another open question waits for the next round.

## Small job

One round: what you'll make or change and where the result goes, plus anything unclear, each with your recommended answer, so "yes" starts it. A paid call puts its budget in this round (law 2). After the yes, make it, check it with `qc`, and come back for the final review: the file's path, what changed, QC's FAIL and WARN lines, and what a person must check by ear and eye, ending with the retro's quick pass (call the Skill tool with "retro"); ask for numbered notes and a yes or no on each retro item. When the job turns out to need a choice between ideas, it's new work: go to `options`.

## Done

The user has answered the round.
- **New work:** the frontier is empty: every question the options need is answered, and the rest is listed under "For the options". Sum up the answers in a few lines. If the user said yes to paid option stills, record that budget (`budget.py propose`, then `budget.py approve`). Then go straight on: call the Skill tool with "options".
- **Small job:** carry on as above, through to the final review.
- **Both:** as soon as the round is answered, append the grill's handoff to the job's `log.md` (`~/creative-harness/job-folder.md`, Handoff). Until it's there, the user is asked before the job's first making step.
