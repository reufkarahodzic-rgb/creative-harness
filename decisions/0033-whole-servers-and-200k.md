# 0033: A server a worker has whole is one entry in its tools line; main chats compact at 200k, the long-chat line at 150k

- **Status:** accepted, built 2026-12-02; since 2026-12-07 main chats compact on auto, not 200k (decision 0035); the rest stands
- **Date:** 2026-12-02 · **By:** the user (approved the first three builds), on Claude's proposal of context-cost tunings after decisions 0029–0032

## Ruling
- **Whole servers.** `agents/connector-tools.json` may give a server `"whole"` instead of names or `'*'`. `settings/connectors.py write` then puts the server into the worker's `tools:` line once: `mcp__<id>` for each account's id of a connector, `mcp__Paper` for a local server. In a `disallowedTools:` line, `"whole"` is the same pattern as `'*'` (`mcp__<id>__*`, both forms). Any other word stops the write.
- `"whole"` is only for a worker meant to have every tool of that server, including tools the server adds later, which come in unseen (decision 0009's reason for names). Today that is designer's Paper (41 of 41). A list that leaves tools out stays named:
  - shot-maker's Magnific (38 of 320 tools), Higgsfield (19 of 204) and ElevenLabs (24 of 252);
  - designer's Figma (14 of 50; #16 left out its paid and unused tools);
  - researcher's quote tools, helper's Influee (download only, Law 3), Notion (read only), cloud drive, Google Drive and Claude Docs (7 of 8, no `delete`).
  `disallowedTools:` lines are unchanged.
- `check.py`'s card check counts a whole server (`mcp__<id>` or `mcp__<id>__*`) on shot-maker's line as every tool the app lists for it. The money gate needs no change: a tool it has never seen on a generation connector needs a budget unless its name reads as a read (`brand_new_paid_tool` in `tests/test_budget_gate.py`), and Paper and Figma never bill.
- **Main chats compact at 200,000 tokens**, not 300,000: `"autoCompactWindow": 200000` in `settings/claude-settings.json` (decision 0029). Workers keep their own windows.
- `settings/apply.py` keeps a key you set to a value of your own (decision 0026). A key still at a value the repo itself set before (`FORMER`: `autoCompactWindow` 300000) moves to the repo's value and is listed with the additions. A Mac installed under decision 0029 gets 200,000 the next time apply.py runs.
- **The long-chat line comes at 150,000 tokens** (`LONG_CHAT` in `hooks/flow-reminder.py` and `skills/garden/scripts/run_size.py`): the last 50k before a compaction, not at a size a main chat now rarely reaches.

## Why
- The lead reads every worker's tool list on every turn. On 2026-12-02 the `tools:` lines were 13,984 characters on main; Paper's 41 names in designer's line were 1,145 of them. As one entry, designer's line goes from 2,965 to 1,820 characters, all lines from 13,984 to 12,839: about 300 tokens a lead turn.
- The hoped-for cut (about 2,800 tokens a lead turn) came from shot-maker's and Figma's lists. Today's app lists far more tools on those servers than the workers carry: 776 on shot-maker's three against its 81. Whole entries there would give shot-maker every brand-kit, project, website and agent tool, and with ToolSearch its runs would load all 776 names, about 50,000 characters (~15k tokens) on every shot-maker turn instead of the lead's ~2k.
- Decision 0009 tested the whole form in the app on 2026-11-27. Retested 2026-12-02 in the desktop app with a throwaway worker whose line held `mcp__Paper` and Magnific's id alone (plus Read and ToolSearch): it saw Paper's 41 tools and Magnific's 320 as names, and `images_models_list` and Paper's `list_resources` both ran. A new agent file showed up only on the session's next turn.
- Chats that ended past 200k were 47% of last week's re-read tokens (the gardener's numbers, 2026-12-02). Every turn re-reads the whole context (decisions 0029, 0031), so compacting at 200k caps what each later turn re-reads.

## Reopen if
- A server a worker has whole gains a tool it shouldn't have: name its list again.
- A server shrinks to about what a worker's named list holds: make that list whole.
- The gardener shows main chats losing a brief detail or redoing a step after compacting at 200k: raise the window, not the line.
