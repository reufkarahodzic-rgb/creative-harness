# 0025: The entry file is three laws and Where to go, capped at 2,500 characters

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27 · **By:** the user, in "What does the entry file hold, and how big may it be?" (ticket #10) (all of it) and "How does a request find its skill or worker?" (ticket #8) (sections 1–2); built in ticket #34

## Ruling
`CLAUDE.md`, the entry file every lead and worker loads, holds four parts and nothing else: a two-line header (the lead hands all making to workers and the skill names which; a worker does its brief, deletes its scratch and replies to the lead); the laws 1 Truth, 2 Money and 3 Send, one line each with their decision numbers; the **Where to go** table, one row per kind of request a job starts from, in the user's own words, pointing to one skill or worker, its last row sending a request no row fits to a skill picked by name and a friction note; and two lines on replies (plain words, folder links and SendUserFile).

`caps.json` holds its cap, `entry_file`: 2,500 characters. `check.py` fails the file above it and warns when it sits 10% or more under it, so the gardener proposes the lower cap. It fails a commit when a name in backticks in the table's last column is neither a skill (`skills/`, `vendor/`, or synced from the claude.ai account into `~/.claude/skills/synced/`) nor a worker (`agents/`). The 200-line and 1,500-word limits and the 1,300-word warning are gone.

## Why
- The entry file loads into the lead and every worker. It was 7,947 characters on 2026-11-30; now it is 2,480. Measured the same day with one probe run twice in `~/lead-test` (the lead setting; the lead starts a shot-maker with an 847-character brief): the lead's start went from 71,484 to 69,925 tokens and the shot-maker's from 13,067 to 11,403, about 1.6k tokens each (#10 estimated 2.2k). The ticket's ~61k and ~27k were estimates from 2026-11-27: since then the shot-maker's narrowed tool list (#27) took it to about 13k, and the same lead probe grew from 63,275 to 71,484 with the old file for reasons outside the entry file.
- Characters track tokens; words and lines don't (a backticked path is one word but many tokens; a table row is one line at any length).
- With the smaller skill list (`skillListingBudgetFraction: 0.005`) most of our skills show by name only; the table gives the lead the request each one is for. Brand skills get rows because they run in folders with no project file.
- A cap in a locked file rises only with the user's yes (a change can't raise its own cap); the 10% warning ratchets it down.
- The rows' words come from this Mac's session records (3,423 typed requests in 253 sessions, 2026-08-07 to 2026-11-30): "recreate that video" (11-04), "HR versions of the same ads" (11-17), "find winners" (11-28), "Brand B example bannerji" (11-23), brand A and Brand B banners (10-28, 11-23), "write me our copy" (10-27), "UGC mashup" (11-25), "a brief for ugc creators" (11-10), "animations for these static ads" (10-22), "check it" (11-02), "Watch this video" (11-10), "transcribe" (11-19), "retro" (11-13), "MAKE THAT A RULE" (10-12), "fact check" (11-23), "najdi orginal v dboxu" (11-26), "a report for last week" (11-09, 11-16, 11-23, 11-30).
- Choices made in the build: `qc` and `creative-review` share a row ("check it", review a cut), since a review follows QC. The weekly report is a row of its own (four Mondays running) and goes to `helper` for the cloud drive counts. "Note this" isn't the user's phrase in the records and has its own path (the flow hook files a friction note), so the retro row is "retro". `brand-a-copywriting` is a synced account skill (decision 0008), so the name check also looks in `~/.claude/skills/synced/`.

## Reopen if
A request type turns up in friction notes twice with no row (the gardener proposes the row, paired with a cut as long); a worker misses the scratch rule or a reply misses its folder link twice; or a Mac without the synced account skills fails the table's name check.

## Where each line of the old file went
Line numbers are the old `CLAUDE.md` (9cdc07a). "Kept" is the new entry file; other homes were checked by grep on 2026-11-30 (most were written by #33, decision 0021).

| Old line | Rule | Home now |
|---|---|---|
| 1 | Title "How we work: every project" | Kept as "How we work" |
| 3 | "We make creative for brands: video ads, UGC edits, AI films, animation, static ads, banners and emails." | README's opening line; the table's rows name the kinds of work |
| 3 | These rules lead in every project; a law wins over a project's CLAUDE.md, house rules and skills | Kept: "Laws (above any project rule)"; README "These rules lead; projects only add their specifics" |
| 5 | "## Laws" | Kept |
| 7 | Law 1: truth outranks voice, which outranks the rest; claims, offers and prices from the named source or a page checked today; references give format, structure and look, never another brand's copy, product or likeness; realistic AI disclosed in the post, story shorts not (0023), never on the picture (0001) | Kept, one line. The disclosure's detail (EU AI Act Art. 50, the platform's AI label and a caption line, named in the hand-off) is in decision 0001, `brand-a-edit-house-rules` and `to-brief` ("AI label: needed or not") |
| 8 | Law 2: one budget per job; open the card, quote, one table with a reserve, `budget.py` propose, approve, charge, refund, add; never approve for the user or route around a block | Kept, one line, with the card (0011). The steps are in `hooks/card_check.py` (`MONEY_STEPS`, shown in every money block), `budget.py --help` and output, and the README's Money section (decision 0021) |
| 9 | Law 3: each send, publish, schedule, upload to an ad account or test send waits for the user's instruction; Influee is download-only, every verdict stays with the user, the user's most important rule (0002); `influee-guard.py` blocks those calls | Kept, one line. The verdict list (approve, decline, accept, reject) and the guard are in decision 0002, `agents/helper.md` and the README's hooks line |
| 10 | Law 4, options before a plan | `options` (0021) |
| 11 | Law 5, cheapest test first | `to-brief`, `produce` (0021) |
| 12 | Law 6, whole cut, then lock | `to-brief`, `produce` (0021) |
| 13 | Law 7, new version, new file | `job-folder.md`, `shot-maker`, `editor` (0021) |
| 14 | Law 8, look before done | `qc`, `produce`, `hooks/qc-gate.py` (0021) |
| 15 | Law 9, judgement in chat, mechanics in scripts | `writing-for-agents`, `gardener` (0021) |
| 17 | "## Working together" | Dropped: a heading; its items are below |
| 19 | The flow, its four stops, the short flow, strategy work, tickets, the retro's pass, handoffs and compaction | `grill-me`, `produce`, the flow hook (0021); the table's first three rows start there |
| 20 | Lead and workers, the worker brief, between the stops | Header line 1; `produce` ("Worker brief", "Between the stops"). "All on Opus": every `agents/*.md` sets `model: opus` |
| 21 | Questions: facts are yours, decisions the user's, one numbered round | `grill-me`, `produce` (0021) |
| 22 | Notes come numbered, one pass, one render | `produce` (0021) |
| 23 | Scope; approved work stays approved | `produce` (0021) |
| 24 | Scratch: a worker deletes its temporary browser profiles, frame dumps and crops before it replies | Header line 2 (every worker loads the entry file). "What it keeps goes into the job" is `job-folder.md` and each worker's output path; the 2026-11-29 incident is in this record |
| 25 | One render at a time | `editor`, `vendor/hyperframes`, the motion skill (0021) |
| 26 | Ads: 3–5 concepts, judging after launch | `options`, `ad-creative-agent` (0021) |
| 27 | Only the formats the job names (0003) | `to-brief`, `qc` (0021); decision 0003 no longer names CLAUDE.md |
| 28 | Feedback becomes rules; one person approves each job | `retro` (0021); "one person approves each job" added there in this build, the one sentence #33 hadn't carried |
| 29 | Plain language, a short summary and what's next | Replies, line 1 |
| 30 | Job folder: `jobs/<slug>/`, read `job-folder.md` first | `produce` (0021), `options` |
| 31 | Folder links and SendUserFile, saved into the job first | Replies, line 2. Dropped: "even when a connector shows it in its own player", since the lead no longer opens connector viewers (decision 0024; #8, section 4) |
| 32 | The harness lives in `~/creative-harness`, pulled at session start; `decisions/`; read the README before changing it | The row "make that a rule, the harness" → `writing-for-agents`, `~/creative-harness/README.md`; the README holds the rest |

Also changed with it: `README.md` (the entry file, the cap, the new test, Changing things), `agents/gardener.md` (a Where to go row from friction notes; the lower cap), `skills/garden/scripts/garden.py` (reads the summary's characters), and the tests (`test_entry_file.py` new; `test_caps.py`, `test_garden.py`, `test_friction.py` follow the new cap and summary).
