
# The ElevenLabs route

The ElevenLabs connector runs ElevenLabs' own voice, sound and music plus partner image and video models (Seedance, Kling, GPT Image, Nano Banana), all through its `creative_*` tools. On an account with no Magnific or Higgsfield (a reference account) it is the only generation route. Its tool prefix carries the connector's id on the signed-in account: `settings/connectors.json`. Written for a first project on 2026-11-14 and brought here on 2026-11-28. These cards are per model family on this route; the per-version cards in `../cards/` hold the Magnific, Higgsfield and VidLab routes.

## Which card

The "use for" column is the connector's own advice (tool descriptions, 2026-11-14).

| Use for | Model id | Card |
|---|---|---|
| Video, the connector's default: realism, physical contact, cuts timed to a sound track, up to 30 s | `bytedance-seedance-v2.5` | [cards/seedance.md](cards/seedance.md) |
| Video: several shots in one clip, 4K, native audio with lip-sync, up to 15 s | `kling-3-pro` | [cards/kling.md](cards/kling.md) |
| Video: up to 30 s, driven by many reference images or videos (beta) | `kling-4` | [cards/kling.md](cards/kling.md) |
| Image with exact rendered text, phone or UI screens, layouts | `gpt-image-2` | [cards/gpt-image.md](cards/gpt-image.md) |
| Image, the connector's default, and its default for "change X in this image" | `gpt-image-2.5-sunburst` | [cards/gpt-image.md](cards/gpt-image.md) |
| Image: edit a photo, compose several into one, keep a character across shots | `gemini-3-pro-image` (Nano Banana Pro) | [cards/nano-banana.md](cards/nano-banana.md) |
| Voiceover | `eleven_v4` | [cards/elevenlabs-voice.md](cards/elevenlabs-voice.md) |
| Sound effect, music | `eleven_text_to_sound_v2`, `eleven_music_v2_5` | [cards/elevenlabs-sound-music.md](cards/elevenlabs-sound-music.md) |

**Ad sizes:** every ad ships in 9:16 and 4:5 (`checks/README.md`, from L15). The image models above offer both. None of the three video models offers 4:5 (schemas, 2026-11-14), so a 4:5 video is a crop of a wider render: frame the action to survive that crop, and settle it at the grill.

A model with no card: read `creative_get_model_guide(model_id)` and `creative_get_model_schema(node_type, model_id)` first, then write its card.

## Calling a model

1. **Read the card, then the live schema.** In the same turn you pass any parameter, call `creative_get_model_schema(node_type, model_id)`: the card is a dated copy, and the connector refuses a guessed name (`duration` where the model wants `duration_secs`) instead of correcting it.
2. **Quote.** Make the exact call with `estimate_only: true`. It returns credits, dollars and runtime, generates nothing, and passes the gate uncounted. It does leave a node on the flow, so quote on the job's flow. The quotes go into the budget proposal (Law 2).
3. **Pick the route.**
   - **Defaults are fine, no references:** `creative_generate_image`, `_video` or `_speech` with `prompt`, `model_id` and `flow_id`. These take no parameters, so you get the model's defaults (often 16:9, 5 s).
   - **Anything else** (a set aspect ratio, duration, resolution or quality, a reference, or one output feeding another): `creative_create_flow` → `creative_add_flow_node` (`node_type`, `model_id`, `prompt`, `model_parameters`) → `creative_connect_flow_nodes` for each reference, with `target_port` set to the input port the schema names (`start_frame`, `end_frame`, `reference_images`, `images`, `reference_audios`…) → `creative_run_flow_nodes` with `node_ids`. Building the flow is free; only the run is paid.
   - **A reference file:** on this Mac, `creative_upload_flow_reference` (the node stays empty until the user picks the file; check it has an asset before running). At a URL or attached to the chat, `creative_attach_reference_file` with `flow_id`.
4. **Run once,** inside the approved budget. Every call starts and charges a new generation, so a failure is reported, never retried. `generations_count` multiplies the price, and the defaults are 4 for images and 2 for speech: set it to what the ticket needs.
5. **Collect.** The rendered view tracks progress. Without one, poll `creative_get_flow_run_status(flow_id, session_ids)` until `all_completed` or `has_failures`, then `creative_get_generations` for each `full_res_url`. Save every take into the job's `raw/<shot>/` and look at it at full size.

**What the gate counts** (`~/.claude/hooks/budget-gate.py`): one budget call for each `creative_generate_*`, `creative_edit_image`, `creative_run_flow_nodes`, `creative_design_voice`, `creative_transcribe_audio` and any other tool that isn't a read. In practice flow building (`creative_create_flow`, `creative_add_flow_node`) and an `estimate_only` run count too (2026-11-28, a first project static-swipe-01: the gate counted them and one picture had to skip its quote). Plan a job's calls as 1 flow, plus 1 node and 1 run per picture, plus 1 quote per flow, plus a reserve. Deletes, shares and phone calls ask the user every time. The speech view's voice switcher starts a new paid take on each switch the user clicks, and the gate never sees those clicks.

## References inside a prompt

Seedance cites references as `@image1`, GPT Image as `Image 1`. Don't type those labels: place an `image_reference` part in the prompt where the reference belongs, and the backend writes the label there. Checked 2026-11-15 (a first project jobs/example-job-01, nodes that never ran): an image part has the shape `{"type": "image_reference", "reference": {"template_node_id": "<node wired into the image port>"}}`; `creative_update_node` takes the parts list as `prompt`, stores it as `prompt_parts`, and estimate_only passes, on `gpt-image-2` (`images`) and `kling-o3-pro` (`reference_images`). GPT Image 2 costs about 235 credits more for each reference image. The connector shows the parts format only for a text reference: `[{"type": "text_reference", "reference": {"template_node_id": "n-abc"}}, {"type": "text", "text": " in watercolor"}]`. The image part probably follows the same shape with `"type": "image_reference"`, but nobody has run it here yet. After the first run with a reference, read the node back with `creative_get_flow_node` and replace this paragraph with the shape that worked. The Kling 4 guide writes `@Image1`, `@Video1` and `@Element1` straight into the prompt; whether to type them or place parts is untested too.

## Prices quoted 2026-11-14

Each is one `estimate_only` call at the model's defaults, one take.

| Model | Settings | Credits | USD | Runtime |
|---|---|---|---|---|
| Seedance 2.5 | 5 s, 720p, 16:9, sound on | 14,005 | 2.31 | ~150 s |
| Kling 3 Pro | 5 s, 1080p, sound on | 5,090 | 0.84 | ~150 s |
| Kling 4 | 5 s, 1080p | 7,121 | 1.17 | ~180 s |
| GPT Image 2 | 1K, medium quality | 185 | 0.03 | ~30 s |
| Nano Banana Pro | 1K | 1,218 | 0.20 | ~56 s |
| Voice, `eleven_v4` | a 139-character line | 139 | 0.02 | ~5 s |
| Sound effect | default length | 61 | 0.01 | ~8 s |
| Music, `eleven_music_v2_5` | default length | 1,818 | 0.30 | ~71 s |

Voice on `eleven_v4` came to 1 credit per character, so a 60 s voiceover (about 850 characters) is about 850 credits a take, and the default 2 takes double that. One credit came to about $0.000165 on this account. Duration, resolution and takes change the price, so quote every job fresh. The account balance (`account_get_usage`) is refused until the connector is reconnected with more access in the app's connector settings.

## Keeping the cards true

Each card copies the connector's guide and schema as read on its date. When a parameter is refused, or `creative_get_flow_node_types` lists a newer version, read both again and update the card and its date. What a real run taught (a prompt that worked, a drift, a refusal) goes in the card's **Learned here**, with the job it came from.
