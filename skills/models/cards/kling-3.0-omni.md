# Kling 3.0 Omni

Last checked 2026-11-09.

Model ids: `kling-omni3` (Magnific)

Tags: **Magnific** marks linked vendor docs, **Route** a dated catalog entry or quote, **Tested** our own runs. Anything else is unverified.

**Name check:** on Magnific this is slug `kling-omni3`. It is not `kling-30`, which is plain Kling 3.0 (see kling-3.0.md), and not Kling 4.0 Omni (`kling-40-omni`).

## Use it for
- Multi-shot where each shot must follow its OWN keyframe or reference image.
- Image or video references for style and motion.

## Inputs, limits and cost (Magnific)
| | |
|---|---|
| Reference images | API field `image_urls`. "Reference them as `@Image1`, `@Image2` in your prompt" [mag-omni]. Through the MCP: `references[]` of type `image`, numbered in upload order (Route 2026-11-09). The image count includes the start frame, end frame, character and product refs (catalog) |
| Video reference | `@Video1` [mag-omni], one, 3–10 s, not at 4K |
| Voice | `<<<voice_1>>>` [mag-omni] |
| Start/end frame | start allowed; end needs a start and is prohibited with image refs (catalog 2026-11-09) |
| Multi-shot | `multi_prompt` up to 6 shots, each at least 3 s, total = sum, `shot_type` customize [mag-omni] |
| Length, size | 3–15 s; 720p, 1080p, 4K; 16:9, 9:16, 1:1 (catalog) |
| Cost, 9:16, 720p silent | 70 credits/s: 3 × 3 s with a start frame and 2 image refs = 630, exact (Route 2026-11-09). Sound adds 20/s (catalog) |

## Prompt shape
- **Reference tags (vendor, Kling API docs for 3.0 Omni video, read 2026-11-26):** images as `@image_1`, `@image_2`… (lowercase, underscore, in send order), elements as `@Name`, videos as `@video_1`. Multi-shot in one prompt: `shot n, m, words;` with up to 6 shots, each at least 1 s, durations summing to the total, each shot's words at most 512 characters. Higgsfield's MCP takes the shots as `multi_prompt` items `{prompt, duration}` instead; its own blog also writes `@image_1`. Untested by us on Higgsfield. Source: https://kling.ai/document-api/api/video/3-0-omni/video-omni.md
- Start each shot's prompt with its mention (`@Image1 …`), then describe that frame and ONE move in words too. Kling's camera guide [kling-cam] says the same (one main move per shot) and gives a multi-shot storyboard pattern for Omni: each shot's duration, size, perspective, content and move. Wording for each move: [AI Camera Movements](https://aicameramovements.com/), clips with prompts (third-party, unverified on our routes).
- Never write a brand name in the prompt. The model letters its own logo (Tested on kling-30, 2026-11-09).

## What we learned
- 2026-11-09, Tested (Brand A, 3 x 3 s, start frame + 2 image refs, 630): each shot bound to its own keyframe. @Image1/@Image2 count in send order and the start frame does not count. Only the start-frame shot copies its frame exactly; referenced shots are a redraw guided by the image (same place and people, slightly different pose or crop). Composited marks on referenced frames may be re-lettered, so screen them. No stepped frames, no frozen tail.
- 2026-11-09: on `kling-30` through the MCP, references never reached shots 2+, whether given as custom keys or as @image1. The Magnific Kling 3 API has only first and last frame [mag-v3]. That is why this card exists.

[mag-omni]: https://docs.magnific.com/api-reference/video/kling-v3-omni/overview.md
[mag-v3]: https://docs.magnific.com/api-reference/video/kling-v3/overview.md
[kling-cam]: https://kling.ai/blog/kling-ai-camera-control-video-guide (Kling, 2026-08-13)
