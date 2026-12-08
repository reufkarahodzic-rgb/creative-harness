# SAM 3.1

Checked: 2026-11-30 · Routes: Magnific `images_segment` (untested by us) · Sources: Meta's [SAM 3 paper][paper], [SAM 3 README][readme], [SAM 3.1 release notes][rel], [Meta blog][blog] and [licence][lic]; Magnific's MCP tool text and `simulate_cost` (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-depth-segment.md` and `10-catalog-quotes.md`.

Model ids: `images_segment` (Magnific tool name; the call sends no model field, so the money gate lets it through once the calling agent has opened any card. Open this one.)

**Tags:**
- **Meta** marks Meta's own pages (linked).
- **Route** marks Magnific's tool text or a free quote, both from 2026-11-30.
- Anything else says unverified or *inference*.

## Use it for

- **A black and white mask of one named thing in a keyframe** (the king, the throne, the sea), to cut it into its own layer in code or to mark the area for `images_retouch`. Magnific: "Produces a black/white MASK of one thing in an image with SAM 3.1" and returns "the `maskCreationIdentifier` that `images_retouch` needs" (Route).
- **Picking one part of a picture by words, clicks or a box**, when a full cut-out is the wrong shape (a single arm, a cloak, one of two characters).

## Use something else for

- **The whole subject cut out with alpha:** the background remover is cheaper and returns the cut-out itself (`background-remover.md`: 3 credits on Magnific, 1 on Higgsfield, against 35 here).
- **Every layer of a picture in one call:** Higgsfield Image Decompose, 2 credits (`higgsfield-image-decompose.md`).
- **Masks across a clip:** Higgsfield `sam_3_video`, no card yet.

## Inputs, limits and cost per route

| | Magnific `images_segment` |
|---|---|
| Input | `creationIdentifier` of an image creation; upload local files first (Route) |
| Pick the thing | `prompt` in plain words ("the dog", "the sky"), and/or `points` (up to 64, each `x`, `y` in 0..1 with `label` 1 = part of it, 0 = not) and `boxes` (up to 16, `x_min`, `y_min`, `x_max`, `y_max` in 0..1). The prompt is optional when points or boxes are given (Route) |
| Output | A black and white mask creation, as `maskCreationIdentifier`. "Returns immediately (no wait needed)" (Route). Which colour marks the thing, and the mask's pixel size, are unverified: Magnific has no public API page for this tool |
| Cost | **35 credits**, exact (Route, 2026-11-30) |

**What Meta says about the model:**
- **3.1 is a video change.** SAM 3.1 adds "Object Multiplex", a faster way to track many objects in video, as "a drop-in replacement for SAM 3" [rel] [blog]. Meta names no change for single images, so SAM 3's image behaviour holds.
- **Text finds every match.** A text prompt "returns segmentation masks and unique identities for all matching object instances" [paper]. Magnific promises a mask "of one thing" and doesn't say how it handles several matches (merged, or the best one): unverified.
- **Visual prompts find one.** With points or boxes used SAM 2-style, "a visual prompt yields only a single object instance" [paper]. Boxes can also add to a text prompt as positive or negative examples [paper]. How Magnific combines the two is unverified.
- **Short noun phrases only.** "SAM 3 is not designed for long referring expressions or queries requiring reasoning" and supports at most "one or two attributes" [paper].
- **Named weak spots:** "fine-grained out-of-domain concepts", "boundary ambiguity", and "occlusion and blur that obscure the extent of the object" [paper]. It reaches "75-80% of human performance" on Meta's benchmark [readme]. Meta says nothing for SAM 3 on hair, thin parts or illustrations. Its benchmark covers "art" among other domains, with no score for it [paper].
- **Working size.** The input is "always a fixed square (usually 1008×1008)" [paper]. Mask output size isn't stated.
- **Licence:** the SAM License, "royalty-free" [lic]. We use it through Magnific's service, so Magnific's terms apply.

## How to call it

- **One thing, one of its kind** (the sea, the throne): `prompt` alone, a short noun phrase with at most two attributes ("the old king", "the wooden throne").
- **One of several look-alikes** (one of two courtiers): a box around it, or points with label 1 on it and 0 on its neighbour. Leave the prompt out, since a text prompt asks for every match (Meta; how Magnific handles it is unverified).
- **A part of a figure** (an arm, a crown): points on the part with label 1 and points on the rest of the figure with label 0.

## How to iterate

- Lay the mask over the keyframe at full size and check the edges at hands, hair, crown points and cloak hems.
- To fix it, add points: label 1 on what it missed, 0 on what it took wrongly. Each call costs another 35 credits.
- Soft ink edges and painted gradients have no tested behaviour yet. Record the first results under "What we learned".

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): on Magnific, SAM 3.1 costs 35 credits a mask, against 3 for a full cut-out and 2 for a Higgsfield layer split. Mask colour, mask size and quality on painted ink edges wait for ticket 05's first call.

[paper]: https://arxiv.org/abs/2511.16719
[readme]: https://github.com/facebookresearch/sam3
[rel]: https://github.com/facebookresearch/sam3/blob/main/RELEASE_SAM3p1.md
[blog]: https://ai.meta.com/blog/segment-anything-model-3
[lic]: https://github.com/facebookresearch/sam3/blob/main/LICENSE
