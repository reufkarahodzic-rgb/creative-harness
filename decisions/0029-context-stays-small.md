# 0029: Context stays small: each worker compacts early, simple workers think less, sessions compact at 300k

- **Status:** accepted, built 2026-12-01; since 2026-12-02 main chats compact at 200,000, not 300,000 (decision 0033)
- **Date:** 2026-12-01 · **By:** the user (asked that the harness stop rereading context constantly), on Claude's proposal

## Ruling
- Every worker sets `autoCompactWindow` in its agent file: 200,000 tokens for the workers that look at pictures and renders (editor, shot-maker, designer), 150,000 for the rest, 100,000 for blind-reader.
- Workers with simple jobs set their own reasoning level: helper and blind-reader `low`; researcher, both reviewers and the gardener `medium`. The makers keep the session's.
- The image-heavy workers, helper and concept-maker have a "Keep your context small" section: sheets instead of frames, numbers instead of pictures, `grep` instead of whole files, one job per run.
- Every session compacts at 300,000 tokens instead of near the full 1M window: `"autoCompactWindow": 300000` in the settings (a worker's own, lower value wins for it). Not the percentage variable `CLAUDE_AUTOCOMPACT_PCT_OVERRIDE`: it applies to every worker too, and 30% of a 150k window would compact every ~45k tokens, each compaction a large request and a cache rebuild.

## Why
- On every turn the model re-reads its whole conversation so far; caching makes that cheaper but it still counts against the plan. Decisions 0026 and 0027 cut what a session loads at start (the lead 134k to 63k, workers 6–17k), but start cost is a small part of a job; how far a run's context grows was never capped.
- 2026-12-01, this Mac: re-reading the context (cache reads) was about 65% of the day's price-weighted use, before v2 as well (70–71% over Nov 17–29). Turns that ran with more than 200k of context made 75% of the day's use; more than 400k, 36%. The heaviest worker runs went 150–380 turns with context peaking at 460k–960k; one editor held 328 frames. Images and long files stay in the context for every later turn.
- Model thinking was 55–88% of a worker run's time, and every worker inherited the session's `xhigh`, a helper fetching one file included.
- The app documents `autoCompactWindow` and `effort` as agent-file keys and `autoCompactWindow` as a settings key (minimum 100,000 tokens; a worker's own value lowers it for that worker) (code.claude.com docs: sub-agents, settings-reference, env-vars, prompt-caching; read 2026-12-01).
- Not done: the one-hour cache for workers (`subagentPromptCacheTtl`). Rebuilds after an expired five-minute cache were 10% of worker use on 2026-12-01, but the one-hour lifetime bills every cache write higher, and writes were 21% of worker use: about even, so it waits for the gardener's numbers.

## Reopen if
The gardener's weekly evidence shows a worker's quality dropping after compaction (a lost brief detail, a redone step), a simple worker's answers getting worse at its lower level, or the weekly use not falling. Then raise that one worker's window or level, not all of them.
