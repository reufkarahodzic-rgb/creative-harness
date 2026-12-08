# 0018: helper finds and fetches every file, and writes only in Claude Docs

- **Status:** accepted, built 2026-11-30 (ticket #28)
- **Date:** 2026-11-27, built 2026-11-30 · **By:** the user, accepting the recommended answers of "What is each worker's exact tool list?" (ticket #16) (section 4) and "How does a request find its skill or worker?" (ticket #8) (section 6)

## Ruling
helper reads and downloads everywhere and writes only in Claude Docs. Its `tools:` line names, and `disallowedTools` is gone:
- Read, Write, Edit, Bash, ToolSearch, WebFetch, WebSearch;
- the built-in browser (12): navigate, computer, browser_batch, get_page_text, read_page, find, tabs_create, tabs_close, tabs_context, javascript_tool, read_network_requests, resize_window;
- cloud drive (10): search, list_folder, get_file_metadata, get_file_content, get_file_content_metadata, download_link, get_shared_link_metadata, list_shared_links, check_job_status, run_file_content_extraction;
- Google Drive (5): search_files, get_file_metadata, read_file_content, download_file_content, list_recent_files;
- Notion (5): notion-search, notion-fetch, notion-get-comments, notion-download-attachment, notion-get-file-download-urls;
- Influee (12, find and download only): get_viewer, list_workspaces, list_brands, list_campaigns, get_campaign, list_collaborations, get_collaboration, list_delivered_content, get_delivered_content, list_tasks, get_creator, get_creator_portfolio;
- Claude Docs (7): read, query, export, guide, create, update, batch. Never delete.

It gets no tool that uploads, shares, moves or deletes on any service, and no Influee approve, decline, accept or reject tool (0002; `hooks/influee-guard.py` still blocks the rest). It also gets no Skill, Artifact, iOS Simulator, visualize, the app's task tools, Claude in Chrome, Figma or Paper. Figma and Paper go to designer (0019), and Claude in Chrome stays with the lead.

It fetches reference pictures before a shot and puts cloud drive, Drive, Notion and Influee files into the job folder. Each file goes where the worker brief says, otherwise into the job's `refs/` (a new row in `job-folder.md`), under its own name, as reference files keep theirs (`job-folder.md`). helper replies with the paths.

The connector tools stand by short name under helper in `agents/connector-tools.json`, and `settings/connectors.py write` writes them in both forms (0009). The browser's 12 are written straight into the line. They have one fixed name (`mcp__Claude_Browser__…`) and no id, and the script leaves entries it doesn't manage as written.

## Why
- helper was defined by what it couldn't use, so it loaded every app tool. On 2026-11-28 to 11-30 it started at 58.7–59.4k tokens (four runs), and at 66.0k in Projects/tuning on 11-29. 41 tools came in full: Artifact, Skill, SearchPlugins, 18 browser tools, the iOS Simulator, visualize and the app's task tools. About 790 connector names came on top.
- The lead no longer calls cloud drive, Influee, Drive, Notion or Claude Docs (#8 section 6; 519 lead cloud drive calls in 30 days), so one worker finds and fetches for it. Fetching reference pictures moves here from shot-maker, whose browser use in 58 runs was only that (#16).
- It writes nowhere but Claude Docs, because uploads and sends wait for the user (Law 3) and the user puts banners into cloud drive themselves. A doc stays private until the user shares it, and in v2 the lead no longer edits docs.

## Measured
Live runs on 2026-11-30 in the desktop app (Claude Code 2.1.331), as a temporary copy named `helper-v2` with the same tools and text, with briefs of about 530 characters. Start cost is the input plus cache tokens of the worker's first turn.
- **Start cost: 18.3k both times** (was 58.7–59.4k). These came in full: the 12 browser tools, Read, Write, Edit, Bash, ToolSearch, SubagentHandback, and Claude Docs' guide, update and batch (Claude Docs marks those three to always load in full). Everything else came as names: 36 connector names (only the `mcp__<id>__` form resolves; Drive's and Notion's second-account ids aren't on this account), plus WebFetch and WebSearch. #16 expected ~16k with a ~2k-token brief; with such a brief this is ~20k. Against concept-maker (10.0k, plain built-ins), the extra ~8k is the browser's 12 schemas in full, ToolSearch and the connector names, the three Claude Docs tools, and helper's longer text, which includes #35's Tips (1.3k characters).
- **cloud drive into a job folder:** it found the file, took a temporary link with `download_link`, saved it with `curl` under its own name in `jobs/helper-v2-test/refs/` and replied with the path. The file is 1,591,539 bytes and 1506×2000 px, and cloud drive's content hash matched. Nothing in cloud drive changed.
- **A reference picture from a web page:** it read a Wikimedia Commons category (51 files) in the built-in browser, picked the clearest photo of the phone alone and saved the original file, not the thumbnail. The file is 6000×4000 px and 1,558,586 bytes, and helper's reply carried the file page, the licence line (CC BY-SA 4.0) and the path.
- Neither run called a tool off its list or had a call blocked. Neither touched Influee.

## Reopen if
helper's start cost goes well past ~20k with a normal brief, or a job needs it to put something into cloud drive, Drive or Notion (that would be a send, Law 3's). The lever if it must be cheaper is the built-in browser: its 12 schemas always load in full, about a third of the start.
