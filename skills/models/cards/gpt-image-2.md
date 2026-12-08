# GPT Image 2

Checked: 2026-11-04 (lessons to 2026-11-23) · Routes: Magnific `images_generate`, mode `gpt-2` (catalog name "GPT 2"); VidLab `vidlab.py run`, id `gpt-image-2` (untested by us) · Sources: OpenAI [model page][model], [image guide][guide] and [prompting guide][prompting] (written for 2.5; OpenAI says its techniques are shared); Magnific API docs for [GPT Image 2][mag]; our Brand B example banner runs.

Model ids: `gpt-2` (Magnific), `gpt-image-2` (VidLab, OpenAI), `gpt-image-2-2026-04-21` (OpenAI snapshot)

Tags: **OpenAI** and **Magnific** mark linked vendor docs, **Tested** our Brand B example banner runs on 2026-10-28, **Route** a dated catalog entry or `simulate_cost` quote. Anything else says unverified.

**Name check.** `gpt-2` is OpenAI's GPT Image 2 (`gpt-image-2`, snapshot `gpt-image-2-2026-04-21`) [model], not the 2019 GPT-2 text model. Route 2026-11-04: the catalog calls it "GPT 2", with GPT Image 2's three quality tiers. Magnific builds its GPT Image 2 endpoint on OpenAI's model [mag], but no Freepik doc names the `gpt-2` slug. The newer GPT Image 2.5 is on Magnific as `gpt-2-mini` (see `gpt-image-2.5.md`). OpenAI points new work to 2.5 [guide] and deprecated `gpt-image-2` on 2026-11-10, with shutdown on 2027-02-10 and GPT Image 2.6 as the replacement ([deprecations][dep], read 2026-11-30).

## Use it for

- Our use: Brand B homepage banner plates, the mascot and a real product in one soft 3D vinyl-toy scene, text-free.
- OpenAI: generation and editing, with flexible sizes and high-fidelity image inputs [model].

## Use something else for

- **Several cables wired to several devices.** Tested: six fails in a row. OpenAI lists precise placement in layout-sensitive scenes as a limit [guide]. Magnific claims better adherence to counts and spatial relationships than diffusion models [mag]; our runs contradict that. OpenAI suggests GPT Image 2.5 Sunburst where GPT Image 2 falls short [prompting] (untested by us).
- **Pixel-identical regions.** OpenAI: repeated edits can change kept details, so composite locally [prompting].

## Inputs, limits and cost per route

Magnific `images_generate`, mode `gpt-2`:

| | |
|---|---|
| Size | Tested: one image per size at its exact ratio, with custom `width` and `height`, so nothing is cropped: WEB 3072×1040, MOBILE 2048×1485. Route 2026-11-04: custom sizes up to 8:1 |
| Quality | Route 2026-11-04: `low`, `medium`, `high` |
| References | Tested: local uploads go in as `{type: "image"}`, in prompt order. `character` and `product` are only for Magnific library assets, as the tool schema also says. Route 2026-11-04: up to 12 per call |
| Cost | Route 2026-11-04: 410 credits per image at high and 125 at medium, for both plates. References don't change the quote |
| Retouch | Tested: a precise `images_retouch` on a WEB plate billed about 150 against a 75 quote. Route 2026-11-04: that quote is "estimated" and scales with the source's resolution |

Spend gate (Tested): quote the maximum, with one retry per plate. Both plates at high: 4 × 410 = 1,640 credits, plus about 150 per retouch.

OpenAI's API limits [guide]: edges in multiples of 16, at most 3840 px, ratio up to 3:1, 655,360 to 8,294,400 pixels. Image inputs always run at high fidelity. The WEB plate (2.95:1) fits. 1485 is not a multiple of 16, so Magnific must resize, crop or expand to deliver 2048×1485 (unverified which).

VidLab (`vidlab.py run`, id `gpt-image-2`; from `vidlab.py model gpt-image-2`, 2026-11-24; untested by us): `resolution` 1k, 2k or 4k and a fixed ratio (1:1, 16:9, 9:16, 4:3, 3:4, 3:2, 2:3), with no custom size and no quality setting, so a 3:1 plate needs a crop; `images` up to 16; `n` 1–4. $0.03 an image at any resolution.

## Prompt shape

1. **References.** Tested: the mascot first, the product second, in prompt order. OpenAI: number each input and give it a role [prompting].
2. **Product.** Tested: it must match its photos and stay big enough to sell (see What we learned).
3. **Text.** Tested: extra text is a reject. OpenAI: text placement and clarity can still fail [guide]. Check printed text against the photos.
4. **Cables.** Tested: hide the device plugs. Stand the devices on a shelf and let each cable slip behind them. Turn the port face sideways into the room; a port face aimed at the camera almost always fails.

## How to iterate

- **Retry.** Tested: pass the failed plate plus the product photo and say "keep everything the same, change only …". OpenAI gives the same pattern [prompting].
- **MOBILE plate.** Tested: build it locally from the approved WEB plate (banner-maker step 9). A recompose keeps the WEB framing and redraws cables.
- **Stray strands.** Tested: paint them out locally. `images_retouch` was hit and miss at 150 credits a try.
- **Wide banner from a portrait render.** Tested: a plain studio backdrop and glossy floor extend locally without seams (Brand B index set, 13 banners). A snow floor with props did not: patch copies made blocks, sampled colour picked up the pine and sky as grey or green bands, and protection masks left halos, which took five local rounds to fix. When the ground carries texture or props, generate at the banner's own shape instead.
- **Reject a plate when** (Tested): the product differs from its photos (shape, ports, misspelled printed text); the character looks different; the subjects are out of scale; extra text appears; hands have the wrong fingers; the product is too small to sell.

## What we learned

- 2026-10-28, Brand B example banners (example 4-port charger): six cable fails. Cables came out of the charger's bottom, second cables ended in the air, and plugs touched the side while the ports stayed empty. The fixes are under Prompt shape and How to iterate.
- 2026-10-28, Brand B example banners: GPT 2 makes the "wow" element bigger than the product.
- 2026-11-19, Brand B December banners (Magnific, medium): the zone percentages in the prompt were ignored on 5 of 5 WEB plates; the mascot and the product landed in the text band. A revise with the failed plate as the first reference plus a colour layout guide moved the far figure on 4 of 5 and left the near product where it was. Mobile recomposes kept the WEB framing in 3 of 5. Local moves (Apple Vision cut-out, move, rebuild the background) fixed every case for free.
- 2026-11-19, same job: Magnific renders `gpt-2` at 1728×576 for 3072×1040 and at 1024×768 for 2048×1485, then upscales (creation metadata), so MOBILE-2K is slightly soft at 100 %. Small printed text (a watch face's "7394 steps", a "CUKTECH" print) came back garbled; pasting the real print from the shop photo fixed it.
- 2026-11-19, same job: a night scene turned a grey power bank navy. Compare the product's measured colour with its shop photo before delivery.
- 2026-12-01, Brand A December banners (Magnific, medium, @img1 gallery photo): placement ignored on 12 of 12 plates. On 3072×1040 the hero's centre landed at 26–36 % of the width whatever the wording ("left third", percentages, "right two thirds empty"); on 2048×1984 the product row came mid-frame. Size in words held on 2 of 3 later takes. Product fidelity held on 12 of 12 (lens layouts, case, colour within a few degrees once "not gold" was named). Fit the plate locally with `banner-maker/scripts/fit-plate.py` instead of a paid recompose. Live quote 125 at 2048×1984 too.
- 2026-11-19, Brand A Owner UGC (medium): a 9:16 take cut to 4:5 lost the mistletoe hanging at the top. For one photo in both formats, generate 3:4 at 1536×2048 (also 125 credits) and cut 9:16 as the middle 1152 px columns and 4:5 as the middle 1920 rows; with "leave plain room around them on the left and right" in the prompt, 10 of 10 kept box and phone inside the 9:16 cut.
- 2026-11-19, same job: with the real box photo as reference, the label's big text (an English claim, "Tested at 56 points") came back right in 13 of 13 takes, but the label's small print was invented in 6 of 10 ("16/256 GB", "15 Pro" on a 16 Pro, "42 units"). OCR every take and blur the strings that aren't on the real label: `jobs/brand-a-example-ugc-2026-11-19/tools/` in example project (`ocr`, Apple Vision; `soften_small_print.py`, run until it reports nothing).
- 2026-11-19, same job: a STYLE block for a native iPhone photo (main camera, deep depth of field, Smart HDR, tungsten white balance, grain, 3° tilt, lived-in flat) gave readable rooms and real clutter in 10 of 10; "shot with the iPhone flash on" gave no visible flash in 2 of 2.
- 2026-11-23, Brand B winter banners (medium): with an approved render as image 3 and "keep image 3 exactly, add only the props", setting and light held, but the camera moved closer (phones about 15 % bigger) in 2 of 2 takes, and 1 of 6 prop takes cut the pine sprig at the frame edge. Check each take's subject box (Apple Vision mask) and reject a take whose props touch the frame.
- 2026-10-23/29, Brand A BF golden ticket (Magnific): an edit re-rolled the background and moved the object, so cut out only the changed object and paste it onto the original. `transparentBackground` with references attached is refused (400/422): generate on plain grey and cut out.
- 2026-11-03, Brand A BF plates (Magnific): swapping a product into a finished plate with `gpt-2` medium and [plate, product] reflowed the layout (a sticker moved 53 px up); `ideogram-4-5` with `preciseEdit: true` (80 credits) kept panel, sticker and logo in place. Use the precise edit first when the layout must not move.
- 2026-11-28, a first client statics (ElevenLabs connector, 2K medium, 2,804 credits for 8 takes): all 8 car takes carried badges, grille roundels or script lettering, painted out by hand afterwards. Corrected 2026-11-29 by the user: a car's own badges can be part of why an ad sells (a car maker's roundel on the wheel of a client's best-selling static), so when remixing a winner keep the makes and badges its picture shows, ask for them in the prompt, and check them at full size for a correct shape; paint out only lettering that isn't the car's own (dealer signs, stickers) and blank the number plates.
- 2026-11-30, painted route ticket 03 (`example-project/jobs/painted-03-image-model`, Magnific, medium 2k, 125 a take): a reference frame sent alone as @img1 and restyled gave the closest drawn look of the job but copied its person (nose, freckles, teeth) or sky layout in 4 of 9 takes; `@img1` instead of "image 1" changed nothing (OpenAI fixes `gpt-image-2` at high input fidelity, "especially facial features"). What held: our own words-only picture of the shot as @img1 (content, faces, framing) plus the frame as @img2 named "a style sample only" with a take and don't-take list, 2 of 2 clean, look 69-71 %, framing within 2 %. Recipe: `example-project/.scratch/painted-route/skill-notes/keyframes.md`. A `style`-type reference is accepted (one, same price); how it reaches GPT is undocumented.

[model]: https://developers.openai.com/api/docs/models/gpt-image-2
[guide]: https://developers.openai.com/api/docs/guides/image-generation
[prompting]: https://developers.openai.com/api/docs/guides/image-prompting
[dep]: https://developers.openai.com/api/docs/deprecations
[mag]: https://docs.magnific.com/api-reference/text-to-image/gpt-image-2/overview
