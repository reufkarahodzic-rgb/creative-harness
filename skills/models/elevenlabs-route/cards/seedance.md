# Seedance (ByteDance), video

Source: `creative_get_model_guide("bytedance-seedance-v2.5")` (the family guide) and `creative_get_model_schema("video-generation", "bytedance-seedance-v2.5")`, read 2026-11-14. `node_type`: `video-generation`. The connector's default video model.

Model ids: `bytedance-seedance-v2.5`, `bytedance-seedance-v2.5-edit`, `bytedance-seedance-v2.5-extend`, `bytedance-seedance-v2.5-flash`, `bytedance-seedance-v2-mini`, `bytedance-seedance-v2`, `bytedance-seedance-v2-fast`, `bytedance-seedance-v1-pro`

The first model to take text, image, video and audio together. Strong on motion realism, character consistency and multi-shot storytelling.

## Versions on the connector

| Model id | What it is |
|---|---|
| `bytedance-seedance-v2.5` | Sharpest realism; up to 30 s; up to 10 image, video and audio references. Up to 4K, but 4K is still rolling out: if a 4K run is refused, use 1080p. Prefer it over 2.0 unless 2.0 is named. |
| `bytedance-seedance-v2.5-edit` | Edits an existing clip: describe the change. Duration follows the source. |
| `bytedance-seedance-v2.5-extend` | Continues from the end of an existing clip: prompt what happens next. |
| `bytedance-seedance-v2.5-flash`, `bytedance-seedance-v2-mini` | Listed in the workspace; the guide doesn't describe them. |
| `bytedance-seedance-v2` | Up to 4K, clips 4–15 s. |
| `bytedance-seedance-v2-fast` | Up to 1080p, clips 4–15 s; same prompting as 2.0. |
| `bytedance-seedance-v1-pro` | The older generation. |

## Parameters (`model_parameters`), `bytedance-seedance-v2.5`

- `aspect_ratio`: `auto`, `21:9`, `16:9` (default), `4:3`, `1:1`, `3:4`, `9:16` (no 4:5)
- `resolution`: `480p`, `720p` (default), `1080p`, `4k` (lower-case k here, unlike Kling's `4K`)
- `duration_secs`: 4–30, default 5
- `generate_audio`: `true` (default), `false`
- Input ports: `prompt`, `start_frame`, `end_frame`, `reference_images`, `reference_videos`, `reference_audios`

## Prompt recipe

```
[shot] + [subject] + [action] + [environment / lighting] + [style]
```

- **Physical contact** (pouring, splashing, a hand on an object) works better here than on most models: describe it concretely.
- **Weather and atmosphere** come out well.
- **Audio to video:** wire an audio track and the model cuts to its beat and lip-syncs to it.
- **Negative phrases work:** "no distortion, no stretching".
- **Seedream to Seedance:** make the reference stills with Seedream (`bytedance-seedream-5.5` and family), then animate them here for the most control.

**From an image (start frame or reference):**
- Describe the motion, not the image ("camera slowly orbits the car"). Re-describing the reference wastes the prompt.
- Hold the look with "maintain exact appearance from reference image" or "consistent character throughout, no deformation or drift".

**Rules:**
- A wired audio reference needs `generate_audio` on. Off, the render comes back silent and the connected track is thrown away.
- One continuous action per clip; a story of several beats drifts.
- With a start and an end frame, write the change between them ("from the covered car to the cover pulled fully away"), not a still description.
- References are cited `@image1`, `@image2`: place an `image_reference` part, don't type the label (see the skill's "References inside a prompt").

## Example (written here to show the recipe, not run yet)

> Slow push-in on a used blue hatchback parked at a European kerb in light rain. A woman in a beige coat opens the driver's door and slides into the seat, raindrops running down the window. Wet cobblestones reflect warm shop lights at dusk. Natural colour, shallow depth of field, no distortion, no stretching.

## Learned here

None yet.
