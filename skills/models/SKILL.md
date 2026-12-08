---
name: models
description: How to use each generation model we work with, one card per model version (Seedance, Kling, Wan, Veo, GPT Image, Nano Banana, Magnific, ElevenLabs and others), and the VidLab route script. Use before writing a prompt for any image, video or voice model, before quoting generation calls for a job's budget, and before any VidLab call.
---

Before you write a prompt for a model, or quote calls for a job's budget, open that model's card in `cards/` and follow it. The global laws come first, then the card, then general habit.

## Find the card

Cards are `cards/<model>-<version>.md`, for example `cards/seedance-2.5.md`. Each one covers the routes we use (Magnific, Higgsfield and so on), because inputs, limits and prices differ per route.

Each card's `Model ids:` line lists, in backticks, every id a route calls its model by. The money gate holds a paid call until the agent making it has opened the card listing the call's model in its own session: a card the lead read doesn't count for a worker. A new route id goes on that line before its first call.

- **No card for this model:** say so before spending. Offer to have the `researcher` agent write one from the vendor's own docs first; go ahead without one only if the user says so.
- **You're about to use a version with no card** (say Kling 4.0, when only `kling-3.0.md` exists): the old card doesn't cover it. Check the vendor's docs and write a new card; keep the old one for work that stays on the old version. A newer version on the route is worth a test, not an automatic switch.
- **The card's "Checked" date is over a month old:** re-check limits and prices (`simulate_cost`, the route's model list) before trusting them.

## The VidLab route

VidLab (vidlab.ai) resells many models from one prepaid wallet in US dollars, and has no connector. Every VidLab call goes through `python3 ~/.claude/skills/models/scripts/vidlab.py` (`--help` lists the commands). `quote` prices a call for free. `run` makes it inside the job's budget, capped at the per-call price in the approved table (`--max-usd`), and gives the budget call back when VidLab fails it. A guard hook blocks every other way in. A card's VidLab line gives the model id and prices, and `vidlab.py model <id>` gives the live input fields. VidLab is one route among the others: pick it per job, on price and on what the cards have tested.

## The ElevenLabs route

When the generation runs on the ElevenLabs connector's `creative_*` tools (Seedance, Kling, GPT Image, Nano Banana, ElevenLabs voice, sound and music), read [`elevenlabs-route/README.md`](elevenlabs-route/README.md) and its family card in `elevenlabs-route/cards/` first: the calling steps, flow building, reference syntax and prices differ there. On Client's account (a first client) it is the only generation route.

## Which model for which job

Read this before picking a model: it holds what we tested across cards, including what failed. A model or tool that isn't here is untested for that job; say so before planning around it. Updated 2026-11-30.

| Job | Tested choice | Tested and failed | Cards |
|---|---|---|---|
| Talking shot where the model speaks the line itself | Kling 3.0, sound on, line in the prompt (Magnific) | Seedance 2.5 multi-shot talking: the mouth moved on 2 of 5 lines | `kling-3.0`, `seedance-2.5` |
| Lip-sync to our own recording, non-human mouth | Wan 2.7 on Higgsfield: start frame plus the line as audio reference | Seedance audio references (flapping mouth), Lipsync 2.0, Veed Sync and LatentSync (no human face, clip unchanged), OmniHuman (added human teeth) | `wan-2.7` |
| The same, Magnific only (Brand A Film 3) | No tested route on 2026-11-04: Kling 3.0 and Wan 2.7 there take no audio reference, and Wan 3.0 now refuses audio with a start frame. Tell the user before planning the shot | | `kling-3.0`, `wan-2.7` |
| Prop flights and busy action between two frames | Seedance 2.5 | | `seedance-2.5` |
| Simple walks and turns | Kling 3.0 | | `kling-3.0` |
| Changing one thing in real footage while the rest stays put | Kling 4.0 `video_modify` on Magnific (a client clip) | Gemini Omni 1.2 Flash: re-drew the whole frame and moved the object | `kling-4.0` |
| Film stills, look dev and keyframes | GPT Image 2.5, graded locally | | `gpt-image-2.5` |
| Brand B example banner plates (vinyl-toy scenes) | GPT Image 2 (`gpt-2`) | Several cables to several devices | `gpt-image-2` |
| Brand A banner plates (forensic macro) | Nano Banana Pro | | `nano-banana-pro` |
| Brand A email heroes (product still life with real phones) | Seedream 5 Pro on Magnific, the real cut-outs as references | Heroes drawn in code instead of an image: "far below the quality we want" (2026-11-02) | `seedream-5-pro` |
| Character voices in Slovenian | ElevenLabs v3, then the voice changer (which doesn't list Slovenian) | | `elevenlabs-v3` |
| A foreign accent on a Slovenian line | Eleven v4: the line in sound-alike syllables of the accent's own script, read by a native voice of that language | `[strong X accent]` tags on accented and native voices; Voice Design (refuses Slovenian text; English-sample voices had no accent) | `elevenlabs-v4` |
| GTA VI game look (Brand A babi BF, 2026-11-17) | Characters: Nano Banana Pro edit of one GTA VI frame (@img1), the person replaced. Video: Seedance 2.5 with GTA clips whose motion matches each shot | A real photo plus GTA frames in one call (the photo won). A room edited from a GTA frame with the shop described in words (the wrong shop). A real photo alone "turned into a GTA VI screenshot" (stayed photographic) | `nano-banana-pro`, `gpt-image-2.5`, `seedance-2.5` |
| Matching a drawn or painted reference look (a channel's or artist's style), first test of any such job (painted route, 2026-11-30) | GPT Image 2 (`gpt-2`, Magnific): our own words-only picture of the shot as @img1 (cast, faces, framing), one reference frame as @img2 named "a style sample only", with what to take and what not to take; look 69-71 %, nothing copied | Words only on Nano Banana Pro and 2.1, GPT Image 2.5 and 2.6, Seedream 5.5 (best 67 %). Nano Banana Pro with the frames as style references (no gain). GPT Image 2 restyling the reference frame alone (copied its person or sky in 4 of 9) | `gpt-image-2`, `gpt-image-2.5`, `nano-banana-pro` |

When a job teaches us a new winner or failure, update this table along with the card.

## Rules for every model

- Keyframes or references first, then animate.
- On Magnific `images_generate`, mention references as `@img1`, `@img2`… in send order. Tested 2026-11-17: `creations_lineage` labels them img1…, and "Image 1" in words did not bind. For `video_generate`, see the model's card.
- On Higgsfield, name each reference as `Image 1 (@Image1)` or `Video 1 (@Video1)`, with a few words on what it shows, counted from 1 in send order, leaving out the start frame. Tested: Seedance 2.5 omni-reference, 6 of 6 takes (2026-11-24, `example-project/jobs/brand-a-example-job/research/higgsfield-route.md`), and GPT Image 2.6, 10 of 10 start poses on design (2026-11-26, brand-a-example-persona). Plain "Image 1, Image 2" went with stills that came back off and cost a round (stills v2, same job). Nano Banana Pro there binds `@img1` (`Edit @img1.`, 2026-11-25, brand-a-example-job).
- Two takes per shot, at most one revise round, one change at a time.
- Quote the exact prompt you will send, tags included; quote again after any wording change.
- Run video **draft first** on Magnific: every take at the model's lowest size (Seedance `480p`, Kling `std`), then only the select through `video_upscale` `magnific_precision` to the delivery size (card `magnific-video-upscale`). Quote both steps with `simulate_cost`. Image models run at medium quality. A bigger take size or another route only when the user names it (the user, 2026-12-03: "we do it on magnific on draft 480 and then we resacale").
- Short shots: split anything that needs more than one action.
- On Magnific, list models (`images_models_list`, `video_models_list`) without `onlyRecommended`, and price each candidate with `simulate_cost` before proposing one: the short list once hid Kling 3.0 (2026-10-09).
- Record the model, version, route, settings, prompt version and credits of every call: the shot-maker in its `shortlist.md`, the lead in `log.md` for calls it makes itself. The gate also logs every paid call in the job's `spend.jsonl`.

## Keep cards honest

A card holds what the vendor's own docs say (with links) and what we learned ourselves (dated, with the job it came from). Anything else is marked unverified. When a generation teaches something new, add one dated line to that card's "What we learned"; `/retro` does this after each job.

<card-template>
# <Model> <version>

Checked: <date> · Routes: <route: tool, model id> · Sources: <vendor docs, links>

Model ids: `<id>` (<route>), `<id>` (<route>)

## Use it for
## Use something else for
## Inputs, limits and cost per route
## Prompt shape
## How to iterate
## What we learned
- <date>, <job>: <lesson>
</card-template>
