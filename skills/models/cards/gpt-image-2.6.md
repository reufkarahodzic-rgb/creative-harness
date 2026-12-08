# GPT Image 2.6

Checked: 2026-11-30 · Routes: Magnific `images_generate`, mode `gpt-2-6` (beta); Higgsfield `generate_image`, models `gpt_image_2_6` (Sunburst) and `gpt_image_2_6_flare` (all untested by us). The ElevenLabs connector has its own route card, `elevenlabs-route/cards/gpt-image.md`. · Sources: OpenAI [launch post][launch], [image guide][guide], [prompting guide][prompting], [Sunburst][sunburst] and [Flare][flare] model pages, [system card][card]; Higgsfield [launch post][hf] and [model catalog][hf-cat]; the routes' catalogs and free quotes (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-gpt26-nb2.md` and `10-catalog-quotes.md`.

Model ids: `gpt-2-6` (Magnific), `gpt_image_2_6`, `gpt_image_2_6_flare` (Higgsfield), `gpt-image-2.6-sunburst`, `gpt-image-2.6-flare` (OpenAI's two models)

**Tags:**
- **OpenAI** and **Higgsfield** mark linked vendor pages.
- **Route** marks a catalog entry or a free quote from 2026-11-30.
- **Tested** marks our own runs. All of them were on GPT Image 2.5 or 2, never on 2.6.
- Anything else says unverified or *inference*.

**Name check.**
- **Two OpenAI models.** Released 2026-11-04 as "Images 2.6": Sunburst, "the base model for workflows that need more detail or precise edits", and Flare, "the smaller model for workflows where speed matters most" [launch] [prompting]. Neither has a dated snapshot [sunburst] [flare].
- **Magnific: one mode.** `gpt-2-6` takes `variant` flare or sunburst. Its catalog marks GPT 2.5 (`gpt-2-mini`) replaced by it (Route).
- **Higgsfield: two ids.** `gpt_image_2_6` is Sunburst and `gpt_image_2_6_flare` is Flare; "do not send a `variant` parameter" [hf-cat]. `gpt_image_2_6` is Higgsfield's default image model (Route).
- **2.5 still stands.** OpenAI still lists 2.5, unlabelled [guide]. GPT Image 2.5 stays our tested pick for film stills (models skill table), so 2.6 is worth a side-by-side test, not a switch.

## Use it for

- **Painted keyframes, as a test against 2.5.** OpenAI claims it is "50% faster" and that Sunburst gives "even greater image consistency across edits" [launch], which suits a short made of many edits of one character. Untested by us.
- **A character on a transparent layer:** `background: transparent` with PNG or WebP [guide].
- **A short looping GIF for a preview or animatic** (Higgsfield `output_format: gif`, OpenAI's edits endpoint). Frames are small (Higgsfield's default is 288×288), so a GIF is not a delivery shot (*inference*).

## Use something else for

- **The tested still look.** GPT Image 2.5's tested lessons (`gpt-image-2.5.md`) are not proven on 2.6.
- **Character identity across ~25 shots.** OpenAI still says "the model may occasionally struggle to maintain visual consistency for recurring characters" [guide]. Compare with Nano Banana Pro's character slots (`nano-banana-pro.md`).
- **Exact placement in a layout:** "the model may have difficulty placing elements precisely" [guide].

## Inputs, limits and cost per route

| | Magnific `gpt-2-6` | Higgsfield `gpt_image_2_6` / `gpt_image_2_6_flare` |
|---|---|---|
| Status | Beta, ~34 s an image (Route) | Default image model (Route) |
| Settings | `extraSettings`: `quality` low, medium, high, xhigh, max; `variant` flare or sunburst; `thinkingLevel` low, medium, high; `transparentBackground` (Route) | `quality` auto, low (**default**), medium, high, xhigh, max; `resolution` 1k (default), 2k, 4k; `background` auto, opaque, transparent; `batch_size` 1–4; `output_format` png, jpeg, webp, gif, svg; `size` WxH; GIF `frame_count` 2–64 and `frame_duration_ms` 20–2000 (Route). No complexity field |
| Sizes | 1k, 2k, 4k; 11 ratios; custom up to 8:1, native up to 3:1, edge ≤ 3840, ≤ 8,294,400 px (Route) | 1k, 2k, 4k; 15 ratios, among them 9:16, 27:16, 16:27 (Route) |
| References | Up to 12 `{type: "image", identifier}` per call on the tool | `medias` role `image_references`, up to 16; none with SVG (Route) |
| Cost, 9:16 | low 1k **55**; medium 1k **80**; medium 2k **135**; high 2k **175** credits. References and thinking level didn't change the quote (medium 1k, 3 references, thinking high: 80). GPT 2.5 medium 1k is 40 | low 1k **0.75**; medium 1k **1**; medium 2k **1.75**; high 2k **2** credits; transparency adds nothing; Flare medium 1k **1**. Higgsfield's post says high 2k is 2.75 [hf]; today's quote says 2 |

All prices are Route, 2026-11-30. VidLab lists no GPT Image 2.6 (Route).

**What OpenAI says about the model:**
- **Complexity is the new setting.** OpenAI calls it `complexity` (low, medium, high; "If you omit `complexity`, both models use `high`") [guide].
  - "Lower complexity can suit focused edits"; "Higher complexity can help with dense text, complex layouts, and relationships between objects".
  - It warns that higher complexity "can increase latency and introduce unwanted changes". It has "no separate fee" [guide].
  - *Inference:* Magnific's `thinkingLevel` is this setting. Higgsfield exposes none, so calls there probably run at `high`.
- **Sizes:** edges in multiples of 16, ratio 1:3 to 3:1, no edge above 3840 px, 655,360 to 8,294,400 pixels [guide]. The pixel size each route returns at 9:16 1k is unverified.
- **Inputs:** each image under 50 MB. Masking "is entirely prompt-based". The new `markup` field (circle what to change) isn't exposed on Magnific or Higgsfield (Route) [guide].
- **Transparency:** "A drawn checkerboard is not transparency" [prompting].
- **Watermark:** SynthID plus C2PA metadata, nothing visible [card].
- **Speed:** "Complex prompts may take up to 2 minutes" [guide].

## Prompt shape

OpenAI's 2.6 advice repeats 2.5's [prompting]. Build the prompt the way `gpt-image-2.5.md` says, with these additions:
- **References:** "Identify each input by number and purpose: subject, style, clothing, or background." On Magnific write `@img1`, `@img2` in send order (models skill rule).
- **Framing:** "Describe body framing, relative scale, gaze, and interaction with objects." On 2.5 the model drifted toward medium full-body shots (Tested, `gpt-image-2.5.md`), so state the shot size every time.
- **Complexity on Magnific:** `thinkingLevel` high for a new keyframe whose composition is open ("try `high` complexity to give the model more room"), low for a one-detail edit ("Start with `low` when you want to change one detail") [prompting].
- **Transparent layer:** set the route's transparency switch, and say in the prompt that the subject stands alone on an empty background.

## How to iterate

- **Edits:** "Pass the previous output as the next edit input, request one change, and repeat the details to preserve" [prompting]. Name the camera angle among them: "identify … camera angle, and surrounding objects that must remain unchanged" [prompting]. GPT Image 2 edits moved the camera about 15 % closer (Tested, `gpt-image-2.md`).
- **Higgsfield defaults to low quality.** Set `quality: medium` on every call, per the house rule.
- **Grade the light locally.** 2.5 stills came back brighter than the target (Tested, `gpt-image-2.5.md`); check 2.6 the same way.

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): on Magnific, 2.6 at medium 1k costs twice what 2.5 does (80 against 40 credits). On Higgsfield it is 1 credit, close to 2.5. Test it against 2.5 on the same shot before switching.

[launch]: https://openai.com/index/introducing-images-2-6/
[guide]: https://developers.openai.com/api/docs/guides/image-generation
[prompting]: https://developers.openai.com/api/docs/guides/image-prompting
[sunburst]: https://developers.openai.com/api/docs/models/gpt-image-2.6-sunburst
[flare]: https://developers.openai.com/api/docs/models/gpt-image-2.6-flare
[card]: https://deploymentsafety.openai.com/chatgpt-images-2-6
[hf]: https://higgsfield.ai/blog/gpt-image-2-6-higgsfield
[hf-cat]: https://github.com/higgsfield-ai/skills/blob/main/higgsfield-generate/references/model-catalog.md
