# Background remover (Higgsfield, Magnific)

Checked: 2026-11-30 · Routes: Higgsfield `generate_image`, model `image_background_remover`, or its `remove_background` tool; Magnific `images_remove_background` (all untested by us) · Sources: Higgsfield's catalog and `estimate_image_cost` (2026-11-30), its [background remover page][hf-app], [Layers help article][hf-help] and [photo-editing blog][hf-edit]; Magnific's [remove-background overview][mg] and [endpoint page][mg-api], its MCP tool text and `simulate_cost` (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-seedream-decompose.md`, `10-depth-segment.md` and `10-catalog-quotes.md`.

Model ids: `image_background_remover` (Higgsfield), `images_remove_background` (Magnific tool name; the call sends no model field, nor does Higgsfield's `remove_background` tool, so the money gate lets both through once the calling agent has opened any card. Open this one.)

**Tags:**
- **Higgsfield** and **Magnific** mark linked vendor pages.
- **Route** marks a catalog entry, tool text or free quote from 2026-11-30.
- Anything else says unverified or *inference*.

**What it is.** Two services' one-click cut-out tools. Neither names its engine [hf-app] [mg].

## Use it for

- **The main character of a keyframe on its own transparent layer**, to move it over the set in code.
- **A clean cut-out of an image made on a plain background**, when a model's own transparency fringes.

## Use something else for

- **Two characters, or one part of one:** the tool takes the main subject only. Higgsfield: "The tool selects the main object" [hf-help]. Use a SAM 3.1 mask (`sam-3.1.md`) or Image Decompose (`higgsfield-image-decompose.md`).
- **The set behind the character:** removing the subject leaves a hole in the background plate. Fill it with an edit (`seedream-5.5.md`).

## Inputs, limits and cost per route

| | Higgsfield `image_background_remover` | Magnific `images_remove_background` |
|---|---|---|
| Input | Exactly one image, `medias: [{role: "image_references", value}]`; no settings (Route). Or the `remove_background` tool with `media_id` and `media_type: "image"`: "the matching background remover is selected automatically" (Route) | `creationIdentifier` of an image creation; optional `backgroundColor` `#RRGGBB` puts the cut-out on one solid colour instead (Route). The API takes JPG or PNG "up to 20 MB" [mg-api] |
| Output | "a clean PNG with a transparent background" [hf-app]. Size limit unverified | "Output is always a PNG with transparency", full size "up to 25 megapixels" [mg]. Bit depth not stated |
| Status | Engine unknown | "This API is currently in beta" [mg]; engine unnamed ("advanced segmentation models") |
| Cost | **1 credit** (Route, 2026-11-30) | **3 credits**, exact (Route, 2026-11-30) |

## How to call it

- **Higgsfield:** upload the image or pass a generation's `job_id`, quote with `estimate_image_cost` `{model: "image_background_remover", medias: [...]}`, generate from the `quote_ref`, then `jobs_wait` and download.
- **Magnific:** upload with `creations_upload_image` (or request, PUT, finalize), then call with the `creationIdentifier` and no `backgroundColor`.
- **Check the edge** at full size against the keyframe, at hair, beard, crown points and cloak hems. Higgsfield's page claims "The model traces every strand of hair" [hf-app]; on painted ink lines that is untested.

## How to iterate

- A cut that takes too much or too little: switch to a SAM 3.1 mask with points on the missed parts (35 credits on Magnific).
- A soft or grey fringe: try the other service once before anything dearer.

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): Higgsfield's remover is 1 credit, Magnific's 3. Neither names its engine, and neither has been tried on ink-line edges.

[hf-app]: https://higgsfield.ai/apps/image-background-remover
[hf-help]: https://higgsfield.ai/enterprise-help-center/platform/layers-image-editing
[hf-edit]: https://higgsfield.ai/blog/edit-photos-with-ai-higgsfield
[mg]: https://docs.magnific.com/api-reference/remove-background/overview
[mg-api]: https://docs.magnific.com/api-reference/remove-background/post-beta-remove-background
