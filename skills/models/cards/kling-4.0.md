# Kling 4.0

Checked: 2026-11-13 · Routes: Magnific `video_generate`, slugs `kling-40` (keyframes), `kling-40-omni` (references) and `kling-40-flash`; Magnific `video_modify`, slug `video-modify-kling4` (edit). Higgsfield not checked. · Sources: Kling's [4.0 user guide][guide], [Inside Kling 4.0][inside] and [4.0 vs 3.0][vs3]; Magnific's live catalogs and tool schemas (Magnific has no docs page for 4.0); our a client job. Every fact with its link: `Example Series/jobs/slowmo-retry/research/kling-4.0.md` and `kling-4.0-magnific-syntax.md`.

Model ids: `kling-40`, `kling-40-omni`, `kling-40-flash`, `video-modify-kling4` (Magnific)

Tags: **Vendor** marks Kling's own documents, **Route** a dated Magnific catalog entry, schema or quote, **Tested** our own runs. Vendor claims are untested by us unless a Tested line says otherwise.

## Use it for

- **Changing one thing in real footage while the rest stays put** (`video_modify`). Tested on a client clip: outside the edit the frame stayed within about 2 levels of the source.
- **Turning a grey 3D mock-up into photoreal footage, keeping its camera.** Tested 2026-11-13 on a 15 s capsule-figure mock-up of a football moment, 5 s at 720p through both doors: `kling-40-omni` with the mock-up as a video reference, and `video-modify-kling4` with it as the source clip. Both kept the camera path, the framing and the timing, and both made believable players out of figures with no faces or hands. Prefer `kling-40-omni`: it also obeyed the real geometry of the scene, where the editor invented a goal behind the subject.
- **Vendor, untested:** one take of up to 30 s through up to 10 keyframes [guide].

## Use something else for

- **A cheap draft.** There is no draft tier. Seedance 2.5 has one.
- **Sound or speech** on Magnific: the three 4.0 slugs list none (Route).
- **A pinned first frame together with a guide video.** Keyframes and references are two separate entry points [guide], and Magnific gives each its own slug.

## Inputs, limits and cost per route

Magnific, catalogs and schemas of 2026-11-13:

| | `kling-40` | `kling-40-omni` | `kling-40-flash` | `video-modify-kling4` |
|---|---|---|---|---|
| Tool | `video_generate` | `video_generate` | `video_generate` | `video_modify` |
| Length | 3–30 s | 3–30 s | 3–20 s | the source clip's, 3–30 s |
| Resolution | 720p, 1080p | 720p, 1080p | 720p | 720p, 1080p |
| Start and end picture | both; an end picture needs no start | none | start only, and not with references | the source clip's own frames, re-drawn |
| References | none | image 10, video 5, character 7, product 7 | as Omni, without a start picture | image 10, character 7, product 7 |
| Credits per second, 9:16 | 720p 190, 1080p 280 | 720p 220 with a reference video | not quoted | 720p 220, 1080p 330 |

- Ratios 16:9, 9:16, 1:1, 21:9; with a start picture the ratio follows it. Prompt up to 26,000 characters.
- Pictures: JPEG or PNG, 300–6,000 px a side, up to 30 MB.
- Source and reference videos: MP4 or MOV, 3–30 s, at least 700 px a side, 24–60 fps, standard dynamic range.
- `keyframes.middle` is in the `video_generate` schema ("Frames between start and end, in order. Kling 4 only."), while the catalog lists only start and end. The vendor allows 10 keyframes in all [guide]. How many Magnific takes is untested.
- `video_modify` can edit a window (`startSeconds`, `endSeconds`); the price covers the window and the result is the window only.

## Prompt shape

- **Order** [guide]: the role of each asset, the overall settings, then the sequence of events. Write shot direction with concrete light, material and composition words.
- **References** are numbered in upload order, `@Image1`, `@Video1`, and each gets a role: "@Image1: preserve the character's appearance" [guide]. How Magnific maps a reference's `name` to these numbers is undocumented. Tested on a client clip: `name: "box"` with "(box)" in the prompt worked.
- **Edit:** open with "Edit @Video1." Say what changes, then list what stays: camera movement, framing, each figure's position and movement, timing, duration. Whatever is not listed may change [guide].
- **Camera copy (Omni):** "Reference the camera path and pacing of @Video1." [guide]
- **Keyframes:** timed sections, `X–Y sec | Keyframe 1: …` [guide].
- **One take:** "single continuous shot, no cuts". Multi-shot is on by default [guide].
- **Slow motion:** in words; there is no setting [guide].
- **Exclusions:** subtitles and background music only. The vendor says further negatives add errors [guide].

## How to iterate

- Test on the shortest piece that shows the risk: 3 s is the minimum, and 5 s at 720p costs 950 to 1,100.
- Check an edit against its source outside the edited region, frame by frame.

## What we learned

- 2026-11-11, a client T1 test (`video_modify`, 1080p, real 4K footage at 25 fps): one take grew a floating hand cut off from the arm; a second take ignored the size and position we asked for and added made-up lettering; the result came back tagged 24 fps.
- 2026-11-13, slowmo-retry: the field names above come from the live schema, because Magnific documents none of this. Kling's developer API pages load only in a browser.
- 2026-11-13, slowmo-retry, the mock-up test (both doors, 720p, 5 s, five image references each):
  - Both takes came back at the source clip's own size, rate and length (720 x 1280, 24 fps, 5.04 s), in one continuous shot with no cut and no frozen stretch.
  - **A reference picture needs its place in the scene, not only its look.** "@Image5: the goal of this match with its goalkeeper in yellow" put the goal straight behind the subject's face, where that camera could not see it. Say where a thing stands relative to the subject and the camera.
  - **It writes a name across the back of a shirt, large and readable, whatever the prompt says about focus.** "All lettering out of focus" did not hold. Frame below the name, or let the shot pass the shirt out of focus, as our reference film does.
  - The editor added action the prompt did not ask for (a ball at the subject's feet in a moment stated as frozen); Omni did not.
  - Omni painted the correct shirt number when the prompt spelled it out digit by digit.

[guide]: https://kling.ai/quickstart/kling-4-model-user-guide
[inside]: https://kling.ai/blog/kling-4-ai-video-model
[vs3]: https://kling.ai/blog/kling-4-vs-3
