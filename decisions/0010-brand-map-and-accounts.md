# 0010: One brand map names each session's brand; connector ids are kept per account

- **Status:** accepted, built 2026-11-28; since 2026-12-07 a worker gets the brand line only when a brand is known (decision 0036)
- **Date:** 2026-11-28 · **By:** the user, in this Mac's session on the second account (the user asked that the agents know which brand each piece of work is for, and approved all four proposed items)

## Ruling
`brands.md` holds one row per brand: the folder words that recognise it, the account it is the default for, where its truth comes from, which skills it uses and which never. `hooks/brand.py` reads it at every session start, resume and compaction, and names the brand in one line, and at every worker's start (`SubagentStart`, as `additionalContext`) the same line goes to the worker: folder words first (a path with two brands' words is unknown), then the signed-in claude.ai organisation, else unknown, when the grill asks. The lead puts the brand first in every worker brief (CLAUDE.md). a first client runs under the shared harness in `~/Projects/tuning` (its ADR 0003, replacing the wall of its 0002), with brand A's and Brand B's skills blocked there.

`settings/connectors.json` keeps each connector's id per account: `id` on the table's `home` (the company account), `accounts` on each other one. Worker lines and allow rules carry every account's ids; `refresh` writes the signed-in account's ids and reads only that organisation's session files. Connectors with `ask_writes` (Klaviyo, Google Ads) make the gate ask before every call that isn't a read, and the gate asks before a send, delete, share or schedule on any connector, not only the generation services.

## Why
- Checked against Claude Code's docs on 2026-11-28 (`research/brand-map-2026-11-28.md`): SessionStart stdout and SubagentStart additionalContext reach the context; a project `Skill(name)` deny can't be overridden; project skills lose a name clash to personal ones, so the brand folder's skills keep names of their own. `CLAUDE_CONFIG_DIR` is the documented way to split accounts, but it would split the skills the user wants shared, and the desktop app doesn't take it per folder.
- Two claude.ai accounts sign in on this Mac and share `~/.claude`. On 2026-11-28 four connectors had other ids on Client's account, and the table's `former` lists already held them: each `refresh` on one account would have switched every worker away from the other.
- That account's Klaviyo `send_campaign` and Google Ads `assets_create_asset` passed the gate with no question (Law 3).
- a first client's walled folder blocked every shared skill, so its work had none of the motion skill, models, qc or the ad agent; the user wants the same skills, with the agents knowing the brand.

## Reopen if
Claude Code gives each claude.ai account its own `~/.claude`, or connector ids stop differing between accounts.
