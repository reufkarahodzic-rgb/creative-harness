# 0009: Connector ids live in one table, and a script writes every tool name from it

- **Status:** accepted, built 2026-11-27; since 2026-12-02 a `tools:` line carries the id form only (decision 0032), and a worker meant to have every tool of a server gets it as one entry, `"whole"` in the lists file (decision 0033)
- **Date:** 2026-11-27 · **By:** the user, in "Which way does each paid service reach its worker?" (ticket #7) (section 3) and "What is each worker's exact tool list?" (ticket #16) (sections 3–5); built in ticket #19

## Ruling
`settings/connectors.json` holds each claude.ai connector's current id on the shared account, and the ids it had before. No other file names a connector id by hand. Each worker's connector tools are listed by short name in `agents/connector-tools.json`. `settings/connectors.py write` writes them into the worker's `tools:` or `disallowedTools:` line in both forms: `mcp__<id>__<tool>` for the desktop app, `mcp__claude_ai_<Name>__<tool>` for the CLI. Paper's names come from its own server. The same command writes the table's allow rules into `settings/claude-settings.json` and `~/.claude/settings.json`.

When a connector is added again under a new id, `connectors.py refresh` reads the new id from the desktop app's session files, and `write` puts it everywhere. At every session start `hooks/sync.py` runs `connectors.py check`. It names every agent or settings file that still carries an old id, and every hook that knows a connector only by an old id. A hook may keep a former id beside the current one, since a gate that knows more ids misses fewer calls. The table is locked, because it decides the allow rules. The lists stay with the workers, in the proposed zone.

A `tools:` line accepts a whole server, tested in the desktop app (Claude Code 2.1.330) on 2026-11-27. With `mcp__Paper`, `mcp__Paper__*` or a connector's id alone (`mcp__1a59c906-…`, Claude Docs), the worker got every tool of that server (41 and 8), and its calls worked. With `ToolSearch` in the line, those tools loaded as names, except the three Claude Docs marks to always load in full. We still write the names out, as #16 decided, so a server that gains a tool doesn't widen a worker without anyone seeing it. For a `tools:` line, `'*'` in the lists file stands for that write-out. For `disallowedTools:` it stays the pattern `mcp__<id>__*`, so a tool the server adds later stays out too.

## Why
- In the desktop app a worker's `tools:` line resolves only the id form. On 2026-11-27 shot-maker's 63 connector names were exactly its id forms (#16).
- An id changes whenever someone adds the connector again on the shared account. ElevenLabs went from `a1acb336-…` to `a1f3ef4d-…`. The desktop app's session files on this Mac show six of the eleven connectors with two to six ids each since August. On 2026-11-27, `~/.claude/settings.json` still allowed the old ElevenLabs id, and researcher's CLI forms lacked three of its Higgsfield quote tools.
- The app's own session files (`~/Library/Application Support/Claude/claude-code-sessions/…/local_*.json`, field `remoteMcpServersConfig`) hold each connector's name, id and tool names. So no session has to load a connector to learn its id, and nothing changes on the shared account (decision 0008).

## Reopen if
The desktop app resolves the `mcp__claude_ai_…` form in a `tools:` line, or gives connectors names that don't change when they are added again.
