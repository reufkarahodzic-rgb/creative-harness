# 0005: Each Mac clones and links the repo; no plugin packaging yet

- **Status:** accepted
- **Date:** 2026-11-27 · **By:** the user, on Claude's proposal

## Ruling
Each Mac clones `~/creative-harness` from GitHub and runs `install.sh`, which links CLAUDE.md, the skills, the workers and the hooks into `~/.claude`. The repo is not packaged as a Claude Code plugin.

## Why
A plugin can't carry CLAUDE.md, and the docs don't say it can carry permission rules. Plugin skills and workers get a prefix (`creative-harness:grill-me`), hooks run from the plugin's own folder (the `~/.claude/hooks/budget.py` path in Law 2 would break), and auto-update for a third-party marketplace is off by default. Linked folders keep every name and path and pick up edits at once (Claude Code docs, checked 2026-11-27).

## Reopen if
The setup is shared with people who shouldn't clone the repo, or plugins gain CLAUDE.md and settings support.
