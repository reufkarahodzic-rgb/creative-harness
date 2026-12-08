# ElevenLabs Eleven v3 + voice changer

Checked: 2026-11-04 · Routes: ElevenLabs connector (Flows): text to speech `eleven_v3`, then voice changer `eleven_multilingual_sts_v2` (Brand A Film 3, the user's choice) · Sources: ElevenLabs docs, linked per claim; our filmkit tests and route facts (Brand A Film 3, 2026-10). "Unverified" marks the rest.

Model ids: `eleven_v3` (text to speech), `eleven_multilingual_sts_v2` (voice changer)

**Newer model.** Eleven v4 came out on 2026-09-28 ([changelog][v4log]), and ElevenLabs recommends it over v3 ([v3 FAQ][v3faq]). The Flows docs disagree on whether Flows has it ([overview][flows] yes, [speech API][flowsapi] no). Our connector has it (2026-11-12); v4 has its own card, `elevenlabs-v4.md`, and this one stays for v3.

## Use it for

Expressive, emotional character dialogue ([v3 FAQ][v3faq]). On Film 3: every Slovenian line, read by a Slovenian voice clone of the team's narrator (the clone's id lives in the job config, passed as `source_voice_id`), and re-voiced per character (route, 2026-10).

## Use something else for

- Sound effects and music: our ElevenLabs connector makes no music, image or video (route, 2026-10). Sound effects: Magnific `audio_sfx_generate` (ElevenLabs model), `durationSeconds` set to the job's duration. Music: Magnific `audio_music_generate` or ElevenLabs Music.
- Professional Voice Clones: not fully optimized for v3; the docs suggest v4 ([best practices][bp]). The Slovenian clone's type: unverified.

## Inputs, limits and cost per route

| | Text to speech `eleven_v3` | Voice changer `eleven_multilingual_sts_v2` |
|---|---|---|
| Per request | 5,000 characters, about 5 minutes ([models][models]) | 5 minutes ([voice changer][vc]); files under 50 MB ([guide][vcguide]) |
| Languages | 70+, Slovenian (`sl`) included ([models][models]) | 29 languages: Croatian and Slovak yes, **Slovenian not listed** ([models][models]). Output keeps the input's language and accent ([guide][vcguide]). Film 3 runs Slovenian through it anyway (route, 2026-10) |
| Settings | On Flows, v3 takes `language_code` and one voice setting, `stability` ([Flows API][flowsapi]). Speaker Boost and Speed don't work on v3. Lower stability widens the range. Too low turns random and rushed, too high monotone. About 50% is the usual start ([TTS guide][ttsguide]) | API: `voice_settings`, `seed`, `remove_background_noise` ([API][vcapi]) |
| Cost | 1 credit per character on the website; the API is discounted ([cost FAQ][v3cost]) | 1,000 characters per minute of audio ([voice changer][vc]) |

- Flows bills each node run like the standalone tool ([Flows][flows]). Real cost: unverified.
- One character's take must fit 5,000 characters and 5 minutes. Split longer parts.
- Scribe v2 (speech to text) rates Slovenian "high accuracy", 5-10% word error rate. It gives word timestamps and takes `language_code` `sl` ([speech to text][stt], [API][sttapi]). Our tool: `creative_transcribe_audio` (tool list, 2026-11-04), Scribe version unverified.

## Prompt shape

- Each line carries its v3 tags in `delivery:` (route, 2026-10).
- Tags go in square brackets where the delivery should change: emotions (`[curious]`, `[crying]`), direction (`[whispers]`, `[shouts]`), reactions (`[laughs]`, `[sighs]`) ([audio tags][tags]).
- The docs apply their v4 advice to v3. Tags land best when the voice already has that delivery in its training. A serious voice may ignore playful tags. Experimental tags (accents, singing) vary by voice. Write clear descriptions like `[low, gravelly voice]`, or a tag may play as a sound effect ([best practices][bp]).
- Ellipses add pauses and weight; CAPS add emphasis. SSML `<break>` doesn't work on v3 ([best practices][bp]).
- `[short pause]` and `[long pause]` appear in the docs only in the Enhance prompt's tag list ([best practices][bp]).
- Minimum prompt length: no vendor doc found.

## How to iterate

Our practice (filmkit, Brand A Film 3, 2026-10):

1. One `voice_id` per character for the whole film, recorded in the film's spec.
2. Record one take per character: all its lines in the narrator clone's voice, separated by `[long pause]`, with `language_code: sl`. Generate 2-4 takes.
3. The TTS node passes on only its last take. To convert another, pin it with `creative_add_flow_asset_node` (its `generation_id`) and wire that node into its own changer.
4. Judge the converted take, never the source take. Register the best.
5. Cut the converted take at the line starts found in the clean source take.
6. Transcribe each piece; it must hold only its own line.
7. A synced line must roughly fit its window. Filmkit time-stretches within 0.82-1.2×.

## What we learned

- 2026-10, Brand A Film 3: the changer keeps timing 1:1 but fills pauses with breath, so cut points come from the narrator's take. Docs: it follows the input's cadence ([guide][vcguide]).
- 2026-10, Brand A Film 3: the changer roughly halves a shouted read (outside listener: narrator 9/10, the monster 5/10). The docs say the opposite: it replicates shouting accurately ([guide][vcguide]).
- 2026-10, Brand A Film 3: the "CRIER" EQ and compression chain (`films/example-film-v2/build/open2_mockup.py`) brings a shouted read back to 8.5/10.
- 2026-10, Brand A Film 3: the Flows changer node takes no stability or style settings; the API takes `voice_settings` ([API][vcapi]).
- 2026-10, Brand A Film 3: ElevenLabs Scribe checks Slovenian words far better than local Whisper.
- 2026-10-08, web-shop ad: write numbers and domains out as words in the line's language (75 becomes "seventy-five" in English; a domain is spoken word by word). To fix one word, re-read only its sentence with the sentence before as context, and splice it in at the pauses.
- 2026-10-19, Brand A Film 2: check generated lines without a prompt. A Whisper check with the script as `initial_prompt` passed takes that dropped "jih". Transcribe each line alone and inside a reel of all lines; pitch with Praat PSOLA, not asetrate ("Dela" became "Delo").
- 2026-10-19, Brand A Film 2: the narrator stressed a word on the wrong syllable. Write the stressed vowel doubled in v3 prompts (captions keep the normal spelling), and check the stress by loudness, not Whisper.
- 2026-10-19: `estimate_only` priced a 48-take run without warning that the balance was short; check the balance separately.
- 2026-11-02, big-head persona ads: one take often drops or changes words; pick takes by Whisper word timings.

[models]: https://elevenlabs.io/docs/overview/models
[v4log]: https://elevenlabs.io/docs/changelog/2026/9/28
[v3faq]: https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/what-is-eleven-v3-alpha
[v3cost]: https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-much-does-it-cost-to-generate-using-eleven-v3-alpha
[bp]: https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices
[tags]: https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4
[ttsguide]: https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech
[flows]: https://elevenlabs.io/docs/eleven-creative/products/flows
[flowsapi]: https://elevenlabs.io/docs/api-reference/flows/text-to-speech/create
[vc]: https://elevenlabs.io/docs/overview/capabilities/voice-changer
[vcguide]: https://elevenlabs.io/docs/eleven-creative/playground/voice-changer
[vcapi]: https://elevenlabs.io/docs/api-reference/speech-to-speech/convert
[stt]: https://elevenlabs.io/docs/overview/capabilities/speech-to-text
[sttapi]: https://elevenlabs.io/docs/api-reference/speech-to-text/convert
