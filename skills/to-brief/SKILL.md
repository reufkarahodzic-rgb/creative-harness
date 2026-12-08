---
name: to-brief
description: Turn the conversation and the picked option into a brief with criteria, checks and cost, without an interview or a stop; the user signs it off at the green light. Use right after the user picks an option for new work.
---

Write the brief from what is already known: the conversation, the picked option, the project's CLAUDE.md and house rules. Don't interview and don't stop: decide each open question with your recommended answer, mark it in the brief as an assumption, and list it in the green light, where the user can change it.

If the project's CLAUDE.md doesn't yet say where brand facts come from, which paid services are used, which formats are delivered and who approves, assume those the same way. Once the user confirms them at the green light, write them into a short "Project" section of that CLAUDE.md.

## Write it

Save `brief.md` in the job folder, using the template. Use the project's own words, and give every claim its source.

- **A remake** ("make a video like this", a new version of a past video): the Concept is a two-column script. The reference's lines and beats go on the left, in order, and the new line goes beside each one. Every change is traced to the note that asked for it. A boss's or team's note is a list of literal swaps ("namesto X: Y" means say Y where X was said); it is never the seed of a new concept. A recipe from a team's task message (hook, body, opening, end screen) quotes the message's own words for each part, with its source named as the message names it. A part whose source the message leaves unclear is a grill question, never a guess. Put the creative ideas into motion and type, and keep the story and the words of the script until the user asks for a new concept.
- **A recipe from a team's task message** (where the hooks, middle, opening or end screen come from): in How we make it, quote the message's own words for each part and name its source exactly as the message does. A part whose source the message leaves open becomes a numbered question at the green light, with your reading of the quoted words as the recommended answer.
- **Claims that wait for the user:** a claim the claims file marks as unverified (⚠️), and any word that claims a price cut ("znižanje", "popust", "akcija", "-X %" against an earlier price), go into What we say as pending. Each one becomes a numbered question at the green light, with your recommended answer.
- **Cheapest test first:** in How we make it, order the making by stage, each one locked before the next, dearer one starts: references and locked assets, then keyframes or stills, then clips, then the final render.
- **Only the formats the job names:** Deliverables lists the formats the user named, and the piece ships in those alone; no extra version, such as a 1.91:1 cut nobody asked for (decision 0003).

<brief-template>
# <Job title>

**For:** <audience> · **The one job:** <what it must make them do or feel> · **Approver:** <one person>

## Concept
The picked option(s) in a few lines, and why they were picked.

## Beats
What the viewer sees and hears, in time order:
- 0–1.5 s: …
- …
- Last seconds: CTA or end card.

## What we say
Each claim, offer and price, with its source. AI label: needed or not, and why.

## How we make it
Sources (footage, AI shots, motion graphics, voice, music), tools, and the assets to lock first (characters, products, locations).

## Deliverables
Formats and platforms (QC presets), lengths, languages, file names.

## Criteria
What "good" means for this piece, as checkable sentences taken from the user's own words. The review judges against these.

## Checks
What QC runs: presets, loudness, durations, safe zones, and any project extras.

## Cost
Paid calls expected (service, count, credits) and the total. At the green light this becomes the job's budget (`budget.py propose`, with its reserve); nothing is spent before the user approves it.

## Out of scope

## Tickets
Only for several deliverables or a film (see below).

## Sign-off
Approved at the green light by: … · Date: …
</brief-template>

## Several deliverables or a film

Split the making into tickets, one file each in `tickets/NN-<slug>.md`, numbered from 01:
- Ticket 01 is always the **rough cut**: the whole piece at full length with placeholders, so pacing is judged before money is spent.
- Each later ticket finishes one deliverable, segment or locked asset, and names what **blocks** it (a locked asset, the voice-over, the end card).
- Add a "watch the whole cut" ticket at each milestone.

Write the files, and list the tickets with their blockers in the green light.

## Done

`brief.md` exists and every section is filled or marked as an assumption. Go straight on: call the Skill tool with "produce", which brings the brief, the rough cut and the budget to the user in one message for sign-off.
