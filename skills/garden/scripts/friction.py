#!/usr/bin/env python3
"""Friction notes: what the lead files on purpose when the harness sent the work the wrong way (decision 0014).

  python3 ~/creative-harness/skills/garden/scripts/friction.py add --title "…" --happened "…" --wanted "…" \\
          --repro "…" --checked "…" --file <harness file> [--project <name>]
  python3 ~/creative-harness/skills/garden/scripts/friction.py list [--all]
  python3 ~/creative-harness/skills/garden/scripts/friction.py close "<title>" --reason "…"

The lead files one when:
- the user corrects a fault the harness caused: a skill, card, rule, check or hook sent the work the wrong
  way or let it through;
- paid work is thrown away, or a step redone, for a reason the harness could have prevented;
- the user says "note this";
- the retro's quick pass writes a "Next time" candidate.
A worker names the trouble in its reply and the lead decides. Taste notes go word for word to the project's
feedback.md; facts about the user go to memory.

One file per note in ~/.claude/garden/friction/, on this Mac only: nothing is sent anywhere and nothing is
written to the repo (decision 0008). The same title again adds a dated "+1" line to that note. The weekly
gardener reads the open notes beside the session records. A note closes when a garden item that cites it
(friction/<slug>) is answered Apply, Edit or Skip, or with `close` after the user answered a retro candidate
in chat; a "+1" after that opens it again.
"""
import argparse
import datetime
import glob
import os
import re
import sys
import unicodedata

HOME = os.path.expanduser(os.environ.get("HARNESS_HOME", "~"))
REPO = os.path.realpath(os.path.expanduser(os.environ.get("HARNESS_REPO", os.path.join(HOME, "creative-harness"))))
GARDEN = os.path.join(HOME, ".claude", "garden")
FRICTION = os.path.join(GARDEN, "friction")

# What looks like a correction: the gardener's evidence counts these, and the flow reminder adds the
# friction-note line to them. A word match only: the gardener reads the session before an item rests on one.
CORRECTION = re.compile(
    r"(^|[.!?\n]\s*)(no[,.! ]|nope|wrong|not (like )?(that|this)|that'?s not|this is(n'?t| not)|i (said|told you|asked)"
    r"|don'?t |stop |why (did|is|are) |again[,.!?]|still (wrong|not)|ne[,.! ]|narobe|popravi|ni (prav|dobro)|spet )",
    re.I)
NOTE_THIS = re.compile(r"(^|[^\w])(note this|make a note|zapiši si|zabeleži si)([^\w]|$)", re.I)
PASTED = re.compile(r"<pasted_content\b[^>]*>.*?</pasted_content>|<pasted_content\b.*", re.S)

OCCURRENCE = re.compile(r"^- (\+1 )?(\d{4}-\d{2}-\d{2})( \d{2}:\d{2})? · ([^·]*)")
CLOSED = re.compile(r"^- Closed (\d{4}-\d{2}-\d{2})( \d{2}:\d{2})?: (.*)$")
ITEM = re.compile(r"^### (G\d+)[^\n]*\n(.*?)(?=^### |\Z)", re.S | re.M)
ANSWER = re.compile(r"\*\*Answer:\*\*\s*(Apply|Edit|Skip)\b")
CITE = re.compile(r"friction/([a-z0-9]+(?:-[a-z0-9]+)*)")


def own_words(text):
    """The message without what the user pasted into it."""
    return PASTED.sub("", str(text or "")).strip()


def looks_like_correction(text):
    text = own_words(text)
    return len(text) <= 500 and bool(CORRECTION.search(text[:300]))


def asks_for_note(text):
    return bool(NOTE_THIS.search(own_words(text)[:300]))


# Who sent a message, and whether it asks to make or change something: the flow reminder shows the flow line on
# a chat's first message the user typed and on later ones that read as making (decision 0036), and the gardener
# can count what the words miss. Word matches only, like the correction test above.
APP_NOTICE = re.compile(r"^(\s*(<system-reminder>.*?</system-reminder>|<artifact-content-authored-by-others/>))+\s*", re.S)
NOT_TYPED = re.compile(
    r"^(<task-notification>|<agent-message\b|Another Claude session sent a message:|<cross-session-message\b"
    r"|<side-sessions-event>|<ci-monitor-event>|<teammate-message\b|<scheduled-task\b"
    r"|(Background|Task) \(from the session that started this one\)|The app was quit while you were working\."
    r"|I hit my usage limit while you were working|This session is being continued from a previous conversation"
    r"|The summarized conversation included)")
APP_TEXT = re.compile(r"<(system-reminder|artifact-view-context|widget_context_hint)\b[^>]*>.*?</\1>", re.S)
MAKING = re.compile(
    r"(?<![\w-])(make|making|made|create|creates|creating|build|generate|generates|generating|render|re-?render|design"
    r"|draft|write|rewrite|redo|re-?do|edit|change|fix|update|add|remove|delete|replace|swap|recreate|re-?make|cut|trim"
    r"|crop|resize|export|produce|animate|translate|rename|adjust|tweak|improve|apply|implement|set ?up|install|convert"
    r"|shorten|lengthen|polish|move|put|insert|variants?|versions?|variations?|redesign|retouch|upscale|extend|use"
    r"|should be|should have|i want|i'd like|i would like|let'?s|lets|do it|redo it"
    # Slovenian, colloquial forms too, and a few Croatian
    r"|naredi|narediš|naredite|naredit|nared|narest|ustvari|ustvarite|zgeneriraj|generiraj|zgenerirej|spremeni|spremen"
    r"|spremenite|popravi|popravite|poprav|uredi|uredite|dodaj|dodej|dodajte|odstrani|odstran|zbriši|izbriši|briši"
    r"|zamenjaj|zamenji|zamenej|napiši|napis|prepiši|prevedi|prevedite|zrenderiraj|renderiraj|oblikuj|pripravi"
    r"|pripravite|sestavi|skrajšaj|podaljšaj|prestavi|premakni|posodobi|izboljšaj|izdelaj|zmontiraj|montiraj|animiraj"
    r"|izvozi|obreži|povečaj|pomanjšaj|verzij[aeo]|variacij[aeo]|uporabi|uporab|želim|zelim|hočem|hocem|rad bi"
    r"|rada bi|naj bo|naj bodo|mora biti|more bit|bi moral[oa]?|napravi|uradi|promijeni|promjeni|ubaci)(?![\w-])", re.I)
NOT_BEFORE = re.compile(r"(?<![\w'-])(don'?t|do not|never|no need to|without|not|nič ne|ne|nikar|nemoj|brez)\s+(\w+\s+){0,2}$", re.I)


def typed_by_user(text):
    """False for what the app or another agent sent: task notifications, worker and session reports, a side
    session's brief, a notice with nothing typed after it. A message the user typed while Claude worked counts
    as typed, and so does one with no text (a picture)."""
    text = str(text or "")
    if not text.strip():
        return True
    rest = APP_NOTICE.sub("", text, count=1).lstrip()
    return bool(rest) and not NOT_TYPED.match(rest)


def asks_to_make(text):
    """A word asking to make or change something, with no "don't", "ne" or the like just before it."""
    text = APP_TEXT.sub("", own_words(text))[:2000]
    return any(not NOT_BEFORE.search(text[max(0, m.start() - 40):m.start()]) for m in MAKING.finditer(text))


def slug_of(title):
    if title.startswith("friction/"):
        title = title[len("friction/"):]
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_title).strip("-")[:60].strip("-")


def one_line(text, n=200):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[: n - 1] + "…"


def where(cwd):
    return os.path.basename(cwd.rstrip("/")) or "~"


def stamp():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


def occurrence(when, project, session, what, plus=False):
    parts = [("+1 " if plus else "") + when, one_line(project, 60).replace("·", "-")]
    if session:
        parts.append("session " + session)
    return "- " + " · ".join(parts + [one_line(what)])


def read_note(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    lines = text.splitlines()
    title = next((l[2:].strip() for l in lines if l.startswith("# ")), os.path.basename(path)[:-3])
    m = re.search(r"\*\*Harness file:\*\*\s*(.+)", text)
    note = {"slug": os.path.basename(path)[:-3], "path": path, "title": title,
            "file": m.group(1).strip() if m else "?", "times": [], "projects": [], "closings": []}
    in_log = False
    for l in lines:
        if l.startswith("## "):
            in_log = l.strip() == "## Occurrences"
            continue
        if not in_log:
            continue
        c = CLOSED.match(l)
        if c:  # a close by hand ends the minute it was written
            note["closings"].append(((c.group(1) + (c.group(2) or " 23:59")), c.group(3).strip()))
            continue
        o = OCCURRENCE.match(l)
        if o:
            note["times"].append(o.group(2) + (o.group(3) or " 00:00"))
            note["projects"].append(o.group(4).strip())
    return note


def answered_citations(garden):
    """friction/<slug> cited in an answered garden item: the item's batch date closes the note for that day."""
    out = {}
    for p in sorted(glob.glob(os.path.join(garden, "proposal-*.md"))):
        day = os.path.basename(p)[9:19]
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for m in ITEM.finditer(text):
            a = ANSWER.search(m.group(2))
            if a:
                for slug in set(CITE.findall(m.group(2))):
                    out.setdefault(slug, []).append((day + " 24:00", "garden %s of %s: %s" % (m.group(1), day, a.group(1))))
    return out


def notes(garden=None):
    """Every note with its occurrences and closings. Open: never closed, or an occurrence came after the
    last closing. A garden answer closes for its whole batch day, so only a "+1" on a later day reopens."""
    garden = garden or GARDEN
    cites = answered_citations(garden)
    out = []
    for p in sorted(glob.glob(os.path.join(garden, "friction", "*.md"))):
        n = read_note(p)
        n["closings"] = sorted(n["closings"] + cites.get(n["slug"], []))
        last_close = n["closings"][-1][0] if n["closings"] else ""
        n["open"] = not last_close or (bool(n["times"]) and max(n["times"]) > last_close)
        n["reopened"] = n["open"] and bool(last_close)
        out.append(n)
    return out


def summary(n):
    days = sorted({t[:10] for t in n["times"]})
    projects = ", ".join(sorted(set(n["projects"]))) or "?"
    status = "open again after: " + n["closings"][-1][1] if n["reopened"] else (
        "open" if n["open"] else "closed: " + n["closings"][-1][1])
    return "friction/%s · %s · %d× (%s) · %s · harness file %s · %s" % (
        n["slug"], n["title"], len(n["times"]), ", ".join(days) or "no date", projects, n["file"], status)


def harness_file_found(path):
    p = os.path.expanduser(path)
    return os.path.exists(p if os.path.isabs(p) else os.path.join(REPO, path))


def add(a):
    title = one_line(a.title, 120)
    slug = slug_of(title)
    if not slug:
        sys.exit("The title needs letters or digits.")
    os.makedirs(FRICTION, exist_ok=True)
    path = os.path.join(FRICTION, slug + ".md")
    when, project = stamp(), a.project or where(os.getcwd())
    session = (os.environ.get("CLAUDE_CODE_SESSION_ID") or "")[:8]
    head = "- **Filed:** %s · **Project:** %s" % (when, project) + (" · **Session:** %s" % session if session else "")
    body = ["# " + title, "", head, "- **Harness file:** " + a.file.strip(), ""]
    for heading, text in (("What happened", a.happened), ("What was wanted", a.wanted),
                          ("How to reproduce", a.repro), ("Already checked", a.checked)):
        body += ["## " + heading, "", text.strip(), ""]
    body += ["## Occurrences", "", occurrence(when, project, session, "filed")]
    try:
        with open(path, "x", encoding="utf-8") as f:
            f.write("\n".join(body) + "\n")
        print("Filed friction/%s: %s" % (slug, path.replace(HOME, "~", 1)))
    except FileExistsError:
        before = next(n for n in notes() if n["slug"] == slug)
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        lead = "" if text.endswith("\n") else "\n"
        if "\n## Occurrences" not in text:
            lead += "\n## Occurrences\n\n"
        with open(path, "a", encoding="utf-8") as f:
            f.write(lead + occurrence(when, project, session, a.happened, plus=True) + "\n")
        after = next(n for n in notes() if n["slug"] == slug)
        print("+1 on friction/%s, now %d×%s: %s" % (slug, len(after["times"]),
                                                    ", open again" if not before["open"] and after["open"] else "",
                                                    path.replace(HOME, "~", 1)))
    if not harness_file_found(a.file.strip()):
        print("Note: %s is neither in ~/creative-harness nor on this Mac; correct the note's harness file if you can."
              % a.file.strip())


def list_notes(a):
    ns = notes()
    shown = ns if a.all else [n for n in ns if n["open"]]
    print("Friction notes: %d open, %d closed (~/.claude/garden/friction/)" % (
        sum(n["open"] for n in ns), sum(not n["open"] for n in ns)))
    for n in shown:
        print("- " + summary(n))


def close(a):
    slug = slug_of(a.title)
    path = os.path.join(FRICTION, slug + ".md")
    if not slug or not os.path.isfile(path):
        sys.exit("No friction note friction/%s; `list --all` shows them." % slug)
    with open(path, encoding="utf-8", errors="replace") as f:
        lead = "" if f.read().endswith("\n") else "\n"
    with open(path, "a", encoding="utf-8") as f:
        f.write("%s- Closed %s: %s\n" % (lead, stamp(), one_line(a.reason)))
    print("Closed friction/%s." % slug)


def main():
    rules = __doc__.split("\n\n", 2)[2]  # when to file, and what happens to a note
    raw = argparse.RawDescriptionHelpFormatter
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=rules, formatter_class=raw)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("add", help="file a note, or +1 the note with the same title", epilog=rules, formatter_class=raw,
                       description="File a friction note. Each field is a sentence or two; the gardener reads them.")
    p.add_argument("--title", required=True, help="the fault in a few words; reuse an open note's title for the same fault")
    p.add_argument("--happened", required=True, help="what happened, with the user's words when they corrected it")
    p.add_argument("--wanted", required=True, help="what was wanted instead")
    p.add_argument("--repro", required=True, help="how to make it happen again (the request, the job, the step)")
    p.add_argument("--checked", required=True, help="what you already looked at, and what you found")
    p.add_argument("--file", required=True, help="the harness file that sent the work the wrong way, e.g. skills/qc/SKILL.md")
    p.add_argument("--project", help="defaults to the current folder's name")
    p = sub.add_parser("list", help="the open notes")
    p.add_argument("--all", action="store_true", help="closed notes too")
    p = sub.add_parser("close", help="close a note after the user answered its retro candidate in chat")
    p.add_argument("title", help="the note's title or friction/<slug>")
    p.add_argument("--reason", required=True, help='e.g. "applied, commit abc1234" or the user\'s no')
    a = ap.parse_args()
    {"add": add, "list": list_notes, "close": close}[a.cmd](a)


if __name__ == "__main__":
    main()
