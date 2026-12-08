# Google Lyria 3 and Lyria 3 Pro (music)

Checked: 2026-11-11 · Routes: Magnific `audio_music_generate`, model `google-lyria-3` (80 credits) or `google-lyria-3-pro` (160 credits); Magnific REST `POST /v1/ai/music-generation/lyria-3`, `model` `clip` (default) or `pro` [mag3] · Sources: Google [Vertex model page][vertex], [AI Studio music guide][studio], [AI Studio model page][studiopro], [Lyria 3 Pro launch post][blog], [Lyria 3 Pro prompting guide][guide], [Lyria prompt guide][pguide], [DeepMind prompt guide][dm]; Magnific [Lyria 3 API][mag3], [overview][mag3o], [older Google Lyria API][magly], [changelog][maglog], [pricing][magprice], [terms of use][magtou]; Magnific pages that return 403 to our fetcher, read from search-engine excerpts on 2026-11-11: [audio credits][magcred], [audio tools][magtools], [AI Products Terms][magai], [music generator][magmusic]. No generation run yet.

Model ids: `google-lyria-3`, `google-lyria-3-pro` (Magnific)

Tags: **Google** and **Magnific** mark linked vendor docs, **Excerpt** a Magnific page we could only read as a search excerpt, **Route** a `simulate_cost` quote on 2026-11-11, **Inference** our reading. Anything else says unverified.

**Which model is which (read first).** Google ships two Lyria 3 models: Lyria 3 Clip (`lyria-3-clip-preview`), max 30 s, and Lyria 3 Pro (`lyria-3-pro-preview`), max 184 s [vertex]. Magnific's REST endpoint picks them with `model: clip | pro` [mag3]. Magnific's credit table lists "Google Lyria 3 up to 30'' 80 credits / song" and "Google Lyria 3 up to 180'' 160 credits / song" (Excerpt, [magcred]). The connector quotes `google-lyria-3` at a flat 80 and `google-lyria-3-pro` at a flat 160 at every length (Route). **Inference:** `google-lyria-3` is the 30 s Clip and `google-lyria-3-pro` is the long Pro model. The quote tool does not check length (1 s and 300 s both quote 80), so an 80-credit quote for 180 s does not mean a 180 s track.

## Use it for

- **Pro (`google-lyria-3-pro`):** full tracks up to 180 s on Magnific (Excerpt, [magcred]), with sections set by timestamps in the prompt [guide] [pguide].
- **Clip (`google-lyria-3`):** 30 s sketches to test a sound before paying for Pro. Google's own advice is to try ideas on Clip before full songs [studio].
- **Our use, brand-a-example-story (2026-11):** a 180 s instrumental bed for a Slovenian comedic story ad, muted and quirky to 1:36, warmer after, no vocals, ducked under the voice-over at −20 dB in our mix. Route: `google-lyria-3-pro`, 160 credits a take. 180 s is at Magnific's 180'' tier ceiling; Google allows 184 s [vertex].

## Use something else for

- **Anything over 180 s:** split it or use another model. ElevenLabs Music on Magnific: "Tracks can be up to 3 minutes long" (Excerpt, [magtools]); "600 credits/30s" [magprice]. No card yet.
- **Slovenian vocals:** vocals and lyrics cover English, German, Spanish, French, Hindi, Japanese, Korean and Portuguese [vertex]. Slovenian is not listed.
- **Negative prompts and a fixed seed:** Lyria 3 doesn't support negative prompting [vertex], and Magnific's Lyria 3 endpoint has no `negative_prompt` or `seed` [mag3]. Magnific's older `google-lyria` model takes both but makes "a single track with a fixed duration of 30 seconds" [magly]; it is valid on the connector at 80 credits (Route). Its Google version: unverified.
- **Editing or extending a track:** "Music generation is single-turn"; editing a track over several prompts isn't supported [studio].
- **Hitting frame-exact cue points:** length is prompt-driven, not a parameter [studio] [guide]. Cut to picture in the edit.
- **Named-artist sound-alikes:** prompts asking for specific artist voices or copyrighted lyrics are blocked [studio]; a named creator is taken as "broad inspiration" [blog].
- **Stems:** no Google or Magnific doc mentions stems. Outputs are listed as audio (MP3) and lyrics text [studiopro].

## Inputs, limits and cost per route

| | Magnific `google-lyria-3` (Clip, Inference) | Magnific `google-lyria-3-pro` (Pro, Inference) |
|---|---|---|
| Max length | 30 s: Google "always generates a 30-second clip" [studio]; Magnific "up to 30''" (Excerpt, [magcred]) | 184 s at Google [vertex]; "up to 180''" on Magnific (Excerpt, [magcred]); "up to 3 minutes" [blog] |
| Min length | No doc found | No doc found |
| Length control | Fixed | Prompt-driven: write the length ("a 2-minute song") or timestamps [studio] [guide]. Magnific's REST body has no duration field [mag3]. The connector requires `durationSeconds` (Route); whether it reaches the model is unverified |
| Prompt | 10 to 2,000 characters [mag3] | Same |
| Reference images | Optional `reference_images`, PNG, JPEG or WebP by public URL, to steer mood and style [mag3]. Google: up to 10 images [studio]. Connector field: unverified | Same |
| Vocals | Vocals, instrumental mode, generated lyrics and your own lyrics all supported [vertex]. No vocals switch: write "instrumental" in the prompt [guide] [studio] | Same |
| BPM, key, intensity | Prompt text only, no parameters on Magnific [mag3]. Google lists BPM and intensity (Clip), plus duration (Pro), as structure controls [vertex], set in the prompt [pguide] | Same |
| Negative prompt, seed | No [vertex] [mag3] | No |
| Outputs per call | 1 clip per prompt [vertex]. Magnific returns a `generated` array [mag3]; count unverified | Same |
| Format | MP3, 192 kbps, 44.1 kHz [vertex]. Conflict: the AI Studio model page says 48 kHz stereo [studiopro]. Magnific names no format [mag3o] | Same |
| Same prompt twice | "Results can vary between calls, even with the same prompt" [studio] | Same |
| Cost (Route) | 80 credits at 30, 60, 120 and 180 s | 160 credits at 30, 60, 120 and 180 s |
| Cost (Magnific docs) | 80 credits / song, up to 30'' (Excerpt, [magcred]) | 160 credits / song, up to 180'' (Excerpt, [magcred]). Pricing page: "Google Lyria 3. 160 credits/song", no tier named [magprice] |

- Other music ids the connector accepts (Route): `google-lyria`, 80 credits. Rejected: `google-lyria-2`, `google-lyria-3-clip`, `google-lyria-3.5`, `elevenlabs`, `elevenlabs-music`, `elevenlabs-music-v1`, `elevenlabs-music-v2`, `eleven-music`, `music-v1`. Whether ElevenLabs Music has a connector id: unverified.
- Google status: both Lyria 3 models are Preview, released 2026-03-25, with no discontinuation date listed [vertex]. Google's music guide now leads with Lyria 3.5 (`lyria-3.5`) [studio]; the connector rejects `google-lyria-3.5` (Route).
- **Watermark:** "All Lyria 3 and Lyria 3 Pro outputs are embedded with SynthID" [blog], "imperceptible to the human ear" [studio]. Vertex also lists Content Credentials (C2PA) [vertex]; whether Magnific's file keeps them is unverified.
- **Licence, Google:** Preview, but "Customers may elect to use it for production or commercial purposes", under Google's Pre-GA Offerings Terms [vertex].
- **Licence, Magnific:** AI Products Terms (Excerpt, [magai]): a paid subscriber owns the Output "provided that their Subscription remains active"; Magnific doesn't guarantee exclusivity; third-party model providers' terms are incorporated by reference; the user takes responsibility for claims from Input and Output. The terms also bar the ElevenLabs-based Music Generator's output from streaming platforms and from sale as standalone audio (Excerpt, [magai]); whether that covers Lyria is unverified. Pricing [magprice]: Premium lists "Commercial AI license"; Plus and Pro list "Commercial AI license + music rights". Our plan: unverified. Indemnity in the terms of use doesn't apply to AI output [magtou].
- **Label (Inference):** our AI-label law names realistic AI-made people, voices and scenes. An instrumental bed is none of those, and SynthID marks it anyway.

## Prompt shape

Google's frame: "[Genre & style] + [Mood] + [Instrumentation] + [Tempo & rhythm] + [Vocal style & language] + [Lyrics]" [pguide] [guide].

- **Genre and era:** lead with the genre and give an era ("early 90s hip-hop") [dm] [guide].
- **Instruments:** name them, or Lyria picks genre defaults [guide] [dm].
- **Tempo and key:** write the BPM ("120 BPM") and the key of a section ("A major") [pguide]. Pro also takes tempo as plain words [guide].
- **No vocals:** say "Instrumental only, no vocals" explicitly [studio]; "Specify 'instrumental'" [guide] [pguide].
- **Structure:** timestamps in `[mm:ss - mm:ss]` form, each section with its instruments and an intensity rating like "Intensity: 1/10 (Very low)" [pguide]. Pro takes intros, verses, choruses and bridges [blog].
- **Detail:** "The more detail you provide, the better Lyria understands your prompt" [guide].
- **Language:** prompts in English (Inference; Slovenian isn't a listed language [vertex]).

Skeleton for the brand-a-example-story bed. Google's format; the music choices are examples to be decided at the option stop:

```
Quirky, understated comedic underscore for a story-driven ad. Instrumental only, no vocals. 3 minutes long. [genre and era]. [2-4 instruments]. Around [BPM] BPM, [key].
[0:00 - 1:36] Muted and quirky: [sparse instruments, playful rhythm]. Intensity: 3/10.
[1:36 - 3:00] Warmer: [what joins, e.g. soft strings or piano], same tempo, fuller but still gentle. Intensity: 5/10. Ends on a held chord at [3:00].
```

- Write the length and timestamps into the prompt even when `durationSeconds` is set, since the REST API takes length only from the prompt [mag3] [studio] (Inference).
- Under a voice-over, keep the arrangement sparse and leave the speech range clear (Inference; no vendor doc). The −20 dB ducking happens in our mix, not in the model.

## How to iterate

- **Cheapest test first:** one or two 30 s Clip calls (80 credits each) to settle the instruments and feel of each half, as Google suggests [studio]. How well Clip predicts Pro is unverified.
- **Then Pro:** at most two 180 s takes at 160 credits each, with one change between them. No editing or extending: a fix is a new call [studio].
- **Check the file:** measure the returned length and look at where the turn lands. Length is prompt-driven [studio], and how closely Pro follows timestamps is unverified. Trim, fade or cut to 1:36 in the edit.
- **Fallback if the turn won't land (Inference):** two Pro calls, a 96 s muted piece and an 84 s warm piece, crossfaded at 1:36. 320 credits.
- **Budget sketch for the lead (Inference):** 2 Clip tests (160) + 2 Pro takes (320) + 1 Pro reserve call (160) = 640 credits.

## What we learned

- 2026-11-11, card written for brand-a-example-story: the connector quote doesn't check length (`google-lyria-3` quotes 80 at 1, 30, 180 and 300 s). Read the length limit from this card, not from the quote.

[mag3]: https://docs.magnific.com/api-reference/music-generation/lyria-3/generate
[mag3o]: https://docs.magnific.com/api-reference/music-generation/lyria-3/overview
[magly]: https://docs.magnific.com/api-reference/music-generation/google-lyria/generate
[maglog]: https://docs.magnific.com/changelog/2026
[magprice]: https://www.magnific.com/pricing
[magtou]: https://www.magnific.com/legal/terms-of-use
[magcred]: https://www.magnific.com/ai/docs/magnific-audio-credits
[magtools]: https://www.magnific.com/ai/docs/audio-tools
[magai]: https://www.magnific.com/legal/ai-products
[magmusic]: https://www.magnific.com/ai/music-generator
[vertex]: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/lyria/lyria-3
[studio]: https://aistudio.google.com/docs/music-generation
[studiopro]: https://aistudio.google.com/docs/models/lyria-3-pro-preview
[blog]: https://blog.google/innovation-and-ai/technology/ai/lyria-3-pro/
[guide]: https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-lyria-3-pro
[pguide]: https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/music/music-gen-prompt-guide
[dm]: https://deepmind.google/models/lyria/prompt-guide/
