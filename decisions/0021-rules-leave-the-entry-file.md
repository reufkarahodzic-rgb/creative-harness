# 0021: Every rule that leaves the entry file is in its home first

- **Status:** accepted, built 2026-11-30 (the expand half; the entry file shrinks in #34)
- **Date:** 2026-11-27 · **By:** the user, in "What does the entry file hold, and how big may it be?" (ticket #10) (sections 2–3); built in ticket #33

## Ruling
Before `CLAUDE.md` shrinks to the three laws and the Where to go table, each rule that leaves it is written once into the skill, worker, guide or hook whose reader acts on it, in that home's own voice, as #10's table lists (the checklist below). Laws 4–9 lose their numbers: no other file cites "Law 4"–"Law 9"; a file names the rule ("look before done") or its home (`qc`). Law 2's steps (propose, approve, charge, refund, add) live where they're needed: in `budget.py`'s help and output, and in the money gate's block messages, built once in `hooks/card_check.py` (`MONEY_STEPS`, `no_budget`).

## Why
- The entry file loads into the lead and every worker (7,540 characters, about 3.1k tokens, on 2026-11-27). A rule only some tasks need costs every session; written where it's used, it costs only the session that reaches it.
- Expand before contract: if the entry file shrank first, a rule with no home would be lost between the two commits.
- "Detail after the call goes in the call's result": an agent blocked by the money gate reads the steps in the block itself.

## Reopen if
A rule that left turns out to be needed by every kind of task (it goes back into the entry file, paired with a cut as long), or a home's reader misses its rule twice (friction notes or the gardener's count).

## Checklist
Each rule's text is found in its home; quotes are as in the files (grep them). "Added" is this build; "Already" was there before it.

| Rule (in `CLAUDE.md` until #34) | Home | Found |
|---|---|---|
| Law 4, options before a plan | `options` | Already: description "show them side by side before a brief is written"; body "Show the user 3–5 genuinely different options side by side"; Done goes on to `to-brief` |
| Ads: 3–5 concepts, a text or CTA swap is an iteration, judging after launch | `options`, `ad-creative-agent` | Already in `options`: "A change of words, colour or CTA on the same idea is one option, not two", "3–5 different concepts for an ad set". Added in `ad-creative-agent`: "**Ad sets:** an ad set is 3–5 different concepts…hook rate, hold, CTR and CPA…keep the winners running" |
| Law 5, cheapest test first | `to-brief`, `produce` | Added: `to-brief` "**Cheapest test first:** in How we make it, order the making by stage"; `produce` "Cheapest test first: each stage is locked before the next, dearer one starts" |
| Law 6, whole cut, then lock | `to-brief`, `produce` | Already: `to-brief` "Ticket 01 is always the **rough cut**…so pacing is judged before money is spent"; `produce` "The rough cut's timing is now locked." Added in `produce`: "the whole piece is judged at the rough cut, where changes are cheap" |
| Law 7, new version, new file | `job-folder.md`, `shot-maker`, `editor` | Added: `job-folder.md` "**New version, new file.**…Reference files keep their names."; `shot-maker` "New version, new file: every take keeps its own name in `raw/<shot>/`"; `editor` "Only selects (and placeholders) go into the cut…Reference files keep their names." Already in `editor`: "a new version every time, never an overwrite" |
| Law 8, look before done | `qc`, `produce`, the QC gate's message | Already in `qc`: "**Then look** at `sheet_safe.jpg` and `cuts_sheet.jpg`". Added: `qc` "**A full-size frame** only where text, logos, hands or product decide", "**Your look is a note for the user, not a pass:**…sound, music, delivery and taste are for a person"; `produce` "Look before done: before each final review, look at QC's sheets"; `hooks/qc-gate.py` the lead's hold "Your look is a note for the user, not a pass", a worker's "what a person must still check by ear and eye" (checked in `tests/test_qc_gate.py`) |
| Law 9, judgement in chat, mechanics in scripts | `writing-for-agents`, `gardener` | Added: `writing-for-agents` "## Judgement or mechanics"; `gardener` "a mechanical miss (a size, a spec, loudness, a banned word) that happened twice is always a check" |
| The flow and its four stops | `grill-me`, `produce`, the flow hook | Added: `grill-me` "**The flow.** Every job runs through four stops"; `grill-me` Done "**Both:**…append the grill's handoff"; `produce` "**Job folder and stops.**…the green light and the final review…Each stop ends with a handoff…after a compaction, offer to continue". The flow hook already names each stop; its pointer now reads "Flow (the grill-me skill lays out the stops)" |
| Questions | `grill-me`, `produce` | Added: `grill-me` "Facts are yours to find; the round asks only the decisions"; `produce` "**Between the stops,** decide and keep going…Facts are yours to find; decisions are the user's". Already: `grill-me`'s round shape with "→ Recommended:" |
| Lead and workers, the worker brief | `produce` | Already: "You are the lead: you plan, hold the gates". Added: "**Worker brief.** Start each worker with the session's brand line…the stops and the user stay yours" |
| Notes | `produce` | Added: "**Notes** come numbered: apply them all in one pass and render once." |
| Scope | `produce` | Added: "**Scope.** Work on the set the user's latest message is about" |
| One render at a time | `editor`, `hyperframes`, the motion skill | Already in `editor`: "**One render at a time:**". Added: `editor` "Renders take turns across this Mac"; `vendor/hyperframes/SKILL.md` Work loop "Local renders take turns on this Mac" (kept through updates by `vendor/README.md`, "Our lines in vendor files"); the motion skill "Renders take turns on this Mac" |
| Ship only the formats the job names (decision 0003) | `to-brief`, `qc`'s delivery check | Added: `to-brief` "**Only the formats the job names:**"; `qc` "A delivery holds only the formats the job names, with `--expect` listing exactly those sizes". Decision 0003 now names these homes |
| Feedback becomes rules | `retro` | Added: "Feedback becomes rules: paste every reviewer note from this job into the project's `feedback.md`". Already: "**Repeats → a rule.**" |
| Job folder | `job-folder.md` via `produce` | Added in `produce`: "The job's files live in `jobs/<slug>/` unless the project names another place; read `job-folder.md` before creating one". Already in `options` |
| The harness | the README | Already: README "What's where" and "Changing things". #34 adds the Where to go row "Change the harness → `writing-for-agents`, `~/creative-harness/README.md`" |
| Law 2's steps | `budget.py`, the money gate's block | Added: `budget.py --help` lists every step in order; `propose` prints the approve step; `approve` and `add` print charge, refund and add; the no-budget block in `budget-gate.py` and `budget.py charge` and the route block in `paid-api-guard.py` carry `MONEY_STEPS` (all five, the card and the reserve). Checked in `tests/test_budget_gate.py` and `tests/test_vidlab_route.py`; `tests/test_card_check.py` now tells a card-check block by its own words ("nothing counted"), since the money block names the card too |

Pointers to the old place, now at the new homes: README's hooks line ("look before done: `qc`, `produce`"), `hooks/qc-gate.py` and `tests/test_qc_gate.py`, `skills/models/scripts/vidlab.py` ("new version, new file"), the motion skill's `styles/ugc-motion.md` and `creative-review` (`qc`, Read it), a `motion-references` study and five dated files in `research/` (the rule's name for its number), the flow hook, decision 0003, and the "Inside the flow" line of eleven brand and edit skills (the stops are in `grill-me`). Citations merged into `main` while this was built got the rule's name too: `agents/helper.md`, `check.py` and decisions 0017 and 0018.

Not in #10's table, so still only in `CLAUDE.md` for #34 to place: Scratch (added 2026-11-29), the opening paragraph (these rules lead; a law wins a conflict), and Plain language and Folder links (the new Replies part).

## Check
`grep -rniE '\blaws? ?[4-9]\b' -I . --exclude-dir=.git --exclude-dir=retired | grep -v '^./CLAUDE.md:' | grep -v '0021'` finds one line: `vendor/ai-video-director/references/race-and-speed.md`, whose "Law 6" is that file's own sixth race law, not ours. This record and its row in `decisions/README.md` name the old numbers only to map them to their homes.
