# MiniMax H3

Checked: 2026-11-30 · Routes: Magnific `video_generate`, slugs `minimax-video-3_0` (H3), `minimax-video-3_0-max` (H3 Max), `minimax-video-3_0-max-turbo` (H3 Max Turbo), frames in `keyframes.start/end` (all untested by us) · Sources: MiniMax's [H3 launch blog](https://minimax.io/blog/minimax-h3) (2026-07-31), [video generation guide](https://platform.minimax.io/docs/guides/video-generation), [create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create), [models intro](https://platform.minimax.io/docs/guides/models-intro), [pricing](https://platform.minimax.io/docs/pricing/overview), [release notes](https://platform.minimax.io/docs/release-notes/models), [H3 feature highlights](https://platform.minimax.io/docs/guides/video-prompt), [Context-IR API](https://platform.minimax.io/docs/api-reference/video-generation-v2-h3-context-ir), [self-host guide](https://platform.minimax.io/docs/guides/local-deploy-h3), the [Hugging Face model card](https://huggingface.co/MiniMaxAI/MiniMax-H3) and [GitHub README](https://github.com/MiniMax-AI/MiniMax-H3) (MiniMax's own orgs), MiniMax's H3 prompt-writing guides [base-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt) (text and keyframe modes) and [ref-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt) (reference mode), and the [Hailuo AI H3 page](https://hailuoai.video/tools/minimax-h3); Magnific `video_models_list` and `simulate_cost`, 2026-11-30. Linked claims are MiniMax's, route facts are dated, and other rules are ours.

Model ids: `minimax-video-3_0`, `minimax-video-3_0-max`, `minimax-video-3_0-max-turbo` (Magnific slugs; modes `MiniMax-Hailuo-3.0`, `MiniMax-Hailuo-3.0-Max`, `MiniMax-Hailuo-3.0-Max-Turbo`), `MiniMax-H3`, `MiniMax-H3-Max`, `MiniMax-H3-Max-Turbo` (MiniMax's own API, no route of ours)

**Names.** MiniMax calls it "MiniMax H3", API id `MiniMax-H3` ([release notes](https://platform.minimax.io/docs/release-notes/models), [create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)). None of MiniMax's pages read on 2026-11-30 says "Hailuo 3.0" or `MiniMax-Hailuo-3.0`: that is Magnific's mode name, and third-party sites use it too. MiniMax's API lists seven ids: `MiniMax-H3`, `-Highspeed`, `-Lite`, `-Max`, `-Max-Turbo`, `-MG`, `-NC`. Magnific offers only the first, Max and Max Turbo.

**Max and Max Turbo** ([create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create), [pricing](https://platform.minimax.io/docs/pricing/overview)):
- `MiniMax-H3` is "the variant for high-quality video creation".
- `MiniMax-H3-Max` is "the fast generation variant".
- `MiniMax-H3-Max-Turbo` is "a faster, lower-cost version of `MiniMax-H3-Max`".
- Both Max variants: 480P or 768P (no 2K), 5-15 s, and a prompt-expansion setting (`disabled`, `balanced` by default, `quality`).
- The pricing page lists both under "H3 extended models", served by fal. Magnific's catalog has no prompt-expansion field, so we can't switch expansion off there (inference).

## Use it for

Untested by us. It is on the candidate list for painted-route "Animated shots" (ticket 11): a painted keyframe as the start frame, animated so a character stands up, recoils or speaks a line.

MiniMax describes H3 as "an open, general-purpose multimodal video model" that takes text, image, video and audio ([guide](https://platform.minimax.io/docs/guides/video-generation)). It does image-to-video from a first frame, a last frame or both, and outputs video with "native stereo sound" ([blog](https://minimax.io/blog/minimax-h3)). The [model card](https://huggingface.co/MiniMaxAI/MiniMax-H3) claims stable dialogue in 11 languages: Arabic, Chinese, English, French, German, Italian, Japanese, Korean, Portuguese, Russian and Spanish.

## Use something else for

- **Every job in the "Which model for which job" table**, until a test says otherwise. H3 has not beaten anything yet: talking shots and simple walks are Kling 3.0, prop flights and busy action are Seedance 2.5.
- **Slovenian lines spoken by the model:** Slovenian is not one of the 11 stable languages. Other languages are supported "to varying degrees" ([model card](https://huggingface.co/MiniMaxAI/MiniMax-H3)).
- **Lip-sync to our own recording from a start frame:** on Magnific, audio references are not allowed with a start or end frame. They need an image, video or character reference, and a start frame doesn't count. The keyframe can then only be a reference, so the first frame is not locked (route catalog, 2026-11-30; untested).
- **Flat 2D cartoon look, held exactly:** MiniMax gives no 2D or cartoon guidance beyond naming the style. Its examples are mostly live action; the reference-mode example asks for a "realistic photographic style" ([README](https://github.com/MiniMax-AI/MiniMax-H3)). Treat look drift as the first thing to check.

## Inputs, limits and cost per route

| | Magnific `minimax-video-3_0` (H3) | Magnific `minimax-video-3_0-max` (Max) | Magnific `minimax-video-3_0-max-turbo` (Max Turbo) |
|---|---|---|---|
| Frames and references | Start frame. Optional end frame (needs the start frame). Or, without frames, up to 9 image, 9 character, 3 video and 3 audio references. An audio reference needs an image, video or character reference | As H3; references add to the cost | Start and end frame only, no references |
| Length and size | 5-15 s; 2K, 768p or 480p; 21:9, 16:9, 4:3, 1:1, 3:4, 9:16, set from the start frame when there is one. Prompt up to 7,000 characters. Multi-shot up to 6 shots, 1-15 s each, with a camera move per shot. 21 camera-move presets. No sound-effects option | 5-15 s; 768p or 480p; same ratios and prompt. Multi-shot up to 6 shots. No camera presets listed. Sound effects required and always on | As Max |
| Cost, 9:16, 5 s | 768p 460 (92 per second), 480p 375 (75 per second) | 768p 400 (80 per second), 480p 250 (50 per second) | 768p 200 (40 per second), 480p 120 (24 per second) |

Inputs from Magnific's `video_models_list`, 2026-11-30. Costs are Magnific credits, from exact `simulate_cost` quotes on 2026-11-30: the lead's for H3, ours for Max and Max Turbo (no frames or references in the quote).
- **No 720p.** 768p is the nearest to our "run video at 720p" rule.
- **Sound on the H3 slug is unverified.** MiniMax's API makes audio by default (`generate_audio` defaults to `true`, [create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)). Magnific's H3 entry says `supportsSoundEffects: false`, so check the first take for audio.
- **The 21 camera presets** are the same list Magnific gives Hailuo 02 and 2.3. MiniMax's H3 API has no camera field, so how Magnific passes a preset to H3 is unknown (inference).
- **Magnific's own note on Max** (not MiniMax's): "Useful for exploring motion and staging; prefer Seedance for final visual quality."

**MiniMax's own API**, which our route may not mirror ([create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create), [guide](https://platform.minimax.io/docs/guides/video-generation)):
- **Length and size:** `MiniMax-H3` makes 480P, 768P or 2K clips of 4-15 s, whole seconds.
- **Frames:** JPG, PNG, WEBP, HEIC or HEIF, 256-5760 px per side, width-to-height 0.4-2.5, up to 30 MB. With a frame, the ratio follows the image (`adaptive`).
- **Frames or references, not both:** image-to-video and reference mode cannot be mixed in one request.
- **Reference limits:** reference videos and audio are 2-15 s each, 15 s in total, and 12 files at most.
- **A last frame alone: MiniMax's own pages disagree.**
  - Its list of input combinations allows one.
  - The `last_frame` role says it "must be paired with first_frame".
  - Magnific requires the start frame.
- **Frame rate:** 24 fps ([models intro](https://platform.minimax.io/docs/guides/models-intro), [model card](https://huggingface.co/MiniMaxAI/MiniMax-H3)), with 32 kHz stereo audio.
- **The open H3-Base model** ([self-host guide](https://platform.minimax.io/docs/guides/local-deploy-h3)):
  - It renders 768p (16:9 is 1344 × 768).
  - Lengths snap to a 17k + 5 frame grid at 24 fps, so a "5 s" clip may run about 5.2 s (inference).
  - 2K comes from a second regeneration stage.
- **Price in USD per second** ([pricing](https://platform.minimax.io/docs/pricing/overview)):

| Model | 2K | 768P | 480P |
|---|---|---|---|
| H3 | $0.13 | $0.08 | — |
| Max | — | $0.08 | $0.05 |
| Max Turbo, image-to-video | — | $0.04 | $0.025 |

## Prompt shape

These rules are from MiniMax's [base-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/base-en.txt) unless marked otherwise.

That guide writes prompts for the open H3-Base model, in a structured form that MiniMax's Context-IR step normally produces. Context-IR is a hosted step that turns a free prompt into that structured one. MiniMax calls it "critical to the quality of the final output" ([README](https://github.com/MiniMax-AI/MiniMax-H3)). Its [API page](https://platform.minimax.io/docs/api-reference/video-generation-v2-h3-context-ir) does not say whether normal generation runs it for you.

The [self-host guide](https://platform.minimax.io/docs/guides/local-deploy-h3) says a self-hosted model "does not reproduce the complete MiniMax Platform Context-IR and 2K workflow", so the platform probably runs it (inference). Max and Max Turbo expand prompts by default ([create-task API](https://platform.minimax.io/docs/api-reference/video-generation-v2-create)). So write plain prose that follows the rules below; the structured form is untested on Magnific.

- **Style first, taken from the frame.** Open the first shot with the overall style and the starting composition. "For keyframe tasks, derive the style from the reference image." "2D-animated" is one of the guide's style words.
- **Image-to-video order:**
  - Anchor the first frame (style, subjects, composition, scene), then the action's onset, its continuous development, and the result or reaction.
  - "Character identity, clothing, colors, key objects, and spatial relationships should remain consistent."
- **Only what shows or sounds.** "Every detail should correspond to something visible or audible." Avoid plot summaries ([prompt skill](https://github.com/MiniMax-AI/MiniMax-H3/tree/main/.claude/skills/h3-prompt-writing)).
- **First and last frame:**
  - Describe the motion path between the two frames, not the two images again.
  - Prefer one shot.
  - The last shot must reach the last frame.
- **Camera: one form per take, which works on Magnific is untested.**
  - The guide's move types are push in or pull out, zoom, pan, truck, tilt, pedestal, arc, tracking, static, slight or strong shake, POV and roll.
  - Write the move "as a natural English action within the shot", not "stacked as separate labels at the end of a sentence".
  - Add "with small amplitude" or "at slow speed" "only when they are meaningful".
  - The platform [guide](https://platform.minimax.io/docs/guides/video-generation) instead says to put "[pan], [zoom], [static]" "directly after key descriptions". That conflicts with base-en.txt.
- **Dialogue:**
  - Give each speaker a stable ID, `(S1)`, introduced by look and voice (age, gender, pitch, timbre, accent).
  - Put only the language tag and the exact words in `<d>[English] ...</d>`, and keep delivery and action outside the tags.
  - For a voiceover, write "says in an off-screen voiceover", then state that the on-screen character's lips remain closed.
  - `<d>` is a tokenizer token of the open model ([README](https://github.com/MiniMax-AI/MiniMax-H3)). Whether it passes through Magnific is untested; a quoted line in plain prose is the fallback.
- **Sound:** describe ambience, action sounds and non-verbal human sounds. Write "N/A" "only when the user explicitly requests complete silence". Music gets instruments, tempo and dynamics, no mood words.
- **Reference mode (no start frame):**
  - Name inputs in send order as `<Picture 1>`, `<Video 1>`, `<Audio 1>`, and say what each controls: identity, style, motion, camera or voice ([self-host guide](https://platform.minimax.io/docs/guides/local-deploy-h3)). MiniMax's [blog](https://minimax.io/blog/minimax-h3) and [feature highlights](https://platform.minimax.io/docs/guides/video-prompt) write "Image 2" and "Audio 3" instead.
  - Which label binds on Magnific is untested.
- **Speech and audio-driven motion, in MiniMax's words:**
  - The blog's example is "have the character in Image 2 sing, with the vocals matching Audio 3".
  - The README's reference example writes "his mouth movements naturally syncing to the new dialogue".
  - [ref-en.txt](https://github.com/MiniMax-AI/MiniMax-H3/blob/main/skills/h3-prompt-writing/references/ref-en.txt): when audio is referenced only for "timbre, rhythm, emotion, or delivery", don't carry its words over. For dialogue that is reused, keep the exact words in `<d>`.
  - No MiniMax page promises lip-sync to a supplied recording.

Our starting skeleton for a painted keyframe (untested): "2D-animated, flat ink lines and painted light, as in the start frame. [Who is where, as in the frame.] [The one action, from onset to finish.] [The reaction or end pose.] The camera holds a static shot." One action per shot.

## How to iterate

- Two takes per shot, at 768p on the H3 slug, or on Max Turbo when sound must be on and the price matters. Quote first.
- On the first take, check four things:
  - whether audio came back on the H3 slug;
  - whether the flat 2D look held or drifted toward 3D or photo;
  - whether the camera form you used (prose or brackets) was obeyed;
  - the real clip length.
- Content moderation applies to text, images and the expanded prompt, with false positives possible ([model card](https://huggingface.co/MiniMaxAI/MiniMax-H3)). A refusal is worth one rewording before switching models.

## What we learned

None yet: we have never run it.
