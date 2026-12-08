# Magnific and Kling lessons, October 2026

Lessons from the web-shop animated ad and Brand A Film 1 and 2 (Magnific: GPT 2, Kling 3.0, Seedance; local
ffmpeg, OpenCV and numpy), 2026-10-02 to 10-20. Each one cost time or credits to find. Prices here are from those
dates: the model cards' dated quotes win.

**Open disagreement:** the slow-motion section below says `minterpolate` smears fast limbs and blends across a take's
internal cuts; `cards/kling-3.0.md` (How to iterate) rebuilds stepped motion with `minterpolate` (mci). Neither has
been retested against the other. Until the user or the gardener settles it, check every `minterpolate` window at full
size.

## Environment (2026-10, may be stale)

- The auto-mode classifier blocked `npx <package>` and Magnific `account_balance`, and once denied `creations_wait`
  as a "real-world transaction". Don't work around it: track spend from each creation's `credits`, and ask the user
  to allow polling or to say when the clips are done.
- The built-in browser's preview server can't read the Desktop folder; serve from the session scratchpad.
- The account balance is shared and can fall more than your jobs cost (one day: 7,245 against 1,800 of ours).
  Report your own spend from each creation's `credits` metadata.
- After a context compaction, Magnific's deferred video tool can lose its schema: booleans arrive as strings, so
  `withSoundEffects` is rejected, and omitting it makes every job fail with "We couldn't start your video
  generation" (nothing charged). What worked: a Magnific Space. `spaces_create`, `spaces_create_node` with `creation`
  nodes (keyframe ids) and `video-generator` nodes whose `data` carries `{slug, duration, resolution, aspectRatio,
  withSoundEffects: false, prompt}`, `spaces_add_connection` from each creation's `output` to `first-frame` or
  `last-frame`, then `spaces_run` (mode `singular`) per node and each creation id from `spaces_run_status`. Same price
  as the direct tool, about 4–6 min.
- Magnific video submits hit a 16-job parallel limit; queue the rest. Failed submits are free.
- Start/end jobs sat in "processing" 6–18 min, against 3–4 min for plain Kling.

## Prices seen (simulate_cost, 2026-10-06/07, per 10 s of 9:16)

| Model | Resolution | Credits |
|---|---|---|
| Kling 3.0 | 720p | 700 |
| Kling 3.0 | 1080p | 900 |
| Kling 3.0 Omni | 1080p | 950 |
| MiniMax H3 Max | 768p | 800 |
| Seedance 2.0 Fast | 720p | 2,350 |
| Seedance 2.5 | 720p | 4,400 |
| Seedance 2.5 | 1080p | 7,900 |
| Seedance 2.0 | 1080p | 7,000 |

MiniMax Live Illustrations (Live2D style): 600 per 5 s. Images: GPT 2 medium 2k 9:16 (1520×2688) 180; Nano Banana 2
2k 75. Seedance costs about 9× Kling, so keep it for the hard shots. WAN 2.2 needs a start frame.

## GPT 2 keyframes

- It copies the reference's hands: a reference with the phone in the right hand gives the right hand. Drop that
  reference and name the hand and its frame side ("left hand, forearm from the lower RIGHT"); derived edits can also
  swap the hand, so compare with the previous keyframe before running Kling.
- It renders "afternoon" as golden hour. Next to neutral daylight takes, ask for "neutral afternoon daylight" or
  grade it (channel gains of about 75 % of the measured difference, a little less saturation).
- It copies a reference's small text verbatim, real prices and garbles included. Compare every keyframe with the
  capture word by word and re-set the site's exact text locally.
- End-frame edits shift the whole picture 2–8 px and redraw clouds, hills and trees: see "Locked background plates".

## Kling 3.0 behaviour

- Output 1080×1912 at 24 fps from a 1520×2688 keyframe, on the keyframe's pixel grid with zero offset: overlays
  (a logo write-on, UI rows, a phone screen) composite exactly at x·1080/1520, y·1920/2688 once the frame is scaled
  to 1080×1920.
- "Tap once" makes the finger wander across the screen; "approach and stop short of the button" works.
- An end frame fixes prop colour drift. Without one, saturated props drift (coral to red).
- It adds pseudo-text to empty UI fields, invents emblems on laptop lids, may blank a camera viewfinder mid-take, and
  corrupts symbols on a static screen (a stroke growing on "€") within about 0.5 s, even with "pixel-identical"
  prompts. For a static screen that must stay exact, use the clean keyframe as a still with a slow push.
- Big "lively Pixar acting" prompts caused childish mugging; prompt calm, restrained, realistic acting. Even calm
  takes end in a bigger expression after 2–3 s: plan to use the start.
- Prompts get no gestures the reference doesn't have: "a small hand gesture" became pointing.
- A pull-back from a close-up to a wide made the subject walk, even with "stands still". "Both feet planted on the
  same spot, like a statue; only her eyes and head move" held her, but people absent from the start frame then
  faded in over about 10 frames. For a crowd reveal, put passers-by partly in the start frame's edges.
- Kling invents its own entrances ("pops up from below" became a walk-up). Check each clip's motion profile before
  retiming. A pop-in from behind a table holds still for about 0.8 s, then rises over about 1.4 s.
- It slows the subject into the end keyframe (about 0.3 s). For an exit, cut before the slow-down.
- Fast launches give 1–2 smear frames, which read like 2D smear frames in motion.
- A start + end keyframe on an object swap (old phone, then new phone) morphs one into the other. Make simple single
  actions (lay it down, let go) from the start frame only, and swap with a cut.
- "Gold dust floats upward / glow breathes" turned into fire and smoke in both takes, and dense dust in the start
  frame became a smoke wisp even unprompted. Remove the dust from the start frame; make shimmer and particle loops
  procedurally in post.
- A start-only "falls out through the bottom edge" gave a slow tumble into the clouds, not a drop.
- When start and end positions are far apart (a diagonal fall), an early ghost of the end pose can appear. Cut the
  character out against the clip's empty sky and keep only the main component.
- A move between two poses of nearly the same orientation gives a rigid sticker slide. For a fall, put a clear
  rotation and limb change in the end frame (a backward tumble) and Kling animates a real flip.

## Start and end frames, chaining

- Upload clean, untextured keyframes as start and end frames (`creations_request_upload`, a curl PUT, then
  `creations_finalize_upload`; free) and add texture once in post.
- Identical start and end images give a fully static clip: don't pay for one, do the camera move in post.
- Kling's last frame matches the end keyframe closely (joins about 0.5 mean difference), so play every clip from its
  frame 0. Trimming a clip's start causes a visible jump, and a crossfade turns the jump into a ghost; get speed by
  fast-forwarding the near-static settles inside a clip (3–5× is invisible there).
- To continue a shot, take the previous take's last frame from the 24 fps original (`ffmpeg -sseof`), upload it and
  use it as the next start keyframe: outfit, light and place match.
- For a zoom-through into a screen, start from the model's real last frame, use a frontal end frame, re-detect the
  screen there and fade the sharp content in over 4 frames. Don't zoom on a composite still.
- A shared element (a logo shrinking into a page header) worked from a start frame with the real logo composited in.
- Cross-clip junction: cut clip A at the source frame whose subject matches clip B's first frame. If the camera
  differs, lay B's subject on A's background at the measured offset, and carry scenery (a roof) out of frame at its
  measured speed.
- Before re-rolling, re-cut: playing a pair's still parts at 1× and fast parts at exactly 2× matched the reference's
  beat timing for 0 credits.

## Locked background plates (Film 1 v9: all 6 clips clean first time)

- Make one master plate per scene (the empty-plate edit, aligned by an integer shift search over the background).
  Every start and end frame is that plate plus only the subject, so the seam is the subject's own outline. Keep
  every static element identical in both frames: an end frame that dropped a roof made Kling move the camera.
- Masks: a difference against the plate (blur, opening, area filter), or a neighbourhood colour match that ignores
  redraw shifts. When subject and background share colours, `images_segment` ("the woman", SAM 3.1, 35 credits) gives
  a clean mask; `images_remove_background` keeps the whole landscape.
- GPT plates keep a faint lighter disk where a head was: re-flatten sky pixels to the row's sky colour. Build sky
  extensions from the plate's own low-pass colour trend plus its high-pass grain; a smooth fill shows a seam once
  the camera moves.
- Plain-sky trick: generate the character's action on a plain locked sky and cut her out per frame. Camera, clouds and
  junctions then stay fully controllable in post. A 2D fall (the character mid-frame, rocking a few degrees, clouds
  rushing past in parallax, dropping out only at the end) needs no Kling at all.
- Track background layers' speed across every clip junction. Never swap a moving background for a still plate:
  continue each layer at its measured speed, then ease to a stop.
- Sprites with a cut sleeve must run out of the frame edge at every position, scale and rotation.

## Screen UI and in-shot text

- Don't ask Kling for readable UI on a moving shot: generate blank, evenly lit screens and composite the UI per frame.
  Re-detect the surface each frame with a colour plus low-gradient mask inside the last quad grown by a margin, at half
  resolution with vectorised numpy; corners from the mask extremes, the mask as the matte so fingers stay in front.
  A pure-Python flood-fill tracker took 31 min for 12 frames.
- A push-in on a laptop page warped every small line, and a typing shot turned a soft smudge into fake letters. Track
  the screen and composite the checked keyframe page per frame: SIFT + RANSAC homography for text-rich pages (128+
  inliers a frame); ECC (`findTransformECC`, MOTION_HOMOGRAPHY, half resolution) with the rewritten area masked out
  for smooth gradient screens. Turn the occlusion guard off when nothing passes in front. OpenCV is in
  `~/.cache/watch/cv-venv`.
- Localising in-shot text: fit the surface quad by edge-fitting its top and bottom lines (sides perpendicular to the
  baseline on a rotated toast). Track in rectified space with SIFT, then `cv2.findTransformECCWithMask` (in OpenCV 5
  the plain call's mask must be input-sized). On blurred frames correlate against the neighbour frame's surface.
  Erase the whole old line's rectangle, interpolated from clean rows above and below. Fit the new font's size to the
  old ink height and sample its colour per frame from the old ink.
- Keep proof text at 3 % of frame height or more.

## Speed, slow motion and timing

- Never speed-ramp AI clips with non-integer speeds (the user: "laggy"): they judder. Play clips at 1× or exactly 2×
  (steps 0/1/2/3), make holds true freezes, write the timeline as (frames, first source frame, step) segments, log
  every source index, and switch speed only where the motion rests or decelerates.
- Kling never holds. Squeezing 4 s clips into 2.2 s voice beats gave 5× the reference's motion and no calm frame.
  Size clips to their slots, or build holds from the clean keyframes with a slow push; ease speed ramps.
- Slow motion: rebuild from the 24 fps originals with `setpts` + `minterpolate mci`, not from conformed takes (they
  duplicate frames). It smears every fast limb (a swipe, a reach, a tightening hand); thumbnails hide this, so check
  each slowed window at full size and keep fast movements at normal speed. Keep 2 frames clear of a take's internal
  cuts. Faces, steam, resting hands and small distant figures slow cleanly, even to 0.3×.

## Voice, music and sound

- Never gate pauses to digital silence, time-stretch words (atempo) or splice takes inside a line. Generate a
  continuous take and cut the picture to it; cut re-spacing only inside digital silence.
- A 3.3 s gap with no voice reads as dead air even with music and effects: keep inserted pauses near one breath
  (about 1 s) unless big action carries the gap.
- A sidechain ducker with a 400 ms release pumps the bed 8–11 dB in every short pause; automate the music level.
- Lyria (`google-lyria-3-pro`) may ignore `durationSeconds` (30 s requests came back about 102 s) and can hold
  stretches of digital silence: profile each cue before choosing sections.
- ElevenLabs SFX through Magnific sometimes comes back near-silent: check RMS before use.
- Word timings without a big download: faster-whisper `small` with `word_timestamps=True` and the script as
  `initial_prompt`, phrase-first words clamped to energy onsets. Use it for timing only, never as a speech check
  (`cards/elevenlabs-v3.md`).
- Master to −14 LUFS.

## Smaller things

- A Nano Banana 2 edit asked to "move the ticket down, keep everything else" changed the envelope and replaced the
  ticket: don't use such edits as keyframes for a reveal.
- A grip change (open hand to gripping hand) reads right as a one-frame swap on the first frame of a fast lift; a
  crossfade reads as see-through.
- Old takes can drift in wardrobe: check them against any new hero shot nearby.
- Captions over big UI: reframe to 86 % about the top centre and fill the edges with a smear of the frame's own edge
  colours (a blurred copy shows ghost UI). With a 2D push, check the crop against overlays such as the logo.
- Measure in the keyframe's own 1520×2688 space or convert; search alignments at quarter resolution, then refine.
- Render a frame range and splice it into the raw video, then rerun only texture and audio, for a partial patch.
