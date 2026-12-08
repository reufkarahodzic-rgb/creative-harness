# ElevenLabs Music v2.5

Checked: 2026-11-25 · Routes: Higgsfield, model `elevenlabs_music_v2_5` (quoted with `estimate_audio_cost`; generation untested by us; other routes not checked) · Sources: ElevenLabs [music docs][el-docs], [prompting best practices][el-bp], [Compose API][el-api], [Music v2.5 launch post][el-blog], [model-specific music terms][el-terms]; Higgsfield's catalog (`models_explore`, 2026-11-25) and [ownership help page][hf-own].

Model ids: `elevenlabs_music_v2_5` (Higgsfield)

**Tags:**
- **ElevenLabs** and **Higgsfield** mark linked pages.
- **Route** marks the catalog read on 2026-11-25 or a quote.
- **Inference** marks our own reading.
- Anything else says unverified.

## Use it for

- Instrumental beds for ads, prompted by genre, BPM, key and arrangement. Music v2.5 is ElevenLabs' "most advanced music model" [el-docs].
- v2.5 against v2: "Songs sound more layered and complex, with better, more natural-sounding instruments", with "more movement", and they "hold together all the way through" [el-blog].

## Use something else for

- **Exact section timing.** On ElevenLabs' own API, a `composition_plan` sets section lengths, and for v2 and v2.5 "section durations are always enforced" [el-api]. Higgsfield exposes no composition plan (Route), so timing on this route comes from prompt words only, and how well they hold is unverified. Cut to picture in the edit.
- **A sound-alike of a real song or artist.** ElevenLabs: "The one thing you can't take with you is a track built on another artist's song"; downloads of such tracks are blocked [el-blog].
- **Film, TV, radio or game placement.** These are outside the media rights of ElevenLabs' self-serve tiers [el-terms]. How that applies through Higgsfield is unverified.

## Inputs, limits and cost per route

| | Higgsfield `elevenlabs_music_v2_5` |
|---|---|
| Fields | `prompt`; `duration` **required**, 3–600 s; `force_instrumental` (default false); `lyrics` (custom lyrics, "up to 120 seconds"; omit for prompt mode); `batch_size` 1–4 variations (Route) |
| Not exposed | `composition_plan`, `seed`, `output_format` (Route) |
| Cost | Quote 2026-11-25: **6.54 credits for 45 s**, `force_instrumental: true`, `batch_size` 1 (the lead; `example-project/jobs/brand-a-example-job/spend.jsonl`, call 81). Unverified: whether it scales by the second or by the started minute, and whether `batch_size` multiplies it. Quote the exact call |
| Output | Format on Higgsfield unverified. ElevenLabs gives MP3 at 44.1 kHz, 128–192 kbps, and WAV [el-docs]; the API's `auto` format is mp3_48000_192 for v2 models [el-api] |

**ElevenLabs' own limits:**
- **Length:** 3 s to 5 minutes on the capability page [el-docs], but `music_length_ms` "Must be between 3000ms and 600000ms" in the API [el-api]. ElevenLabs contradicts itself; Higgsfield allows 600 s (Route).
- **Seed:** reproducibility "is not guaranteed" [el-api].
- **Model ids:** `music_v1` is deprecated (removal 2027-01-31); `music_v2` stays available [el-docs] [el-blog].

**Licence:**
- **Higgsfield:** "You own your outputs". Its Terms "do not restrict commercial use of outputs", and "There is no separate commercial license to purchase". Indemnity against IP claims is "available on the Enterprise plan only". The page doesn't mention third-party model terms [hf-own].
- **ElevenLabs:**
  - "Eleven Music is cleared for nearly all commercial uses", including advertisements [el-docs].
  - Self-serve tiers: "All online and offline commercial use permitted, except film, TV, radio, and Studio Games"; attribution is required only on Free [el-terms] (last updated 2026-10-09).
  - The music terms also require users to review Output for clearance before publishing, and bar building a music library from it (search excerpt of [el-music-terms]; unverified).
- **Inference:**
  - Paid Reels and TikTok ads are online commercial use, allowed under both sets of terms.
  - Whether ElevenLabs' tier table binds output made through Higgsfield is addressed by neither.
  - An instrumental bed is not a realistic AI person, voice or scene, so it needs no AI label of its own.

## Prompt shape

ElevenLabs' advice [el-bp]:
- **Decide everything up front.** "Decide genre, mood, instruments, tempo, and era before the model decides for you." Anything left open gets "the most statistically likely choice".
- **Give tempo and key.** "The model accurately follows BPM and often captures the intended musical key." Write "130 BPM", "in A minor".
- **Narrate the arrangement in order,** with "start with", "then", "bring in". Mark silences explicitly, or the model fills them.
- **No vocals.** Add "instrumental only", and on Higgsfield also set `force_instrumental: true`, which on the API "guarantees" an instrumental [el-api].
- **Length.** Write it ("60 seconds") as well as setting `duration` (*inference*: prompt and field agree).
- **ElevenLabs' instrumental examples:** "dreamy guitar loop, 140 BPM, F sharp minor, emo trap, four bars, instrumental"; "boom bap drum break, 90 BPM, dusty and swung, four bars, no melody — just drums".

**Skeleton for a chase bed** (brand-a-example-job). This is ElevenLabs' format; the music choices are examples to settle at the option stop:

```text
Instrumental only, no vocals. A 45-second driving chase cue for a video-game-style police chase ad. Modern trap and breakbeat hybrid with dark analog synths, 126 BPM, in F minor.
Start with a ticking closed hi-hat and a pulsing sub-bass synth arpeggio. At 0:04 bring in a hard breakbeat with punchy 808 kicks and snappy snares, and a gritty detuned synth riff. At 0:16 add rising synth stabs and short siren-like synth swells, the energy climbing.
At 0:24 everything cuts to silence for one beat, then a soft filtered pad only, calm and warm, no drums, until 0:34.
From 0:34 a short triumphant synth-brass hit and a low boom, then a clean ending at 0:38. Silence after 0:38.
```

- Keep game names, artist names and song titles out of the prompt (*inference*: Higgsfield's IP filter blocks "recognizable IP" ([enterprise help][hf-issues]), and ElevenLabs blocks tracks "built on another artist's song" [el-blog]).
- "Siren-like synth swells" asks for a musical colour. Real sirens come from our sound-effects layer.

## How to iterate

- **One prompt, two variations.** `batch_size: 2` (once its price is quoted) gives two variations of one prompt, a cheaper way to choose than two separate calls if `batch_size` isn't billed per variation. Unverified until quoted.
- **Check the file.** Measure the returned length, find where the cut at 0:24 actually lands, and fit the bed to the locked rough cut in the edit (trim, fade, or cut on a bar line). Prompt timing is unverified on this route.
- **A fix is a new call.** No editing or extending of a track is exposed on Higgsfield (Route).

## What we learned

- 2026-11-25, brand-a-example-job (card written, no generation yet): Higgsfield quotes 6.54 credits for a 45 s instrumental; its catalog has no composition plan, so section timing rests on prompt wording.

[el-docs]: https://elevenlabs.io/docs/overview/capabilities/music
[el-bp]: https://elevenlabs.io/docs/overview/capabilities/music/best-practices
[el-api]: https://elevenlabs.io/docs/api-reference/music/compose
[el-blog]: https://elevenlabs.io/blog/music-v2-5-model
[el-terms]: https://elevenlabs.io/eleven-music-model-specific-terms
[el-music-terms]: https://elevenlabs.io/music-terms
[hf-own]: https://higgsfield.ai/creator-hub/help-center/account-and-privacy/who-owns-my-generations-and-can-i-use-them-commercially
[hf-issues]: https://higgsfield.ai/enterprise-help-center/support/issues
