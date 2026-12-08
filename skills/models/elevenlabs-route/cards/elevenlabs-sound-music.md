# ElevenLabs sound effects and music

Source: `creative_get_model_guide` for `eleven_text_to_sound_v2` and `eleven_music_v2_5`, `creative_get_model_schema` for both, and `creative_get_flow_node_types`, read 2026-11-14.

Model ids: `eleven_text_to_sound_v2`, `eleven_music_v2_5`

Neither has its own generate tool: use `creative_generate_in_flow(node_type, model_id, prompt, flow_id)` for defaults, or the flow route to set parameters.

## Sound effects: `eleven_text_to_sound_v2` (`node_type`: `sfx`)

The only sound model in this workspace (the guide's heading names a v3 the workspace doesn't list).

**Parameters:** `duration_seconds` 0.5–30 · `prompt_influence` 0–1 (default 0.3; 1 follows the prompt strictly) · `loop` true or false (a seamless loop). Input port: `prompt`.

**Prompt:** short, usually one sentence or a fragment.
- Name the sound concretely.
- Add texture, pitch or transient ("crisp", "deep", "metallic", "soft thud").
- Name the space when it matters ("close-mic", "in a large hall", "distant").
- Example: "Car door closing on a solid saloon, deep muffled thud, close-mic."
- Sound words only: visual or cinematic words don't translate.
- One sound per node; layer several nodes for a layered sound.
- Keep it short: the default length is usually right, and long clips loop or drift.

## Music: `eleven_music_v2_5` (`node_type`: `music`)

Also `eleven_music_v2` and `eleven_music_v1`.

**Parameters:** `duration_seconds` 3–600 · `lyrics_type` `auto` (default), `custom`, `instrumental` · `instrumental` true or false · `lyrics` (text, ignored when instrumental). Input ports: `prompt`, `lyrics`, `audio`.

**Prompt:** 1–3 sentences on how it sounds, covering at least:
- genre and sub-genre ("lo-fi hip hop", "indie folk");
- mood and energy ("upbeat" alone is vague: say how upbeat);
- key instruments;
- tempo or rhythm ("slow tempo", "driving beat");
- production style when it matters ("vinyl warmth", "crisp modern production").
- For a longer piece, how the energy moves across it.
- Example: "Warm, mid-tempo acoustic pop with fingerpicked guitar, light hand claps and a soft bass line, building gently in the last third. Clean, modern production."

## Other audio nodes (no card yet: read the guide before first use)

| Node type | Model id | What it does |
|---|---|---|
| `composition` | `eleven_composition` | Mixes video, voiceover, music and sound effects on a timeline; levels each clip for its role and ducks music under speech. |
| `audio-effects` | `eleven_audio_effects` | Phone, radio or room sound, distance and background noise on existing audio. Free to run; always the last audio step. |
| `video-to-music` | `eleven_video_to_music_v1` | Scores a connected video to its mood and pace. |
| `voice-changer` | `eleven_multilingual_sts_v2` | Turns recorded speech into another voice, keeping emotion and timing. |
| `voice-isolator` | `audio_isolation` | Removes background noise, keeps the voice. |
| `dubbing-audio`, `dubbing-video` | `dubbing_v2_audio`, `dubbing_v2_video` | Dubs into `target_language_code`. |
| `speech-to-text` | `eleven_scribe_v1` | Transcribes connected audio. |

## Learned here

- **Check the length first.** A music run can report success and `completed`, and bill the full asked length, yet return a much shorter piece. jobs/example-job-04 asked for 146 s, billed 2,190 credits and got a finished 37.1 s piece with its own fade; example-job-05's bed, made at the same time with the same prompt shape, came back full length (2026-11-17). Run `ffprobe` on the download before measuring anything else.
