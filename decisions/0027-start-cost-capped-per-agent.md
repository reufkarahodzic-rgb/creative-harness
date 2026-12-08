# 0027: Start cost is capped per agent

- **Status:** accepted, built 2026-12-01
- **Date:** 2026-11-27 · **By:** the user, in "What do the hooks and check.py enforce in v2, at the time a rule is broken?" (ticket #17) (section 5); built in ticket #36, where the user chose on 2026-12-01 to have the lead's runs opened by a session and corrected, rather than opening them by hand

## Ruling

The lead and every worker in `agents/` has a **start-cost cap** in `caps.json` (`start_cost.<agent>`), with the readings it was set from. Start cost is the first turn's input, cache-creation and cache-read tokens in Claude Code's session record, with a one-line brief. A cap is the lowest of three runs, rounded up to the next 1,000, and never above 65,000 for the lead or 30,000 for a worker. It rises only with the user's yes (the file is locked) and a new date and reason. The gardener reads each agent's start cost weekly (ticket #37).

| Agent | Readings, 2026-12-01 | Cap |
|---|---|---|
| lead | 63,315 · 63,286 · 63,335 (measured 64,006 · 63,977 · 64,026, see Why) | 64,000 |
| helper | 16,450 ×3 | 17,000 |
| shot-maker | 11,838 ×3 | 12,000 |
| editor | 11,470 ×3 | 12,000 |
| designer | 9,946 ×3 | 10,000 |
| gardener | 8,297 ×3 | 9,000 |
| researcher | 8,231 ×3 | 9,000 |
| concept-maker | 8,027 ×3 | 9,000 |
| reviewer-rules | 6,778 ×3 | 7,000 |
| reviewer-brief | 6,321 ×3 | 7,000 |
| blind-reader | 5,191 ×3 | 6,000 |

Start cost can't be measured at commit, so `check.py` fails the structural causes of the big jumps (tests in `tests/test_agent_caps.py`):
- **An agent without a tool list.** A worker needs a `tools:` line; a `disallowedTools:` line alone isn't one. The lead is the agent `settings/claude-settings.json` names under `"agent"`. Its `disallowedTools:` line counts as its tool list, and it fails only with neither line.
- **A worker listing connector or server tools without `ToolSearch`.** These are any `mcp__…` name.
- **A worker listing the Skill tool.**
- **An agent in `agents/` with no start-cost cap.** A cap above its target fails too, and so does a cap without dated readings (`{"date": "YYYY-MM-DD", "tokens": N}`). A cap for an agent no longer in `agents/` warns.

## Why

- **Per agent, not one shared 30k** (#17 §5): it locks in the gains of "What is each worker's exact tool list?" (ticket #16). On 11-27 the researcher went from about 12k to 19.7k by gaining three Higgsfield tools that loaded in full, and the ToolSearch rule fails that commit. Four workers took on about 12.5k each when the app added Artifact, and each one's own cap flags it the next week. One shared 30k cap would have hidden both.
- **Which agents count:** every file in `agents/` in the repo, so 12 with `blind-reader` and `lead`. Test copies in `~/.claude/agents/` don't count.
- **The lead's tool list.** Decision 0026 gave the lead a `disallowedTools:` line and no `tools:` line on purpose: it keeps every tool but the connectors and the few app tools it hides. A `tools:` line would have to name every built-in and app tool the lead uses, and it would drop the next one the app adds. So the hidden list counts as its tool list. The lead is found through the settings rather than by its name, so the rule follows whichever agent the settings start sessions as.
- **"Connector tools" means any `mcp__` name.** claude.ai connectors, Paper and Figma desktop all load in full without `ToolSearch` (#16). The built-in browser's tools load in full either way, so for a worker with only browser tools the rule costs `ToolSearch`'s schema and no saving. No worker is in that case today (helper lists ToolSearch). One rule with no list of exceptions is easier to keep.
- **Workers measured:** three rounds on 2026-12-01 at 11:52, 11:54 and 11:58 CET, from a lead session in a scratch project. Each worker got the 99-character brief "Start-cost measurement for ticket #36. Use no tool and write nothing. Reply READY and nothing else." The three runs of each worker matched to the token.
  - project's CLAUDE.md (510 characters) and memory index (137) are within 50 characters of a creative project' (469 and 173).
  - shot-maker's runs include the user's uncommitted edit in `~/creative-harness` that adds two Magnific tools (`images_depth_map`, `images_segment`), loaded as names through ToolSearch.
  - Earlier readings were higher mostly because of their briefs (847 characters to about 2k tokens): shot-maker 11.4k (#34), researcher 9.1k (#27), concept-maker 10.0k, editor 13.1k and  9.1k (#30), helper 16.5k (#28), designer 10.3k (#32).
- **Lead measured:** three fresh sessions in `~/Projects/a creative project` at 12:03 CET (`1632209c`, `5c7e3b5b`, `7c9ebb2d`), each told to reply READY and use no tool. On the user's word, the lead session opened them, and they measured 64,006, 63,977 and 64,026.
  - **How a session opened by another session differs** from one the user opens, part by part in the session record:
    - its server instructions are 3,067 characters instead of 14,222 (only Chrome's and Paper's, as #32 found);
    - its desktop-app block is 2,410 characters longer (the side-session section);
    - its first message is 4.6k characters: the linked-sessions list, mostly session ids, and the brief;
    - its environment names the notes folder;
    - the easel plugin's one tool arrives just after start.
  - Every other part matches, character for character, `09908065`: a lead the user opened in a creative project at 11:10 the same day, under the same settings, with a 289-character prompt, at **63,312**. The matching parts are the worker list, the skill list, CLAUDE.md and the other 12 blocks of the system prompt.
  - So the correction is measured, not estimated. It is the runs' mean (64,003) less 63,312, which is 691 tokens, and the corrected readings are 63,315, 63,286 and 63,335. `fa534edd`, another lead the user opened that morning with a 243-character prompt, read 63,247 (decision 0026).
  - The user had picked to start them and add #32's ~4.4k for the missing server instructions. Measured, the extras such a session carries outweigh the instructions it lacks, so the net correction is −691, not +4.4k.
- **The cap is a floor.** It's measured with a one-line brief, and a real run adds its brief (a 2k-token brief is about 2k over). So the gardener compares each reading less its brief: `start-cost.py` prints the brief's size, at about 3.3 characters per token. For the lead it subtracts the first prompt.

## Reopen if

- An agent's start cost moves for a reason outside its own files: an app update (as Artifact did), a new built-in tool, or the server instructions. Measure three runs again and change the cap with the user's yes.
- A worker needs what the rules forbid: the Skill tool, or a server tool without ToolSearch.
- The lead's cap nears 65,000. The next cut is the worker list in its first message, 27,728 characters (decision 0026).
- Sessions opened by another session start to get the same server instructions as the user's. The lead can then be measured directly, with no correction.
