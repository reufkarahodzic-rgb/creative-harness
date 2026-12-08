# VidLab UGC Image 1

Checked: 2026-11-24 · Routes: VidLab `vidlab.py run`, id `ugc-image-1` · Sources: the model's [API entry][api] and VidLab's [model list][list]. VidLab doesn't name the model or provider underneath. Untested by us.

Model ids: `ugc-image-1` (VidLab)

## Use it for

Realistic phone-shot photos of UGC people, "the kind of picture a creator would take on a phone" [list], optionally with our product put in from a photo. A candidate for the native iPhone UGC look, to test against GPT Image 2.

## Use something else for

- **Products that must be exact, until a test shows it keeps them.** It writes its own long description from our words, makes a new photo, then puts the person and products into it [list]. Check every take against the real product photo.
- Banner plates and other non-UGC stills: the house choices are in the table in `SKILL.md`.

## Inputs, limits and cost per route

One image a call, $0.09 whichever way [list]:

| Way | What to send |
|---|---|
| From words | `prompt`, up to 2,000 characters, and `aspect_ratio` |
| With your pictures | The same, plus `images` (up to 15) and `extra.image_roles`, one per picture in the same order: `person`, `product` or `reference`. With no roles, every picture is a reference |
| Edit your photo | `images` with the photo first (then up to 15 references), `extra.mode: "edit"`, and `prompt` saying what to change. The rest of the photo is kept |

Ratios: 9:16 (default), 16:9, 1:1, 4:3, 3:4, 2:3, 3:2. Pictures: JPEG, PNG or WEBP up to 20 MB. Finished as a 4K image [list]. `n`, `resolution` and `seed` are refused before anything is held.

## Prompt shape

The vendor's advice: a few plain words for who, where, what they do and the mood [list]. It expands them itself, so a long prompt may fight its own description (unverified).

## How to iterate

Two takes per image, as for every model. A failed or blocked generation is free, and `vidlab.py run` gives its budget call back.

## What we learned

[api]: https://vidlab.ai/v1/models/ugc-image-1
[list]: https://vidlab.ai/docs/model-list.md
