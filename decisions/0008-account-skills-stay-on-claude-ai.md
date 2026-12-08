# 0008: Account skills and connectors stay as the company set them

- **Status:** accepted
- **Date:** 2026-11-27 · **By:** the user

## Ruling
The claude.ai account is shared with colleagues, so the harness changes only this Mac. Skills, plugins and connectors that come from the account stay on claude.ai and keep syncing; the repo holds no copies of them. What is quieter here is set in local settings only: synced plugins this studio doesn't use are off with `"<name>@synced": false` in `enabledPlugins` (`settings/claude-settings.json`). That key doesn't reach the desktop app's copies; `"<name>@inline": false` does (decision 0015).

## Why
The user, 2026-11-27: colleagues use some of the claude.ai skills. A repo copy would win over the synced one on this Mac and hide colleagues' later updates; turning anything off on claude.ai would change it for everyone.

## Reopen if
The user owns a skill alone and wants this repo to be its master copy.
