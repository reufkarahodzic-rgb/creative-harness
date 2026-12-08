# Skills

Every skill in the harness, by group. Claude picks a skill by its description, so this page is for people and for the gardener: what exists and how Claude reaches it. Our skills live in `skills/<name>/`. Third-party skills are listed in the main README under Third-party skills.

**Reach:** *auto*: Claude sees the description and picks it on its own. *name-only*: listed by name only (`skillOverrides` in `settings/claude-settings.json`), so it costs almost nothing until Claude or you call it by name.

## Flow (the four stops)

| Skill | What it does | Reach |
|---|---|---|
| `grill-me` | Stop 1: one round of numbered questions, each with a recommended answer | auto |
| `options` | Stop 2: 3–5 different options side by side | auto |
| `to-brief` | Turns the picked option into a brief with criteria, checks and cost | auto |
| `produce` | The green light, then makes, checks and reviews the piece with workers | auto |
| `retro` | Lessons for the next job at every final review | auto |
| `garden` | The weekly gardener: proposals from the week's sessions, then applying the accepted ones | auto |

## Craft

| Skill | What it does | Reach |
|---|---|---|
| `models` | One prompting card per model version, plus the route script | auto |
| `qc` | Mechanical checks for renders, images, pages and copy | auto |
| `creative-review` | Two reviewers, house rules versus brief, on a finished piece | auto |
| `writing-for-agents` | How to write skills, workers, cards, house rules and CLAUDE.md (MIT, from Matt Pocock's skills; see its LICENSE and NOTICE.md) | auto |

## Retired

Retired skills are off the skill list. To bring one back, move its folder back into `skills/` and run `./link-skills.sh`.
