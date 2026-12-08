# 0034: Connectors stay off until a project needs them

- **Status:** accepted, built 2026-12-04
- **Date:** 2026-12-04 · **By:** the user (set the rule that the harness loads no connectors until the project demands them).

## Ruling

- **Off by default.** Every claude.ai connector stays switched off on the account (`set_session_connector_enabled`, saved account-wide). Plugins, desktop servers (Paper, Figma desktop) and security settings are not part of this rule.
- **The brand's list.** `settings/connectors.json` `projects` names, per brand row in `brands.md`, the connectors a job of that brand may switch on. The session's brand comes from the folder words in `brands.md`.
- **Switch on one turn ahead.** Before a step that needs a connector, the lead checks the brand's list, switches the connector on, and starts the worker on the next turn: the switch takes effect when the turn ends, and a worker inherits what the session has at its start.
- **Off at the end.** When the job ends, the lead switches the job's connectors off again.
- **Off the list.** A connector the brand's list doesn't name is switched on only on the user's word, and is then added to the list.

## Why

1. Every session paid about 62–64k tokens of fixed overhead, with about 3,000 deferred connector tool names in context, most of them for services the job never used (Instantly, Make, RedTrack, Spur, Jotform and the rest).
2. Long brand sessions started near 150k and compacted again and again; the user asked why each new session already started near 150k.
3. All 20 claude.ai connectors were switched off on 2026-12-04; a job switches on only what its step needs.

## Reopen if

- an unattended (scheduled) task needs a connector on at its start;
- the app gains per-project connector settings;
- switching a connector on mid-job proves unreliable for workers.
