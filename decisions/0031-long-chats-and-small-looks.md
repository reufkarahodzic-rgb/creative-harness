# 0031: Long chats get a line, pictures are looked at small, makers think at high, the gardener counts each run's context

- **Status:** accepted, built 2026-12-01; since 2026-12-02 the long-chat line comes at 150,000 tokens, before a main chat compacts at 200,000 (decision 0033); since 2026-12-07 it comes once at 150,000, then at every further 50,000, and only on a message the user typed (decision 0036)
- **Date:** 2026-12-01 · **By:** the user (approved the five builds), on Claude's list of further tunings after 0029 and 0030

## Ruling
- **The long-chat line.** When the chat's last turn ran with 200,000 tokens of context or more, the flow reminder adds one line to the user's message: the chat's size, and that a new job or a step that doesn't need the history goes to a new chat from the job's `log.md` ("continue the job in jobs/<slug>"). The lead says so in one line; the user decides (`hooks/flow-reminder.py`).
- **Pictures are looked at small.** `skills/qc/scripts/peek.py <file> <times>` saves a frame or picture at 540 px (about 700 tokens instead of about 1,600) into the job's `qc/peek/`. The "Keep your context small" sections of editor, shot-maker, designer, helper and concept-maker, and `qc`, send a closer look there; a full-size frame only where text, a logo, hands or the product decide.
- **The makers think at high, not xhigh.** editor, shot-maker, designer, concept-maker and  set `effort: high` in their agent files, and the settings carry `"effortLevel": "high"` as the default (a level you choose in the app still wins for your session). helper, blind-reader and the reviewers keep their lower levels (decision 0029).
- **Shorter worker descriptions.** The four longest (helper, shot-maker, designer, editor) lose 581 characters; the lead reads every description on every turn.
- **The gardener counts each run's context.** The weekly evidence gets a "Context size per run" section (`skills/garden/scripts/run_size.py`): for each agent, its runs, turns, median and highest peak context, and the tokens its turns re-read; the long chats; the runs that grew past their compaction window after it was committed; the heaviest worker runs; and the last pack's totals.

## Why
- 2026-12-01, this Mac's last seven days: chats whose last turn ran at 200k or more were 65 of 102 main sessions and 47% of all the tokens re-read; the longest went 1,486 turns. Every turn re-reads the whole context, so the next message in a long chat is the most expensive one; a new chat from the job's handoff starts near 63k.
- A full frame is about 1,600 tokens and stays in the context for every later turn; one editor held 328 frames. Most looks need the composition, not the pixels.
- Both reference harnesses (a reference harness, a second reference harness) run at high, not xhigh; thinking was 55–88% of a worker run's time (decision 0029's measurements).
- Not done: dropping the `claude_ai_*` duplicate tool names from the tool lists (about 1,900 tokens a lead turn). Decision 0009 keeps both forms so the workers also run in the terminal; that's the user's call.

## Reopen if
The long-chat line comes on chats where the history is needed more often than not, a maker's work gets worse at high (the gardener's corrections and redone steps), or `peek.py`'s small frames miss faults a full frame would have caught.
