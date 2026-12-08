# Nano Banana (Google Gemini), images

Source: `creative_get_model_guide("gemini-3-pro-image")` (the family guide), `creative_get_model_guide("gemini-nano-banana-2.1")`, `creative_get_model_schema("image-generation", "gemini-3-pro-image")` and `creative_get_flow_node_types`, read 2026-11-14. `node_type`: `image-generation`.

Model ids: `gemini-3-pro-image`, `gemini-3.1-flash-image`, `gemini-3.1-flash-lite-image`, `gemini-nano-banana-2.1`, `gemini-2.5-flash-image`

Google's natively multimodal image models: they follow a narrative paragraph far better than tags, and they are strong at editing from references, composing several images into one, and keeping a character the same.

## Versions on the connector

| Name | Model id | What it is |
|---|---|---|
| Nano Banana Pro | `gemini-3-pro-image` | Highest fidelity in the family, best text rendering. The connector's pick for editing an existing image, composing several, or holding a character across shots. |
| Nano Banana 2 | `gemini-3.1-flash-image` | Near-Pro quality at Flash speed. |
| Nano Banana 2 Lite | `gemini-3.1-flash-lite-image` | Listed; the guide doesn't describe it. |
| Nano Banana 2.1 | `gemini-nano-banana-2.1` | Listed; the connector has no guide for it yet (universal guidance only). |
| Nano Banana | `gemini-2.5-flash-image` | The original: fastest and cheapest. |

## Parameters (`model_parameters`), `gemini-3-pro-image`

- `aspect_ratio`: `auto`, `1:1`, `2:3`, `3:2`, `3:4`, `4:3`, `4:5`, `5:4`, `9:16`, `16:9` (default), `21:9`
- `resolution`: `1K` (default), `2K`, `4K`
- No `quality` setting.
- Input ports: `prompt`, `images`

**Aspect-ratio quirks:** the ratio can slip when only the prompt sets it; wire a reference of the right shape if it matters. On edits add "Do not change the input aspect ratio." With several inputs of different shapes, the output takes the last image's ratio.

## Prompt recipe

Open with the action when it helps: generate, edit, transform, restyle, compose, localize. Then cover subject, action or pose, setting, framing, light, camera or lens feel, textures and materials, colour or style, and text treatment if there are words. Say what should be there rather than what shouldn't.

Two patterns; pick per brief:
- Recipe: `[subject] + [action] + [context] + [composition] + [style]`
- Sentence: "A [style] [shot type] of [subject], [action or expression], set in [environment]. The scene is lit by [lighting], creating a [mood] atmosphere. Shot with [camera or lens], emphasising [textures and details]."

**References: say what each one gives.**
> Using the attached references:
> - Reference 1 provides [the exact car body shape and badge]
> - Reference 2 provides [the showroom light and floor]
>
> Create [the new image], preserving [what must match exactly] while [what changes].

**Edits: change and keep.**
> Edit the provided image.
> Change: [exactly what to change]
> Keep: [everything else, named: face, pose, angle, framing, background, light]
> Match the original image seamlessly.

**Compositing:** ask for physical believability: match perspective, scale, light direction, reflections and shadow softness, and keep the rest unchanged.

**Style transfer:** keep the content (layout, positions, shapes, perspective) and change only the rendering.

**Text in the image:** quote the exact words; give each line its font or type style, colour, size, weight and placement; add layout (alignment, spacing) and effects (outline, shadow) when they matter. For another language, ask to localize "while preserving the same hierarchy, colours and emphasis".

**Character consistency:** describe the person once in detail, then refer back to them in later prompts on the same flow.

**Refining:** small follow-ups beat rewrites: "Keep everything else identical, but make the light warmer."

**Avoid:** "make it better"-style asks, keyword spam ("8k, masterpiece"), heavy negative phrasing, references without a stated role, edits without a keep list, text without the exact words in quotes.

## Learned here

None yet.
