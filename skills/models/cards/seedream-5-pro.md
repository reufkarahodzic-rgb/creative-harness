# Seedream 5 Pro

Checked: 2026-11-02 · Route: Magnific `images_generate`, mode `seedream-5-pro`. · Sources: our Brand A email tests of 2026-11-02 (two email-set prompt files in a job folder); the team's image rules in the email handoff's design-system notes and its imagery prompt file.

Model ids: `seedream-5-pro` (Magnific)

Tags: **Tested** our runs on 2026-11-02, **Route** a dated quote. Anything else says unverified.

## Use it for

- Brand A email heroes: one premium product still life or scene with real phones in it, built around the email's headline. Tested: 9 images on 2026-11-02 (a safe, a satin reveal, a counter, a box of six phones, a queue, falling tags). The user called the first one "much closer" to the quality wanted than heroes drawn in code.
- The team's rule puts Higgsfield GPT Image 2.5 first and this model second; on 2026-11-02 the Higgsfield balance was 0, which counts as not reachable.

## Use something else for

- Text in the image: keep every word live in the email's HTML.
- People and hands: banned in Brand A emails (AI-made people), even without faces.

## Inputs, limits and cost

| | Magnific `seedream-5-pro` |
|---|---|
| Resolution | 2k (Tested) |
| Aspect ratios | 3:4 gives 1728 × 2304, best for a centred hero; 4:3 and 16:9 work for wide subjects. 4:5 isn't supported and snaps to 3:4 (Tested) |
| References | The product cut-out of each product in the picture, one cropped view each, plus the DS plate `hero-plate-ds.jpg` for the colour world; uploaded with `creations_request_upload` → PUT → `creations_finalize_upload` (Tested) |
| Cost | 100 credits an image, exact, with 2 or 3 references (Route 2026-11-02, `simulate_cost`) |
| Quote | `simulate_cost` needs `mode`, `aspectRatio`, `resolution` and the references (or `pendingImageReferenceCount`). With a `model` field instead it silently prices auto mode ("65, variable") (Tested) |

The Magnific account is shared: the balance moves with other people's work, so the per-call cost is the spend.

## Prompt shape

1. The kind of picture: "Premium minimal product still life photograph" or "Realistic editorial photograph", vertical 3:4.
2. One subject: where it sits, how much of the width it fills (ask for about 80 % from the start), camera height, angle and lens.
3. Moving parts, side by side: what's on the outside and what's on the inside.
4. Materials and light, with the brand colours as hex. Keep the light on the phone neutral white.
5. Each phone: "the blue iPhone 13 from the reference image, seen from the back:" plus its camera layout, "exact same colour, proportions and flat edges as the reference", and "Only one phone" (or the exact number).
6. Calm empty space where the headline goes, usually the upper third.
7. Close: "Photorealistic, crisp detail, real physics, soft contact shadows. No people, no hands, no text, no numbers, no letters, no logos, no neon, no glass, no grain, no light streaks."

## How to iterate

A second take uses the first image as the scene reference: "Same scene as the first reference image … Change only these things: 1) … 2) …", with the phone's cut-out as the next reference. If a phone is still wrong, generate the scene empty and place the real cut-out in HTML with a contact shadow. A wrong phone never goes into an email.

## What we learned

2026-11-02, Brand A emails:
- The phones came out as the right model and colour whenever the cut-out was a reference, including six iPhone 13 colours in one box on the second take.
- A safe came back with its dial painted on the inside of the open door. Say what each side of a moving part shows.
- Green glow tinted the blue phone teal and dull. Keep the phone's own light white.
- In a wide scene (a queue) "the phone fills a third of the height" was ignored; it came back at about a tenth. Move the camera close or plan a tight crop.
- First take of six phones in a row: squashed, almost square. Second take, after naming the proportions: right.
- First take of an empty queue: posts in a ring round the pedestal, read as a roped-off exhibit. Say "a straight lane".
