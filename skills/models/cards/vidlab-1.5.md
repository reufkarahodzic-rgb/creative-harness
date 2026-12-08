# VidLab 1.5

Checked: 2026-11-24 · Routes: VidLab `vidlab.py run`, id `vidlab-video-flash` · Sources: the model's [API entry][api] and VidLab's [model list][list] and [input fields][fields]. VidLab doesn't name the model or provider underneath, or the output resolution. Untested by us.

Model ids: `vidlab-video-flash` (VidLab)

## Use it for

Cheap first tests of a video idea: one 10 s clip from a prompt or a start frame, and Talking Video, where a presenter speaks a short script, in the model's own voice or in the voice of a reference recording. At $0.20 a clip it costs about a tenth of a Seedance 2.5 clip at 720p.

## Use something else for

- **Final talking shots, until it has beaten Kling 3.0 in a test.** Kling 3.0 is our tested choice for a model speaking its line (the table in `SKILL.md`).
- Any length but 10 s, any ratio but 9:16 or 16:9, end frames, or more than one image.
- Slovenian lines are untested: the docs' accent examples are American, British, Canadian and Western.

## Inputs, limits and cost per route

| Field | What to send [list] [fields] |
|---|---|
| `prompt` | The scene, up to 2,000 characters. Text to video and image to video |
| `images` | One start frame: JPEG, PNG or WEBP, up to 20 MB, fitted to the ratio |
| `text` | Talking Video: the exact script, up to 400 characters and 10 s of speech (about 25 words). Longer is refused before anything is held. Sent instead of `prompt` |
| `audio` | Talking Video: the voice reference, any audio or video file with sound up to 200 MB. Left out, the model's own voice |
| `accent` | Optional accent hint, up to 80 characters |
| `aspect_ratio` | `9:16` (default) or `16:9` |

Cost: $0.02/s, always 10 s, so $0.20 a clip. A backup route may finish it for up to $0.288, which is the hold `vidlab.py run` caps the call at (estimate, 2026-11-24). Budget it at $0.29 a call.

## Prompt shape

Only the vendor's so far: the scene in plain words, or `text` for Talking Video. Write ours here after the first test.

## How to iterate

Two takes per shot, as for every model. A failed or blocked generation is free, and `vidlab.py run` gives its budget call back.

## What we learned

[api]: https://vidlab.ai/v1/models/vidlab-video-flash
[list]: https://vidlab.ai/docs/model-list.md
[fields]: https://vidlab.ai/docs/input-fields.md
