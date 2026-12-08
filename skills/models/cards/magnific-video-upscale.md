# Magnific video upscale

Checked: 2026-12-03 · Route: Magnific `video_upscale`, modes `magnific` (Creative), `magnific_precision` (Precision) and `topaz` · Sources: Magnific's [Video Upscaler overview][std], [its API reference][std-api], [Precision overview][prec], [Precision API reference][prec-api] and [changelog][log], read 2026-12-03; the `video_upscale` tool schema as loaded in the shot-maker session of 2026-12-03 (the tool doesn't load in a worker session, so it was read from that transcript); `simulate_cost` quotes of 2026-12-03; an earlier client research note of 2026-11-11.

Model ids: `magnific`, `magnific_precision`, `topaz` (the `mode` of `video_upscale`)

Tags: **Magnific** marks the linked docs, **Route** the tool schema or a `simulate_cost` quote of 2026-12-03, **Ours** a file from our jobs. Nothing here is **Tested**: no upscale of ours is logged. Anything else says unverified.

## Use it for

- **A generated take that must go up in size without changing what's in it**: a Seedance 480p take to 1080×1920 for Meta Reels, for example. Use `magnific_precision`. Magnific says it gives "faithful detail recovery" and adds no AI-generated content [prec].
- **Material with little detail that may get new texture** (backgrounds, snow, abstract motion): `magnific` with `creativity` above 0 [std]. Untested.

## Use something else for

- **SDR to HDR.** "Resolution only: no SDR→HDR (use video_hdr)" (Route).
- **Changing the frame rate for delivery** (24 to 30 fps for Meta). `fpsBoost` raises the frame rate, but no source says to what rate (see Frame rate). Conform in the edit.
- **Price checks on `topaz`.** It can't be quoted before the call: "cost depends on the actual video file (fps, resolution)" (Route, quote 2026-11-11 research note and 2026-12-03).
- **A take we'd still drop.** Upscale only the select; it costs more than the 480p take itself (Cost).

## Inputs, limits and cost

| | |
|---|---|
| Input | `creationIdentifier` (a finished video in our Magnific account) or `videoUrl` (a Freepik video URL) (Route). A local file has to be uploaded first, with `creations_request_upload` and `creations_finalize_upload` (Route, the `simulate_cost` error text) |
| Input size and length | The tool refuses "a source above the mode's max side, or with a short side above the largest output" (Route), but no source gives the max side. Max length: no primary source found. "Up to 8 seconds" came only from a search snippet of a product page that returns 403 (client research note), so it's unverified |
| Output size | `targetResolution` is the **output width**, 640–3840, required on `magnific` and `magnific_precision` (Route). `magnificResolution` is the preset: `720p`, `1k`, `2k` or `4k`. Its height must be at least the source's short side, or the request is refused (Route). The API's default preset is `2k` [std-api] |
| Our 9:16 480p source | Seedance 2.5 at 480p or Draft on Magnific comes back 480×854, 24 fps, 24n+1 frames: 97 for 4 s, 121 for 5 s, 241 for 10 s (Ours: `Projects/example-project/jobs/brand-a-example-job/raw/v10/shortlist.md`, `Projects/Example Series/jobs/slowmo-retry/log.md`). Expect 145 frames (6.04 s) for 6 s (inference). Width 1080 on 480×854 gives about 1080×1921 (inference: the docs don't say how the height is rounded; Topaz keeps the aspect ratio [log]). Check the result with ffprobe and scale or crop to exactly 1080×1920 in the edit |
| Output file | H.264 MP4. `proResOutput` adds a ProRes 422 HQ `.mov` master, ignored on preview (Route, [std-api]) |
| Billing | Per frame, at a per-frame rate that depends on the output preset; `fpsBoost` raises the frame count [std]. The Precision API bills at least 12 frames, and 1.6× the frames with `fps_boost` [prec-api] |

**Cost** (Route, `simulate_cost` 2026-12-03, all `"certainty": "estimated"`, "Cost assumes the clip runs the whole duration at that frame rate"; every quote came back `payment.coverage: "not_full"`, so check `account_balance` first):

| 24 fps, `mode` and options | 1 s | 6 s | **6.04 s** (a real 6 s take) | 12 s |
|---|---|---|---|---|
| `magnific_precision`, `1k` | | 2,697 | **3,097** | |
| `magnific`, `1k` (the API default without `magnificResolution`: same) | 697 | 2,697 | **3,097** | 5,097 |
| `magnific`, `720p` | 652 | 2,430 | | 4,563 |
| `magnific`, `2k` | | 2,963 | | |
| `magnific`, `4k` | | 4,297 | | |
| `magnific`, `1k`, `premiumQuality` | | 3,177 | | |
| `magnific`, `1k`, `turbo` | | 1,737 | | |
| `magnific`, `1k`, `premiumQuality` + `turbo` | | 2,025 | | |
| `magnific` or `magnific_precision`, `1k`, `fpsBoost` | | 4,137 | | |
| `magnific_precision`, `1k`, `turbo` + `premiumQuality` (Creative-only switches) | | 2,697 (ignored) | | |
| `magnific`, `1k`, 30 fps source | | 3,297 | | |
| `preview: true` with a `duration` | | 2,697 (not priced: the flag is ignored without a real creation) | | |

- **Formula** (inference from the quotes): 297 per call plus a per-second rate at 24 fps: `720p` about 356, `1k` 400, `2k` about 444, `4k` about 667. `premiumQuality` is ×1.2 on the per-second part, `turbo` ×0.6, `fpsBoost` ×1.6. The 1.6 matches the Precision API's frame multiplier [prec-api].
- **Part seconds round up.** 0.5 s quotes as 1 s; 6.04 s quotes as 7 s. A 6 s Seedance take has 145 frames, so quote it at 6.04 s: **3,097, not 2,697**. Whether the bill rounds the same way, or bills the 145 frames (about 2,714), is unverified. Budget the 3,097.
- **The resolution preset now changes the quote.** On 2026-11-11 `1k` and `4k` quoted the same. Use today's numbers.
- **Turbo conflict.** The docs say the Turbo endpoint has "premium quality automatically applied" and has its own per-frame rate [std], and that `turbo` and `premium_quality` left the standard endpoint on 2026-02-27 [log]. The route still takes both and quotes turbo 0.6× and premium 1.2×. What the bill and the look follow is unverified.
- **Preview.** `preview: true` "Upscales and bills only the first frames. A longer source is cut server-side; send the whole clip" (Route, 2026-12-03). The 2026-11-11 schema said "the first 12 frames" (client research note). It needs a real creation to quote. Inference: about 297 + 12 × 16.7 ≈ 500 at `1k`, at most 697 if it bills a whole second. `magnific` and `magnific_precision` only; no ProRes on a preview.
- **Comparison for 6 s 9:16** (Route quotes by the shot-maker, 2026-12-03, `jobs/Brand B-example-variacije-2026-12-03/log.md`): Seedance 2.5 at 720p straight **2,640**; at 1080p native **4,740**; at 480p **1,200**. 480p plus a `1k` upscale is 3,897 at the 6 s quote, or **4,297 at the 6.04 s quote**. That is 1,657 more than 720p straight and 443 under 1080p native.
- **Spend gate:** quote every call at the take's real length (frames ÷ fps, from ffprobe) before the gate, not at the length you asked Seedance for.

## Settings

| Setting | Modes | What it does | Faithful or adds detail |
|---|---|---|---|
| `mode` | all | `magnific_precision`: "diffusion-based… faithful detail recovery", no creativity or flavor controls [prec], [log]. `magnific`: Creative, with creativity and flavor [std]. `topaz`: Topaz Starlight and other Topaz models, "generative detail synthesis" (client research note) | Precision is the faithful one. Creative is faithful only at `creativity` 0. Topaz Starlight and Astra are generative |
| `targetResolution` | all; required on Magnific modes | Output width, 640–3840 (Route) | Neutral |
| `magnificResolution` | Magnific modes | Preset `720p`/`1k`/`2k`/`4k`; sets the per-frame price (Route, [std]). How it interacts with `targetResolution` is not documented. Inference: use `1k` for a 1080-wide output | Neutral |
| `strength` | `magnific_precision` | 0–100, default 60. "0 returns the original video, 100 returns the fully upscaled result"; values in between blend. Ignored with `fps_boost` [prec-api]. Magnific suggests 60, or 20–40 for subtle enhancement [prec] | Lower stays closer to the source (and softer) |
| `creativity` | `magnific` | 0–100, default 0. "Higher values introduce more AI-generated detail"; start at 0 for faithful enhancement [std] | **Adds detail above 0** |
| `flavor` | `magnific` | `vivid` (API default): "enhances colors and adds more detail". `natural`: "preserves the original color palette… for faithful reproduction" [std] | `vivid` adds detail and colour; `natural` is faithful. Set it every time: the default is vivid |
| `sharpen` | Magnific modes (Topaz 0–1) | 0–100, default 0; "Higher values increase edge definition" [std-api] | Changes edges; no new content (inference) |
| `smartGrain` | Magnific modes | 0–100, default 0; film-grain texture "for footage that should retain a filmic quality rather than appearing digitally smooth" [std] | Adds grain, not objects (inference) |
| `fpsBoost` | Magnific modes | Default false. "Increases the video frame rate for smoother motion" and the frame count [std]; 1.6× frames billed [prec-api]; on Precision it overrides `strength` [prec-api]. Target rate: no primary source found (a search summary said 24 to 48, unverified) | Invents in-between frames (inference) |
| `premiumQuality` | `magnific` | No description beyond "magnific only" (Route); ×1.2 in the quote. What it changes: no primary source found | Unknown |
| `turbo` | `magnific` | Faster, "premium quality automatically applied" [std]; ×0.6 in the quote | Unknown, see the Turbo conflict |
| `preview` | Magnific modes | Upscales and bills only the first frames (Route) | Neutral |
| `proResOutput` | Magnific modes | Adds a ProRes 422 HQ `.mov` master (Route) | Neutral |
| `folderReference` | all | Where the result is saved (Route) | Neutral |
| Topaz only | `topaz` | `upscaleFactor` 1–8, `targetFps` 0–60 (0 keeps the source's), `enhancementModel` (`proteus`, `artemis`, `nyx`, `rhea`, `gaia`, `colorize`, `dione`, `theia`, `iris`, `themis`, `starlightFast2`, `astra2`, `starlightPrecise26`), `frameInterpolation` `apollo`/`chronos`, `focus`, `details`, `compression`, `recoverOriginalDetailValue`, `noise`, `focusFixLevel`, `auto`, `halo`, `prenoise`, `preblur`, `blur`, `grain`, `grainSize`, and `astraPrompt`, `astraCreativity` ("how much new detail to invent", default 0.5), `astraRealism`, `astraSharp` for Astra 2 (Route) | Astra and Starlight add detail |

**Frame rate.** Without `fpsBoost` the output keeps the input's frames: the bill counts the input's frames and only `fpsBoost` raises the count [std], [prec-api] (inference that the rate is unchanged; untested). `fpsBoost` gives a higher, unstated rate. For a 30 fps Meta timeline, conform the 24 fps upscale in the edit.

**Faithful settings for a product or face shot** (from the docs, untested by us):
- `mode: "magnific_precision"`, `magnificResolution: "1k"`, `targetResolution: 1080`, `strength: 60` (or 40 if the preview shows invented texture), `sharpen: 0`, `smartGrain: 0`, `fpsBoost: false`, `proResOutput: false`. Same price as Creative at `1k`.
- If Creative is used instead: `creativity: 0`, `flavor: "natural"` (never leave the vivid default), `sharpen: 0`, `smartGrain: 0`, `fpsBoost: false`, no `turbo` or `premiumQuality` until either is tested.

## How to iterate

- **Preview first** on the first upscale of a job: `preview: true` with the same settings, then compare the logo, the product's text and the faces against the 480p frames at the same frame number. Then run the full clip.
- **Invented texture** on a product or face: lower `strength` (Precision), or go back to `creativity` 0 and `natural` (Creative). Raise `sharpen` or `smartGrain` only in steps of about 10 after the look is faithful (Magnific: "start with low values and increase gradually" [std]).
- **Check after download:** size (1080 wide; crop or scale to exactly 1080×1920), frame count equal to the source's, and frame rate.

## What we learned

- 2026-12-03: nothing tested yet. A client job (2026-11-11) planned a Precision upscale but ran no upscale on Magnific. The first run adds its dated lines here: the real bill against the 6.04 s quote, the output size, the frame rate, and how Precision handled the product.

[std]: https://docs.magnific.com/api-reference/video/video-upscaler/overview.md
[std-api]: https://docs.magnific.com/api-reference/video/video-upscaler/upscale-video.md
[prec]: https://docs.magnific.com/api-reference/video/video-upscaler-precision/overview.md
[prec-api]: https://docs.magnific.com/api-reference/video/video-upscaler-precision/upscale-video.md
[log]: https://docs.magnific.com/changelog/2026

## Needs a browser

- https://www.magnific.com/ai/docs/video-upscaler (403): max input length and size, the `fpsBoost` target rate, what premium quality changes.
- https://www.magnific.com/ai/video-upscaler (403): the "up to 8 seconds" limit and the frame rates offered.
- https://www.freepik.com/ai/docs/magnific-precision-video-upscaler (403): whether fps boost doubles the rate, and the Precision limits.
