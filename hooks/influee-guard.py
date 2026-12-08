#!/usr/bin/env python3
"""PreToolUse guard, run on every MCP tool call: Influee is download-only (Law 3, the user's
most important rule, 2026-11-25). Approving, declining, accepting or rejecting a creator,
application or video stays with the user in Influee.

Blocks with exit 2:
- on the Influee connector, every tool that isn't a read (get, list, search, show, download, ...);
- on any connector, a tool whose name gives a verdict (approve, decline, accept, reject, deny,
  refuse), unless the name starts with a read word (list_rejected_videos is a read);
- on any connector, an input that sets a verdict field (status, decision, action, ...) to a
  verdict, or turns on a verdict flag (approve: true).

The desktop app names connectors by ID (mcp__<uuid>__tool), the CLI by name; a server whose
name contains "influee" counts on its own, and once the Influee connector is linked its ID goes
in INFLUEE_IDS. Only the user widens this guard.
"""
import json
import re
import sys

# The Influee connector in the Claude desktop app (one workspace), linked 2026-11-25.
INFLUEE_IDS = {"ph-id-38"}

VERDICT = (r"(approve|approved|approval|approvals|approving|decline|declined|declining|reject|rejected"
           r"|rejection|rejecting|accept|accepted|accepting|acceptance|deny|denied|refuse|refused)")
VERDICT_WORD = re.compile(r"(^|_)" + VERDICT + r"(_|$)")
READ_START = re.compile(r"^(get|list|search|show|fetch|read|download|describe|find|view|query|export|preview)(_|$)")
READ_END = re.compile(r"_(list|get|search|show|status|download|downloads|url|urls|metadata|info|details)$")
# A write word anywhere makes it no read, whatever the name ends or starts with: Influee's
# create_list, edit_list and remove_list end in "list", and get_upload_url is for uploading.
NOT_READ = re.compile(r"(^|_)(create|add|edit|update|remove|delete|set|save|send|submit|upload|uploads)(_|$)")
VERDICT_KEYS = re.compile(r"^(status|decision|action|verdict|state|outcome|review|review_status|approval_status"
                          r"|submission_status|application_status|result|response|answer|type)$")


def snake(name):
    name = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", str(name))
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def is_influee(server):
    return server in INFLUEE_IDS or "influee" in server.lower()


def is_read(tool):
    if NOT_READ.search(tool):
        return False
    return bool(READ_START.search(tool) or READ_END.search(tool))


def verdict_in_input(value):
    """The first verdict the input sets, as 'key=value', or None."""
    if isinstance(value, dict):
        for key, inner in value.items():
            k = snake(key)
            if isinstance(inner, str) and VERDICT_KEYS.match(k) and VERDICT_WORD.search(snake(inner)):
                return "%s=%s" % (key, inner)
            if inner is True and VERDICT_WORD.search(k):
                return "%s=true" % key
            found = verdict_in_input(inner)
            if found:
                return found
    elif isinstance(value, list):
        for inner in value:
            found = verdict_in_input(inner)
            if found:
                return found
    return None


def block(why):
    sys.stderr.write(
        "Blocked by influee-guard: %s Influee is download-only: through it you find and download "
        "videos, and every approve or decline stays with the user in Influee (Law 3). Tell the user "
        "what you wanted to do so they can do it themselves.\n" % why
    )
    sys.exit(2)


def main():
    data = json.load(sys.stdin)
    name = data.get("tool_name", "")
    parts = name.split("__", 2)
    if len(parts) != 3 or parts[0] != "mcp":
        sys.exit(0)
    server, tool = parts[1], snake(parts[2])

    if is_influee(server) and not is_read(tool):
        block("%s isn't a read or download tool." % parts[2])
    if VERDICT_WORD.search(tool) and not READ_START.search(tool):
        block("%s gives a verdict." % parts[2])
    found = verdict_in_input(data.get("tool_input"))
    if found:
        block("%s sets a verdict (%s)." % (parts[2], found))
    sys.exit(0)


if __name__ == "__main__":
    main()
