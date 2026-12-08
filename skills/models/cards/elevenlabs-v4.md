# ElevenLabs Eleven v4

Checked: 2026-11-12 · Routes: ElevenLabs connector (Flows), `creative_generate_speech` with `eleven_v4`; Magnific `audio_tts` with `eleven_v4` (price checked only) · Sources: the connector's own v4 guide and schema (`creative_get_model_guide` and `creative_get_model_schema` for `eleven_v4`, read 2026-11-12); [v4 changelog][v4log]; [audio tags][tags]; our test (accent-test, 2026-11-12). "Unverified" marks the rest.

Model ids: `eleven_v4` (ElevenLabs connector, Magnific)

Sound effects, music and the voice changer work as in `elevenlabs-v3.md`.

## Use it for

- Speech with audio tags: emotion, delivery and pauses written into the text. It's the connector's default speech model (connector guide).
- **A foreign accent on a Slovenian line.** Spell the line with sound-alike syllables in the accent's own script, then have a native voice of that language read it with no accent tag. Tested 2026-11-12 for a Chinese accent; the user's verdict: "Yes, it works". The recipe is under Prompt shape.

## Use something else for

- An accent from a tag or an accented voice. v4 reads Slovenian text with clean Slovenian pronunciation. `[strong Chinese accent]` on the voices Oolong (Chinese-accented English) and Arthur (native Mandarin) gave 4 takes, and the user rejected all 4. The user later said the chat player wouldn't play for them, so that verdict may not rest on listening.
- An accent from Voice Design (`creative_design_voice`, `eleven_ttv_v3`). The connector's language check refuses Slovenian sample text as Serbian ("looks like it's written in 'sr'"), even with distinctly Slovenian words. With an English sample it made 3 voices, and the user found the accent in none of them.
- Pace: v4 has no speed setting. Use `[slowly]` and `[pause]` (connector guide).

## Inputs, limits and cost per route

| | ElevenLabs connector (Flows) | Magnific `audio_tts` |
|---|---|---|
| Model id | `eleven_v4` | `eleven_v4`, also `eleven_v4_turbo` |
| Text per request | Unverified | 10,000 characters (tool schema) |
| Settings | `language_code` (BCP-47), `stability` (default 0.5), `similarity`. Leave voice settings out of a new voiceover (schema) | `stability`, `similarityBoost`; `speed` is ignored on v4 |
| Voices | `voice_id` from `creative_list_voices` | integer `voiceId` from `audio_voices_list`, a different catalog |
| Cost | 1 credit per character, tags included: a 62-character prompt cost 62 credits per take, 13 Chinese characters cost 13 (2026-11-12). `estimate_only: true` prices the exact prompt and charges nothing | `simulate_cost`: 4 credits for the 13-character line (2026-11-12, not run) |

## Prompt shape

- The prompt is the spoken text. Tags go in square brackets right before the words they colour, and each holds until the next tag. Write plain words without hyphens: `[high voice]`, not `[high-pitched]` (connector guide; full list in [audio tags][tags]).
- Pronunciation: IPA between slashes, as in `Meet /ʃɪˈvɔːn/` (connector guide). Untested by us.
- **Accent recipe** (tested 2026-11-12):
  1. Write the line as sound-alike syllables in the accent language's script, the way that language spells foreign names. Use the Slovenian pronunciation: final `-l` sounds `-u` (dobil → 多比乌), and a final `-m` the language lacks becomes its nearest sound (sem → 森).
  2. Pick a native voice of that language. Add no accent tag; the language's own sounds and tones are the accent.
  3. Example: `耐斯，图，米特，尤！` (nài sī, tú, mǐ tè, yóu) for "Nice to meet you!", read by a native Mandarin library voice, 2.8 s. (A made-up example; the shape is what matters.)

## How to iterate

1. Price the exact final prompt with `estimate_only`. Tags count as characters, so a prompt changed after the estimate costs more.
2. Two takes per call (`generations_count: 2`).
3. Save every take as a file. `creative_generate_speech` returns no file link, and the chat player may not play for the user. `creative_show_flow_results` with the run's `session_ids` returns each take's `content_url` (signed, it expires): download it into `raw/` and send it with `SendUserFile`.
4. If the accent is too heavy to understand, change one syllable's character at a time.

## What we learned

- 2026-11-12, accent-test: accent tags and accented voices gave clean Slovenian; Voice Design refused Slovenian text twice, and the budget gate counted both refused calls; sound-alike Chinese characters read by a native Mandarin voice gave the accent, for 13 credits a take.
- 2026-11-12, accent-test: the user couldn't play takes in the connector's chat player; files from `creative_show_flow_results` reached them.
- 2026-11-02, big-head P01 Black Friday ad: "Black Friday" inside a Slovenian line read right on `eleven_v4` with the English spelling (the user's pick); the respelling "Blek Frajdej" on `eleven_v3` sounded wrong.

[v4log]: https://elevenlabs.io/docs/changelog/2026/9/28
[tags]: https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4
