# 0026: the lead runs without connectors, under 65k

- **Status:** accepted
- **Date:** 2026-11-27, built 2026-12-01 · **By:** the user, on Claude's proposal

## Ruling

Every session on this Mac starts as the lead: `"agent": "lead"` in `~/.claude/settings.json`, from `settings/claude-settings.json` through `settings/apply.py`, in every folder, `~/Projects/tuning` included. `agents/lead.md` hides every claude.ai connector in the table, in both name forms and on both accounts (written by `settings/connectors.py write` from the lead's entry in `agents/connector-tools.json`), Paper, Figma desktop and the figma plugin's server. It also hides SearchPlugins, SuggestPluginInstall, SuggestSkills and the built-in browser's preview and resize tools. Deny rules take Artifact, ArtifactComments, ArtifactData, the iOS Simulator and visualize out of every session, and `Agent(general-purpose)`, `Agent(Explore)`, `Agent(Plan)`, `Agent(claude)` and `Agent(lead)` keep those types from running as workers; fork, web-fetch, statusline-setup and claude-code-guide stay. The skill list's budget is `skillListingBudgetFraction: 0.005`. A lead the user starts in a creative folder begins at about 63k tokens.

## Why

- Decided in "Does a lead under the agent setting hide the connectors while its workers keep theirs?" (ticket #11), "Do deny rules on unused app tools and a smaller skill list bring the lead under 65k?" (ticket #13), "How does a request find its skill or worker?" (ticket #8) (section 5) and "What is each worker's exact tool list?" (ticket #16) (section 6). Built in "ticket #32" (ticket #32). The 65k target is the spec's.
- **Start cost**, measured 2026-12-01 in `~/Projects/a creative project` (Claude Code 2.1.331, Opus 5.5), in sessions the user opened, from the first turn's usage as in #13:

  | Session | Setup | Start |
  |---|---|---|
  | `69b3d0b2` | main's settings, no lead (08:23, started by another session) | 134,293 |
  | `59a06f49` | the ticket's switches, 901-character prompt | 67,852 |
  | `9fe0857a` | the same, 243-character prompt, four stale test agents gone | 67,270 |
  | `fa534edd` | the lead also hides the suggestion and preview tools, 243-character prompt | **63,247** |

  Every lead had no connector name and no Paper or Figma name among its 117 deferred tools, and ToolSearch found nothing for magnific, higgsfield, elevenlabs, cloud drive, notion, figma or paper.
- **Why the extra hidden tools.** A session the user opens gets the server instructions of 10–11 servers, connectors included (14.5k characters, about 4.4k tokens), lead or not; a session another session opens gets only Chrome's and Paper's (every session record on this Mac since 11-30). Hiding a server's tools doesn't stop them: both `mcp__<id>__*` and `mcp__<id>` were tried. The earlier tests (#11, #13, #29, #34) all ran in sessions another session opened, so their 63k left these out, and #11's "the connectors' instructions don't load" came from that, not from the agent file. Hiding the three suggestion tools and five preview and window tools took the full tool schemas from 75,517 to 64,359 characters (43 tools to 35), −4,023 tokens.
- **`Agent(…)` deny rules work in the desktop app.** Explore, Plan and `claude` were refused with "Agent type '…' has been denied by permission rule 'Agent(…)' from userSettings". Asked for directly, general-purpose and `lead` were stopped first by auto mode's own check, and a Workflow's `agent()` with `agentType: 'general-purpose'` got "'general-purpose' is denied by permission rule 'Agent(general-purpose)'". The blocked types leave the lead's worker list, and a running session drops them as the rules land. The app picks the main session's agent by name with no permission check, so `Agent(lead)` only keeps it off the worker list.
- **A Workflow's agents.** An `agent()` with no `agentType` runs as `workflow-subagent`, not general-purpose: it started at 77,946 tokens with about 3,700 connector names it can load, and no Agent or Workflow tool. With `agentType` it must name a type that isn't denied. So a Workflow's default agent can still reach every connector; the money gate still checks its calls (hooks run in workers), and a Workflow runs only on the user's own words. The fork started at 70,564 with the lead's tools and no connector; web-fetch at 3,729.
- **`claude` and `lead`** go beyond #16's list. `claude` is the app's all-tools catch-all, like general-purpose (0 runs on this Mac); the user chose to block it. `lead` is never a worker.
- **Tuning:** the user chose that it starts as the lead like every folder; its own files stay unchanged. Its `ai-video-ad` skill has the lead quote ElevenLabs calls itself (`estimate_only`), which a shot-maker now does, as decision 0024 says everywhere.
- **The gates** see the lead as before: a main session under the `agent` setting sends hooks `agent_type: "lead"` and no `agent_id` (the CLI's hook schema), and every hook tells a worker by `agent_id`.
- **Open sessions follow the setting at their next turn.** The app restarts a session between turns, and each start reads `agent` again. During the test, this build session and a the painted-route project session that were already open recorded `agentSetting: lead` and lost their connector tools mid-conversation; the denied app tools came back as soon as the settings were restored. So `apply.py` changes every open session at its next turn: run it when no session is in the middle of making.
- **End to end** (`~/Projects/example/jobs/lead-test-2026-12-01`, session noted in the log, never published). The lead ran the grill and wrote its handoff. helper found the Maxlife DualPower 30W charger on example.com and saved its photo and link into `refs/` (16.5k at start). A shot-maker planned and quoted 2 credits on Higgsfield; the lead showed one budget table and ran `budget.py propose`, and the user approved it in their own terminal. The shot-maker uploaded the reference (free), quoted again and made one Nano Banana Pro take, 2048×2048, billed 2 credits; the gate counted it as call 1 of 2 in `spend.jsonl`, by `shot-maker` (12.2k at start). The designer built a 1080×1080 artboard with the take and TEST in a new Paper file and exported it into `design/` (10.3k at start; its first run stopped because the Paper app wasn't open, and the same designer ran again). The lead ran `qc` (0 FAIL, 0 WARN on both files) and sent the take from `raw/charger/` and the export with SendUserFile. Spend: 2 credits. A designer reaching Paper while the lead hides it closes the question #8 and #16 left open.

## Reopen if

- A lead the user opens passes 65k. The next cut is the worker list in the lead's first message: 27k characters, 20k of them shot-maker's, helper's and designer's tool names in every form (#36).
- An app update stops honouring `agent` in the user settings, the `Agent(…)` deny rules or the lead's hidden tools.
- A new connector appears on the account: add it to `settings/connectors.json` and the lead's entry, or the lead loads it.
- The lead needs a tool it hides; or a Workflow's default agent makes a paid call outside a shot-maker.
