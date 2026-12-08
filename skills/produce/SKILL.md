---
name: produce
description: Make what a brief or ticket describes, with workers doing the heavy parts. Prepares the green light (brief, rough cut and budget in one message), then makes the shots, cuts, finishes, checks and reviews without stopping, and brings the finished piece to the final review. Use right after to-brief writes a brief, or when the user names a brief or ticket to make.
---

Make the brief or ticket the user names, or the one `to-brief` just wrote. Read it, then state its title and what it delivers before starting.

You are the lead: you plan, hold the gates, keep `log.md` and decide between the stops. Workers make everything, a single asset included, and hand back files; who writes which file is in `~/creative-harness/job-folder.md`.

**Worker brief.** Start each worker with the session's brand line (from `brands.md`), the objective, the input paths, the decisions already locked, what to leave alone, the output path and format, and when to stop. A worker does only the task in its agent file and brief, then replies to you; the stops and the user stay yours.

**Between the stops,** decide and keep going. A question that comes up waits for the next stop, where you show it with the answer you went with. Facts are yours to find; decisions are the user's, asked in one numbered round, each with your recommended answer, so "yes" accepts it.

**Scope.** Work on the set the user's latest message is about, and do only what it asks: no extra versions, formats, stories or research; a short question ("what about the 1.91?") points at what was just delivered. Approved work stays as approved: a fault you spot in it gets one line in your reply and waits for a yes.

**Notes** come numbered: apply them all in one pass and render once.

**Job folder and stops.** The job's files live in `jobs/<slug>/` unless the project names another place; read `job-folder.md` before creating one or changing its layout. This skill holds the flow's last two stops, the green light and the final review (the grill and the option pick come first: `grill-me`, `options`). Each stop ends with a handoff in `log.md` (`job-folder.md`, Handoff); after a compaction, offer to continue the job in a fresh session from it.

## 1. Plan

List what must be made: each generated shot or audio asset, with its model picked from the job table in the `models` skill (call the Skill tool with "models"), and the cut. Each shot gets one `shot-maker`; the cut gets one `editor`; reference pictures to fetch get one `helper`, back before the shot plans start; Figma or Paper work gets a `designer`. Write the list in `log.md`.

Cheapest test first: each stage is locked before the next, dearer one starts (references and locked assets, then keyframes or stills, then clips, then the final render), and the whole piece is judged at the rough cut, where changes are cheap.

## 2. Prepare the green light, all at once

The rough cut and the shot plans don't wait on each other, so start them together:
- the `editor` for the rough cut: the whole piece at full length in the final format, timed to the brief's beats, with placeholders at the planned shot lengths, and QC. For a coded motion piece (HyperFrames, Remotion or HTML), build it from the project's own motion brief, starter project and proof first. It has no skill list, so its brief names by path each SKILL.md it reads: the engine's (`~/.claude/skills/hyperframes/SKILL.md`, `~/.claude/skills/remotion-best-practices/SKILL.md` or the project's edit skill), `~/.claude/skills/qc/SKILL.md`, and the brand's edit skill from `brands.md`;
- one `shot-maker` for the job's shots in phase 1 (plan): prompt, batch and quote for each shot's path up to its draft (stills and clips at draft size); a second only for another service. Continue it (SendMessage) for phase 2 and each revise round, so it reads the card and the brand skill once. It has no skill list, so its brief names by path the model's card (`~/.claude/skills/models/cards/<model>.md`) and the brand skill's SKILL.md when one covers the piece (`brands.md`). You quote nothing yourself: every number in the table comes from a shot-maker's batch.
- yourself, meanwhile: check every source the cut uses (footage, photos, stills, end screens) against the brand's red lines (its house-rules skill in `brands.md`), and each product it shows against the site's stock today. A footage or UGC shortlist times each visible face in seconds, read from frames every 0.5 s across the window, and the pick round quotes that number.

Add the batches up into one table (shot, model, route, calls, credits), then the reserve (one call in ten, at least one, for resubmitting calls that failed unbilled) and the total. Record it: `python3 ~/.claude/hooks/budget.py propose <job> --calls <calls with reserve> --credits <total>`. The table holds the drafts and the reserve only: an upscale or other finishing call on a select is quoted once the select is picked, shown at the final review with its cost, and run after the user's yes and `budget.py add`.

## 3. Green light (stop)

Show the user one message:
- the brief in a few lines: the one job, the criteria, each assumption you made for an open question, with the answer you went with, and each source that misses a red line or today's stock, with your call;
- the rough cut as a rendered video, sent so the user can play it (with a side-by-side against the reference when there is one), its path and length, and what is still a placeholder; stills and sheets go alongside the video, never in its place;
- the budget table with its reserve and total;
- what a yes starts: the shots get made, cut to this timing, finished, checked and reviewed, and you come back with the finished piece (first with the stills on one board, when the shots start from stills the user hasn't seen).

Ask for a yes or numbered notes. Notes: apply them and show the green light again. Yes: write the approver and date under the brief's Sign-off, run `python3 ~/.claude/hooks/budget.py approve <job>` (or `add <job> --calls N --credits X` when the job already has a budget), and log "Green light: <date>, <calls> calls, <credits> credits". The rough cut's timing is now locked.

## 4. Run

1. Continue each `shot-maker` (SendMessage) in phase 2 (make), with its batch files and the date of the user's yes. When the shots start from generated stills or key poses the user hasn't seen on this job, run phase 2 in two passes: first only the still stages of each batch, then all the stills on one board for the user's yes or numbered notes (cheapest test first) before any clip is paid for. After the yes, the rest runs without stopping.
2. As each shortlist comes in, open it and its sheet; open a take at full size only for a close call on text, logos, hands or product. Pick each shot's select against the brief and the locked references, copy it to `selects/`, keep the runner-up as the alternate, and log both.
3. A blocked or failed call stops its worker. Have its shot-maker resubmit it once from the reserve when the provider shows it wasn't billed. A shot that fails twice keeps its placeholder; its shot-maker plans it a simpler batch (split it, drop an action, change the angle) for the final review.
4. With the selects in, start the `editor`, with the same SKILL.md paths, to drop them into the locked timing and finish: sound, captions, grade and end card. It runs QC and fixes mechanical FAILs itself. A FAIL that needs judgement comes back to you: decide it and send it back once; what's left goes to the final review.
5. Call the Skill tool with "creative-review". Fix what it finds through the right worker, once; what's left goes to the final review.

## 5. Final review (stop)

Show the user one message: the render's path and length, how it meets each criterion, the alternate take for each shot, the review summary, QC's FAIL and WARN lines, what a person must check by ear and eye, and the spend from `budget.py status`. End it with the retro's quick pass (call the Skill tool with "retro"). Ask for numbered notes and a yes or no on each retro item.

Apply the notes and the accepted retro items, and show the result the same way. A note that needs paid calls: show those calls and their cost, and run `budget.py add` after the yes. A note that changes timing is fine: the editor re-times and refinishes.

Look before done: before each final review, look at QC's sheets and the render yourself (`qc`, Read it). Your view of quality is a note for the user, not a pass, and what you couldn't check (sound, music, delivery, taste) is named for a person.

## Ship

Delivering, uploading, sending or publishing waits for an explicit instruction for that send (law 3). When the user calls the job done, run `budget.py close <job>`.

## Done

A new version is saved in `out/` (never overwritten), QC passes, the review is done, `log.md` has the entries and the budget is closed. Hand over the file path and length, what changed since the last version, and what a person must check by ear and eye.
