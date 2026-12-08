# ElevenLabs voice (text to speech)

Source: `creative_get_model_guide("eleven_v4")` (the family guide), `creative_get_model_schema("tts", …)` for `eleven_v4` and `eleven_multilingual_v2`, and the `creative_generate_speech` and `creative_list_voices` tool definitions, read 2026-11-14. `node_type`: `tts`.

Model ids: `eleven_v4`, `eleven_v3`, `eleven_multilingual_v2`, `eleven_turbo_v2_5`, `eleven_flash_v2_5`

## Versions

| Model id | Audio tags | Notes |
|---|---|---|
| `eleven_v4` | yes | The connector's default. No `speed`: pace with tags. |
| `eleven_v3` | yes | As v4. |
| `eleven_multilingual_v2` | no | Has `speed`, `style`, `use_speaker_boost`. |
| `eleven_turbo_v2_5`, `eleven_flash_v2_5` | no | Per the guide, v4 costs twice as much per character as these. |

## The call

`creative_generate_speech(prompt, model_id, voice_id, generations_count, flow_id)`
- `prompt` is the words spoken, nothing else: no scene description.
- `voice_id` comes from `creative_list_voices` or from the user, never from memory. Search with `search` plus filters: `languages` (ISO codes, `["en"]`), `accent` (with one language), `gender`, `age`, `use_cases` (`advertisement`, `social_media`, `narrative_story`…), `descriptives` (`confident`, `warm`, `calm`…), `voice_category`.
- `generations_count` defaults to 2 takes.
- The result has a voice switcher. Each switch the user clicks starts another paid take, which the budget gate doesn't see.
- To set `language_code` (BCP-47) or `voice_settings`, use the flow route (`creative_add_flow_node` or `creative_update_node`).
- A new voice: `creative_design_voice` (a voice description, plus a line to speak and its language, both from the user) → `creative_save_designed_voice` for the one they pick. Designing is a paid call.

## Parameters

**`eleven_v4`:** `language_code`. Voice settings: `stability` 0–1 (default 0.5; 0.7 and up for steadier takes), `similarity` 0–1 (about 0.85 keeps it close to the voice).
**`eleven_multilingual_v2`:** `language_code`. Voice settings: `stability`, `similarity_boost`, `style` (0.3–0.5 more dramatic, 0 neutral), `use_speaker_boost`, `speed` 0.7–1.2 (0.85 slower, 1.1 a bit faster).

Leave `voice_settings` out of a new voiceover; set them only to change how an existing one sounds, and change only what was asked.

## Writing the words

- **Punctuate for delivery:** commas and full stops pause, ellipses (…) pause longer, em dashes (—) make a short beat.
- **Emphasis:** capitals on a key word, sparingly ("I told you NOT to").
- **Numbers, prices, URLs:** on v4 and v3, keep them as the user wrote them; in a script we write, use the normal written form for the language. On the other models, write them out for speech ("dot com", euros in words, a pause between digit groups).
- **Pronunciation**, when a word will likely be misread: on v4 and v3, its IPA between slashes ("Meet /ʃɪˈvɔːn/"); on the others, a respelling ("Meet Shih-VAWN").
- **Only facts from the user or a tool:** write around a missing detail or ask; never a made-up number, quote or offer, never a placeholder (Law 1).
- **Voice first:** pick a voice whose character fits before reworking the words.

## Audio tags (`eleven_v4`, `eleven_v3`)

Free words in square brackets, right before the words they colour. A tag holds until the next one, so change tags where the delivery changes. Tags describe how the line is spoken; stage directions (`[grinning]`, `[pacing]`) aren't performed. Plain words, no hyphens: `[high voice]`.

- **Emotion:** `[excited]` `[happy]` `[sad]` `[angry]` `[nervous]` `[curious]` `[sarcastic]` `[surprised]` `[tired]` `[warmly]`
- **Delivery:** `[whispers]` `[shouting]` `[softly]` `[dramatically]` `[mischievously]` `[cautiously]` `[slowly]`
- **Voice quality:** `[deep voice]` `[high voice]` `[raspy]` `[breathless]` `[trembling voice]`
- **Non-verbal:** `[laughs]` `[chuckles]` `[sighs]` `[exhales]` `[gasps]` `[clears throat]`
- **Pauses:** `[short pause]` `[pause]` `[long pause]`
- **Dialogue (one speaker per node):** `[interrupting]` `[jumping in]` `[overlapping]`
- **Only when asked for:** sounds (`[applause]`), accents (`[strong Scottish accent]`), `[singing]`

Stack tags for layered emotion: "[sad] [whispers] …". Tags, punctuation and capitals work together: "[tired] Two weeks listed... [sighs] and not ONE call." A one-line script gives tags little room: offer a few takes.

**Changing the tone of a v4 take:** keep the words, swap or add tags (calmer is `[softly]`, not `[slowly]`), no voice settings. Slower or faster on v4: `[slowly]` and `[pause]`.

## Models without tags (`eleven_multilingual_v2`, `eleven_turbo_v2_5`, `eleven_flash_v2_5`)

They read bracket text aloud, so no tags. Shape emotion with punctuation, sparing capitals and word choice. A precise pause: `<break time="1.0s" />` (up to 3 s), a few per script at most. Calmer: raise `stability`, `style` 0–0.1; livelier: lower `stability`, raise `style`.

## Learned here

None yet.
