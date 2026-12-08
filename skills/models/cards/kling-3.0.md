# Kling 3.0

Checked: 2026-11-04 · Routes: Magnific `video_generate`, slug `kling-30`, frames in `keyframes.start/end`; Higgsfield `generate_video`, model `kling3_0`, `std` or `pro`, start/end frame (not for Brand A Film 3: Magnific only there, the user's rule since 2026-10-26); VidLab `vidlab.py run`, id `kling-3.0` (untested by us) · Sources: Kling's [VIDEO 3.0 user guide](https://kling.ai/quickstart/klingai-video-3-model-user-guide) and [3.0 audio blog](https://kling.ai/blog/kling-video-3-omni-native-lip-sync-audio-guide) (2026-07-03); Kling's older [image-to-video](https://kling.ai/quickstart/image-to-video-guide), [text-to-video](https://kling.ai/quickstart/text-to-video-prompt-guide) and [start and end frames](https://kling.ai/quickstart/ai-video-start-end-frames) guides (5 or 10 s clips; none names 3.0); our filmkit tests (Brand A Film 3, Magnific, 2026-10-26). Linked claims are Kling's, route facts are dated, and other rules are ours.

Model ids: `kling-30` (Magnific), `kling3_0` (Higgsfield), `kling-3.0` (VidLab)

## Use it for

Talking shots where Kling speaks the line itself (sound on, line in the prompt) and we time our take to it. Simple walks and turns.

## Use something else for

- **Prop flights and busy action:** Seedance 2.5. Kling's [text-to-video guide](https://kling.ai/quickstart/text-to-video-prompt-guide) also calls complex physics, like a bouncing ball, hard.
- **Lip-sync to a recording we already have:** neither route takes an audio reference for Kling 3.0 (catalogs 2026-11-04). Use Wan.
- **A newer Kling:** Kling 4.0 has its own card, `kling-4.0.md`.

## Inputs, limits and cost per route

| | Magnific `kling-30` | Higgsfield `kling3_0` |
|---|---|---|
| Frames and references | Start frame. Optional end frame and up to 3 each of character, product and image references, all needing the start frame. No audio reference | Start and end image only |
| Length and size | 3-15 s; 720p, 1080p or 4K; 16:9, 9:16, 1:1. Prompt up to 2,500 characters. Negative prompt, except with multi-shot. Multi-shot up to 6 shots (untested by us) | 3-15 s; `std`, `pro` or `4k`; 16:9, 9:16, 1:1. `sound` is on by default |
| Cost, 9:16 | Magnific credits per second, silent / with sound: 720p 70 / 105, 1080p 90 / 140 (quotes 2026-11-04; 720p silent also 70 on 2026-10-26) | Per 5 s clip: `std` 10 credits with sound, 7.5 silent; `pro` 8.75 silent (quote 2026-10-22, not re-checked) |

Inputs from the route catalogs, 2026-11-04.

VidLab (`vidlab.py run`, id `kling-3.0`; from `vidlab.py model kling-3.0`, 2026-11-24; untested by us): start frame in `images` (one) and `end_image`; no character, product or audio references; 3–15 s; 720p, 1080p or 4k; 16:9, 9:16, 1:1; `negative_prompt`; `generate_audio`. Per second, silent / with sound: 720p $0.09 / $0.13, 1080p $0.12 / $0.17, 4K $0.42.

## Prompt shape

- Name the subjects and how they move; the image already gives the scene ([image-to-video guide](https://kling.ai/quickstart/image-to-video-guide)). A prompt far from the image can cause a cut (same guide).
- Keep start and end frames as alike as you can. Big differences can cause a cut ([start and end frames guide](https://kling.ai/quickstart/ai-video-start-end-frames)).
- Dialogue: `Name (tone, language): "line"`, in Chinese, English, Japanese, Korean or Spanish. Tag an accent or dialect the same way ([3.0 guide](https://kling.ai/quickstart/klingai-video-3-model-user-guide)).
- Pace: Kling's [audio blog](https://kling.ai/blog/kling-video-3-omni-native-lip-sync-audio-guide) says to split complex sentences into shorter lines for a natural rhythm. We found every comma or exclamation mark adds a pause. So a timed line gets no inner punctuation and "quickly in one breath". Give a character who rushes it "a natural, unhurried pace" and a target length.
- Faces: keep the speaking face readable ([audio blog](https://kling.ai/blog/kling-video-3-omni-native-lip-sync-audio-guide)). Start talking shots on a frontal, medium-close face. Leave the eyes alone: "half-lidded", or any eye acting, grows eyelids on the lens eyes.
- Motion: "smooth, fluid, continuous motion on every frame, like a Pixar film". Never "stop-motion", not even negated.
- Camera: one main move per shot. Kling's [camera control guide](https://kling.ai/blog/kling-ai-camera-control-video-guide) (2026-08-13, VIDEO 3.0 and 3.0 Omni) lists the move verbs and warns that stacked or contradictory moves give unstable results. For a move's wording, start from [AI Camera Movements](https://aicameramovements.com/): 46 moves, each a looping clip with a prompt that states the move, its speed, how framing holds and the end frame (third-party, unverified on our routes).
- Multi-shot (untested by us): label each shot and give its framing, subject and motion ([fal's Kling 3.0 guide](https://blog.fal.ai/kling-3-0-prompting-guide), a host's guide, 2026-02-05, with clips beside the prompts).

## How to iterate

- Two takes per shot.
- Check every take for stepped frames and a frozen ending. ffmpeg's mpdecimate misses most. `steps()` in `films/example-film-v2/studio/edit/rough_cut_v4.py` finds and drops them, then `minterpolate` (mci) rebuilds the motion. Cut every shot before its frozen ending.
- Time our take and Kling's speech from 50 ms loudness steps. Whisper pins the first word to 0.0 s. Kling's effects reach speech level, and a breath before the first word fools an onset detector (0.03 s for a line that starts at 0.45 s).
- Retime with one constant speed per shot, at most 1.25x for a talking shot. A speed change inside a shot reads as start-and-stop.

## What we learned

- 2026-10-26, Brand A Film 3: with sound on, Kling spoke our Slovenian line phonetically, not translated into English as Kling's [3.0 guide](https://kling.ai/quickstart/klingai-video-3-model-user-guide) says it would be. The mouth followed its own speech (meter r ~0.47).
- 2026-10-26, Brand A Film 3: it paused at every comma or exclamation mark and spoke slower than our takes (2.3-2.7 s against 1.4-1.5 s). In the 20-shot run, girl lines with "quickly in one breath" landed within 0.76-0.94 of the takes, but the monster rushed it.
- 2026-10-26, Brand A Film 3: on an extreme close-up whose start frame had the lips pressed shut, Kling would not open the mouth.
- 2026-10-26, Brand A Film 3: a big bounce smeared the lens eyes for a few frames.
- 2026-10-26, Brand A Film 3: a prop pushed into frame came with a real human hand.
- 2026-11-24, Brand A, a product-pull line (Higgsfield `kling3_0` std, 720p, start frame only, 6–7 s):
  - Plain Kling 3.0 takes no product reference. Both takes redrew the product from the start frame: an invented second logo, a generic leaf in place of ours, the box's shape changed.
  - The user: "READ SYNTAX FOR THE MODEL YOU ARE USING … YOU DIDNT PUT THE ORIGINAL BOX REFERENCE IMAGE TOGETHER WITH THE PROMPT".
  - **When the product must stay exact,** use Kling 3.0 Omni (`kling-omni3`, start frame plus `@Image1` = product photo) or Kling 4.0 Omni, never plain `kling3_0`.
  - Both takes also panned toward the product although the prompt said the camera tracks left with the character.
- 2026-10-26, Brand A Film 3: an "exploded view" split the phone into two whole phones. A glow that heals the cracks read cleaner.
- 2026-10-26, Brand A Film 3: on Magnific, several clips came back stepped on twos (every other frame a near-copy differing only by grain). Others froze for the last 0.5-1.3 s.
- 2026-10-02 to 10-20, web-shop ad and Brand A Films 1–2 (Magnific): start/end chaining, locked background plates, screen-text tracking, integer-speed retiming and slow-motion smears are in `../references/magnific-kling-lessons-2026-10.md`. Its `minterpolate` warning disagrees with "How to iterate" above; still open.
- 2026-10-05, web-shop ad: Custom Multi-Shot (`multi_prompt`) worked from one GPT 2 keyframe as the only reference. Shot lengths must be whole seconds that sum to the total (fractions are rejected after queueing), and the cut points drift about 0.3 s.
- 2026-10-07, Brand A Film 1 v8–v9: make each end frame as an image edit of its start frame on one locked background plate, changing only the subject; change scenes only on a hard cut or a shared bridge frame. 11 of 12 clips came out clean first time.
- 2026-10-19, Brand A Film 2: a thrown phone comes back down and is caught, objects already in the air hover, a phone seen edge-on turns into a beige stick, and morphs come late in the clip. A single action with no throw worked.
- 2026-10-19, Brand A notebook ad: Kling put a thin silver ring on the hand in every clip; describing it in the batch prompt made all 15 page turns pass first time.
- 2026-11-23, Brand A Xmas intro: forced start and end keyframes for a slip made the woman squat in place. Transition intros go to Seedance 2.5, start frame only (its card has the recipe).
