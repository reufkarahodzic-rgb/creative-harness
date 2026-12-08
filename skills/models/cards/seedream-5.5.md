# Seedream 5.5

Checked: 2026-11-30 · Routes: Magnific `images_generate`, mode `seedream-5-5`; Higgsfield `generate_image`, model `seedream_5_5`; VidLab `vidlab.py run`, id `seedream-5.5` (all untested by us) · Sources: BytePlus ModelArk [Seedream 5.5 tutorial][bp55], [image API][api], [image tutorial][tut] and [4.x prompt guide][pg]; ByteDance [Seed launch blog][seed] (2026-11-09); Higgsfield [launch post][hf]; the three routes' catalogs and free quotes (2026-11-30). Gathered for the painted route, ticket 10: `~/Projects/example-project/.scratch/painted-route/research/10-seedream-decompose.md` and `10-catalog-quotes.md`.

Model ids: `seedream-5-5` (Magnific), `seedream_5_5` (Higgsfield), `seedream-5.5` (VidLab), `dola-seedream-5-5-261028` (BytePlus)

**Tags:**
- **BytePlus**, **Seed** and **Higgsfield** mark linked vendor pages.
- **Route** marks a catalog entry or a free quote from 2026-11-30.
- Anything else says unverified or *inference*. We have made no Seedream 5.5 call yet.

**Name check.** ByteDance's newest image model, released 2026-11-09 [seed]. On Magnific every older Seedream (4, 4.5, 5 Flash, 5 Lite, 5 Pro) is now marked replaced by it (Route). It is not Seedream 5 Pro (`seedream-5-pro.md`, tested on Brand A product scenes). ByteDance says "A Pro version of the Seedream 5.5 series will follow" [seed].

## Use it for

- **Painted keyframes, as one of three candidates** (Nano Banana Pro and GPT Image 2.5/2.6 are the others; ticket 03 of the painted route judges them). VidLab pitches it for "cartoons, animation and 3D-animated characters" (Route). Untested on our look.
- **A character or prop born on its own transparent layer**, for 2.5D compositing in code. It makes RGBA from text alone; Seedream 5.0 Pro can't [api]. Seed claims "full and partial transparency" [seed].
- **Small edits that must leave the rest alone** (a blink, a mouth shape, a hand moved). Seed: it can "Preserve unedited regions at the pixel level and eliminate color shifts", over "100 rounds of editing" [seed]. Higgsfield routes to it "an edit of a supplied image that must keep everything untargeted unchanged" (Route).
- **Character sheets.** Higgsfield's routing line names it for these (Route). Seed shows a series made from one set of character references, keeping "defining features and textures" [seed].

## Use something else for

- **Splitting a picture into layers.** The model can do it (`layer_decomposition`, "one base image and up to 99" PNG layers [bp55]), but none of our three routes exposes that field (Route). Use Higgsfield Image Decompose (`higgsfield-image-decompose.md`).
- **4K.** BytePlus offers 1K, 1.5K and 2K only [api], and Higgsfield's own post says "For 4K images, select Seedream 4.5" [hf]. Higgsfield's catalog still lists `4k` (Route). What that returns is unverified.
- **Several images per call.** Not supported on 5.5 [api]. Higgsfield's "1 to 4 images per run" [hf] is probably separate calls (*inference*).
- **Photoreal product stills with real phones:** Seedream 5 Pro is the tested model (`seedream-5-pro.md`).

## Inputs, limits and cost per route

| | Magnific `seedream-5-5` | Higgsfield `seedream_5_5` | VidLab `seedream-5.5` |
|---|---|---|---|
| Resolution | 1k, 1.5k, 2k; custom `width` and `height` up to 16:1 | 1k, 1.5k, 2k (default), 4k (see above) | 1k, 1.5k, 2k |
| Ratios | 1:1, 4:3, 3:4, 16:9, 9:16, 3:2, 2:3, 21:9 | auto plus the same 8 | the same 8 plus 2:1 and 1:2 |
| References | Up to 12 per call on the tool; the model takes 10 [api]. `{type: "image", identifier}` | `medias`, role `image_references`, up to 10 | `images`, up to 10 |
| Transparency | `extraSettings: {transparentBackground: true}` (its only extra setting) | `background`: auto (default), transparent, opaque; "Output is always PNG" | No field listed |
| Cost, 9:16 | 1k **25**, 1.5k **25**, 2k **40** credits, **plus 10 per reference** (2k with 3 references: 70). Transparency adds nothing | 1k **1**, 2k **1.5**, 4k transparent **2.5** credits. References weren't quoted: the quote needs uploaded media ids | 1k or 1.5k **$0.0192**, 2k **$0.0336**, plus **$0.0077 per input picture** (2k with 3: $0.0567) |

All prices are Route, 2026-11-30.

**What BytePlus says about the model:**
- **Pixel sizes at 9:16:** 1K 800×1424, 1.5K 1152×2048, 2K 1584×2816 [api]. The doc says sizes are "not limited to the standard values", so check the first file. *Inference:* 1.5k already clears a 1080×1920 delivery, and on Magnific it costs the same 25 as 1k. Medium is the house rule; 1.5k is this model's cheapest size at delivery height.
- **Input images:** jpeg, png, webp, bmp, tiff, gif, heic or heif, up to 30 MB, up to 6000×6000 [api].
- **Prompt length:** "no more than 300 Chinese characters or 600 English words" [api].
- **Visible watermark.** The vendor's API stamps "AI generated" in the lower-right corner unless `watermark` is false [api]. Whether Magnific, Higgsfield or VidLab pass that default on is unverified. Our rule is no label on the picture (decision 0001). Look at the corner of the first output before using any frame.
- **Editing input:** "we recommend using an image without an alpha channel (an RGB image) as the input" and "setting `background` to `opaque` while editing" [bp55].
- **No 5.x prompt guide exists.** The newest is for 4.0–4.5 [pg].

## Prompt shape

1. **The scene in plain sentences:** "subject + action + environment" [tut], then style, colour, light and framing words when the look matters [pg]. Keep it "concise and precise" rather than "stacking ornate and complex vocabulary" [pg].
2. **The ratio and purpose in words** as well as in the route's ratio field: the vendor's API sets the ratio from the prompt [tut].
3. **References by number,** each with its job: "Replace the clothing in image 1 with the outfit from image 2" [tut]; "clearly specify what to reference or edit from each image" [pg]. On Magnific write `@img1`, `@img2` in send order (models skill rule, tested on other models). On Higgsfield and VidLab the form is unverified; the vendor's own examples say "image 1".
4. **For a transparent layer:** set the route's transparency switch and describe the empty background in the prompt (text-to-RGBA: "describe the transparent background in the prompt" [bp55]).
5. **Any words in the picture go in double quotes** [pg]. We keep pictures free of text.

**Edits:** use the last output as the input and "state clearly what to change and preserve" [bp55]. The vendor's own keep clause reads: "Preserve the identity, facial features, gaze, hairstyle, pearl earrings." [bp55] Name the character's marks the same way (face, beard, crown, robe). The model list marks 5.5 for point and box editing with tags like `<bbox>x1 y1 x2 y2</bbox>`, coordinates 0–999 [bp55]; whether the tags survive our routes is unverified.

## How to iterate

- One change per round, with a keep list. Seed's claim of stable edits "across 100 rounds" [seed] is untested by us.
- For a layer that will be composited, generate it on an opaque plain background first only if the transparent take fringes; then cut it with the background remover (`background-remover.md`).
- On Magnific each reference costs 10 credits. Send only the references the shot needs (the character sheet and one style frame).

## What we learned

- 2026-11-30, painted route ticket 10 (card written, no call yet): at 2k on Magnific it is the cheapest of the three painted-look candidates with no references (40 credits against GPT Image 2.5's 65 and Nano Banana Pro's 75), but each reference adds 10. On Higgsfield (1.5) and VidLab ($0.0336), GPT Image 2.5 at medium 2k is cheaper. Check the vendor's visible watermark and the Higgsfield 4k tier first.

[bp55]: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/seedream-5-5
[api]: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/image-generation-api
[tut]: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/image-generation-tutorial.md
[pg]: https://ai.byteplus.com/ark/region:ap-southeast-1/docs/seedream-4-0-5-0-prompt-guide.md
[seed]: https://seed.bytedance.com/en/blog/more-realistic-images-more-stable-editing-across-100-rounds-introducing-seedream-5-5
[hf]: https://higgsfield.ai/blog/seedream-5-5-higgsfield
