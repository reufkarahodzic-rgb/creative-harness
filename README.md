# creative-harness

A Claude Code harness for making ads, videos, banners and emails for brands: the rules, skills, worker agents, hooks, model cards and checks that turn a request into a reviewed, budgeted piece of work. It is published as an example of how the pieces fit. Brand content, client names, account ids and private paths are removed; the brand map in `brands.md` has one placeholder row.

Licensed under MIT (see [LICENSE](LICENSE)). Third-party skills keep their own licenses and are linked, not copied (see below).

## Install

```bash
git clone https://github.com/reufkarahodzic-rgb/creative-harness ~/creative-harness
bash ~/creative-harness/install.sh
```

`install.sh` links `CLAUDE.md`, the skills, the workers and the hooks into `~/.claude`, shows the settings it would add (run `python3 ~/creative-harness/settings/apply.py --dry-run` first) and then adds them, keeping your own values and making a backup. It also lists what this Mac lacks, such as ffmpeg or Node. Start a new Claude Code session afterwards. After adding, renaming or removing a skill, worker or hook, run `./link-skills.sh` again.

Check the repository with `python3 check.py`. It runs every limit and every test in `tests/`; FAIL stops a commit made through the pre-commit hook in `.githooks/`, WARN is for the weekly gardener.

## How it is organised

- **`CLAUDE.md`**: the entry file, loaded into every session and every worker. It holds three laws (truth, money, send), the **Where to go** table that sends each kind of request to its skill or worker, and two lines on replies. It has a size cap in `caps.json`.
- **`skills/`**: the flow and the production skills (see `skills/README.md`). Each skill is a folder with a `SKILL.md`.
- **`agents/`**: the worker definitions the lead hands work to: `researcher`, `concept-maker`, `shot-maker`, `editor`, `reviewer-rules`, `reviewer-brief`, `gardener`, `helper`, `designer`. A worker's tool list decides what it can call; `check.py` checks those lists and each worker's start-cost cap.
- **`hooks/`**: the money gate, the flow reminder, the grill check, the compaction hook, the QC gate, the harness guard (which keeps the zones below) and the sync.
- **`settings/`**: the permission rules, hook entries and skill visibility for `~/.claude/settings.json`, and the connector id table (`connectors.json`, placeholders here).
- **`decisions/`**: the dated rulings behind the rules, one short record each. Numbers are kept so that references stay stable.
- **`caps.json`**: every size and cost limit `check.py` holds, each with the date and reason it was set.
- **`brands.md`**: which brand a session is working for, from its folder words or account. `hooks/brand.py` reads it.
- **`job-folder.md`**: what goes where in a job folder and who writes each part.

## The flow

Every job runs through four stops. New work stops for you four times; in between, Claude runs on its own.

| Stop | What you get | Skills |
|---|---|---|
| 1. Grill | One round of numbered questions, each with a recommended answer | `grill-me` |
| 2. Option pick | 3 to 5 different options on one board | `options` |
| 3. Green light | The brief, the rough cut and the budget in one message | `to-brief`, then `produce` |
| 4. Final review | The finished piece, the review and QC results, and a "Next time" list | `produce`, `retro` |

Small jobs (a fix, a variant, one asset) take the short flow: one round of questions, then the final review. Along the way `models` gives one card per model version before any paid call, `qc` checks an output before anything is called done, and `creative-review` reads the result after QC.

## Learning loop

Once a week a scheduled run of the `garden` skill starts the `gardener` worker. It reads the last week of session records on this Mac (corrections, gate blocks, QC failures, which skills and workers were used, start costs against their caps) and writes at most ten proposals to `~/.claude/garden/`. Each proposal has its evidence and the exact small edit. You answer each one with Apply, Edit or Skip; the gardener writes nothing outside its garden folder. Friction notes (`skills/garden/scripts/friction.py add`) record a fault the harness caused, so the gardener can check it later.

## Zones

What Claude may change, and how (enforced by `hooks/harness-guard.py`):

| Zone | What | How it changes |
|---|---|---|
| Locked | `CLAUDE.md`, `hooks/`, `tests/`, `settings/`, `decisions/`, `check.py`, `caps.json`, `install.sh`, `harness.py`, `.githooks/` | only after your yes for that change, through `harness.py approve <path> --reason '...'` |
| Proposed | `skills/`, `agents/` | small edits you approved; a whole-file rewrite or a large cut is blocked |
| Append-only | "What we learned" lines in model cards | dated one-line additions; `check.py` warns when a section grows long |

## Money

Paid generation runs on one budget per job. Claude quotes the calls, shows a table with a small reserve for failed calls, and records it with `budget.py propose`; your yes becomes `budget.py approve`, which asks you to confirm. Inside the budget nothing asks again.

- Free tools (quotes, model lists, status, uploads and downloads) pass the gate.
- Any tool that publishes, shares, deletes, comments or changes account settings asks you every time, budget or not.
- A paid call first needs the model's card to have been opened by the agent making the call (`Model ids:` line).
- Every counted call is logged in the job's `spend.jsonl`, and the gate blocks once the approved budget is used up.
- Scripts that call a paid API run `budget.py charge` before each call. Direct API calls from the shell are blocked by `paid-api-guard.py`.

`python3 ~/.claude/hooks/budget.py status` shows calls used against approved.

## Third-party skills

Some skills are third-party and are linked from their own repositories rather than copied here; they keep their own licenses.

- **writing-for-agents** is shipped in `skills/writing-for-agents/` with its MIT license and a NOTICE: it is adapted from Matt Pocock's skills at <https://github.com/mattpocock/skills>.
- Other third-party skills are listed with their sources in [`skills/README.md`](skills/README.md). Install them from their source; the repository does not redistribute them.

## Checks

`python3 check.py` runs the checks; `python3 tests/test_<name>.py` runs one test file. Tests use made-up session records and fixtures; none of them needs a paid service or a live account.
