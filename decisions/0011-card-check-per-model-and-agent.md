# 0011: The money gate checks the called model's own card, per agent

- **Status:** accepted
- **Date:** 2026-11-27 (ruling), 2026-11-30 (built) · **By:** the user, on Claude's proposal

## Ruling

A paid call passes only when the agent making it opened **that model's own card in its own record**. A card the lead read doesn't count for a worker, nor one worker's for another. Each card names its model on a `Model ids:` line. When no card lists the call's model, the call is blocked uncounted: write its card first, or add the id to the card that covers it. When the gate can't read a model from the call, it passes only if this agent opened some card, and the call's shape is logged for the gardener; a brand-kit video that names no model is blocked until it does (2026-11-30). `vidlab.py run` gets the same check in the Bash guard.

Decision tickets: "What do the hooks and check.py enforce in v2, at the time a rule is broken?" (ticket #17) (sections 1–2) and "How often do sessions follow the money law, the flow and QC, measured by the order of tool calls?" (ticket #14). Build: ticket #20.

## How it works

`hooks/card_check.py`, called by `budget-gate.py` (connector calls) and `paid-api-guard.py` (`vidlab.py run`); tests in `tests/test_card_check.py`.

- **The call's model:** `model`, `model_id`, `slug`, `params.model`, then `mode`; an empty field or `auto` (the service's own pick) counts as none. A Higgsfield `quote:` ref takes the model of the quote call that made it, an ElevenLabs flow run the models of its nodes (the latest add, update or read of each node wins), a Higgsfield batch the models of all its requests. Quotes and nodes are looked up in every record of the session, since the lead may quote or build what a worker runs; the lookups are kept per session, so each call reads only what was written since the last.
- **Brand kits** (2026-11-30): a Magnific `images_generate` with a `brandKitId`, or a kit's validation round (`extraSettings.validationRunId`), runs Magnific One, `magnific-one`, whatever its `mode` says, so it needs that card. Sources: the tool schema ("Forces Magnific One") and `images_models_list` ("Brand Kit only works with Magnific One"). `brandKitId: "app"` is a Build app's kit, and none when no app links one, so it also needs the `mode`'s card. A `video_generate` with a kit and no `slug` is blocked uncounted until it names one: the service picks the model, and neither the call nor the docs say which (the user, 2026-11-30).
- **Not the model** (tool schemas, 2026-11-30): `mode` on `images_retouch` (the edit: replace, erase, edit), `spaces_run` (run scope), `video_illusion_generate` and `images_animate_svg` (quality tiers); `model` on `video_move_create` (the agent's own language model).
- **Opened:** a Read or Grep of the card file, or a Bash command naming it outside a heredoc, also as `cards/<name>.md` from inside the models folder. The `models` skill alone is no card.
- **Exact ids:** GPT Image 2 (`gpt-2`) and 2.5 (`gpt-2-mini`), Kling 3.0 and 4.0, and ElevenLabs' `kling-4` against Magnific's `kling-40` are different cards. An id may sit on two cards (a model card and its ElevenLabs route card); either one counts.
- **Remembered:** each card an agent was seen to open, per session, agent and card, in `~/.claude/harness/card-reads/`. A later switch to another model is checked again.
- **Logged** in `~/.claude/harness/gate-events.jsonl`, `"gate": "money"`, for the gardener (ticket #37): `no-card-read` and `no-card` for each block, `no-model` once per session, agent and tool when the fallback passes and for every fallback block, `no-record` when a worker's own record can't be found (the call then passes, as before).
- `check.py` fails a card, in `cards/` or `elevenlabs-route/cards/`, with no `Model ids:` line in its first lines.

## Written down: generation tools whose model the gate can't read

They land in the fallback (some card, logged). From the tool schemas, 2026-11-30:

- **Model in another field.** Magnific: `images_skin_enhancer` (`version`), `video_vfx` (`vfxId`), `models3d_text_generate` (`provider`, `aiModel`, `modelVersion`), the upscalers' sub-model (`engine` on `images_upscale`, `enhancementModel` on `video_upscale`; their `mode` is read). Higgsfield: `generate_audio`'s `params.variant`, `upscale_video`'s `params.provider`.
- **Model inside something saved.** Magnific `flows_run` and `spaces_run`; Higgsfield `execute_preset`, a `sandbox:` or `preset:` ref, and `params` sent as a bare string.
- **No model choice.** Magnific `images_relight`, `images_change_camera`, `images_remove_background`, `images_replace_background`, `images_to_svg`, `images_generate_svg`, `images_character_sheet`, `images_depth_map`, `images_pbr_maps`, `images_segment`, `video_relight`, `video_music`, `video_camera_angle`, `video_color_grade`, `video_hdr`, `video_motion_shake`, `audio_sfx_generate`, `audio_voice_change`, `audio_voice_clone`, `audio_isolate`, `audio_clean_speech`. Higgsfield `upscale_image`, `remove_background`, `outpaint_image`, `reframe`, `motion_control` (always Kling 3.0), `voice_change`, `ai_influencer_generate`, `ads_studio_generate`. ElevenLabs' flow-building tools other than `creative_add_flow_node`, and `creative_design_voice` without `model_id` (it then runs `eleven_ttv_v3`).

## Why

- On this Mac, 2026-11-04 to 2026-11-27, 12 of 22 sessions opened each model's own card before its first call. Workers did so 45 of 47 times per agent and model, the lead 25 of 40, mostly by switching models without opening the new card.
- The check it replaces passed once any card path appeared anywhere in the session, from any agent, and then remembered the whole session. It would have let all 9 breaks through connectors pass.
- This check blocks all 9: replayed on 2026-11-30 in each agent's own call order, it blocks at least one call in each of the 9 sessions. In v2 the lead makes no paid calls, so the 2 left are both shot-makers: one switched to Kling 4 video-modify having opened no card (the lead had opened Seedance's), one made Nano Banana Pro retouches having opened only the GPT Image 2 card. `tests/test_card_check.py` replays both.
- Brand kits (2026-11-30): ticket #31's walk-through found the brand A statics (`images_generate` with `brandKitId` and no `mode`) passing the fallback on any card the shot-maker had opened. They now need Magnific One's card; until a card lists `magnific-one`, they are blocked uncounted, as for any model without a card. `tests/test_card_check.py` replays the call.

## Reopen if

- The gardener's `no-model` lines show a tool used often enough to deserve its own reader, or `no-card-read` blocks show agents opening the right card in a way this check doesn't see.
- The lead starts putting a card's text into worker briefs, so a worker has read the card without opening it.
- `no-record` lines show workers' records stored somewhere else.
