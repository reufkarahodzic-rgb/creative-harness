# Magnific One

Checked: 2026-11-30 · Route: Magnific `images_generate`, mode `magnific-one` (the only model a brand kit runs on) · Sources: Magnific's [overview][ov], [Create Image reference][gen] and [changelog][log]; the connector's catalog (`images_models_list`, `images_models_settings`), the `images_generate` tool schema, its brand-kit guide and `simulate_cost` quotes, all read 2026-11-30.

Model ids: `magnific-one` (Magnific connector and API)

Tags: **Magnific** marks the linked docs, **Route** the connector's catalog, schema, guide or a `simulate_cost` quote of 2026-11-30. Nothing here is **Tested** yet: no run of ours is logged. Anything else says unverified.

## Use it for

- **Images with a Magnific brand kit.** A kit works with no other model: `images_generate` with a `brandKitId` always runs Magnific One, whatever `mode` says (Route: catalog, schema; a quote with the kit and no mode came back `modelSwitched` from auto to `magnific-one`). The kit carries the colours, fonts, logo and bans into every image (Route, guide).
- **Our use:** the Brand A brand-kit statics (`ad-creative-agent`, playbook Job 3, kit "Brand A® by example.com").
- **Magnific:** art-directed images from a short prompt. The model picks composition, style, light and treatment before it renders. Its pitch: key visuals, concept exploration, banners up to 3:1 [ov].

## Use something else for

- **A real product that must match its photos** (Brand A phones from their cut-outs). The API docs treat references as style only: palette, treatment, mood [ov]. The connector also takes `image` and `product` references (Route), but whether they hold a phone's shape is unverified. Seedream 5 Pro and Nano Banana Pro have tested product routes.
- **The official logo and exact small print.** The playbook says it redraws the kit's logo, which can drift (an extra ®); that note's source run isn't recorded, so it's unverified. The Brand A rule is the official vector only, placed by a designer.
- **A literal prompt with your own camera and light.** Magnific asks for intent and decides the look itself [ov]. The catalog tells agents not to add style, light, lens or framing (Route).

## Inputs, limits and cost per route

Magnific connector, `images_generate`, mode `magnific-one`:

| | |
|---|---|
| Aspect ratios | Route: 1:1, 2:1, 3:1, 2:3, 3:2, 3:4, 4:3, 16:9, 9:16, 21:9. No 4:5: the playbook says a 4:5 comes back 3:4 at 1536×2048 (unverified). Custom `width` + `height` up to 8:1 (Route); 1536×1920 with the kit quoted 180, but the schema says sizes past the model's native one are outpainted, and the catalog gives no native size (unverified) |
| Resolution | `1k`, `2k`, `4k` (Route). The connector's default quotes at 2k |
| Quality | `extraSettings.quality`, `medium` or `high` (Route). Unset, the connector quotes medium and the catalog calls 2k medium its default; the API's default is `high` [gen]. Set it on every call |
| Draft | `extraSettings.draft`: 4, 8 or 16 tiles on the connector (Route), 8 or 16 in the API [gen]. Draft takes no kit and no custom size (schema) |
| References | Connector: up to 12, of types `image`, `style`, `character`, `product`, `locations` (Route). API: 1–10 style images [gen]. They don't change the price ([ov]; Route, 3 pending references quoted 180) |
| Count | 1–8 takes of one prompt in one call (schema). Same `seed` and settings repeat a result; take i uses seed + i (schema) |
| Kit options | `channel` (only when the placement is known: a wrong surface applies rules meant elsewhere), `templateSlug`, `logoVariant` (schema). No worker holds the kit tools that list templates and logo marks |
| Time and access | About 74 s per generation; premium plans only; catalog flag `private`, "internal or feature-flagged" (Route) |

Cost (Route, `simulate_cost`, certainty "exact", credits per image, the same at every ratio, with or without the kit or references):

| | medium | high |
|---|---|---|
| 1k | 100 | 325 |
| 2k | 180 | 600 |
| 4k | 250 | 1,000 |

- **The statics' call** (kit, 3:4, `count` 2, no quality set) quoted 360: 180 an image. With `quality: "high"` the same call quoted 1,200.
- **Draft** quoted 250 a call at 4, 8 or 16 tiles. The docs bill a draft once at the medium 2k price [gen], 180 here. Which one the bill follows is unverified, so quote 250.
- **Every quote** came back `payment.coverage: "not_full"`. Check `account_balance` before a make.
- **Spend gate:** medium at 2k unless the user asks for more (models skill). A static's batch is 2 takes, 360; its one revise round of 2 takes is another 360.
- **Always pass `mode: "magnific-one"` with `brandKitId`.** The money gate reads the model from `mode`, and a kit call without it shows the gate no model (ticket #31).

## Prompt shape

1. **With a kit,** the topic and the hard constraints only: the kit owns the colours, fonts and logo (Route, guide).
2. **Every word that must appear, in quotes,** exactly as it should read (playbook).
3. **Intent over camera.** Subject, mood and purpose; the model sets composition and light [ov].
4. **Length.** Up to 2,000 characters [gen].

## How to iterate

- **Draft, then render** the chosen direction in quality mode, Magnific's own advice [ov]. Draft takes no kit, so for branded work it explores unbranded directions only (untested).
- **Brand A statics:** the playbook's Job 3, steps 4–6, holds the checks on each take (the kit's brand check, every letter, the text-free fallback, the logo).
- **The same fault on every take** is fixed in the kit, with a ban its owner adds in Magnific (Route, guide); a prompt change only reaches one call.

## What we learned

- 2026-11-30, card written for ticket #31's Brand A statics: no run of ours yet. The first make adds its dated lines here.

[ov]: https://docs.magnific.com/api-reference/text-to-image/magnific-one/overview
[gen]: https://docs.magnific.com/api-reference/text-to-image/magnific-one/generate
[log]: https://docs.magnific.com/changelog/2026
