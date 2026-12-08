# 0004: Skill folders keep their paths; groups live in the catalog

- **Status:** accepted
- **Date:** 2026-11-27 · **By:** the user, on Claude's proposal

## Ruling
Skills stay at `skills/<name>/` (ours) and `vendor/<name>/` (third-party). Grouping them into folders such as `skills/flow/` was turned down; `skills/README.md` groups them instead.

## Why
Skill docs, scripts and existing film projects use paths like `skills/<skill-name>/...` (15+ places on 2026-11-27). Moving the folders would break them. Claude Code also expects personal skills at `~/.claude/skills/<name>/SKILL.md`, which `install.sh` links flat anyway.

## Reopen if
Nothing outside the repo uses skill paths any more, and the catalog stops being enough to find things.
