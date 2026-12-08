# 0015: Skills and plugins load only where they are used

- **Status:** accepted, built 2026-11-30, Google Ads changed 2026-12-01
- **Date:** 2026-11-27, 2026-12-01 · **By:** the user, in "Which skills and plugins load everywhere, and which only in their project?" (ticket #9) and "Which local switch keeps a synced plugin, and the skill list, out of a session on this Mac?" (ticket #15); built in ticket #25

## Ruling
- **Three skills retire** to `retired/`: `comic-animation`, `reverse-any-video` and `style-sampling`. The motion skill's comic style still builds from `comic-animation`'s template, so its guide reads the skill by path there. `./link-skills.sh` now removes a link into the repo whose target is gone, so a retired skill's link goes at the next run.
- **Account plugins stay off this Mac's sessions with `"<manifest name>@inline": false`** under `enabledPlugins`. The desktop app hands the account's plugins to every Code session under that id. `settings/claude-settings.json` sets the key in user settings for `sales`, `cowork-plugin-management` and the 21 `google-ads-*` skills, so they're off in every folder. The older `@synced` keys stay, since they still reach the CLI's own synced copies. Nothing changes on claude.ai (decision 0008).
- **No Google Ads on this Mac.** The plan was to keep the Google Ads skills and the local `google-ads` MCP server in `~/Google ADS` only. On 2026-12-01 the user ruled that Google Ads was not needed at all. So the skills are off everywhere, and the server's setting is gone from `~/.claude.json`. Its program and credentials file stay on disk.

## Why
- **Use, 30 days to 2026-11-27 (#9).** None of the three skills was invoked or opened. The 21 Google Ads skills and the `sales` and cowork plugins weren't used in any creative folder. The `google-ads` server loaded in 41 sessions and was never called. Colleagues use these plugins on claude.ai, so only this Mac changes.
- **The switch (#15).** `@synced` and marketplace keys, `skillOverrides` and `Skill(…)` deny rules all left the plugins loaded. In a folder's settings, `"<name>@inline": false` removed the plugin's skills and its `plugin:sales:*` servers, one plugin at a time, in that folder only.
- **One key in user settings covers every folder.** In Claude Code 2.1.331 an `@inline` plugin's on/off value is taken from the first settings file that names it: managed, then flag, then local, then project, then user. A user-level key therefore reaches every folder, and a folder's own key would override it. The live test below confirms the user-level part.
- **Cost.** The saving in start tokens is small: the skill list is capped at about 30,000 characters, and the space freed goes to other skills' descriptions (#15, test C). What it buys is a list without 59 skills this studio never calls, and no Google Ads tools at all.

## Live test, 2026-11-30 to 12-01
The branch's 23 keys were put in `~/.claude/settings.json`, and the server moved to `~/Google ADS`. Claude Code was 2.1.331, in the desktop app.
- **A creative folder.** In a fresh session in `~/Projects/a creative project` (`69b3d0b2`), the first skill list held 101 skills (29,969 characters): 0 `sales`, 0 cowork and 0 Google Ads. No `plugin:sales:*` server waited for sign-in, and no google-ads tool appeared anywhere in the record. The same folder's session on 2026-11-26 had listed 155 skills: 36 `sales`, 2 cowork and 21 Google Ads, plus 20 `plugin:sales:*` servers and the 7 google-ads tools.
- **Outside `~/Google ADS`.** A project session resumed under the new settings dropped the 7 google-ads tools, and the 20 sales servers no longer asked for sign-in.
- **The server.** `claude mcp list` connected it in `~/Google ADS` and showed no server in `~/Projects/a creative project`. It was then removed on the user's ruling.
- **Not tested.** No session was run in `~/Google ADS`, so a folder key overriding the user key rests on the code reading above. Since 12-01 it is no longer needed.
- **Afterwards.** The 23 keys came out of `~/.claude/settings.json` again until the branch is merged. `python3 settings/apply.py` puts them back.

## To bring Google Ads back to one folder
In that folder's `.claude/settings.json`, set the 21 `google-ads-*@inline` keys to true. Then, in a terminal outside Claude (inside a session, `claude mcp add-json -` is refused), run:

```bash
cd <folder> && claude mcp add google-ads --scope local -e GOOGLE_APPLICATION_CREDENTIALS=$HOME/.config/google-ads-mcp/adc.json -- $HOME/.local/share/mamba/envs/google-ads-mcp/bin/google-ads-mcp
```

## Reopen if
- The account adds a plugin this studio doesn't use: add its `@inline` key.
- A session in a creative folder lists `sales` or Google Ads skills again, which would mean the app stopped using `@inline` ids.
- The user needs Google Ads again (see above), or a creative job needs one of these plugins.
