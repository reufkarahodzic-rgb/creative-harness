# 0032: A worker's tools line carries the desktop app's id form only

- **Status:** accepted, built 2026-12-02
- **Date:** 2026-12-02 · **By:** the user (approved dropping them), on Claude's proposal in decision 0031's "Not done"

## Ruling
- `settings/connectors.py write` puts a connector's tools into a worker's `tools:` line in the id form only (`mcp__<id>__<tool>`, every account's id), no longer also as `mcp__claude_ai_<Name>__<tool>`. It removes the CLI names it finds there.
- A `disallowedTools:` line and the allow rules keep both forms, so a tool kept from a worker or allowed stays so in the terminal too. The money gate, the Influee guard and the gardener keep knowing both forms.
- In the terminal (the `claude` CLI), workers have no connector tools. Jobs that use connectors run in the desktop app.

## Why
- The lead reads every worker's tool list on every turn. The CLI names were 141 of the lines' names and 6,299 characters, about 1,900 tokens a lead turn (2026-12-02), and the desktop app, where the jobs run, never resolves them in a `tools:` line (decision 0009).
- Every turn re-reads the whole context (decisions 0029, 0031), so a cut in what the lead loads saves on every turn of every job.

## Reopen if
Jobs need connector workers in the terminal, or the desktop app starts resolving the `mcp__claude_ai_…` form in a `tools:` line (then that form alone may be the shorter one).
