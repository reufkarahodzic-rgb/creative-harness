# 0017: shot-maker and researcher name their exact tools, and a check holds the model cards to shot-maker's list

- **Status:** accepted, built 2026-11-30
- **Date:** 2026-11-27, 2026-11-30 · **By:** the user, in "What is each worker's exact tool list?" (ticket #16) (sections 1–3, 5), "Which way does each paid service reach its worker?" (ticket #7) and "How does a request find its skill or worker?" (ticket #8) (section 4); built in ticket #27, where the user added two ElevenLabs tools and Higgsfield `transactions` on 2026-11-30

## Ruling
shot-maker's tool list is Read, Write, Edit, Bash, ToolSearch, WebFetch, WebSearch, Monitor and TaskStop, plus Magnific (36), Higgsfield (19) and ElevenLabs (24) by short name in `agents/connector-tools.json`. `settings/connectors.py write` writes those in both forms (decision 0009), and with ToolSearch in the line they load as names. shot-maker has no Skill tool, no built-in browser, and no Glob or Grep. Reference pictures come from helper before the shot.

researcher's list is Read, Write, Edit, Grep, Glob, ToolSearch, WebFetch and WebSearch, plus its nine free model-list and quote tools (Magnific 5, Higgsfield 4), which now load as names. Neither worker has a `disallowedTools` line.

Every shot-maker downloads each take into `raw/<shot>/`, rejected ones too. It writes `shortlist.md` and the contact sheet `sheet.jpg` there. The lead shows takes only from those files, never from a connector's viewer.

`check.py` fails when a model card (`skills/models/cards/`, `skills/models/elevenlabs-route/cards/`) names a tool that isn't on shot-maker's list (mechanics in scripts). A name counts as a tool when it is in backticks, alone or called with arguments, and the desktop app lists a tool by that name on a connector shot-maker uses. The app's list comes from `connectors.py`, which reads it from the newest session file. On a Mac with no such session, the check warns and doesn't fail. The fix is to add the tool to shot-maker in `agents/connector-tools.json` and run `write`, or to reword the card.

## Why
- #16 measured shot-maker at 29.0k tokens at start on 2026-11-27. The Skill tool was 11.3k of that, and the 10 built-in browser tools 5k, since they load in full even with ToolSearch. researcher measured 11.7–19.7k, because without ToolSearch its three Higgsfield quote tools loaded in full (about 7k). The target was about 12k for shot-maker and about 11k for researcher.
- shot-maker used the browser only to fetch reference pictures (Wikimedia Commons in 6 of 58 runs, GSMArena once). That work moves to helper.
- #16 set shot-maker's list as every tool a model card names, plus quoting, waiting, upload, download, balance and the model lists. On its first run, the check found two ElevenLabs tools that four route cards send shot-maker to and the decided 22 lacked: `creative_update_node` (language and voice settings) and `creative_get_flow_node_types` (the current model version). The user added both (24).
- The live run on 2026-11-30 (`~/shot-maker-test/jobs/shot-maker-v2-live/`, one Nano Banana Pro still on Higgsfield at 1k) showed shot-maker couldn't confirm what its call billed, so the lead checked it. The user added Higgsfield's free, read-only `transactions` (19), so the shortlist records billed credits, not only the quote.
- Measured in the same run, in the desktop app with the new files: shot-maker started at 12,461 tokens (12,849 with its 1,005-character brief), researcher at 9,135. 6 and 7 tools were sent in full. WebFetch, WebSearch, Monitor and TaskStop load as names, like the connector tools. The quote was 2 credits and the bill 2. One call of the budget's two was used, and nothing was blocked or retried. The take, `shortlist.md` and `sheet.jpg` landed in `raw/s01/`.
- #8: the lead makes nothing that needs a connector, so it can't open a take in a connector's viewer. The takes have to be local files.

## Reopen if
A worker's start cost after a change is more than 3k over its target. Or the app loads ToolSearch-listed connector tools in full again. Or Glob and Grep load next to Bash, so shot-maker could use them.
