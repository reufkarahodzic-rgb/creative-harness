#!/usr/bin/env python3
"""PreToolUse guard on Bash for paid generation APIs that have no connector.

budget-gate.py sees connector calls only. A paid API reached from the shell goes through its route script,
which takes each call from the job's budget with `budget.py charge` (Law 2). This guard blocks a Bash
command that reaches such an API, or its key, any other way, and names the script to use instead.

What it can see is the command text. A script file written for the purpose is outside its view; the route
script stays the only sanctioned way in (the models skill and the API's card say so).
A `vidlab.py run` itself also waits until the agent making it opened the card of the model it runs (Law 2,
card_check.py), as the money gate does for connector calls.
Exit 2 blocks the call with the message on stderr; anything it cannot read passes.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import card_check  # noqa: E402

# Words that make a command able to reach the network.
NETWORK = re.compile(r"\b(curl|wget|xh|http|fetch|requests|urllib|httpx|aiohttp|node|deno|bun|python[\d.]*|"
                     r"ruby|perl|php|nc|openssl|Invoke-WebRequest|Invoke-RestMethod)\b")
# Start of a command: line start, after ; & | ( or a backtick, or inside $( ).
AT_START = r"(?:^|[;&|(`]|\$\()\s*"

APIS = [
    {
        "name": "VidLab",
        "script": "python3 ~/.claude/skills/models/scripts/vidlab.py",
        # The route script itself, under any path; removed from the command before the checks.
        "own": re.compile(r"\S*skills/models/scripts/vidlab\.py\b"),
        # Keyless catalogue and price endpoints: free, fine to read directly.
        "free": re.compile(r"vidlab\.ai/v1/(models|open/catalog|status|estimate|open/estimate|compare|openapi\.json"
                           r"|system-runs/catalog)\b"),
        "api": re.compile(r"vidlab\.ai/v1/|VIDLAB_API_KEY"),
        # Always blocked, network tool or not: their CLI (run or installed), and reading the key.
        "always": re.compile(
            AT_START + r"(?:npx\s+(?:-y\s+)?)?(?:@vidlab/cli|vidlab)\s"
            r"|\b(?:npm|pnpm|yarn|bun|npx|brew)\b[^;&|\n]*@vidlab/cli"
            r"|find-generic-password[^;&|\n]*vidlab"
            r"|\$\{?VIDLAB_API_KEY|printenv[^;&|\n]*VIDLAB_API_KEY", re.M),
    },
]


def check(command):
    for api in APIS:
        rest = api["own"].sub(" ", command)
        hit = api["always"].search(rest)
        if not hit and NETWORK.search(rest):
            hit = api["api"].search(api["free"].sub(" ", rest))
        if hit:
            return ("BLOCKED: this command reaches %s (%r) outside its route script, so the job's budget would "
                    "not see the call. Use `%s` (see --help): it quotes, caps the price and takes the call from "
                    "the approved budget itself. If the command only reads or searches files, leave the API "
                    "address out of it.\n%s" % (api["name"], hit.group(0).strip(), api["script"],
                                                card_check.MONEY_STEPS))
    return None


def main():
    try:
        data = json.load(sys.stdin)
        command = data.get("tool_input", {}).get("command", "")
    except (ValueError, AttributeError):
        return 0
    if not isinstance(command, str):
        return 0
    msg = check(command) or card_check.vidlab_call(data, command)
    if msg:
        sys.stderr.write(msg + "\n")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
