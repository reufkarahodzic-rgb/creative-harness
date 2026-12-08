# 0020: concept-maker, editor and  name plain tool lists; their briefs name the skills they read

- **Status:** accepted, built 2026-11-30 (ticket #30)
- **Date:** 2026-11-27, built 2026-11-30 · **By:** the user, accepting the recommended answers of "What is each worker's exact tool list?" (ticket #16) (section 5) and "Which skills and plugins load everywhere, and which only in their project?" (ticket #9)

## Ruling
Each of the three workers has a `tools:` line with built-in tools only, and no `disallowedTools`:
- `concept-maker`: Read, Write, Edit, Bash, WebFetch, WebSearch;
- `editor`: Read, Write, Edit, Bash, WebFetch, Monitor, TaskStop;

They lose Skill (and with it the whole skill list), Artifact and SearchPlugins. So the lead's worker brief names, by path, each SKILL.md the worker reads: `options` for the concept-maker (the brand's skills from `brands.md`, the engine's skill for a local test, `models` and the card for a generated still), `produce` for the editor (the engine's skill, `qc`, the motion skill for a coded motion piece, the brand's edit skill), and `creative-review` for the brand's house rules where a project has none. 's agent file already names every file it reads (`the motion skill/references/critic.md`, `bar.md`, the example sheet).

## Why
- A worker defined by what it can't use (`disallowedTools`) loads every app tool: `Artifact` alone is ~12.5k tokens, and the Skill tool adds the skill list, ~30,000 characters (~10k tokens). Start cost before this change, from this Mac's records: concept-maker 36.6k (11-18), editor 33.6–38.7k (11-12, 11-13) 33.8–33.9k (11-16, 11-17). Expected after: about 11k, 11k and 8k (#16's formula with a ~2k-token brief).
- Workers already read skills mostly by path (brand-a-edit-house-rules 22 times by 11-27), and the three agent files already named their engine and reference files by path.
- A named list also keeps out whatever the app or the shared account adds later (#16, section 1).
- Live runs, 2026-11-30: see "Measured" below.

## Measured
Live runs on 2026-11-30 in the desktop app (Claude Code 2.1.331), on a 4-second test card with briefs of 0.7–1.0k characters, as temporary copies named `<worker>-v2`. Start cost is input plus cache tokens of the worker's first turn. Each got its listed tools and SubagentHandback (the app adds it to every worker), no skill list and no deferred tool names:
- **concept-maker:** 10.0k (was 36.6k). It read `hyperframes/SKILL.md` by path and wrote its option sheet.
- **editor:** 13.1k (was 33.6–38.7k). It read `hyperframes/SKILL.md` and `qc/SKILL.md` by path, rendered the card once in the foreground (4.00 s, 1080x1920, 30 fps) and ran QC: 0 FAIL, 3 WARN (no audio, two holds). The ~2k over #16's estimate is Monitor's schema (7,752 characters, ~2.5k tokens), which the estimate left out. Monitor stays: 11 of the last 49 editor runs used it (39 calls), TaskStop 6. Expect about 13k.

None of the three called the Skill tool or any tool off its list.

Before this, editors loaded hyperframes (22 times), hyperframes-cli (2), qc (2) and brand-a-edit-house-rules (1) through the Skill tool; concept-makers loaded brand-a-copywriting (8), brand-a-brand-guidelines (2), paper-animation (2) and motion-references (1). The brief lines name those by path; the account skills sit in `~/.claude/skills/synced/<account folder>/<name>/`.

## Reopen if
A worker's run needs a skill its brief didn't name and can't find it by path, or a run of one of the three starts well above its expected cost.
