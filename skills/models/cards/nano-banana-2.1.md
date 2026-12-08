# Nano Banana 2.1

Checked: 2026-11-25 · Routes: Higgsfield `generate_image`, model `nano_banana_2_1`; Magnific `images_generate`, mode `imagen-nano-banana-2-1` (catalog read 2026-11-30; both untested by us) · Sources: Google [image generation docs][google] and [model page][model]; Higgsfield's catalog (`models_explore`, 2026-11-25), [Nano Banana 2.1 page][hf-page] and [Nano Banana price blog][hf-price]; our GTA-look tests with Nano Banana Pro (Brand A babi BF, 2026-11-17).

Model ids: `nano_banana_2_1` (Higgsfield), `imagen-nano-banana-2-1` (Magnific), `gemini-nano-banana-2.1` (Google)

**Tags:**
- **Google** and **Higgsfield** mark linked vendor and route pages.
- **Route** marks the catalog read on 2026-11-25 or a quote.
- **Tested** marks our own runs, all of them on Nano Banana Pro, not 2.1.
- Anything else says unverified.

**Name check.**
- Nano Banana 2.1 is Google's `gemini-nano-banana-2.1`, "An update to Nano Banana 2", listed as Stable, latest update October 2026 [google] [model].
- It is the "more efficient counterpart" to Nano Banana Pro (`gemini-3-pro-image`) [model], **not** a newer Pro.
- Google: "Recommended for all new projects to use Nano Banana 2.1" over Nano Banana 2 [google].
- On Higgsfield's connector, `nano_banana_2` is Nano Banana 2, a separate model from Pro (catalog, 2026-11-30; card `nano-banana-2.md`). Only Higgsfield's command-line catalog calls it Pro's alias ([Higgsfield skill model catalog][hf-cat]). Don't confuse the two.

## Use it for

- **Batches that must match one approved look:** Higgsfield's line is "Pro for the one perfect image; 2.1 for the fifty that need to match it" [hf-page].
- **Masked edits:** Higgsfield exposes a full-frame `mask` with `is_inpaint`, which restricts "the edit to the supplied mask" (Route). Nano Banana Pro on Higgsfield has no mask role (Route).
- **A still from a video clip:** one `video_references` input. Google calls it video-to-image generation "using a video's context as a multimodal reference" [google]. Higgsfield: "Upload a video and generate images straight from it. No frame extraction needed" [hf-page].
- **Extreme strips:** 4:1, 1:4, 8:1 and 1:8 (Route) [google].

## Use something else for

- **The GTA VI game look (characters).** Our tested winner is **Nano Banana Pro**: an edit of one GTA VI frame with the person replaced (models SKILL.md job table, 2026-11-17). On Higgsfield, Pro costs the same at 2k (see the cost table). 2.1 is untested for this; try it only as a side-by-side test.
- **Real locations turned into a game screenshot.** No Nano Banana has done it for us (Tested, `example-project/jobs/brand-a-example-job/raw/assets-gta/shortlist.md`):
  - Pro "barely changed" a real counter photo.
  - Pro re-drew a GTA-frame room as "a clean architectural render", losing the game look.
  - GPT Image 2.5 high won both location picks.
  - Untested on 2.1.
- **Style references:** Google gives 2.1 object and character slots only. Pro has 3 style slots [google].
- **Hardest precision** (text, quantities, faces, perspective): Higgsfield calls Pro "The most precise version with quantities, text, faces and perspective" [hf-price].

## Inputs, limits and cost per route

| | Higgsfield `nano_banana_2_1` |
|---|---|
| References | `image_references` up to 14; `mask` (full-frame, one); `video_references` (one) (Route) |
| Other settings | `resolution` 1k (default), 2k, 4k; `thinking_level` minimal, medium (default), high; `enable_web_search`, `enable_image_search`; `seed` 0–2147483647; `is_inpaint` (default false) (Route). No `count` field is listed. Pro's isn't either, yet `count: 2` worked on Pro (Tested, 2026-11-24). For 2.1: unverified |
| Ratios | auto, 1:1, 3:2, 2:3, 4:3, 3:4, 4:5, 5:4, 9:16, 16:9, 21:9, 4:1, 1:4, 8:1, 1:8 (Route). On Higgsfield, `auto` needs at least one reference (said of Nano Banana 2 Lite [hf-media]; for 2.1, unverified) |
| Cost | Quote 2026-11-25 (the lead): **2 credits per image at 2k**, 9:16 or 16:9. Higgsfield's blog (pricing checked 2026-11-09): 1.5 at 1k, 2 at 2k, 3 at 4k; Nano Banana Pro 2 / 2 / 4 [hf-price] |
| Parallel | Plus plan: "up to 6 Videos, 8 Images" at once ([pricing.md][hf-pricing]) |

**Google's limits** [google] [model]:
- **Reference split:** up to 14 references: "Up to 10 images of objects with high-fidelity" and "Up to 4 images of characters to maintain character consistency".
  - Conflict: Higgsfield's page says up to 5 characters and 14 objects [hf-page]. Plan on Google's 4 + 10.
- **Pixel sizes at 9:16:** 768×1376 (1K), 1536×2752 (2K), 3072×5504 (4K). At 16:9 the same, turned.
- **512 px:** "not supported on Gemini Nano Banana 2.1".
- **Inputs and outputs:** text, image, video and PDF in; image and text out.
- **Grounding:**
  - Google Search plus image search.
  - Grounding can't use "real-world images of people from web search".
- **Languages:** best in the listed languages, English among them.
- **Watermark:** "All generated images include a SynthID watermark". Higgsfield says its outputs are also C2PA-signed [hf-page].
- **Image count:** the model "won't always follow the exact number of image outputs" asked for.

**Google's API price, for reference** [model]: about $0.0336 (1K), $0.0504 (2K), $0.113 (4K) per image.

**Mask format** (which colour marks the edit area): not documented on the route or by Google. Google's own inpainting is conversational, with no mask field [google]. Unverified; test on one cheap 1k call before relying on it.

**Magnific route** (Route, catalog and `simulate_cost`, 2026-11-30): mode `imagen-nano-banana-2-1`, name "Google Nano Banana 2.1", released 2026-10-06, ~42 s an image; ratios auto, 1:1, 21:9, 8:1, 4:1, 16:9, 9:16, 1:4, 1:8, 4:3, 4:5, 5:4, 3:4, 3:2, 2:3; resolutions 1k, 2k, 4k; custom size up to 8:1; reference types style, character, product, image; no `thinkingLevel` listed. Magnific's catalog ranks it its first-choice image model (`agentRecommendation` sota, rank 1) and marks the first Nano Banana `replacedBy` it. Quote, 9:16: **50 at 1k, 65 at 2k** (exact).

## How it differs from Nano Banana Pro

| | Nano Banana 2.1 | Nano Banana Pro |
|---|---|---|
| Google's role | "primary high-efficiency workhorse", "Flash-level speed and cost efficiency", "improved visual quality, text rendering, multi-turn consistency" [google] | "The premium choice for complex visual tasks", "optimized for professional asset production" [google] |
| References | 10 objects + 4 characters, no style slot [google] | 6 objects + 5 characters + 3 style images [google] |
| Thinking | minimal / medium / high, medium default [google] | Always on, can't be disabled [google] |
| Extra inputs | Video reference; image-search grounding; 4:1 to 8:1 ratios [google] | None of these |
| On Higgsfield | `mask`, `video_references`, 15 ratios (Route) | `image_references` only (14), 10 ratios, 1k / 2k (default) / 4k (Route) |
| Price on Higgsfield | 1.5 / 2 / 3 credits at 1k / 2k / 4k [hf-price]; 2 at 2k (quote) | 2 / 2 / 4 [hf-price]; 2 per image (Tested, 4 credits per 2-image call, 2026-11-24) |
| Our tests | None | GTA-look characters: winner. Locations: lost. Brand A banners and edits: good |

## Prompt shape

**Naming references:**
- On Higgsfield `generate_image`, our tested habit with **Pro** is "Edit @img1. Keep everything …" or "Use the first image (@img1) for …", with references in send order (Tested, `example project/jobs/brand-a-example-persona-2026-11-23/spend.jsonl`, 2026-11-23/24).
- Unverified on 2.1; use the same form.
- Higgsfield: state in the prompt "what each reference is for" [hf-page].

**Editing toward a new render style while keeping the identity:**
- **One instruction, the change only.**
  - Google: "Provide an image and describe your change. The model will match the original image's style, lighting, and perspective."
  - For style transfer: "Provide an image and ask the model to recreate its content in a different artistic style." [google]
- **Name what must survive, in detail.** Google: "To ensure critical details (like a face or logo) are preserved during an edit, describe them in great detail along with your edit request." [google]
  - For a character, list the face shape, hair, beard, clothes and props that make the person.
- **Lock the rest.** Google's inpainting template: "Keep everything else in the image exactly the same, preserving the original style, lighting, and composition." [google]
- **Say it positively.** Google: "Semantic Negative Prompts": describe what you want instead of listing what to leave out. Be "Hyper-Specific", give the purpose, and use camera terms (`wide-angle shot`, `macro shot`, `low-angle perspective`) [google].

**The GTA game look** (Tested on Pro, 2026-11-17; unverified on 2.1):
- @img1 is one GTA VI trailer frame whose light and lens fit the shot.
- The edit replaces its person with ours, described in words or given as @img2.
- What failed:
  - A real photo plus GTA frames in one call: the photo won.
  - A real photo alone "turned into a GTA VI screenshot": it stayed photographic.
- Keep GTA, Rockstar and "GTA VI" names out of the prompt. Higgsfield's filter blocks "recognizable IP" ([enterprise help][hf-issues]), and Take-Two enforces its marks (`example-project/jobs/brand-a-example-job/research/gta-look-method.md` §8). Describe "a modern open-world crime video game, real-time game-engine rendering".

**Character sheets** [google]:
- "You can generate 360-degree views of a character by iteratively prompting for different angles."
- "include previously generated images in subsequent prompts to maintain consistency".
- "For complex poses, include a reference image of the selected pose."
- Higgsfield: use "clean, well-lit reference shots of the subject from several angles" [hf-page].
- For video, keep large face marks small: "Seedance exaggerates bold face marks" [hf-issues].

**Real location photos to game screenshots** (untested on 2.1; *inference* from our Pro and GPT tests):
- An edit that keeps the photo's pixels and changes light and render holds the place.
- A full re-draw loses either the place or the look.
- Ask for the change in render terms ("real-time game-engine render: slightly simplified textures, baked global illumination, bloom and haze, low warm sun from behind"), not "make it look like GTA".
- Compare one 1k take against GPT Image before running a batch.

**Products:**
- Every call that shows a product sends the real product photo (Tested rule, Owner, 2026-11-24). Without it, the screens and logos were redrawn.
- Camera changes asked for in an edit were ignored on Pro; the output kept @img1's framing (Tested, Owner `log.md` line 229). To change the camera, start from a frame that already has it.

## How to iterate

- **Small steps.** Google: "Don't expect a perfect image on the first try"; refine with small follow-up changes [google].
- **Test cheaply first.** Run 1k (1.5 credits) before 2k or 4k when testing a new method (*inference* from [hf-price]).
- **Look at full size.** Check hands, extra limbs and product marks at full size. A Pro edit gave an extra hand, and one of 2 images was a false-positive "nsfw" flag (Tested, Owner `log.md` lines 186–187). Flagged images are refunded for most models [hf-ip].

## What we learned

- 2026-11-30, painted route ticket 03 (quote only): on Magnific 2.1 costs 65 at 2k against Nano Banana Pro's 75, and Magnific has it as mode `imagen-nano-banana-2-1`.
- 2026-11-25, brand-a-example-job (card written, no 2.1 call yet): on Higgsfield, 2.1 at 2k costs the same 2 credits as Pro, so pick by tested results, not price. For the GTA look, Pro is the tested winner.

[google]: https://aistudio.google.com/docs/image-generation
[model]: https://aistudio.google.com/docs/models/gemini-nano-banana-2.1
[hf-page]: https://higgsfield.ai/nano-banana-2-1-intro
[hf-price]: https://geo.higgsfield.ai/blog/recommended/where-to-use-nano-banana
[hf-pricing]: https://higgsfield.ai/pricing.md
[hf-cat]: https://github.com/higgsfield-ai/skills/blob/main/higgsfield-generate/references/model-catalog.md
[hf-media]: https://github.com/higgsfield-ai/skills/blob/main/higgsfield-generate/references/media-inputs.md
[hf-issues]: https://higgsfield.ai/enterprise-help-center/support/issues
[hf-ip]: https://higgsfield.ai/creator-hub/help-center/troubleshooting/my-generation-blocked-for-copyright-or-ip
