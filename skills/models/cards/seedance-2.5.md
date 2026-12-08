# Seedance 2.5

Checked: 2026-11-04 · Routes: Magnific `video_generate`, slug `bytedance-seedance-pro-2.5`; Higgsfield `generate_video`, model `seedance_2_5` (not for Brand A Film 3: Magnific only there, the user's rule since 2026-10-26); VidLab `vidlab.py run`, id `seedance-2.5` (untested by us) · Sources: our filmkit tests (Brand A Film 3, 2026-10-23 to 2026-10-26); BytePlus's Seedance 2.5 prompt guide [bp25] (updated 2026-11-07, read 2026-11-11; the page loads only in a browser) and ModelArk overview [bp-ov]. The guide also offers a prompt-writing skill, `sd25-pe` (installed with `npx skills`), not installed or tested by us. Older 2.0 guides: [BytePlus](https://docs.byteplus.com/en/docs/ModelArk/seedance-2-0-prompt-guide), [Dreamina](https://dreamina.capcut.com/resource/how-to-use-seedance-2-0). "Unverified" marks claims from the third-party Seedance skills retired on 2026-11-04 (`~/creative-harness/retired/`).

Model ids: `bytedance-seedance-pro-2.5` (Magnific), `seedance_2_5` (Higgsfield), `seedance-2.5` (VidLab)

## Use it for

Action, prop flights and busy motion between a start and an end frame, and clips with planned hard cuts.

## Use something else for

- **Talking shots.** In two 3-shot tests with one audio reference each, the mouth moved on only 2 of 5 lines, and two shots froze (20 held frames). Use Kling 3.0 with sound on and the line in the prompt, or Wan with an audio reference.
- Complex physics, several subjects interacting and fine hand gestures (unverified). For exact on-screen text, use the guide's fix under "Prompt shape".
- **Shots that must match Seedance 2.0 clips.** The same prompt and reference give a visibly different look on 2.0 and 2.5 [bp25]. Keep one film on one version; to carry the 2.0 look into 2.5, extend a 2.0 clip with MOV output [bp25].

## Inputs, limits and cost per route

| | Magnific | Higgsfield (column checked 2026-11-25) |
|---|---|---|
| Frames and references | Start/end frame **or** references, never both: it refuses a start/end frame together with any reference, audio included | Mode `omni_reference` only (route, `models_explore`): start/end frame plus up to 30 images counting the frames, 10 videos, 10 audio clips. Tested 2026-11-24: start frame + 2 image refs + 1 video ref in one call. Name them `Image 1 (@Image1)`, `Video 1 (@Video1)`, each with a short description. Count image refs from 1 without the start frame, and call it "the first frame" (tested; Higgsfield documents no syntax). An audio reference for lip-sync (tested 2026-10-23) |
| Cost, 9:16 | 720p with audio: 440 Magnific credits per second (quote 2026-10-26) | Per second (quotes 2026-11-25, matching Higgsfield's pages): 480p 3, 720p 7, 1080p 16, 4K 28 (4K from the pages only). A video ref no longer than the take adds nothing (7 s + 7 s ref = 49, tested 2026-11-24); a longer one: unverified. Sound costs the same (route). `bitrate_mode: high`: Higgsfield's fix for smeared fast motion; same price in its 1080p test (route; 720p unverified). `draft: true` is a 480p roll at 3/s. The vendor finalizes only at 1080p or 4K (vendor; 720p on Higgsfield unverified), billed for the full length at 16/s. Draft plus final is 19/s against 7/s straight at 720p |

`simulate_cost` is free: quote every batch before the spend gate.
Frames: crop to exactly 9:16 and upload at the output size (720×1280). Stills larger than the output give odd textures. An end frame with a different ratio from the start frame gets stretched [bp25].
Vendor API limits (our routes may cap lower; check the route's catalog): 4–30 s, up to 1080p [bp-ov]; any ratio from 0.4 to 2.5, set by the input assets; up to 50 references per request: 30 images, plus 10 videos and 10 audio clips with at most 30 s of each in total. 1–5 subjects are the most stable [bp25]. Extensions to 180 s (unverified).

VidLab (`vidlab.py run`, id `seedance-2.5`; from `vidlab.py model seedance-2.5`, 2026-11-24; untested by us): `images` up to 30 (ratio 0.4–2.5), read as a first frame or as references by `image_mode` (`first_frame` or `reference`), plus `end_image`; `videos` up to 10 (MP4 or MOV, 2–30 s each, 30 s in total) and `audios` up to 10 (MP3 or WAV, 30 s in total); 4–30 s in whole seconds; 480p, 720p or 1080p; 16:9, 9:16, 1:1, 4:3, 3:4, 21:9 or `adaptive`; `generate_audio`. Per second: 480p $0.09, 720p $0.21, 1080p $0.52; with a reference video $0.059, $0.15, $0.34, and the reference bills at least 5/3 of the output's length. Whether `@Image1` mentions bind on this route is unverified.

## Prompt shape

In this order:
1. With references: bind each one by upload number and role, numbered in the order the subjects first appear ("the knight in Image 1", "Image 2 for lighting only"). A name written only on the reference image gets characters swapped or doubled [bp25].
   - On Magnific, mention references as `@Image1`, `@Video1`, `@Audio1`, counted per type in array order [mag-sd25]. In `video_generate`, set each reference's `modifier_key` to that same label (`Image1`, `Video1`) and send the references in that order. Tested 2026-11-17: `creations_lineage` keeps each reference with its key, and the take followed every image reference. The image tool's `@img1` belongs to `images_generate` only.
   - Give each reference its role and what not to take from it ("@Video1 defines the rooftop bar; do not use the two people in it").
   - **Each shot's video reference contains that shot's motion: a walk for a walk, a counter for a counter.** Tested 2026-11-17: clips of people standing gave a walk with frozen arms.
2. One sentence for the look and smooth motion. The guide's summary sentence also names subject, place, event and camera [bp25].
3. The design card for each character, starting with whatever drifts (often the eyes).
4. The shots, with whole-second timestamps and the camera inside each: `Shot 1 [0s-3s]: … Shot 2 [3s-4s]: …`. A cut inside one clip is "Hard cut, instant, no transition, to …", plus "Exactly one cut." Cuts land within about 0.2 s when every shot has a time budget. Leave no gaps between ranges. A range with too little in it lets the model improvise; one with too much gets extra cuts or dropped beats. 2.0 ignored timestamps, while 2.5 follows them [bp25]. Tested 2026-11-17: a two-shot prompt in timestamps cut at 3.58 s instead of 4.0.
   - When cut times must hold (music), use Magnific's multishot instead: `multi_prompt`, up to 6 shots, each with a `duration`, all summing to the clip's `duration` [mag-sd25]. Untested by us.
5. The location's setting line.
6. One constraint line.

- Leave out what the start and end frames already show; a second description that differs creates a contradiction.
- The end frame sets the last shot's framing: write that shot with the camera locked, with no zoom or push.
- When a reference video is exact, use the guide's wording, "Strictly refer to the actions and camera movements in Video 1, and keep the sequence consistent with the video.", instead of describing them again. For the camera alone: Video 1 "should only be used as a reference for camera movement, camera motion, shot rhythm … Do not reference its visual content" [bp25].
- One main camera move per shot, with a speed word (unverified). Shot sizes, moves and angles work as plain words. Spell out a niche term ("rack focus: the foreground trees blur as the person behind sharpens"), and give a transition its second and its method [bp25]. For a move's wording, start from [AI Camera Movements](https://aicameramovements.com/) (clips with prompts, third-party).
- On-screen text: spell the word letter by letter, in order, or give the text as an image reference [bp25].
- Storyboards: one sheet of 15 or fewer line-art panels only guides the plot. For a strict match, give each panel as its own image and open with "Use Images 1 to N in order as keyframes." [bp25]
- Worked templates by job (UGC, commercial and product, narrative, stylized, action), each with timed segments, named references with what to inherit and what not to, and a pitfalls note: [LearnPrompt/awesome-seedance](https://github.com/LearnPrompt/awesome-seedance) (third-party, written for 2.0 and 2.5, unverified on our routes).
- Props get exact counts, each with a path and a landing spot ("four phones, left, right, left, right, never more than three in the air"). Open counts ("nonstop", "several") multiply props.
- Say the wanted state positively, then one short "no X" line. The guide supports negatives for subtitles and audio ("No subtitles.", "No BGM.") [bp25]. Drop studio names ("Pixar"), expressive eye words ("eyes pop wide") and long negative paragraphs. If eyes glow anyway, put "normal human eyes; no glowing eyes" first in the constraint line and calm the emotion words ("amazed", not "fanatical") [bp25].
- Audio: set `generate_audio` to false unless the shot lip-syncs to an audio reference; we mix our own sound.
- Dialogue: write the exact line. To lip-sync to our recording, call it the dialogue track: `The audio reference is the dialogue track. Phoneme-level lip-sync to it: "…"`. "In the voice of the audio reference" only borrows the timbre, and Seedance re-speaks the line at its own pace.
- Several lines: write each as `Character's line (emotion): "…"`, with nothing after the closing quote. Repeating words after a line or giving per-word acting notes brings subtitles back, and so does a reference video that has subtitles [bp25].

## How to iterate

- Two takes per shot. Fix a bad take with a short "Revision: …" line added to the same prompt, logged as a new take; don't rewrite the shot.
- Check every take against the master frame, not just the board.
- When a shot keeps failing, split it, drop an action or change the angle.
- A job that mixes several references with edits: split it into a reference pass, then an edit pass on that output [bp25].
- An edit pass comes back about 0.33 s shorter than its input unless the input has 8n+1 frames (161 frames for 6 s 17 f at 24 fps) [bp25].

## What we learned

- 2026-10-23, Brand A Film 3: a start frame that cropped the floor got it filled with phones of other colours and models; a low, close start frame came back with long pole legs and a taller body.
- 2026-10-23, Brand A Film 3: lip-sync to an audio reference in multi-shot clips failed on 3 of 5 lines (see "Use something else for").
- 2026-10-26, Brand A Film 3: on Magnific a start/end frame plus any reference is refused, so start frame plus dialogue track works only on Higgsfield. Re-checked 2026-11-26 (docs and live model list): still either-or; the docs allow audio with a start frame, the model list doesn't.
- 2026-11-17, Brand A babi BF gate 2 (8 s, 2 shots, `promptMode` manual, keyframes as image references, two GTA VI clips): Seedance kept each keyframe's world (a photographic room stayed photographic; the game clips' look didn't override it); fixed frontal set-ups came back static and deep-focused; the cut landed at 3.58 s instead of 4.0; a walk from a third of the frame height to knees-up in 4 s, "slow motion", static camera, glided, so write walks with the camera tracking at the walker's pace (they stay the same size) and describe the gait and the swinging bags.
- 2026-11-17, another creator's GTA-look prompt that worked (Lucia example, `refs/example-lucia/`): no keyframes, a trailer clip as the location ("@Video1 defines the rooftop bar"), one look line ("look and feel exactly like @Video1 and @Video2"), sections Goal / References / What happens / Sound / Consistency with no shot list; the take came back with trailer coverage (over-the-shoulder, rack focus, a reaction close-up).
- 2026-11-24/25, brand-a-example-persona takes on Higgsfield (6 takes, `omni_reference`, 720p, 9:16, 7 s; notes in `example-project/jobs/brand-a-example-job/research/higgsfield-route.md`): a start frame, image references and a video reference ran in one call (tested), although BytePlus's API forbids mixing a first frame with omni references (vendor; how Higgsfield bridges it is unverified, so check each take's first frame against its still); `Image 1 (@Image1)`, `Image 2 (@Image2)` and `Video 1 (@Video1)`, each with a description, bound in all 6 takes (tested), but the start frames showed the same subjects, so the number alone isn't proven; a ~7 s video reference added nothing to the price, 49 for 7 s at 720p (tested); output 720×1280 at about 24 fps, one take with two duplicated frames mid-move (tested).
- 2026-11-25, filters (same research): BytePlus refuses reference images or videos with real human faces (vendor); Higgsfield blocks "recognizable IP" and refunds blocked jobs, and an unchanged retry of a blocked job blocks again (route); real product photos with logos passed 5 times (tested).
- 2026-11-23, Brand A Xmas intro: transition intros follow the shoulder-bump recipe: a start frame only, a timed action script, the object flying toward the lens, speed ramps and a freeze in the edit. Kling with forced start and end keyframes made a slip squat in place. Human action stays at walking plus one contact: no slips, falls or catches.

[bp25]: https://docs.byteplus.com/en/docs/ModelArk/seedance-2-5-prompt-guide (Markdown copy: https://docs.byteplus.com/docs/en/modelark/seedance-2-5-prompt-guide.md)
[mag-sd25]: https://docs.magnific.com/api-reference/video/seedance-2-5-pro/overview.md (read 2026-11-18)
[bp-ov]: https://docs.byteplus.com/en/docs/ModelArk/product-overview
