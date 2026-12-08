# Nano Banana 2

Checked: 2026-11-30 · Routes: Higgsfield `generate_image`, model `nano_banana_2`; Magnific `images_generate`, mode `imagen-nano-banana-2-flash`; VidLab `vidlab.py run`, id `nano-banana-2` (all untested by us). The ElevenLabs connector has its own route card, `elevenlabs-route/cards/nano-banana.md`. · Sources: Google [image generation docs][google], [model page][model], [changelog][log] and [pricing][price]; Higgsfield's [skills model catalog][hf-cat] and [Nano Banana 2 page][hf-page]; the routes' catalogs and free quotes (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-gpt26-nb2.md` and `10-catalog-quotes.md`.

Model ids: `nano_banana_2` (Higgsfield connector), `imagen-nano-banana-2-flash` (Magnific), `nano-banana-2` (VidLab), `gemini-3.1-flash-image` (Google)

**Tags:**
- **Google** and **Higgsfield** mark linked vendor pages.
- **Route** marks a catalog entry or a free quote from 2026-11-30.
- Anything else says unverified or *inference*.

**Name check.**
- **Google's model.** Nano Banana 2 is Gemini 3.1 Flash Image, `gemini-3.1-flash-image`, launched 2026-02-26 [model] [log]. It is the Flash model, not Nano Banana Pro (`gemini-3-pro-image`, card `nano-banana-pro.md`).
- **Deprecated, replaced by 2.1.** Google's changelog: "The `gemini-3.1-flash-image` model is deprecated (no shutdown date announced)" (2026-10-06). Its docs say "Recommended for all new projects to use Nano Banana 2.1" [log] [google]. Card: `nano-banana-2.1.md`.
- **On Higgsfield's connector it is not Pro.** `nano_banana_2` is listed as Google's "Nano Banana 2" beside a separate `nano_banana_pro`. It has a 1k default against Pro's 2k, an `auto` ratio, a `mask` role that Pro lacks, and its own price (Route). Which Google model it calls is undocumented.
- **The alias note covers the command line only.** Higgsfield's skills catalog says "The id `nano_banana_2` resolves to Nano Banana Pro" [hf-cat]. That file covers the CLI, where Nano Banana 2 is `nano_banana_flash`; the connector answers "Model not found" for that id. The note on `nano-banana-pro.md` and `nano-banana-2.1.md` calling it Pro's alias dates from that file.
- **On Magnific** it is `imagen-nano-banana-2-flash`, "Google Nano Banana 2". Magnific's own tool text warns that `imagen-nano-banana-2` is Pro (Route).

## Use it for

- **A side-by-side test only**, when a test wants Higgsfield's pick for illustration. Higgsfield's routing line: "Only for a new cartoon or illustrated character, or when the user asks for Nano Banana 2. Not for photos, product shots, edits of a photo, or exact text." (Route)
- **A masked edit on Higgsfield** (`mask` with `is_inpaint`), if 2.1 fails one. Untested.

## Use something else for

- **New work by default: Nano Banana 2.1.** Google recommends it. On Higgsfield it costs the same (1.5 / 2 / 3 credits at 1k / 2k / 4k, Route), and on Magnific it is cheaper (50 at 1k and 65 at 2k, against 75 here). It has the same mask input on Higgsfield. Google's API also prices 2.1 lower at every size [price].
- **Style references:** Google gives Nano Banana 2 object and character slots only. Nano Banana Pro has 3 style slots [google].

## Inputs, limits and cost per route

| | Higgsfield `nano_banana_2` | Magnific `imagen-nano-banana-2-flash` | VidLab `nano-banana-2` |
|---|---|---|---|
| Settings | `resolution` 1k (default), 2k, 4k; `is_inpaint` (default false), "Whether to restrict the edit to the supplied mask" (Route) | 1k, 2k, 4k; `extraSettings`: `thinkingLevel` minimal or high, `useGoogleSearchTool` (Route) | 0.5k, 1k, 2k, 4k; `n` 1–4 (more than one needs 1k or larger) (Route) |
| Ratios | auto, 1:1, 3:2, 2:3, 4:3, 3:4, 4:5, 5:4, 9:16, 16:9, 21:9 (Route) | 15, among them 8:1 and 1:8; custom up to 8:1 (Route) | 1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3 (Route) |
| References | `medias`: `image_references` (no maximum given) and one `mask`, "Full-frame mask for regional image editing" (Route) | Up to 12 per call on the tool | `images`, up to 14 (Route) |
| Cost, 9:16 | 1k **1.5**, 2k **2**, 4k **3** credits | 1k **75**, 2k with 3 references **75** credits (exact) | 0.5k $0.07, 1k **$0.03**, 2k **$0.03**, 4k $0.04 |

All prices are Route, 2026-11-30.

**What Google says about the model** [google] [model] [price]:
- **References:** up to 14: "Up to 10 images of objects with high-fidelity" and "Up to 4 images of characters". No style slot. Higgsfield's page says 5 characters and 14 objects [hf-page]; plan on Google's numbers.
- **Pixel sizes at 9:16:** 384×688 (512), 768×1376 (1K), 1536×2752 (2K), 3072×5504 (4K).
- **Thinking:** minimal (default) or high. It can't be switched off, and the model "generates up to two interim images to test composition and logic".
- **Inputs:** text, image, video and PDF in; image and text out. Grounding by Google Search and image search, which can't use "real-world images of people from web search".
- **Known limits:** it may not return the exact number of images asked for. "All generated images include a SynthID watermark".
- **Google's API price:** $0.067 (1K), $0.101 (2K), $0.151 (4K) an image, more than 2.1 at every size.

**Mask format** (which colour marks the edit area): documented by neither Higgsfield nor Google, whose inpainting is conversational [google]. Unverified. Test it on one 1k call before relying on it, as `nano-banana-2.1.md` says for 2.1.

## Prompt shape

Google's prompting advice is the same across the family. Follow `nano-banana-2.1.md`:
- References in send order (`@img1` on Magnific; the tested Higgsfield habit on Pro is "Edit @img1. Keep everything …").
- One change per edit, with what must survive described in detail.
- "Keep everything else in the image exactly the same, preserving the original style, lighting, and composition."
- Describe what you want rather than what to avoid.

## How to iterate

- Run 1k first (1.5 credits on Higgsfield) and compare against the same prompt on 2.1 before any batch.
- Check hands and faces at full size, as with Pro and 2.1.

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): Higgsfield's connector runs `nano_banana_2` as its own model, not as Pro, at 2.1's price. Google has deprecated it for 2.1, so 2.1 is the default; this card exists so a call to the id finds the right card.

[google]: https://aistudio.google.com/docs/image-generation
[model]: https://aistudio.google.com/docs/models/gemini-3.1-flash-image
[log]: https://aistudio.google.com/docs/changelog
[price]: https://aistudio.google.com/docs/pricing
[hf-cat]: https://github.com/higgsfield-ai/skills/blob/main/higgsfield-generate/references/model-catalog.md
[hf-page]: https://higgsfield.ai/nano-banana-2-intro
