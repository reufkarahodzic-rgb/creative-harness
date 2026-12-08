# Higgsfield Image Decompose

Checked: 2026-11-30 · Routes: Higgsfield `generate_image`, model `image_decompose` (untested by us) · Sources: Higgsfield's catalog (`models_explore get image_decompose`) and `estimate_image_cost` (2026-11-30); Higgsfield's [Layers page][layers], [Layers help article][help] and [photo-editing blog][edit]; BytePlus [image API][api] for the Seedream layer feature. Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-seedream-decompose.md` and `10-catalog-quotes.md`.

Model ids: `image_decompose` (Higgsfield)

**Tags:**
- **Higgsfield** and **BytePlus** mark linked vendor pages.
- **Route** marks the catalog entry or a free quote from 2026-11-30.
- Anything else says unverified or *inference*.

**What it is.** A Higgsfield tool that splits one image into layers. The catalog names no provider and gives no description (Route).
- No Higgsfield source ties it to a model. Higgsfield's web **Layers** editor says it is "powered by Seedream 5.0" [layers], but that tool has Standard and Fast modes and a layer count [help]. This one has `granular` and `standard` modes and no count (Route), so they may not share a backend.
- Seedream 5.5 has its own layer feature ("one base image and up to 99" PNG layers [api]). Nothing says this tool uses it.

## Use it for

- **Cutting a painted keyframe into layers for a parallax camera in code**, at the lowest price on our routes: 2 credits a picture. A depth map is 5 on Magnific, a SAM mask 35 (Route).

## Use something else for

- **One clean cut-out of the main character:** the background remover returns exactly that (`background-remover.md`, 1 credit on Higgsfield).
- **One named part** (an arm, one of two courtiers): a SAM 3.1 mask (`sam-3.1.md`).
- **Ordering planes by distance:** a depth map (`depth-anything-3.md`). Decompose names no depth order (unverified).

## Inputs, limits and cost per route

| | Higgsfield `image_decompose` |
|---|---|
| Input | Exactly one image: `medias: [{role: "image_references", value: <media_id or job_id>}]`, "The image to decompose. Exactly one image is required." (Route). Upload formats on Higgsfield: png, jpg/jpeg, webp, gif ([media-inputs][media]). The web Layers tool takes "images up to 4K resolution" [layers]; for this tool, unverified |
| Settings | `mode`: `granular` (default), "split into many fine-grained layers", or `standard`, "fewer, coarser layers"; `folder_id` (Route). No resolution, layer-count, prompt or format field |
| Output | Unverified: how many layers, whether they are PNG with alpha, cropped to their content or kept in place on the full canvas, and whether the hole behind a lifted layer is painted in. The web editor exports both "Cropped layers" and "Positioned Layers" zips, with a "Base" layer holding the original image [help] |
| Cost | **2 credits** in either mode (Route, 2026-11-30). The web editor's prices (12–48 credits [help] [edit]) are for that tool, not this one |

## How to call it

1. Upload the keyframe (`media_upload`, PUT, `media_confirm`), or pass the `job_id` of a Higgsfield generation.
2. Quote: `estimate_image_cost` with `{model: "image_decompose", mode: "standard", medias: [...]}`. Then generate with the quote's `quote_ref`.
3. `jobs_wait`, then download every output, not just the first.
4. Record under "What we learned": the number of layers, their pixel size, alpha or not, cropped or positioned, and whether the base has holes.

Start with `standard`. A painted still has soft shapes, and fewer, larger layers are easier to place in depth (*inference*). Try `granular` only if a character comes out merged with the set.

## How to iterate

- If the base plate has holes where a character was lifted, fill them with an edit of the base: Seedream 5.5 (`seedream-5.5.md`) or a masked Nano Banana inpaint (`nano-banana-2.1.md`). Keep the original keyframe as the guide.
- If a character is split across several layers, merge them in code before animating.

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): 2 credits a split, engine unknown, output form unknown. Ticket 05's first call settles what comes back.

[layers]: https://higgsfield.ai/higgsfield-layers
[help]: https://higgsfield.ai/enterprise-help-center/platform/layers-image-editing
[edit]: https://higgsfield.ai/blog/edit-photos-with-ai-higgsfield
[media]: https://github.com/higgsfield-ai/skills/blob/main/higgsfield-generate/references/media-inputs.md
[api]: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/image-generation-api
