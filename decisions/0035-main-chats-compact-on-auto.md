# 0035: Main chats compact on auto, not 200k

- **Status:** accepted, built 2026-12-07
- **Date:** 2026-12-07 · **By:** the user, who ran `/autocompact auto all` that morning, then on Claude's question whether auto should replace the harness's 200k: "Yes, make it auto"
- **Replaces:** the 200k main-chat window of decision 0033 (and the 300k of decision 0029 before it). The rest of 0033 stands.

## Ruling
- **Main chats compact on auto.** `settings/claude-settings.json` sets no top-level `autoCompactWindow`. Its `modelSettings` gives each model `"autoCompactWindow": "auto"`, the same block `/autocompact auto all` wrote to `~/.claude/settings.json`. Auto is the window Claude Code tunes for the model, about 400k on the 1M models (the command's own message: "near 400k, for your 1M models").
- **Workers keep their own windows.** Each agent file's `autoCompactWindow` (100k–200k, decision 0029) is unchanged.
- **The long-chat line stays at 150k.** The flow reminder's line comes from what every turn re-reads, not from where the chat compacts, so it now comes well before the compaction (decision 0031).
- **Moving a Mac over.** `settings/apply.py` removes a top-level `autoCompactWindow` still at a value the repo set before (200000 or 300000; `DROPPED`), and adds `modelSettings` where it's missing. A value of your own stays.
- **The weekly size report.** On auto, a main session has no fixed window, so `run_size.py` doesn't judge it against one; workers are judged as before.

## Why
- The user wants the larger, model-tuned window for main chats.
- Claude Code reads `modelSettings.<model>.autoCompactWindow` as a number (at least 100000) or `"auto"`. Within one settings file it replaces the top-level `autoCompactWindow` for that model, and the model's canonical name also matches its dated, [1m], Bedrock and Vertex spellings (Claude Code 2.1.332, the setting's own help text).

## Cost
- Main chats can now run to about 400k before they compact. Every turn re-reads the whole context, so a turn late in a long chat costs about twice what it did at 200k. The 150k long-chat line is what keeps that in check: it suggests a new chat from the job's `log.md`.
- A model missing from `modelSettings` gets Claude Code's own default. `/autocompact` adds a new model when it's run.
