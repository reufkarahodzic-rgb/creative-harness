# 0019: designer does all Figma and Paper work

- **Status:** accepted
- **Date:** 2026-11-27, built 2026-11-30 · **By:** the user, on Claude's proposal

## Ruling

A worker, `designer` (`agents/designer.md`), does all Figma and Paper work, reading and writing. Its tool list is Read, Write, Edit, Bash, ToolSearch and WebFetch, plus the Figma connector (14 tools), Paper (all 41) and Figma desktop (4), written from `agents/connector-tools.json` by `settings/connectors.py write` (decision 0009). It has no Skill tool and no generation tools: it reads Figma's own skills through the connector's `get_figma_skill`, Paper's guide through `get_guide`, and the brand skill by the path the worker brief names. A picture a model must make goes to a shot-maker. The lead continues the same designer for each round of the user's notes. Screenshots and exports go into the job as files (`design/`, `out/`), since the lead can't open a connector's viewer.

## Why

- In the 30 days before 2026-11-27 the lead made about 1,470 Figma and 1,506 Paper calls itself, mostly in image jobs. In v2 the lead makes nothing that needs a connector, and its setting also hides Paper and Figma desktop. Decided in "How does a request find its skill or worker?" (ticket #8), section 5.
- The tool list is from "What is each worker's exact tool list?" (ticket #16), section 5. Without the Skill tool it starts at about 12k instead of 23k. Left out of the Figma connector: `generate_image`, `generate_vector_illustration`, the 16 `weave_*` model tools, shaders, generative plugins and code connect.
- Turned down: helper taking it on (it is the worker that makes nothing, and its list would get very wide); the lead keeping Paper and getting the Figma connector back (design calls fill the lead's context).
- Tested on 2026-11-30 in `~/designer-test` ("ticket #29" (ticket #29)), under a lead that hides the claude.ai connectors, Paper and Figma desktop. The lead's tool list held none of the 59 design tool names. The designer had all three and called each: the Figma connector (`whoami`, `get_figma_skill`) and Paper (`get_guide`) answered; Figma desktop's call reached the app's Figma bridge, which answered "enable the Dev Mode MCP Server" because the Figma app wasn't running, so nothing was read through it. It read frame `VITAPUR_BF_cvrtnik_1x1_rekreacija` (3419:2676) in Brand B 2026's weekend-deal deal section and saved its screenshot, wrote a 1080×1080 artboard in a new Paper file, and took a round of notes through SendMessage as a new artboard beside the first. Start cost: 10,663 tokens with a 1,553-character brief, about 12.2k with a 2k-token brief; six tools in full, the 59 design tools as names. Only the home account's id form loaded; the other account's and the CLI forms loaded nothing, as decision 0009 expects.
- Paper's server instructions still reach a lead that hides Paper's tools, and they don't reach the designer. So `designer.md` has it call `get_guide` before any other Paper tool.

## Reopen if

- A designer can't reach Paper or Figma desktop while the lead hides them, after an app update.
- Its start cost passes 16k, or a job needs a Figma or Paper tool its list lacks (add it to `agents/connector-tools.json`, then run `write`).
- A job needs Figma's paid tools: those go on a shot-maker's list, with a card and the money gate.
