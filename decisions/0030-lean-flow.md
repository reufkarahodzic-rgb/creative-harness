# 0030: Lean flow: banners and template sets take the short flow, one shot-maker per job, helper on Haiku

- **Status:** accepted, built 2026-12-01
- **Date:** 2026-12-01 · **By:** the user (approved the build), on Claude's proposal after the usage check of 0029

## Ruling
- **Short flow for formats a brand skill defines.** A set made in a format a brand skill already defines (slider banners, a weekend-deal template, statics or an email from its template, re-cuts, sizes, language versions) is a small job: the grill's one round with its budget, the brand skill's steps, then the final review. No option pick and no rough cut; options only when the user asks for directions or no format fits (`grill-me`, the banner skills' and the weekend-deal template's "Inside the flow" line).
- **One shot-maker per job.** It plans every shot of the job in one quoted batch, and the lead continues the same worker (SendMessage) for the make phase and each revise round, so it reads the model card and the brand skill once. A second shot-maker only for another service (`produce`, `agents/shot-maker.md`, the banner skills, the ad playbook).
- **helper runs on Haiku** (`model: haiku`, low effort, compacting at 100,000 tokens, the point above which Haiku 5.5 costs more on the API). blind-reader stays on Opus: it judges pictures.

## Why
- 2026-12-01, a creative project: three brand A slider banners took most of a day through the full flow (grill, four concept-maker option sheets, a rough cut on placeholders, three shot-maker plans); the user's friction note said this was the longest any banner job had taken. The user's own retro the same day (commit af2083e) already put brand A banners on a short flow; this makes it the rule for every format a brand skill defines.
- The same day: one shot-maker per shot meant several workers each reading the same card and brand skill (about 12 reads before the first paid call) and each growing its own context; 19 of 22 shot-maker runs were separate plan runs.
- Anthropic's docs recommend Haiku for simple subagent work (code.claude.com/docs: sub-agents, choose a model; costs). helper fetches and lists files; it was 19% of the day's weighted use with an average context of 242k.
- The reference harnesses (a reference harness, a second reference harness) run one agent per job and put mechanical steps in scripts; neither starts a worker per step (`side-session-notes/…/speed-tokens-reference-repos.md`).

## Reopen if
A banner set needs a real choice between ideas more often than not, a single shot-maker's context compacts away details a big job needs (then split by service or by half), or helper's Haiku runs miss files or misread pages the gardener can show.
