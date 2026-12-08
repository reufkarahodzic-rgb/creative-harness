# GPT Image (OpenAI), images

Source: `creative_get_model_guide("gpt-image-2")` (the family guide), `creative_get_model_schema("image-generation", "gpt-image-2")` and `creative_get_flow_node_types`, read 2026-11-14. `node_type`: `image-generation`.

Model ids: `gpt-image-2`, `gpt-image-2.5-sunburst`, `gpt-image-2.5-flare`, `gpt-image-2.6-sunburst`, `gpt-image-2.6-flare`, `gpt-image-1.5`

OpenAI's image models: the best at rendered text, spatial layout, infographics, multi-panel layouts and UI mockups. Up to 10 reference images. PNG (with transparency) and WebP out.

## Versions on the connector

| Model id | What it is |
|---|---|
| `gpt-image-2` | The guide's model ("GPT Image 2"): exact text, phone and UI screens, layouts. |
| `gpt-image-2.5-sunburst` | The connector's default for new images and for reference edits ("change X into Y in this image"). Its node also offers `quality` `xhigh` and `max`. |
| `gpt-image-2.5-flare` | Listed; the guide doesn't say how it differs from Sunburst. |
| `gpt-image-2.6-sunburst`, `gpt-image-2.6-flare` | Also make short looping GIFs (below). |
| `gpt-image-1.5` | The older generation. |

## Parameters (`model_parameters`), `gpt-image-2`

- `aspect_ratio`: `auto`, `1:1`, `4:5`, `5:4`, `3:4`, `4:3`, `2:3`, `3:2`, `1:2`, `2:1`, `9:16`, `16:9` (default), `21:9`, `1:3`, `3:1`
- `resolution`: `1K` (default), `2K`, `4K`
- `quality`: `low`, `medium` (default), `high`. A quality word never goes in `resolution`.
- `custom_width` and `custom_height`: pixels, 64–3840 per edge, ratio at most 3:1. Set both together; they override `aspect_ratio` and `resolution`. Leaving them out keeps a size set earlier; both `null` clears it.
- Input ports: `prompt`, `images` (up to 10 references)

Above 2K is experimental, per OpenAI. For a production size, generate at 2K or less and upscale (`topaz-image-upscale-v2` is on the connector).

## Prompt recipe

```
[background / scene] > [subject] > [key details] > [constraints]
```

- Say what it is for (an ad, a UI mock, an infographic): the model sets its polish by that.
- Brief it like an art director: surfaces, light sources, lens, exact copy, and what must not drift. "Overhead fluorescent light, one tube dimmer than the rest" is information; "stunning, 8K, ultra-detailed" is noise.
- Be concrete about materials, shapes, textures and medium (photo, watercolour, 3D render). Any format works (a paragraph, a list, JSON-like); keep one format within a job.

**Text in the image:**
- Exact copy in quotation marks or ALL CAPS.
- Spell a tricky name letter by letter.
- Font style, weight, colour and placement, stated.
- Add "verbatim — no extra characters, no substitutions" when the words must be exact.
- Several lines: describe the hierarchy line by line.
- 1–5 words per line work best.
- Example: `EXACT TEXT: SUMMER COLLECTION in bold uppercase serif, centered, white on charcoal`

**Edits: three parts.**
```
Change: [exactly what changes]
Preserve: [face, identity, pose, lighting, framing, background, geometry, text, layout]
Constraints: [no extra objects, no redesign, no logo drift, no watermark]
```
Without the preserve list, faces, logos and text drift.

**Several references:** give each input a role, then say what to do with it ("apply the colour palette and texture of [reference] to [product reference]"). The model calls them `Image 1`, `Image 2`: place `image_reference` parts in order, don't type the labels (see the skill's "References inside a prompt").

## Looping GIF (`gpt-image-2.6-sunburst`, `gpt-image-2.6-flare`)

- `output_format`: `"gif"`; works with or without input images (animate a still by wiring it to `images`).
- `frame_count`: 2–6, 8, 9, 12 or 16 (default 9). `frame_duration_ms`: 20–2000, rounded to 10 (default 200). So 9 frames at 200 ms loop every 1.8 s.
- Frames are 512 px on the short side, shaped 1:1, 3:2, 2:3, 16:9 or 9:16 (another ratio takes the nearest). `resolution`, custom sizes and masks are ignored.
- Describe the motion and the loop ("the key fob swings left and right, then returns to rest"). A few large movements read better than many small ones.
- The price follows the sprite sheet's shape, not the frame count: at 16:9, 9 frames is the cheapest.

## Learned here

None yet.
