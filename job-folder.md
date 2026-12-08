# Job folder

What goes where in a job, and who writes it. A project's CLAUDE.md can name other places; then it wins.

Each job lives in `jobs/<slug>/`:

| Path | What | Written by |
|---|---|---|
| `brief.md` | The brief, signed off at the green light | the lead (`to-brief`, `produce`) |
| `refs/` | Reference pictures and source files fetched for the job (web pages, cloud drive, Drive, Notion, Influee), under their own names | helper |
| `options/` | One sheet per option (`NN-<slug>.md`) with its proof, and `board.md` | concept-makers; the board by the lead |
| `tickets/` | `NN-<slug>.md`, for several deliverables or a film | the lead (`to-brief`) |
| `prompts/`, `batches/` | Shot prompts (`<shot>-v<N>.md`) and quoted calls (`<shot>-v<N>.json`) | shot-makers |
| `raw/<shot>/` | Every take, `shortlist.md` with every call, and `sheet.jpg`, the takes on one contact sheet | shot-makers |
| `design/` | Screenshots and exports of Figma frames and Paper artboards, `<frame>_v<N>.png`, a new file every time | the designer |
| `selects/` | Approved takes, the only ones that go into the edit | the lead |
| `out/` | Renders named `<slug>_v<N>_<format>`, a new file every time; previews and parked versions in `out/_<name>/` | the editor or the designer, or the lead on a small job |
| `qc/` | QC reports and sheets | the `qc` script |
| `review/v<N>/` | The evidence pack and both reviews | the lead (`creative-review`) |
| `log.md` | Decisions, approvals and notes, append only, with a handoff at every stop | the lead only |
| `budget.json`, `spend.jsonl` | The budget and every paid call | `budget.py` and the gate only |

Workers read what they need, write only their own files and reply with paths; the lead opens what they made before showing it to the user.

**New version, new file.** A take, prompt, batch or render never overwrites an earlier one: each change gets the next `v<N>` or a new name. Raw attempts stay in `raw/` and approved selects in `selects/`; only selects go into the edit. Reference files keep their names.

## Handoff

At every stop the lead appends this to `log.md`, so any session can pick the job up from what's written:

```
## Handoff: <date> <time>, <stop>
- Approved: <what, by whom, when>
- Open: <numbered notes not yet applied; questions waiting for the next stop>
- Next: <the next step>
- Paths: <brief, latest render or sheet, budget>
```

The stop's name ends the heading line, and the grill check reads it (decision 0013): until `log.md` holds `## Handoff: <date> <time>, grill`, the user is asked before the job's first making step. Write the grill's handoff as soon as the grill is answered.

To continue in a fresh session ("continue jobs/<slug>"), read `brief.md` and the last handoff, then carry on from its next step. After a compaction, a hook prints the newest job's last handoff.

Next to `jobs/`, for the whole project: `feedback.md` (reviewer notes, verbatim), `house-rules.md` (this brand's judgement rules) and `qc.json` (formats and extra checks).
