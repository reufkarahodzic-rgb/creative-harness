# GPT Image 2.5

Checked: 2026-11-04 · Routes: Higgsfield `generate_image`, model `gpt_image_2_5`; Magnific `images_generate`, mode `gpt-2-mini` (catalog name "GPT 2.5"; not a mini model). Brand A Film 3 is Magnific only, the user's rule since 2026-10-26. · Sources: OpenAI [Flare][flare] and [Sunburst][sunburst] model pages, [image guide][guide] and [prompting guide][prompting]; Magnific API docs for [GPT Image 2.5][mag]; our filmkit tests.

Model ids: `gpt-2-mini` (Magnific), `gpt_image_2_5` (Higgsfield), `gpt-image-2.5-flare`, `gpt-image-2.5-sunburst` (OpenAI's two variants)

Tags: **OpenAI** and **Magnific** mark linked vendor docs, **Tested** our Brand A Film 3 runs (2026-10-22 to 2026-10-26), **Route** a dated catalog entry or quote. Anything else says unverified.

**Name check.** GPT Image 2.5 is two OpenAI models with snapshot 2026-09-08: `gpt-image-2.5-flare`, OpenAI's fastest model for high-quality everyday generation, and `gpt-image-2.5-sunburst`, the base model built for quality [flare] [sunburst] [prompting]. There is no plain `gpt-image-2.5` ID. Both routes pick one with `variant`; Higgsfield defaults to `flare` (route 2026-11-04). Our notes don't record which variant made the film stills.

## Use it for

- Our use: filmkit stills (look dev, plates and keyframes) from character sheets and references.
- OpenAI: Sunburst where editing precision matters most, Flare for fast everyday generation [guide].

## Use something else for

- **Exact size ratios between characters.** Tested: GPT can't hit numeric ratios, though OpenAI says to describe relative scale [prompting]. Composite instead (paste-up lesson below, model not recorded).
- **Layout-exact placement.** OpenAI lists it as a limit, as is character drift over many generations [guide].

## Inputs, limits and cost per route

| | Higgsfield `gpt_image_2_5` | Magnific `gpt-2-mini` |
|---|---|---|
| Settings (route 2026-11-04) | `variant` flare or sunburst; `quality` low (default) to max; `resolution` 1k (default), 2k, 4k; `background` auto, opaque, transparent | Same variants, qualities and resolutions; `transparentBackground`; custom `width` and `height` up to 8:1 |
| References (route 2026-11-04) | `medias`, role `image_references` | Up to 12 `{type: "image"}` per call |
| Cost | Tested: look dev at 0.25 credits a still (settings not recorded) | Route 2026-11-04, 1k: 15 at low, 95 at high, 325 at max, either variant. Quote 2026-10-26: "GPT 2.5 Flare 1k image 15" |
| Batches | Tested: about 8 per batch call at most; 429 above that | Unverified |

OpenAI's API limits [guide]: GPT Image 2's size rules (edges in multiples of 16, at most 3840 px, ratio up to 3:1), experimental above 2560×1440. Quality adds `xhigh` and `max`.

Magnific's API docs say `xhigh` and `max` bill at the `high` price [mag]. The route quote disagrees: 325 at `max` against 95 at `high`. Trust `simulate_cost`.

## Prompt shape

- **Framing.** Tested: GPT Image drifts to medium full-body shots. Write close-ups as "extreme close-up …, cropped hard by the frame edges, no legs visible". OpenAI also says to state body framing [prompting].
- **Descriptions.** Tested: a character's description never mentions another character.
- **Shot type.** OpenAI suggests labelled sections for complex prompts [prompting]. Tested: a SHOT TYPE line that mentions a character puts one in the frame.
- **References.** OpenAI: number each reference and give it a role [prompting].

## How to iterate

- **Grade.** Tested: grade every plate and keyframe locally to its location target.
- **Edits.** OpenAI: feed the last output back, ask for one change, restate what must stay, and composite locally when a region must stay pixel-identical [prompting].

## What we learned

GPT Image 2.5, named in our notes:
- 2026-10-22 to 2026-10-26, Brand A Film 3: every still came back at 0.40-0.49 luma against the opening's 0.26.
- 2026-10-22 to 2026-10-26, Brand A Film 3: "a quarter of the monster's height" in the girl's description put the monster into her solo shots.
- 2026-10-22, Brand A Film 3: a scene or look image passed as a reference copies its composition and look; pass only character sheets.
- 2026-11-23, portrait job: for a real person's likeness, GPT Image 2.5 high (`gpt-2-mini`, 175 credits at 2k) making the whole person from 8 of their own photos plus one setting-only reference beat Nano Banana Pro face swaps (head too big, "not me"). Check every take for a doubled head.

Observed in filmkit stills, model not recorded (Brand A Film 3, date not recorded):
- A reference sheet with front and back side by side comes back as two objects (two phones). Attach one cropped view per object.
- Size ratios in words are ignored; even "her head is level with his mouth" only reached 1.6-1.9x. A harmonising edit shrank the monster to 1.5-1.66x and invented a third eye. What holds: generate the big figure alone, then paste the small figure's cut-out at its measured height. Scale down, never up.
- A plate edit keeps the plate's camera distance, so a close-up comes back wide. Follow it with one "the camera moves in to …" edit.
- "Eyes level with her head" shrinks the monster.
- A prop in the cast appears before the action brings it in.
- A prop described as "cracked" undoes a repair, so the renewed phone gets its own entry.
- Name the prop's colour and shape in every edit, or it comes back as another object.
- Close-up poses chain off an approved close-up; a wide reference pulls them back to wide.
- Magnific relight and upscale cost 72-90 credits an image, too much for a harmonise.

[flare]: https://developers.openai.com/api/docs/models/gpt-image-2.5-flare
[sunburst]: https://developers.openai.com/api/docs/models/gpt-image-2.5-sunburst
[guide]: https://developers.openai.com/api/docs/guides/image-generation
[prompting]: https://developers.openai.com/api/docs/guides/image-prompting
[mag]: https://docs.magnific.com/api-reference/text-to-image/gpt-image-2-5/overview
