#!/usr/bin/env python3
"""UserPromptSubmit hook: the flow line, the friction-note line and the long-chat line (decision 0036).

- A message the user didn't type (a task notification, a worker or session report, a side session's brief, a
  notice from the app) gets neither the flow line nor the long-chat line: friction.typed_by_user decides.
- The flow line comes on the chat's first message the user typed, and on a later one only when it reads as a
  request to make or change something (friction.asks_to_make), so a job still goes through the stops.
- The friction-note line comes on a message that looks like a correction or asks for a note, as before
  (decision 0014).
- The long-chat line comes once the chat's last turn ran with LONG_CHAT tokens of context or more, then again at
  each further STEP, and from LONG_CHAT again after the chat compacts: every turn re-reads the whole
  conversation, so a long chat is the costliest place to keep working (decisions 0031, 0036).
The word tests live next to the friction test in skills/garden/scripts/friction.py, so the gardener reads
messages the same way. The session record is read backwards from its end, at most SCAN bytes. The hook always
exits 0, since exit 2 would block the message. A folder with its own agent setup marks itself with
.claude/own-setup, and this hook stays out of it."""
import json
import os
import re
import sys

LONG_CHAT = 150000   # tokens of context on the chat's last turn (input + cache read + cache write); well before
                     # a main chat compacts on auto (~400k on 1M models), since every turn re-reads it all (0033, 0035)
STEP = 50000         # the line again at each further 50k: a starting guess the gardener measures (0036)
CHUNK = 2000000      # bytes read at a time, from the end of the record
SCAN = 64000000      # bytes read at most; past that, an earlier typed message counts as not found
SHOWN = re.compile(rb"This chat already holds about (\d+)k tokens")
# Keys of the record's own entries; quoted inside a message they are escaped (\"type\"), so these find only entries.
ASSISTANT = re.compile(rb'"type":\s*"assistant"')
USER = re.compile(rb'"type":\s*"user"')
TOOL_RESULT = re.compile(rb'"type":\s*"tool_result"')
QUEUED = re.compile(rb'"type":\s*"queued_command"')
SIDECHAIN = re.compile(rb'"isSidechain":\s*true')
COMPACTED = re.compile(rb'"subtype":\s*"compact_boundary"')
PROMPT_HOOK = re.compile(rb'"hookEvent":\s*"UserPromptSubmit"')

FLOW = ("Flow (the grill-me skill lays out the stops): when this message starts or changes a job, it goes through the "
        "stops. The grill comes first (one round, each question with a recommended answer) and the final review last, "
        "ending with the retro's quick pass; the option pick and the green light join when there's a choice or a cost. "
        "Brand and project skills work between the stops.")
FRICTION = ("If the harness (a skill, card, rule, check or hook) caused what this message corrects, or it asks for a "
            "note, file a friction note, not a memory note: "
            "python3 ~/creative-harness/skills/garden/scripts/friction.py add --help")
LONG = ("This chat already holds about %dk tokens, and every turn re-reads all of it. If this message starts another "
        "job or a new step that doesn't need the history, say so in one line and suggest a new chat from the job's "
        "log.md (\"continue the job in jobs/<slug>\").")


def backwards(path):
    """The record's lines, last first, at most SCAN bytes of them."""
    with open(path, "rb") as f:
        f.seek(0, 2)
        end, rest = f.tell(), b""
        stop = max(0, end - SCAN)
        while end > stop:
            start = max(stop, end - CHUNK)
            f.seek(start)
            lines = (f.read(end - start) + rest).split(b"\n")
            rest = lines.pop(0) if start > 0 else b""
            for raw in reversed(lines):
                yield raw
            end = start


def context(entry):
    """The context of a main-chat assistant turn, in tokens, or None for any other entry."""
    if entry.get("type") != "assistant" or entry.get("isSidechain"):
        return None
    u = (entry.get("message") or {}).get("usage")
    if not u:
        return None
    return (u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0)


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(x, dict) and x.get("type") == "tool_result" for x in content):
            return None
        return "\n".join(x.get("text", "") for x in content if isinstance(x, dict) and x.get("type") == "text")
    return None


def typed_entry(entry, friction):
    """Whether this entry of the record is a message the user typed."""
    a = entry.get("attachment") or {}
    if entry.get("type") == "attachment" and a.get("type") == "queued_command":
        origin = a.get("origin") or {}
        if origin or "humanTurn" in a:
            return origin.get("kind") == "human" or a.get("humanTurn") is True
        return a.get("commandMode") == "prompt" and friction.typed_by_user(a.get("prompt"))
    if entry.get("type") != "user" or entry.get("isSidechain"):
        return False
    text = text_of((entry.get("message") or {}).get("content"))
    if text is None:
        return False
    if "turnOrigin" in entry:
        human = entry["turnOrigin"] == "human"
    else:
        human = not entry.get("isMeta") and entry.get("promptSource") != "system"
    return human and friction.typed_by_user(text)


def typed_before(path, friction):
    """Whether the chat holds a message the user typed before this one. This one may already be in the record,
    as its last typed entry with no answer after it."""
    answered = False
    found = 0
    for raw in backwards(path):
        if b'"usage"' in raw and ASSISTANT.search(raw) and not SIDECHAIN.search(raw):
            answered = True
            continue
        if not (USER.search(raw) and not TOOL_RESULT.search(raw)) and not QUEUED.search(raw):
            continue
        try:
            entry = json.loads(raw)
        except ValueError:
            continue
        if typed_entry(entry, friction):
            found += 1
            if answered or found > 1:
                return True
    return False


def long_chat(path):
    """(size, shown): the context of the chat's last turn, and the size the long-chat line last named since the
    chat last compacted (0 when it hasn't come since). A dip under LONG_CHAT is no reset: clearing old tool
    output takes a long chat 20k or so under it and back on most turns."""
    size = None
    for raw in backwards(path):
        if size is None:
            if b'"usage"' in raw and ASSISTANT.search(raw):
                try:
                    size = context(json.loads(raw))
                except ValueError:
                    continue
                if size is not None and size < LONG_CHAT:
                    return size, 0
        elif COMPACTED.search(raw):
            return size, 0
        elif b"This chat already holds about" in raw and PROMPT_HOOK.search(raw):
            try:
                entry = json.loads(raw)
            except ValueError:
                continue
            m = SHOWN.search(raw)
            if m and entry.get("type") == "attachment":
                return size, int(m.group(1)) * 1000
    return size or 0, 0


def due(size, shown):
    """The long-chat line at LONG_CHAT, then at each further STEP."""
    return size >= LONG_CHAT and (not shown or (size - LONG_CHAT) // STEP > (shown - LONG_CHAT) // STEP)


def main():
    try:
        data = json.loads(sys.stdin.read() or "{}")
    except Exception:
        data = {}
    project = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if os.path.isfile(os.path.join(project, ".claude", "own-setup")):
        return
    prompt = data.get("prompt") or ""
    path = data.get("transcript_path") or ""
    try:
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "..", "skills", "garden", "scripts"))
        import friction
    except Exception:
        print(FLOW)  # without the tests the flow line stands, as it did on every message before
        return
    typed = friction.typed_by_user(prompt)
    if typed:
        try:
            first = not os.path.isfile(path) or not typed_before(path, friction)
        except Exception:
            first = True
        if first or friction.asks_to_make(prompt):
            print(FLOW)
    try:
        if friction.looks_like_correction(prompt) or friction.asks_for_note(prompt):
            print(FRICTION)
    except Exception:
        pass
    if typed:
        try:
            size, shown = long_chat(path)
            if due(size, shown):
                print(LONG % (size // 1000))
        except Exception:
            pass  # no record or no usage yet: no line


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
