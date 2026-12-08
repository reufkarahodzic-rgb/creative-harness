# 0036: The always-on lines fit everyday work: the flow line where it helps, the long-chat line every 50k, the brand line to workers only when known, the connector table kept current

- **Status:** accepted
- **Date:** 2026-12-07 · **By:** the user, who accepted the recommended answer of each decision ticket in one round (ticket #39, ticket #40, ticket #41, ticket #42, ticket #43), on Claude's proposal from the everyday-harness study (ticket #38)
- **Changes:** how often the long-chat line of 0031 comes, and which workers get the brand line of 0010.

## Ruling
- **Scope.** This change covers the flow reminder's lines, the brand line to workers and the connector-id table. Unused skills, the app's notices about servers, the QC gate, per-brand folders and the ideas from Matt's and pstack's skills stay out (#43).
- **The flow line.** Never on a message the user didn't type: task notifications, worker and session reports, a side session's brief, the app's notices. Always on the chat's first message the user typed. On a later one only when a Slovenian and English word test, next to the friction test in `skills/garden/scripts/friction.py`, reads a request to make or change something (#39).
- **The long-chat line.** Once when the chat's last turn passes 150k tokens, then again at every further 50k; never on a message the user didn't type. The 50k step is a starting guess the gardener measures. The friction-note line is unchanged (#40).
- **The brand line to workers.** Only when a brand is known. The lead's line at session start is unchanged (#41).
- **The connector-id warning** stays as it is. Today's ElevenLabs mismatch is fixed through `settings/connectors.py`, with its approval (#42).

## Why
From the study's rechecks (`research/everyday-harness-2026-12-07/recheck-sessions.md`, 30 days of session records):
- The flow line fired 3,729 times, at least 981 of them (26%) on events nobody typed (queued commands 472, auto-mode notices 162, skill-list updates 112, others), and on worker reports.
- Grill before a session's first making step: 2 of 98 sessions before the line came (2026-11-09), 30 of 103 to 2026-11-30, 13 of 62 since. Other flow changes landed on the same days, so the line can't take the credit alone, but nothing supports removing it.
- A word test for "make or change something" hit 1,561 of 7,172 messages; in a hand read about 25 of 30 hits were making, and about 2 of 30 making messages were missed, mostly one-word approvals in a job already under way.
- The long-chat line fired 346 times in 20 sessions, about 17 per long chat; a new chat in the same folder followed within 10 minutes in 1 of the 20.
- 441 of the 1,110 brand lines sent to workers (40%) said "Brand: not known". The lead's "not known" line carries an instruction (the grill's first question asks which brand); a worker's carries nothing it can act on, and the lead's brief names the brand.
- The connector-id warning came in 18 sessions, 10 of them in a creative project, where ElevenLabs is in the brand's connector list. An earlier proposal to show it less often was withdrawn: 18 sessions is not every chat.

## Reopen if
- The grill-before-making rate (read monthly by the gardener) falls below 13 of 62, or the gardener traces a skipped grill to a making message the word test missed.
- New chats after the long-chat line stay at about 1 in 20 long chats.
- A worker without a brand line does work for the wrong brand.
- The connector-id warning comes in most sessions again.
