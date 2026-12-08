# 0024: Brand skills and produce hand every making step to a worker

- **Status:** accepted
- **Date:** 2026-11-27, built 2026-11-30 · **By:** the user, on Claude's proposal

## Ruling

No step in two brands' banner makers, a weekend-deal template, `ad-creative-agent` (its references included) or `produce` has the lead call a connector. Each making step names its worker and what its worker brief holds; workers have no skill list (decisions 0017–0020), so every brief names by path each SKILL.md and card the worker reads.

| Skill | Step | Worker | The brief names |
|---|---|---|---|
| banner maker, brand A | 2: the product photos into `refs/` | helper | the photo URLs, `refs/` |
| | 5–7, the retry in 8, a MOBILE recompose in 9 | one shot-maker per banner | the skill's SKILL.md and `models/cards/gpt-image-2.md`, the job folder, the banner's `name` as its shot, its scene and the mascot reference, the quality |
| banner maker, brand B | 2: the gallery photos into `refs/` | helper | the photo URLs, `refs/` |
| | 5–6, the retry in 7, a recompose | one shot-maker per banner | the skill's SKILL.md, `gpt-image-2.md` and `nano-banana-pro.md`, the job folder, the banner's `name`, its scene, the gallery photo |
| weekend-deal template | 5–8, step 9's screenshot, every fix round, `relayout_lines.js` | one designer, continued for each round | the skill's SKILL.md, the job folder, the steps; it replies with place.js's audit and the screenshot in `design/` |
| `ad-creative-agent` | Job 1's scan, steps 1–5 | helper | `references/playbook.md` (Job 1), `references/brand A.md`, the headless-Chrome line, `competitors.md`; the lead writes the patterns and the gap |
| | statics and their 1:1 and 9:16 sizes; video ads | one shot-maker per ad | `SKILL.md`, `references/playbook.md` (Job 3 or 4), `references/brand A.md` (only brand A's own phone photos), the model's card, the ad's brief, kit `O9JhynmeIa`, folder `9087ef8a-…`, the campaign's `statics/` or `videos/` as its job folder |
| | typesetting a static, placing the official logo | designer | `SKILL.md`, `references/brand A.md`, the master, the exact copy, the Figma file |
| `produce` | reference pictures; Figma or Paper work | helper; designer | (step 1) |

For a first client, every ad brief also names `references/brand-first-client.md`, and its shot-makers the ElevenLabs route's README.

`produce` loses "One small asset you may make yourself": workers make everything, a single asset included, and one asset is one shot-maker, planned and then made. Its shot-maker brief names the model's card and the brand skill's SKILL.md by path, as the editor's already did. The lead adds the shot-makers' batches into the budget table and quotes nothing itself; a resubmit or a simpler batch comes from the same shot-maker.

The lead keeps: the words (scenes, copy, spec.json, copy.json, static and video briefs), the picks and QC judgement, the budget table and `budget.py`, the skills' local scripts (both renderers, `qc-sheet.py`, the weekend-deal deal scripts up to `build_job.py`, the local MOBILE build, the 4:5 crop with `sips`) and reading pages to check a fact or price. Takes are shown from the files in `raw/`, never from a Magnific link.

## Why

- Decided in "How does a request find its skill or worker?" (ticket #8), section 3: the lead makes nothing that needs a connector; these four brand skills were named as the ones still telling the lead to call Magnific, Figma or cloud drive. Section 4: takes are shown from files.
- Decided in "Which way does each paid service reach its worker?" (ticket #7), section 2: every paid call is quoted in a shot-maker's plan, a single small asset included, and the lead holds no quote tools. In the 30 days before 2026-11-27 the lead made about 790 generation calls itself.
- Built in ticket #31, after the workers' tool lists (#27, #28, #29, #30).
- The Ad Library scan went to helper too: `ads_library_search` is a connector tool, no worker's list has it and `settings/connectors.json` has no Meta Ads connector, so helper reads the website in a headless Chrome, as the skill's Job 1 line already said.
- Three of these skills are pinned in `caps.json` (decision 0016), so the hand-offs had to fit in their size. They fit by cutting what a card or script already holds: the GPT 2 and Nano Banana Pro prices and billing lessons (on the cards the shot-maker reads), the pill style's sizes (in `fill.js`), the QC block's fields (`qc-sheet.py` prints them), and repeats of the renderer's darkening and delivery refusal. Each ends 12–49 characters under its pin (`check.py` warns until the pins come down), so #33's 7-character "Inside the flow" change still fits; lower the pins after #33.
- Test walk, 2026-11-30, in `~/brand-handoff-test`, each skill read from the branch's copy:
  - Helpers fetched the first brand and brand A product photos into `refs/` (1600 and 1500 px, checked), and ran a one-brand Ad Library scan in a headless Chrome with no connector (example.com: one active ad, 185 days). The Brand B helper flagged that the lead had picked a lifestyle photo with a real person in it: step 2's "pick the clearest front view" is the lead's to do by looking.
  - Three shot-makers planned and quoted in phase 1 with `simulate_cost` only: the first-brand web plate at 250 credits plus a 125 revise; the brand A banner's four plates at 430 plus 250 for two retries; the ad static's master and two sizes at 620 plus a 360 revise. No job had a budget, so the money gate would have blocked any paid call; none was made. The static's plan found no card for Magnific One, so its make phase waits for a researcher's card, as the `models` skill says. Its report also put `brand A.md` into the ad briefs and today's expand price into the playbook.
  - The designer read the weekend-deal template, its section, both masters and every layer the fill script names, saved the master's screenshot into `design/`, and planned steps 5–8 without writing.

## Reopen if

- A worker misses a step twice from these briefs (friction notes or the gardener's count): the brief lines change, not the hand-off.
- A Meta Ad Library connector comes back: it goes on helper's list, and the scan's row says so.
- A brand skill gains a step that calls a connector: it becomes a hand-off in the same shape.
