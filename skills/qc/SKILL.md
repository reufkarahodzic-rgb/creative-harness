---
name: qc
description: Mechanical checks for a finished render, image, folder of images, page, PDF or piece of copy (size, frame rate, codecs, length, loudness, black, frozen or silent stretches, cuts, flash cuts, single-frame pops, sparse frames, safe zones, blank or cut-off images, counts per size, the project's banned claims and phrases, pages wider than a phone, a PDF's page count and page size), plus contact sheets, page slices and PDF page sheets to look at. Use before calling any video, image, page, PDF, copy or delivery done, or when the user asks to check, QC or verify files.
---

QC checks what a script can measure. It never judges quality; that's for the review and the user.

## Run it

```bash
python3 ~/.claude/skills/qc/scripts/qc.py <file> [--preset <name>] [--config <project>/qc.json] [--out <dir>] [--joins 3.5,8.3,9.93] [--captions words.json]
```

- **Presets:** `meta-reels`, `meta-stories`, `shorts`, `tiktok`, `vertical-all` (fits Meta and Shorts at once), `feed-4x5`, `square`, `landscape`. `--list-presets` prints their numbers.
- **1.91:1 videos** (1200×628 and other 1.91 sizes) fail under 10 s whatever the preset says, when a job names one (the user, 2026-11-10; kept by decision 0003).
- **The project's `qc.json`** overrides the preset: `preset`, `size` with `exact_size` (banners), `fps`, `duration` (`min`, `max`), `loudness`, `safe` (the safe box as a share of the frame per side, `top`, `bottom`, `left`, `right`; the sparse check and `sheet_safe.jpg` read it), and allowed stretches, each with its reason as a third item: `"allow_freeze": [[27.5, 30, "the end card holds still"]]`, `"allow_pops": [[9.9, 10.1, "a cut inside the footage"]]`, or `"allow_flashes"` (below). The report prints each allowed moment with its reason, and asks for one when a range has only two items.
- **Flash cuts** (WARN): two hard cuts within 10 frames, where the picture changes and changes again, so the frames between can flash an old scene back. Step those frames. A meant one, such as a flood or a push through a letter, goes in `"allow_flashes": [[16.6, 16.8, "the flood"]]`.
- **Single-frame pops** (WARN): a frame that changes at least 3× more than the three frames either side of it, away from a detected cut. This is usually something appearing, vanishing or flooding in one frame. Snapshot it and give it a move or a fade of 0.3 s or more.
- **Sparse frames** (WARN): for 0.4 s or more, the content in the safe area (the frame minus 6 % margins without a preset) spans under 30 % of its height. That's one small thing on a flat ground: a lone dot, a small header, a single line. Fill it with the hero. A meant one, such as one word slammed in at a drop, goes in `"allow_sparse": [[22.5, 22.9, "one word slammed in on the drop"]]`.
- **Joins** (a cut you made from a cut list): pass every segment boundary with `--joins` (or `"joins"` in `qc.json`), our own cuts inside a slot included. Scene detection misses a join between similar shots; QC names each missed one, adds it to the cuts the flash and pop checks use, and puts a frame either side of each join on `cuts/` and the cuts sheet, so you look at every join.
- **Short shots** (WARN): a shot between two cuts under 1.5 s (`min_shot` in `qc.json`; 0 turns it off) goes by before it reads. A meant one, such as a hook montage, goes in `"allow_short": [[0.8, 4.3, "the hook montage"]]`.
- **Cuts inside a spoken line** (WARN): give the on-camera speaker's words with `--captions` (creative-review's `transcribe.py` words.json of the render, or a caption list), or `"captions"` in `qc.json` beside it, and QC names each cut that falls between two words of one line (words under 0.25 s apart, `line_pause`). A voice-over over B-roll is cut freely, so leave it out.
- **Output** goes to the job's `qc/<file name>/` folder: `report.md`, `report.json`, `sheet.jpg` (16 frames), `sheet_safe.jpg` (the same frames with the platform's unsafe areas in red) `cuts/` (a frame after each hard cut) and `cuts_sheet.jpg` (those frames on one labelled sheet). For an image, `safe.jpg`.
- **Render and check in one turn** (the editor's way): `python3 ~/creative-harness/skills/qc/scripts/render_check.py <output> [--vs prev --at 2,5.5] -- '<render command>'` waits for other renders on this Mac, never renders over an earlier version, runs this QC with the first `qc.json` from the output up to the project, and prints only the FAIL and WARN lines and the sheets. `--vs` puts the previous version's moments above the new ones, the change boxed, with where it changed in px; a folder of statics is compared file by file.
- **Takes side by side:** `python3 ~/.claude/skills/qc/scripts/contact_sheet.py <files> --out <sheet.jpg>` puts images and video takes (three frames each, one row per take) on one labelled sheet.
- **Images** also get pixel checks:
  - **blank** (FAIL): the whole picture is one flat colour;
  - **flat area** (WARN): an outer third is plain white or black, usually a background that didn't load in the export;
  - **edge** (WARN): something runs into the frame edge, like a sticker or product cut off. Set `"edge_check": false` in `qc.json` for full-bleed photos.
- **AI label** (FAIL), on images, folders and 16 full-size video frames: text such as „Ustvarjeno z UI“ read on the picture (decision 0001: the disclosure goes in the post). It needs `swiftc`; without it the report says it wasn't checked.
- **A folder of images** (a delivery, a batch of exports): `qc.py <folder> [--expect 1080x1920=10,1200x628=10] [--delivery] [--out <dir>]`.
  - It checks every image and counts them per size; `--expect` turns the counts into PASS or FAIL.
  - It draws one `sheet_<size>.jpg` per size, in name order.
  - It skips folders named `qc` and folders starting with `_`, where old versions are parked.
  - Run it with `--delivery` on every delivery folder before you say it's done: it fails a folder that holds more than one size, since a delivery has one subfolder per format.
  - A delivery holds only the formats the job names, with `--expect` listing exactly those sizes: no extra version, such as a 1.91:1 cut nobody asked for (decision 0003). A size in the counts that the brief doesn't name comes out before delivery.
- **Copy** (a text file: ad copy, captions, an ad-platform export; `.md .txt .csv .tsv .json .html .srt .vtt`): `qc.py <file> --config <project>/qc.json` checks it against the project's `copy_rules` (a regex, FAIL or WARN, the rule's source and what to write instead, optionally only when the text names a brand) and warns on years already past ("Smo v 2025"). A customer's verbatim quote that trips a rule goes in `"copy_allow"`. Run it on every piece of copy before it goes into a design or an upload.
- **A page** (HTML, an artifact): `python3 ~/.claude/skills/qc/scripts/render_page.py <page.html> [--out <dir>]` renders it the way an artifact shows it, at 1280 px and at a true 390 px phone width, light and dark. It FAILs when something runs past the phone screen outside its own scroll box, and cuts every render into slices in `slices/`.
- **A PDF** (a brief, a deck, a print file): `qc.py <file.pdf> [--page-size A4] [--pages 4]`, or the job's spec in `qc.json` as `"pdf": {"page_size": "A4", "pages": {"min": 1, "max": 4}}`.
  - **page size** (FAIL off the spec): a paper name (`A3`–`A6`, `Letter`, `Legal`, `Tabloid`) takes either orientation, `"A4 landscape"` pins it, `[210, 297]` or `--page-size 210x297` gives mm. Within 1 mm counts. Without a spec the report names the size, and warns when the pages differ.
  - **page count** (FAIL off the spec): `--pages 4` or `--pages 2-6`.
  - **blank pages** (WARN): usually a print overflow, content a few pixels past the page before.
  - It renders every page into `pages/` (1240 px wide) and puts them on `pages_sheet.jpg`, 12 pages a sheet. It needs `swiftc`, like the AI-label check.
- **A long image**: `python3 ~/.claude/skills/qc/scripts/slices.py <render.png> [--height 1400]` cuts it into screen-high slices, top to bottom.
- **Exit code** 1 means at least one FAIL.

## Read it

- **FAIL** breaks a spec: fix it and run again.
- **WARN** needs a look: fix it, or say in the handover why it stays.
- **Then look** at `sheet_safe.jpg` and `cuts_sheet.jpg` (or `safe.jpg`) yourself: no text, logo or product detail in the red areas, nothing cut off, no broken frames.
- **For a page or long image,** look at every slice in order, desktop and phone, to the last one.
- **For a PDF,** look at `pages_sheet.jpg`, and open a page in `pages/` where text, logos or prices decide.
- **A closer look at a moment:** `python3 <this skill's folder>/scripts/peek.py <file> <times>` saves it at 540 px (about 700 tokens; a full-size frame costs about 1,600, and stays in the context for every later turn). A full-size frame only where text, logos, hands or product decide.
- **Your look is a note for the user, not a pass:** automatic judges of video agree poorly with people. Then list what you couldn't check: sound, music, delivery and taste are for a person.

The loudness target (−14 LUFS, true peak −1 dBTP) is a house convention, since no platform publishes one. The safe zones come from Meta's and YouTube's own specs as of 2026-11-04. TikTok publishes its zones only as templates, so `tiktok` uses the combined vertical box.

## Done

Every FAIL is fixed, every WARN is fixed or explained, and you have looked at the safe-zone sheet, or at every slice of a page or long image.

The QC gate (`~/.claude/hooks/qc-gate.py`) holds the end of a turn, the lead's and each worker's, until every image, video, copy file, page and PDF changed in a job's `out/` (by the session, or by that worker) has a report written after its last change. A folder run covers the images in it; each video, copy file, page and PDF needs its own run. The hook finds reports anywhere in the job, so keep the default `--out`. Moving or renaming a file counts as a change, so run QC on the delivery folder in its final layout.
