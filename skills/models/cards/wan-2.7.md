# Wan 2.7

Checked: 2026-11-04 · Routes: Higgsfield `generate_video`, model `wan2_7`, one start frame plus the dialogue as `audio_references` (not for Brand A Film 3: Magnific only there, the user's rule since 2026-10-26); Magnific `video_generate`, slug `wan-2-7` (untested by us; lists no audio reference) · Sources: Alibaba Cloud Model Studio's [Wan 2.7 image-to-video API](https://www.alibabacloud.com/help/en/model-studio/image-to-video-general-api-reference) (updated 2026-10-27), [video generation overview](https://www.alibabacloud.com/help/en/model-studio/use-video-generation) (2026-11-02) and [Wan prompt guide](https://www.alibabacloud.com/help/en/model-studio/text-to-video-prompt) (2026-10-11), all for Alibaba's own API; our filmkit test on the Brand A cable monster (Brand A Film 3, Higgsfield, 2026-10-23). Linked claims are Alibaba's, route facts are dated, and other rules are ours.

Model ids: `wan2_7` (Higgsfield), `wan-2-7` (Magnific)

## Use it for

Lip-sync on a non-human mouth to our own dialogue recording, on Higgsfield. Alibaba's [API](https://www.alibabacloud.com/help/en/model-studio/image-to-video-general-api-reference) says the audio drives the lip-sync and the timing of actions.

## Use something else for

- **Brand A Film 3:** it is Magnific only, where Wan 3.0 (`wan-3-0`) is the route. Wan 3.0 has no card yet. It costs 100 Magnific credits per second at 720p with audio (quotes 2026-10-26 and 2026-11-04). On 2026-10-26 its catalog entry took a start frame plus an audio reference. On 2026-11-04 it forbids audio references with a start or end frame and wants an image, video, character, product, style or effect reference instead. Check before planning shots.
- **A line typed into the prompt:** Alibaba's [prompt guide](https://www.alibabacloud.com/help/en/model-studio/text-to-video-prompt) says lip-sync to typed words is unreliable. Use the recording.
- **A newer Wan:** both routes list Wan 3.0 (catalogs 2026-11-04). Alibaba's [overview](https://www.alibabacloud.com/help/en/model-studio/use-video-generation) now recommends Wan 3.0 within the Wan series.

## Inputs, limits and cost per route

| | Higgsfield `wan2_7` | Magnific `wan-2-7` |
|---|---|---|
| Frames and references | Start frame, end frame, audio references | Start frame. Optional end frame (needs the start frame). Up to 5 image and 5 video references, 1 character, 1 product, 1 style. No audio reference |
| Length and size | 2-15 s; 720p (default) or 1080p; 16:9, 9:16, 1:1, 4:3, 3:4. Output 30 fps (2026-10-23) | 2-15 s; 720p or 1080p; the same five ratios. Prompt up to 5,000 characters, negative prompt up to 500. Multi-shot up to 5. 52 camera-move presets |
| Cost, 9:16 | 720p: 1.5 credits per second (2026-10-23, not re-checked) | 130 Magnific credits per second at 720p, with or without sound; 200 at 1080p (quotes 2026-11-04) |
| Jobs at once | About 7; above that it returns 429 (2026-10-23) | Unverified |

Inputs from the route catalogs, 2026-11-04.
Alibaba's [API](https://www.alibabacloud.com/help/en/model-studio/image-to-video-general-api-reference), which our routes may not mirror: driving audio is wav or mp3, 2-30 s, up to 15 MB. Audio longer than the clip is cut; shorter audio leaves the rest silent. Without audio, the model adds its own music or effects. Frames are 240-8000 px, up to 20 MB. The output follows the first frame's aspect ratio, but not exactly, with sides in multiples of 16. `prompt_extend`, on by default, rewrites short prompts. The [overview](https://www.alibabacloud.com/help/en/model-studio/use-video-generation) gives 30 fps MP4.

## Prompt shape

- The image sets subject, scene and style, so the prompt covers motion and camera ([prompt guide](https://www.alibabacloud.com/help/en/model-studio/text-to-video-prompt)). "Quickly" or "slowly" sets the motion's speed and strength (same guide).
- Camera: "camera pushes in" or "camera moves left"; "fixed camera" holds it still (same guide).
- "Generate single shot." asks for one shot. Multi-shot prompts give each shot a number and a timestamp, as in `Shot 1 [0-3 s]`. "No dialogue." and "No background music." switch those off (same guide).
- Talking shot: one start frame, no end frame, a camera move (push-in or drift) and body acting (bobbing, gesturing, leaning in).
- Never write "tabletop". On close-ups, write "the camera stays this close the whole time".

## How to iterate

- Two takes per shot. Keep at most about 7 jobs running, and resubmit a failed one when a slot frees.
- Make the clip as long as the line: Alibaba's [API](https://www.alibabacloud.com/help/en/model-studio/image-to-video-general-api-reference) cuts audio that runs past the clip.
- A static take: drop the end frame, then add a camera move and body acting.

## What we learned

- 2026-10-23, Brand A Film 3 (cable monster, Higgsfield): `wan2_7` with the shot's own dialogue as `audio_references` and one start frame lip-synced a non-human mouth. The mouth followed syllables and pauses and opened dark red inside. The body and camera moved, and it stayed on-model.
- 2026-10-23, Brand A Film 3: on the same mouth, Seedance audio references gave a flapping mouth and a static body. Lipsync 2.0, Veed Sync and LatentSync found no human face and returned the clip unchanged. OmniHuman was lively but added human teeth.
- 2026-10-23, Brand A Film 3: a locked camera plus nearly identical start and end frames gave static clips.
- 2026-10-23, Brand A Film 3: with "tabletop" in the prompt, Wan pulled back and showed a wooden table.
- 2026-10-23, Brand A Film 3: Wan on Higgsfield ran about 7 jobs at once and returned 429 above that.
