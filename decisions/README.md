# Decisions

Dated rulings behind the rules, and ideas already turned down, so the next agent doesn't re-open them. CLAUDE.md and the skills hold the rule itself in one line; the record here holds when, why and what would reopen it.

Add a record when the user settles something that would otherwise be asked again, or when an idea is turned down that will otherwise come back. Copy the shape below to the next free number. Records are locked (README, "Zones"): a new record or a change takes the user's yes. When a later ruling replaces one, mark the old record `superseded by NNNN` and keep it.

| # | Decision | Date |
|---|---|---|
| [0001](0001-no-label-on-the-picture.md) | No AI label on the picture itself | 2026-11-17, 2026-11-25 |
| [0002](0002-influee-download-only.md) | Influee is download-only | 2026-11-25 |
| [0003](0003-only-the-formats-the-job-names.md) | Videos ship only in the formats the job names | 2026-11-26 |
| [0004](0004-skill-folders-keep-their-paths.md) | Skill folders keep their paths; groups live in the catalog | 2026-11-27 |
| [0005](0005-clone-and-link-not-a-plugin.md) | Each Mac clones and links the repo; no plugin packaging yet | 2026-11-27 |
| [0006](0006-github-free-plan-local-protection.md) | GitHub free plan; protection lives on the Mac | 2026-11-27 |
| [0007](0007-self-improvement-signals-and-gardener.md) | Self-improvement: signals and a weekly gardener, the user approves each change | 2026-11-27 |
| [0008](0008-account-skills-stay-on-claude-ai.md) | Account skills and connectors stay as the company set them; only this Mac changes | 2026-11-27 |
| [0009](0009-connector-ids-in-one-table.md) | Connector ids live in one table, and a script writes every tool name from it | 2026-11-27 |
| [0010](0010-brand-map-and-accounts.md) | One brand map names each session's brand; connector ids are kept per account | 2026-11-28 |
| [0011](0011-card-check-per-model-and-agent.md) | The money gate checks the called model's own card, per agent | 2026-11-27, 2026-11-30 |
| [0012](0012-qc-gate-holds-workers.md) | The QC gate also holds a worker that stops with unchecked output; HTML and PDFs are covered | 2026-11-27, 2026-11-30 |
| [0013](0013-grill-check-before-making.md) | The lead is asked before a job's first making step when the grill left no handoff | 2026-11-27, built 2026-11-30 |
| [0014](0014-friction-notes.md) | The lead files friction notes on purpose; the gardener reads them beside the session records | 2026-11-27, built 2026-11-30 |
| [0015](0015-skills-and-plugins-load-where-used.md) | Skills and plugins load only where they are used: three skills retired; `sales`, cowork and Google Ads off on this Mac with `@inline` keys; no google-ads server | 2026-11-27, 2026-12-01 |
| [0016](0016-caps-file-skills-by-characters.md) | One locked caps file holds every cap; skills are capped by characters | 2026-11-27, built 2026-11-30 |
| [0017](0017-shot-maker-and-researcher-tool-lists.md) | shot-maker and researcher name their exact tools; `check.py` holds the model cards to shot-maker's list | 2026-11-27, built 2026-11-30 |
| [0018](0018-helper-finds-and-fetches-every-file.md) | helper finds and fetches every file and writes only in Claude Docs; it names its tools | 2026-11-27, built 2026-11-30 |
| [0019](0019-designer-does-figma-and-paper.md) | The designer worker does all Figma and Paper work; the lead hides both | 2026-11-27, built 2026-11-30 |
| [0020](0020-plain-tool-lists.md) | concept-maker, editor and  name plain tool lists; their briefs name the skills they read | 2026-11-27, built 2026-11-30 |
| [0021](0021-rules-leave-the-entry-file.md) | Every rule that leaves the entry file is in its home first; Laws 4–9 lose their numbers | 2026-11-27, built 2026-11-30 |
| [0022](0022-project-memory-holds-facts-about-the-user.md) | Project memory holds facts about the user only; the gardener watches each index's size | 2026-11-27, built 2026-11-30 |
| [0023](0023-no-ai-label-on-story-shorts.md) | Story shorts carry no AI label or AI caption line in the post | 2026-11-30 |
| [0024](0024-brand-skills-hand-making-to-workers.md) | Brand skills and produce hand every making step to a worker; the lead quotes nothing | 2026-11-27, built 2026-11-30 |
| [0025](0025-entry-file-three-laws-and-where-to-go.md) | The entry file is three laws and Where to go, capped at 2,500 characters | 2026-11-27, built 2026-11-30 |
| [0026](0026-the-lead-runs-without-connectors.md) | Every session starts as the lead, which hides every connector, Paper, Figma desktop and a few app tools; deny rules and a 0.005 skill list bring it to ~63k | 2026-11-27, built 2026-12-01 |
| [0027](0027-start-cost-capped-per-agent.md) | Each agent's start cost has its own cap (lead 64k, workers 6–17k); check.py fails a worker without a tool list, connector tools without ToolSearch, the Skill tool, or an agent without a cap | 2026-11-27, built 2026-12-01 |
| [0028](0028-gardener-reports-caps-and-rates.md) | The gardener sets each agent's start cost against its cap and counts the gates' events weekly, and reports the card, grill and QC rates monthly (100%, 95%, 100%); an agent over its cap, one 10% under, or a rate under target becomes an item | 2026-11-27, built 2026-12-01 |
| [0029](0029-context-stays-small.md) | Context stays small: each worker compacts early, simple workers think less, sessions compact at 300k | 2026-12-01 |
| [0030](0030-lean-flow.md) | Lean flow: banners and template sets take the short flow, one shot-maker per job, helper on Haiku | 2026-12-01 |
| [0031](0031-long-chats-and-small-looks.md) | Long chats get a line, pictures are looked at small, makers think at high, the gardener counts each run's context | 2026-12-01 |
| [0032](0032-tools-lines-id-form-only.md) | A worker's tools line carries the desktop app's id form only | 2026-12-02 |
| [0033](0033-whole-servers-and-200k.md) | A server a worker has whole is one entry in its tools line; main chats compact at 200k, the long-chat line at 150k | 2026-12-02 |
| [0034](0034-connectors-off-until-a-project-needs-them.md) | Connectors stay off until a project needs them: the lead switches on what the brand's list in `settings/connectors.json` names, a turn before the worker starts, and off when the job ends | 2026-12-04 |
| [0035](0035-main-chats-compact-on-auto.md) | Main chats compact on auto (the window tuned for the model, ~400k on 1M models), not 200k; workers keep their own windows | 2026-12-07 |
| [0036](0036-always-on-lines-fit-everyday-work.md) | The always-on lines fit everyday work: the flow line on the first typed message and on later ones that ask to make or change something, never on what nobody typed; the long-chat line every 50k; the brand line to workers only when known; the connector table kept current | 2026-12-07 |

## Shape

```
# NNNN: <the ruling, in a few words>

- **Status:** accepted (or: superseded by NNNN)
- **Date:** YYYY-MM-DD · **By:** the user (or: the user, on Claude's proposal)

## Ruling
One or two sentences, as the rule reads in CLAUDE.md or the skill.

## Why
The user's words, or the evidence.

## Reopen if
The concrete condition that would change it.
```
