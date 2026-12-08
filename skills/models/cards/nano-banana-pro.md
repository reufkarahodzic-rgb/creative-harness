# Nano Banana Pro

Checked: 2026-11-04 · Routes: Magnific `images_generate`, mode `imagen-nano-banana-2` (catalog name "Google Nano Banana Pro"); Higgsfield `generate_image`, model `nano_banana_pro`; VidLab `vidlab.py run`, id `nano-banana-pro` (untested by us) · Sources: Google [image generation docs][google] and [model page][model]; DeepMind [Nano Banana Pro page][deepmind]; Magnific API docs for [Nano Banana Pro][mag] and [Nano Banana Pro Flash][mag-flash]; our Brand A banner runs.

Model ids: `imagen-nano-banana-2`, `retouch-precise-nano-banana-pro` (Magnific), `nano_banana_pro` (Higgsfield; its nano_banana_2 is a different model, Nano Banana 2, card nano-banana-2.md), `nano-banana-pro` (VidLab), `gemini-3-pro-image` (Google)

Tags: **Google**, **DeepMind** and **Magnific** mark linked vendor docs, **Tested** our Brand A banner runs (dates not recorded; the skill holding them was last edited 2026-10-30), **Route** a dated catalog entry or quote. Anything else says unverified.

**Name check.** Both routes are Google's Nano Banana Pro, which Google calls Gemini 3 Pro Image: model ID `gemini-3-pro-image`, listed as stable [google] [model]. Magnific's API docs describe their Nano Banana Pro endpoint as Google's model, built on Gemini 3 [mag]. Route 2026-11-04: Magnific's `images_generate` description says `imagen-nano-banana-2` is Nano Banana Pro. The "2" in that slug is a trap. Google's Nano Banana 2 is a different model, Gemini 3.1 Flash Image (`gemini-3.1-flash-image`) [google]. Magnific runs it as mode `imagen-nano-banana-2-flash` (route 2026-11-04), and its API docs call it "Nano Banana Pro Flash" [mag-flash]. Nano Banana 2.1 (`gemini-nano-banana-2.1`) updates Nano Banana 2, not Pro [google], so it is not a newer version of this card.

## Use it for

- Our use: Brand A homepage banner plates, one real phone shot close under a hard raking light.
- Google: complex visual tasks. It reasons ("Thinking") to follow complex instructions, keep brands consistent and render high-fidelity text [google].

## Use something else for

- **Readable copy.** Tested rule: no text in the plate. DeepMind lists small faces, accurate spelling and fine details as weak spots [deepmind].
- **Big relights, masked edits, multi-image blends.** DeepMind says these can give artifacts [deepmind]. Untested by us.

## Inputs, limits and cost per route

| | Magnific `imagen-nano-banana-2` | Higgsfield `nano_banana_pro` |
|---|---|---|
| Size | Tested: 3072×1024 desktop and 1600×1500 mobile, set with custom `width` and `height`, then the frame is cut locally. Route 2026-11-04: custom sizes up to 8:1 | Route 2026-11-04: `resolution` 1k, 2k (default) or 4k; ratios 1:1, 3:2, 2:3, 4:3, 3:4, 4:5, 5:4, 9:16, 16:9, 21:9. No custom size and no 3:1 |
| References | Tested: one gallery photo as `references`. Route 2026-11-04: up to 12 per call | Route 2026-11-04: `medias`, role `image_references` |
| Cost | Tested: billed 75 per image at both sizes while the quote said 105. Route 2026-11-04 quotes: 105 at either custom size, 75 at 1k or 2k, 150 at 4k | Quote 2026-10-22: 2 credits per image at 1k or 2k. Not re-checked |

Spend gate (Tested): give both numbers, the 105 quote and the 75 actually billed.

Google's limits [google]: ratios 1:1, 2:3, 3:2, 3:4, 4:3, 4:5, 5:4, 9:16, 16:9 and 21:9, at 1K, 2K or 4K (2K at 21:9 is 3168×1344). Neither 3:1 nor 16:15 is native, so Magnific must expand or crop to make our plates. Which one is unverified. Its quote tool says custom sizes include "any expand charge", which may be the 30-credit gap (unverified). On Higgsfield, a 3:1 plate would need 21:9 and a local crop (unverified). Up to 14 references: 6 objects at high fidelity, 5 characters, 3 style images. Thinking is always on. Every image carries a SynthID watermark.

VidLab (`vidlab.py run`, id `nano-banana-pro`; from `vidlab.py model nano-banana-pro`, 2026-11-24; untested by us): `resolution` 1k, 2k or 4k; ratios 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3, with no custom size; `images` up to 14; `n` 1–4. $0.04 an image at 1k or 2k, $0.08 at 4k.

## Prompt shape

- **Product.** Tested: reference the exact phone model and colour with its gallery photo. The camera layout, frame and finish must match it.
- **Text.** Tested: no text in the plate, only the markings printed on the real phone.
- **Detail.** Google: be hyper-specific. For product shots, name the surface, the lighting setup and its purpose, the camera angle and the detail in sharp focus. Use camera terms such as macro shot or low-angle perspective [google].
- **Negatives.** Google: describe the wanted scene positively instead of "no X" [google]. Our no-text rule is about the result; its prompt wording is untested.
- **Edits.** Google: to keep a logo or other detail through an edit, describe it in detail in the edit request [google].

## How to iterate

- **Small steps.** Google: make small changes in follow-up turns, for example "keep everything the same, but change …" [google].
- **Check.** Tested: compare every plate with the gallery photo for camera layout, frame, finish and printed markings.

## What we learned

- Date not recorded, Brand A banners: Magnific billed 75 credits per image at 3072×1024 and 1600×1500 while the quote said 105.
- Date not recorded, Brand A banners: the phone must match its gallery photo in camera layout, frame and finish.
- 2026-10-22, Higgsfield quote: `nano_banana_pro` costs 2 credits per image at 1k or 2k.
- 2026-11-06, Brand A brief pictures (Magnific, 1k, 9:16, edit of one reference photo, 2 takes per call): billed 75 credits per image, as quoted. Person, room and the Brand A® box wordmark stayed intact in all 6 takes. Files came back 768×1376 while the metadata said 768×1344.
- 2026-11-06, same job: "an old black smartphone … plain unbranded front" gave a round iPhone-style home button in 4 of 4 takes. When a phone must not read as an iPhone, also write "no home button, plain bottom bezel", or paint the button out locally afterwards.
- 2026-11-19, Brand B example December: Magnific `images_retouch` (mode replace, editType precise; Auto picks `retouch-precise-nano-banana-pro`) drew the new gift boxes well outside small masks, so a paste-back cut them. It billed 150 on a 3072 px source (4k tier) and 75 on a 2048 px one, while `simulate_cost` said 75 for both. To add objects, cut them from the take and composite them locally, or size the masks for the objects.
- 2026-10-20, Brand A notebook ad: a Nano Banana Pro edit (the blank photo as image, an approved page as style, 75 credits at 2k) wrote the text, and its ink was divided out onto one fixed photo; this beat a handwriting font. Ask for "normal lowercase, NOT all capitals" and fill 50–80 % of the page.
- 2026-11-06, Brand A Pixel series: four phones in one plate drew Pixel 8 visors and an extra camera bar, twice. For a line-up, composite the real example.com cut-outs (`composite-series.py`, job google-pixel-2026-11). Mobile plates put the camera under the CTA; `extend-top.py` in that job fixed it for free.
- 2026-11-30, shot-maker-v2-live (Higgsfield, 1k, 1:1): `jobs_wait` and `job_display` name a `nano_banana_pro` job `nano_banana_2`; the bill (`transactions`) says Nano Banana Pro, 2 credits, as quoted. The job record's name is not the model that ran.

[google]: https://aistudio.google.com/docs/image-generation
[model]: https://aistudio.google.com/docs/models/gemini-3-pro-image
[deepmind]: https://deepmind.google/models/gemini-image/pro/
[mag]: https://docs.magnific.com/api-reference/text-to-image/post-nano-banana-pro
[mag-flash]: https://docs.magnific.com/api-reference/text-to-image/nano-banana-pro-flash/overview
