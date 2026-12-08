# Depth Anything 3

Checked: 2026-11-30 · Routes: Magnific `images_depth_map` (untested by us) · Sources: ByteDance Seed [README][readme], [API doc][api], [paper][paper] and [Hugging Face cards][hf]; Magnific's MCP tool text and `simulate_cost` (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-depth-segment.md` and `10-catalog-quotes.md`.

Model ids: `images_depth_map` (Magnific tool name; the call sends no model field, so the money gate lets it through once the calling agent has opened any card. Open this one.)

**Tags:**
- **Seed** marks ByteDance Seed's own pages (linked).
- **Route** marks Magnific's tool text or a free quote, both from 2026-11-30.
- Anything else says unverified or *inference*.

## Use it for

- **A depth map of one painted keyframe**, to sort it into near, middle and far planes for a parallax camera built in code. Magnific: "near is bright, far is dark", "Useful as a control image or for parallax/3D effects" (Route).
- **The cheapest still depth on our routes**: 5 credits (Route). Higgsfield has no depth tool for stills, only `depth_anything_video` for clips.

## Use something else for

- **Clean edges around a character.** The model works at about 504 px on the long side (Seed), so its edges will be soft at 1080×1920 (*inference*). Cut characters out with a mask (`sam-3.1.md`), the background remover (`background-remover.md`) or Image Decompose (`higgsfield-image-decompose.md`), and use depth only to order the planes.
- **Real distances.** Most variants give relative depth: "scale–shift-invariant" (Seed). Magnific doesn't say which variant it runs.
- **Depth of a moving clip.** Higgsfield `depth_anything_video` (VDA-Large, 7.5 credits per 150 frames) or Magnific's video depth-map tool (325 credits per 5 s). Neither has a card yet.

## Inputs, limits and cost per route

| | Magnific `images_depth_map` |
|---|---|
| Input | `creationIdentifier` of an image creation. Upload a local file first (`creations_upload_image`, or `creations_request_upload` → PUT → `creations_finalize_upload`) (Route) |
| Settings | `colormap`: grayscale (default), inferno, viridis, turbo; the colours "tint it for viewing", so code takes grayscale. `maxSize`: "Cap the longest side (256..4096) before estimating. Default: the model decides" (Route) |
| Output | A depth image, near bright. Pixel size, file type and bit depth are unverified: Magnific has no public API page for this tool (`docs.magnific.com/llms.txt` lists none). The result comes back as a new creation, to download like any other (Route) |
| Cost | **5 credits**, exact, at default size and at `maxSize` 4096 (Route, 2026-11-30) |

**What Seed says about the model:**
- **Variants.** Giant, Large, Base and Small give relative depth. Mono-Large gives relative depth plus a sky mask. Metric-Large and the Nested Giant model give depth in metres. Seed names no default variant [readme].
- **Prefer -1.1.** "Models with the `-1.1` suffix are retrained after fixing a training bug" [readme].
- **Working size.** Images are resized so the long side is 504 px by default. The depth comes back at that processed size, as float32. Seed's example: "Input: 1200×1600 → Output: 378×504" [api]. Whether Magnific scales it back up is unverified.
- **Named limits.** Only general ones: "may have limitations on certain domain-specific images" and "Performance may vary depending on image quality, lighting conditions, and scene complexity" [hf]. No Seed source covers painted, cartoon, thin, reflective or transparent subjects, or parallax.
- **Licence.** Weights are CC BY-NC 4.0 for Giant, Large and Nested, and Apache 2.0 for Base, Small, Metric and Mono [readme]. We use it through Magnific's service, so Magnific's terms apply.

## How to call it

1. Upload the approved keyframe at its full size.
2. Call with `colormap` grayscale and no `maxSize`.
3. Download it and record its pixel size, mode (8- or 16-bit) and file type under "What we learned". The first call answers what Magnific doesn't document.
4. In code, cut the map into 3–5 planes with thresholds. Take each character's edge from a mask, never from the depth map.

## How to iterate

- One call per keyframe. A second call with `maxSize` set to the source's long side costs the same 5 credits; try it only if the planes come out too coarse. Whether it changes anything is unverified: the cap acts "before estimating".
- If a plane boundary cuts through a character, fix it with a mask, not another depth call.

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): Magnific runs an unnamed Depth Anything 3 variant at 5 credits. Its output size, bit depth and behaviour on a painted still are all unknown until ticket 05's first call.

[readme]: https://github.com/ByteDance-Seed/Depth-Anything-3
[api]: https://github.com/ByteDance-Seed/Depth-Anything-3/blob/main/docs/API.md
[paper]: https://arxiv.org/abs/2511.10647
[hf]: https://huggingface.co/depth-anything/DA3MONO-LARGE
