# Kling (Kuaishou), video

Source: `creative_get_model_guide("kling-3-pro")` (the family guide) and `creative_get_model_schema` for `kling-3-pro` and `kling-4`, read 2026-11-14; schemas for `kling-o3-pro` and `kling-omni-video`, and Kling's API docs (https://kling.ai/document-api/api/video/3-0-omni/video-omni and …/image-to-video), read 2026-11-15. `node_type`: `video-generation`.

Model ids: `kling-4`, `kling-4-edit-video`, `kling-3-pro`, `kling-3-pro-motion-control`, `kling-2.6-pro-motion-control`, `kling-o3-pro`, `kling-o3-edit-video`, `kling-omni-image`, `kling-omni-video`, `kling-omni-edit-video`, `kling-2.6-pro`, `kling-2.5-turbo`

## Versions on the connector

| Model id | What it is | Reach for it when |
|---|---|---|
| `kling-4` (beta) | 3–30 s, 720p or 1080p. Takes a start frame (and an end frame), or up to 10 reference images, 5 reference videos (3–30 s each, 30 s combined) and 7 elements, cited `@Image1`, `@Video1`, `@Element1`. An end frame can't be combined with references. | a long clip, or many references |
| `kling-3-pro` | The flagship: 3–15 s, 1080p or 4K (the guide says 4K at 60 fps), up to 6 camera angles in one clip, native audio with lip-sync, strong character consistency | several shots in one clip, sound, 4K |
| `kling-4-edit-video` (beta) | Edits an existing 3–30 s video by instruction, citing it as `@Video1`; optional reference images and elements | changing a clip you have |
| `kling-3-pro-motion-control`, `kling-2.6-pro-motion-control` | Follows an explicit motion path | a set camera move |
| `kling-o3-pro` | Kling 3.0 Omni ("Kling O3", 2026-11-15: Runway's API page titles it "Kling O3 (Kling 3.0 Omni)"): 3–15 s, 1080p or 4K, start and end frame, a reference video and `reference_images`; audio off by default. Multi-shot like 3 Pro | several shots in one clip that must each match a keyframe or a reference sheet |
| `kling-omni-image`, `kling-omni-video`, `kling-omni-edit-video` | Kling O1: stills, and video at 5 or 10 s only (schema, 2026-11-15); Omni Image makes start frames for Kling video | a start frame in Kling's own look |
| `kling-o3-edit-video` | Edits a video with Kling 3.0 Omni | (test before relying on it) |
| `kling-2.6-pro` | 5–7 elements per prompt | |
| `kling-2.5-turbo` | Speed first; 3–4 elements and one camera move per prompt | a fast draft |

The guide also names Kling 4.0 Flash; this workspace doesn't list it (2026-11-14).

## Parameters (`model_parameters`)

**`kling-3-pro`**
- `duration_secs`: 3–15, default 5
- `aspect_ratio`: `16:9`, `9:16`, `1:1` (no 4:5)
- `resolution`: `1080p` (default), `4K`
- `generate_audio`: `true` (default), `false`
- `negative_prompt`: text
- Input ports: `prompt`, `start_frame`, `end_frame`

**`kling-4`**
- `duration_secs`: 3–30, default 5
- `aspect_ratio`: `auto`, `16:9`, `9:16`, `1:1`, `21:9`
- `resolution`: `720p`, `1080p` (default)
- No `generate_audio` and no `negative_prompt` in its schema
- Input ports: `prompt`, `start_frame`, `end_frame`, `reference_images`, `reference_videos`

## Prompt recipe: five layers, in this order

1. **Scene and environment:** specific spatial detail.
2. **Action timeline:** actions in sequence ("he walks round the car, pauses at the rear wheel, then crouches to look at the tyre").
3. **Camera:** professional terms ("slow tracking shot from behind", "medium close-up, shallow depth of field"). Always name it; left out, the model picks.
4. **Audio and atmosphere:** the sounds you want.
5. **Style and mood:** light, treatment, look.

- Under 300 words: the model ignores the excess and may invent.
- One body-sized action per shot, named first, with an end ("then holds still", "until the cut"). A second beat after "then" lands in the take's last part, often past the cut (example-job-04 S05, example-job-05 S07, S23). Small eye or finger actions get dropped or deformed (example-job-04 S14, example-job-03 S24).
- Scene descriptions, not keyword lists.
- Mid-strength verbs: "turns her head", not "sharply"; "sinks", not "slumps". Kling turns intensity up (example-job-04 S05, S15; example-job-03 S12).

**Several shots in one clip, each with its own length (Kling 3.0 and 3.0 Omni).** Kling's API docs (read 2026-11-15, the Image to Video and Omni pages) give the prompt template:

```
shot 1, 3, <words>; shot 2, 4, <words>;
```

- `n` is the shot number, 1 to 6; `m` its length in whole seconds, at least 1; the lengths add up to `duration_secs` exactly; each shot's words at most 512 characters, the whole prompt under 2,500 recommended. Semicolons only between shots.
- Kling's API sets `multi_shot` to true by default; the connector has no such parameter, so the first multi-shot call of a job is also the test that the template works there.
- Each shot's words carry their own framing, subject and motion, with the bible's names repeated word for word (the template leaves no shared header). It knows profile shots, macro close-ups, tracking shots, POV and shot-reverse-shot.
- **3 Pro:** the `start_frame` anchors shot 1 only; later shots come from words alone. **3.0 Omni (`kling-o3-pro`):** wire later shots' keyframes and the reference sheets into `reference_images` (at most 4 on the connector) and cite them in that shot's words as reference parts; the connector writes them as `@Image1`….
- Timed to a narration, `multishot.py` in `ai-video-ad` writes these prompts and cuts the clip back to the voice.
- Unofficial guides use "Shot 1 (Duration: 3s):" labels; follow the template above, which is Kling's own.

**What got shots right first time** (173 first takes and 21 retakes, example-job-02 to 05; counts and every shot in `research/clip-prompts-what-worked-2026-11-18.md`):

*Plan the clip before the words.*
1. **Length:** ask 0–0.5 s more than the line, never less. That was clean in 54 of 83 shots, against 12 of 33 asked shorter and 19 of 46 asked 0.5–1 s longer: Kling spreads the action over the whole take, so spare seconds push the last beat past the cut. A line under 2.5 s joins a neighbour in a multi-shot clip, or names its key action first in a 3 s single.
2. **Grouping:** 2–3 shots a clip, never 4 (1 of 8 clean), with equal asked lengths, never 2 s apart, and the clip at 6–8 s. Shots more than 1 s off their asked length: 0 of 31 at equal lengths, 6 of 20 at 2 s apart.
3. **One mood per clip:** a happy shot beside a let-down one passes its smile across (example-job-02 S10, example-job-03 S35). A shot whose prop differs from its neighbour's gets its own clip.
4. **Static camera.** A move only when the move is the point and the shot has no car, no writing and no crowd: 4 of 20 moving first takes were retaken, against 11 of 148 static.
5. **Phones at the ear, face down or seen from behind.** At the ear: 0 of 31 turned. Read, aimed or used in the hand: 3 of 12 turned despite the guard.
6. **Every gaze has a target in the frame.** Two people looking only at each other never looked at the camera (0 of 13). A lone person looking "at someone off to the left" looked at the lens (example-job-05 S08).
7. **Actions Kling can't do:** finger counting and hand signs, circling or "lap after lap", getting in or out of a car, a car turning toward the camera or reversing, crowds in a wide shot, void scenes full of objects, and eye-only actions.
8. **The start frame owns the first 0.5–1.5 s, and often the whole shot.** A lens stare or a smile in the keyframe survives the words: 11 of 21 camera looks started from such a keyframe. Whatever the clip needs in hand is already in hand. A keyframe fault gets a new keyframe (2 of 2 fixed), never clip words (0 of 2).

*Each shot's words, in this order.*
1. **The cut.** In a single clip, `One continuous shot.`. In a later shot of a multi-shot clip, `a hard cut to a new camera position, as in @ImageN:` (same place) or `a hard cut to a new place and camera, as in @ImageN:`. Drift toward a neighbour's keyframe fell from 9 of 34 with no cut words to 1 of 22 (example-job-04, example-job-05).
2. Size and camera position as the keyframe has them, then `static camera`.
3. The person by the bible's name, where the start frame has them, holding what they already hold.
4. The line's one action, then its end.
5. The gaze on someone or something in the frame, then `never at the camera`.
6. The guards `checks/clipprompt.py` asks for. For a door or a direction, state the end state with `the whole time` and what must not happen: `the door stays closed the whole time, he never opens it and never goes through it` (example-job-04 S39 take 2); `it never reverses`. For a prop in hand: `the one phone already in his right hand … no other phone ever appears` (example-job-08 S11).
7. What stays still: `the silver hatchback stays parked and still, its plates plain and blank`.
8. `in the same 3D animated style;`. After the last shot comes `No prop from one shot appears in another.`, which still let props and smiles bleed in 4 cases. One mood per clip is the real guard.

*Retakes: one change aimed at the cause.* Name the fault's source: the start frame, a neighbour's bleed, the camera move, an impossible action, or the timing.
- A start-frame fault gets a new keyframe.
- Anything else gets the shot's own single clip from its own keyframe, with a static camera and the line + 0–0.5 s, at least 3 s. That fixed 6 of 9 shots pulled out of multi-shot clips.
- Open the prompt by describing the start frame as it is. Words that re-create what's already there make a second copy: "takes his phone from his pocket", with the phone already at his ear, gave two phones (example-job-05 S08 take 2).
- A second miss goes to the edit's simpler plan, never a third take.

*Pre-flight, with eyes on each start frame at full size:*
- Who looks at the lens, and who smiles.
- Which way every screen faces.
- Badges and lettering.
- Stray props and how many people there are.
- Every prop, pose and door state the prompt names is there as written, so nothing has to appear, vanish or be re-done.
- Where an aimed action points (photographing, pointing, walking to), it turns no screen or face toward the camera.

**Keeping a person the same:** elements (references of one person or object from several angles) hold identity best. Identity drifts over long clips: keep a clip to 8 s or less and reuse the same descriptors when chaining. Name each person by something visible ("the man in the grey fleece").

**Negative prompt works:** "No morphing clothes, no distorted hands, no flickering textures, stable facial features."

**Against the too-clean look:** add film grain, skin pores, fabric creases, condensation. Anchor hands to objects: "his fingers grip the car key" beats "he moves his hands".

**Motion control:** state the path ("camera orbits 90 degrees clockwise around the car"); Kling follows direction words closely.

## Example (written here to show the layers, not run yet)

> Shot 1: wide shot of a silver estate car on a gravel dealer lot, overcast morning, puddles reflecting a grey sky. A man in a grey fleece walks slowly along the car's side, then stops at the rear wheel. Slow tracking shot from the side at waist height. Gravel crunching underfoot, distant traffic. Shot 2: close-up of his hand pressing the tyre tread, fingers firm on the rubber, then he looks up toward the camera. Static camera, shallow depth of field. Muted natural colours, light film grain, documentary realism.

## Learned here

- 2026-11-16: in a 12 s `kling-o3-pro` clip of 5 shots asked as 3, 2, 3, 2, 2 s, the shots came back 2.38, 2.50, 2.54, 2.38 and 2.25 s: close to an even split, not the asked `m`. Every shot was there, in order, and no prop crossed between shots ("No prop from one shot appears in another" was in the prompt). The longest line (3.36 s) came back short and had to be slowed to 71 %. Group shots of similar narration length in one clip (jobs/multishot-test).
- 2026-11-16: that clip billed 8,145 credits, its quote, at the same 678.7 credits a second as single clips. Multi-shot saves only the seconds not generated: 12 s for 5 shots against 16 s as singles, −25 % (jobs/multishot-test).
- 2026-11-16: in that clip, 4 of 5 shots matched the keyframes wired as references ("as in @ImageN"). The watch close-up came back in a new framing: a macro on a bare wrist, without the keyframe's navy sleeve and yard, and closer to a realistic render. Check every shot against its keyframe, and give a shot whose framing must hold its own clip (jobs/multishot-test).
- 2026-11-16: on the connector only `kling-4` takes 720p. `kling-o3-pro` and `kling-3-pro` refuse it ("Input should be '1080p' or '4K'"), though Kling's own API offers 720p on 3.0 and 3.0 Omni. And `kling-4` at 720p costs more a second than `kling-o3-pro` at 1080p: 951.42 credits against 678.72. Quotes for 12 s at 9:16: `kling-4` 11,417.04 at 720p and 17,089.20 at 1080p; `kling-o3-pro` and `kling-3-pro` (no audio) 8,144.64 at 1080p. The connector keeps Kling's own price ratios. To spend less, use multi-shot on `kling-o3-pro`, not 720p (jobs/multishot-test; `research/kling-multishot-2026-11-16.md`).
- 2026-11-16: `kling-4` on the connector takes a start frame together with reference images: 7 wired, and the estimate raised no error. Kling's 4.0 guide says its Keyframes and Omni Reference entries can't be combined (jobs/multishot-test).
- 2026-11-16: neither Kling's current API pages nor the connector have a structured multi-shot form (a `multi_prompt` list with per-shot durations, `shot_type`). Kling's pages have only `settings.multi_shot` and the `shot n, m, words;` template. The connector's schemas for `kling-o3-pro`, `kling-3-pro` and `kling-4` have neither the flag nor a list. Some third-party hosts expose `multi_prompt` (Replicate). On the connector a shot's length goes in the template's `m` (`research/kling-multishot-2026-11-16.md`).
- 2026-11-16: Kling 4.0 has no shot template. Its API pages have no multi-shot field, and its guide (Nov 4, 2026) says multi-shot is on by default and the model splits the shots itself, with timing written as `0–X s:` lines. Its middle-frame keyframes, which could pin each shot, aren't on the connector: `kling-4` has only `start_frame`, `end_frame`, `reference_images` and `reference_videos` (`research/kling-multishot-2026-11-16.md`).
- 2026-11-16: in a phone shot Kling turns the phone round to the camera and invents a screen with gibberish whenever the action is "reading" or "reacting" (jobs/example-job-08 S03): write "its back to the camera the whole time; he never turns it round". A clip meant to end on an emotion can resolve into a smile (S01, shock to grin): write "stays … to the very end; he never smiles".
- 2026-11-16: Kling redraws writing on a screen or sign whenever the camera moves toward it or something crosses it: a push-in turned a website's text into gibberish, and a snap zoom with a hand passing smeared "+€2,000" for 0.4 s, while a locked-off shot kept "FOR SALE €9,500" perfect (jobs/example-job-01 v5). A shot with readable writing gets a locked camera, nothing crossing the writing, and only small body motion.
- 2026-11-15: in a multi-shot clip, Kling carries a prop from one shot into the next: a phone from shot 2 floated into shot 3's opening, and a POV phone in shot 1 turned shot 2's laptop push-in into a phone (jobs/example-job-01 v3, C2 and C6). Keep a shot whose prop differs from its neighbour's in another clip, or check each shot's opening frames, not only its middle.
- 2026-11-15: the multi-shot template works on `kling-o3-pro`: all 6 clips of 3 shots came back with every shot, in order, each matching its keyframe; the lengths came back Kling's own (a 3.22 s shot as 2.21 s), so cut by order, never by the planned lengths (jobs/example-job-01, `ai-video-ad` → `multishot.py cut`).
- 2026-11-15: the echo of a new `kling-o3-pro` node can show `enhance_prompt: true`, but the stored node doesn't carry it and `creative_update_node` refuses it as an unknown parameter: the connector doesn't expose a prompt enhancer for this model (jobs/example-job-01).
- 2026-11-15: reference parts in a `kling-o3-pro` prompt (`image_reference` parts naming a node wired into `reference_images`) work: the connector writes them as `@Image1`, `@Image2`… in the order the images are wired (jobs/example-job-01).
- 2026-11-15: the connector takes at most **4** `reference_images` on `kling-o3-pro` ("Kling O3 Pro can reference up to 4 images"), though Kling's API allows 7: split a clip that needs more (jobs/example-job-01). Reference images don't change the price: 679 credits a second at 1080p without audio.
- 2026-11-18: guard phrases help but don't hold on their own. "stays … to the very end and never smiles" still smiled in 14 of 75 shots: where the start frame smiled, where the clip's neighbour was happy, or where the person talked (example-job-02 S01, S10; example-job-04 S15, S17, S25). "its back to the camera the whole time" broke in 5 of 74 and "never at the camera" in 8 of 35, mostly where the keyframe already looked at the lens or the phone was aimed in the hand. Planning held better: phones at the ear, two people looking at each other, one mood per clip (`research/clip-prompts-what-worked-2026-11-18.md`).
- 2026-11-18: "static camera" held in about 145 of 148 first takes, but not when a person or car crosses the frame: example-job-05 S26 take 2 tracked the walking dealer anyway, and example-job-03 S35 take 2 pulled back (**note**, 2 cases).
- 2026-11-18 (**note**, 4 cases): black-stage and void metaphor shots pop things in: cars in and out (example-job-02 S30), a duplicate car (S42), an outline turning solid (example-job-03 S21), coins and lights (S43).
