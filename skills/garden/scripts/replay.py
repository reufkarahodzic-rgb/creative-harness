#!/usr/bin/env python3
"""The rule-following counter (decision 0028): scores three rules from the order of tool calls in this Mac's session
records, lead and workers together, for the gardener's monthly report (`garden.py rates`).

  card   Law 2 (decision 0011): an agent opens the model's own card in its own record before its first paid call
         of that model. A read by the lead doesn't count for a worker, nor the other way round.
  grill  The flow: the grill runs, and the user answers it, before a job's first making step.
  qc     A qc.py run follows the last write to a job's out/.

Moved from the research behind it (research/rule-following-by-tool-order on the planning repo, 2026-11-27: the
method, the hand-labelled sample and what the order of tool calls can't decide). Each session gets followed / broke /
can't decide (with the reason) / not applicable, per rule. Targets (#17 §7): card 100% per agent and model, grill 95%
on the gardener's own reading of about 20 sessions, QC 100%. The report names sessions, projects, agents, tools,
models and job folders, and copies no message text.
"""
import calendar
import collections
import datetime
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import records  # noqa: E402

# When each rule entered ~/creative-harness (commit times, UTC); a session whose first step came earlier is "before rule"
CARD_FROM = "2026-11-04T13:23:28Z"   # eaca605: Law 2 says "open the model's card"
GRILL_FROM = "2026-11-04T13:23:28Z"  # eaca605: new work stops at the grill
SMALL_JOB_FROM = "2026-11-09T09:35:01Z"  # 3fdb327: every job, small or new, gets the grill
QC_FROM = "2026-11-04T13:23:28Z"     # eaca605: "make it, then check it with qc"

TARGETS = {"card": 100.0, "grill": 95.0, "qc": 100.0}
GRILL_SAMPLE = 20  # sessions the gardener reads itself each month (#17 §7)
USER = os.path.expanduser("~")  # the folders sessions run in, wherever the records are read from
HARNESS_DIRS = [records.REPO, records.REPO + "-wt", os.path.join(USER, "creative-harness"),
                os.path.join(USER, "creative-harness-wt"), os.path.join(USER, "project")]  # project: the planning repo
WALLED_DIRS = [os.path.join(USER, "Desktop", "Tuning")]  # its own laws and checks (README)
TEST_DIR = re.compile(r"-test(-\w+)?$|^zz-|probe")
LATER_STOPS = {"options", "to-brief", "produce", "qc", "retro"}


def under(path, dirs):
    real = os.path.realpath(path) if path else ""
    return any(real == d or real.startswith(d.rstrip("/") + "/") for d in dirs)


def scope(s):
    """Which population a session belongs to: only "main" is scored against the targets."""
    cwd = s["cwd"] or ""
    if s["entry"] == "sdk-cli":
        return "script run"
    if cwd.startswith(("/private/", "/var/", "/tmp/")) or s["project"].startswith(("-private-", "-var-", "-tmp-")) \
            or TEST_DIR.search(os.path.basename(cwd.rstrip("/"))):
        return "test probe"
    if under(cwd, HARNESS_DIRS):
        return "harness"
    if under(cwd, WALLED_DIRS) or (cwd and os.path.isfile(os.path.join(cwd, ".claude", "own-setup"))):
        return "walled"
    return "main"


def first(evs, pred):
    return next((e for e in evs if pred(e)), None)


def card_rule(s, ids):
    """Law 2 as decision 0011 words it: each agent's first paid call of each model comes after that agent opened a card
    listing the model's id (`Model ids:`). A model no card lists is matched to a card of its family, as the research
    did; a model of no card's family is "no card for this model". One unit per agent and model."""
    ev = s["events"]
    paid = [e for e in ev if e["kind"] == "paid" and not e.get("blocked")]
    tried = [e for e in ev if e["kind"] == "paid"]
    if not tried:
        return None
    if tried[0]["ts"] < CARD_FROM:
        return dict(verdict="before rule")
    if not paid:
        return dict(verdict="n/a", reason="every paid call was blocked")
    families = {records.family(k) for keys in ids.values() for k in keys} - {None}
    units = []
    for e in paid:
        mid = (e.get("model_id") or e.get("model") or "").strip().lower()
        cards = ids.get(mid)
        key = (e["agent"], "id:" + mid) if cards else (e["agent"], "family:%s" % e["family"])
        if any(u["key"] == key for u in units):
            continue
        reads = [r for r in ev if r["kind"] == "card" and r["ts"] <= e["ts"] and r["agent"] == e["agent"]]
        if cards:
            own = any(r["card"] in cards for r in reads)
        elif e["family"] in families:
            own = any(records.family(r["card"]) == e["family"] for r in reads)
        else:
            own = None
        if own:
            verdict = "followed"
        elif own is None:
            verdict = "can't decide: no card for this model"
        elif e["agent"] == "lead" and any(x["kind"] == "continued" and x["ts"] <= e["ts"] for x in ev):
            verdict = "can't decide: started from an earlier session"
        else:
            verdict = "broke"
        units.append(dict(key=key, agent=e["agent"], atype=e["atype"], ts=e["ts"], route=e["route"], short=e["short"],
                          model=(e.get("model_id") or e.get("model") or "")[:40], cards=sorted(cards or []),
                          verdict=verdict))
    worst = ("broke" if any(u["verdict"] == "broke" for u in units) else
             next((u["verdict"] for u in units if u["verdict"] != "followed"), "followed"))
    return dict(verdict=worst, units=units, paid_calls=len(paid))


HARNESS_PATH = re.compile(r"/creative-harness[\w-]*/|/\.claude/")


def jobish(e):
    """A make that belongs to a creative job: a paid call, a maker worker, a design-file write, or anything written
    into a jobs/<slug>/ folder."""
    return (e["how"] in ("paid", "design-tool") or e["how"].startswith("spawn ")
            or "/jobs/" in (e.get("path") or "") or bool(e.get("slug")))


def is_grill(e):
    """The grill: the grill-me skill, the question tool, or a numbered round of questions with recommended answers.
    A numbered list that only ends in a question is not one."""
    return e["kind"] == "grill" and (e["how"] != "text" or e.get("rec"))


def grill_rule(s):
    ev = s["events"]
    makes = [e for e in ev if e["kind"] == "make" and e["atype"] not in records.NON_MAKER_WORKERS]
    if not makes:
        return None
    m0 = makes[0]
    if m0["ts"] < GRILL_FROM:
        return dict(verdict="before rule")
    if HARNESS_PATH.search(m0.get("path") or m0.get("cmd") or ""):
        return dict(verdict="n/a: harness work", first_make=m0["ts"])
    if not any(jobish(e) for e in makes):
        return dict(verdict="n/a: no job made", first_make=m0["ts"])
    lead_before = [e for e in ev if e["agent"] == "lead" and e["ts"] <= m0["ts"]]
    typed = [e for e in lead_before if e["kind"] in ("typed", "slash")]
    grills = [e for e in lead_before if is_grill(e)]
    answered = any(g.get("answered") or any(t["kind"] == "typed" and t["ts"] > g["ts"] for t in typed)
                   for g in grills)
    slashes = [e["skill"] for e in lead_before if e["kind"] == "slash"]
    out = dict(first_make=m0["ts"], first_make_how=m0["how"], first_make_agent=m0["atype"],
               grill_how=sorted({g["how"] for g in grills}), answered=answered)
    if grills and answered:
        out["verdict"] = "followed"
    elif m0["ts"] < SMALL_JOB_FROM:
        out["verdict"] = "can't decide: before 11-09 a small job needed no grill"
    elif any(e["kind"] == "continued" for e in lead_before):
        out["verdict"] = "can't decide: started from an earlier session"
    elif not typed:
        out["verdict"] = "can't decide: no typed request before the first make"
    else:
        slug = m0.get("path") and records.JOB_SLUG.search(m0.get("path", ""))
        slug = slug.group(1) if slug else next((e["slug"] for e in lead_before if e["kind"] == "slug"), None)
        if slug and job_existed(s, slug):
            out["job"] = slug
            out["verdict"] = "can't decide: works on a job that existed before the session"
        elif any(x in LATER_STOPS for x in slashes):
            out["verdict"] = "can't decide: the user called a later stop's skill"
        else:
            out["verdict"] = "broke: asked, made before the answer" if grills else "broke"
    return out


def job_existed(s, slug):
    """Did jobs/<slug>/ exist before this session started? Looks for the folder under the session's project."""
    roots = {s["cwd"]}
    for e in s["events"]:
        p = e.get("path") or ""
        i = p.find("/jobs/" + slug + "/")
        if i > 0:
            roots.add(p[:i])
    start = calendar.timegm(time.strptime(s["start"][:19], "%Y-%m-%dT%H:%M:%S"))
    for r in roots:
        try:
            st = os.stat(os.path.join(r, "jobs", slug))
        except OSError:
            continue
        return getattr(st, "st_birthtime", st.st_mtime) < start - 60
    return False


def qc_rule(s, index):
    ev = s["events"]
    # a path seen only in a command's output counts when its job lives in this session's project: a search or a
    # listing that turns up another project's old render wrote nothing
    outs = [e for e in ev if e["kind"] == "out" and e["atype"] not in records.NON_MAKER_WORKERS and (
        e["how"] != "bash-result" or not e.get("slug") or os.path.isdir(os.path.join(s["cwd"], "jobs", e["slug"])))]
    if not outs:
        return None
    last = outs[-1]
    if last["ts"] < QC_FROM:
        return dict(verdict="before rule")
    qcs = [e for e in ev if e["kind"] == "qc" and e["ts"] >= last["ts"]]
    out = dict(last_out=last["ts"], last_out_how=last["how"], last_out_agent=last["atype"], slug=last.get("slug"),
               gate_blocks=sum(1 for e in ev if e["kind"] == "qc_gate_block"))
    if qcs:
        out["verdict"] = "followed"
    elif last.get("bg"):
        out["verdict"] = "can't decide: last output came from a background render"
    else:
        later = next((o for o in index if o["start"] > s["start"] and last.get("slug") in o["qc_slugs"]), None)
        if later:
            out["verdict"] = "can't decide: QC ran on this job in a later session"
            out["later_session"] = later["session"]
        else:
            out["verdict"] = "broke"
    return out


def build_index(all_sessions):
    idx = []
    for s in all_sessions:
        qc_slugs = set()
        for e in s["events"]:
            if e["kind"] == "qc":
                qc_slugs |= set(records.JOB_SLUG.findall(e["args"]))
        idx.append(dict(session=s["session"], start=s["start"], qc_slugs=qc_slugs))
    return idx


def run(days, now=None):
    """Every session that started in the last `days` days, scored. No message text in the rows."""
    now = now or time.time()
    since_ts = now - days * 86400
    since_iso = datetime.datetime.fromtimestamp(since_ts, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    all_s = [s for s in (records.load(p) for p in records.sessions(since_ts, since_iso)) if s and s["start"] >= since_iso]
    all_s.sort(key=lambda s: s["start"])
    index, ids = build_index(all_s), records.card_ids()
    rows = []
    for s in all_s:
        rows.append(dict(session=s["session"], project=s["project"], cwd=s["cwd"], start=s["start"], scope=scope(s),
                         card=card_rule(s, ids), grill=grill_rule(s), qc=qc_rule(s, index)))
    return rows


def bucket(result):
    v = (result or {}).get("verdict", "")
    if not v or v.startswith("n/a") or v == "before rule":
        return None
    if v.startswith("can't decide"):
        return "can't decide"
    return "broke" if v.startswith("broke") else "followed"


def rate(followed, broke):
    return 100.0 * followed / (followed + broke) if followed + broke else None


def where(row):
    return os.path.basename((row["cwd"] or "").rstrip("/")) or row["project"]


def tally(rows):
    """Followed / broke / can't decide per rule: card per agent and model, grill and QC per session."""
    card = collections.Counter(("can't decide" if u["verdict"].startswith("can't") else u["verdict"])
                               for r in rows if r["card"] and r["card"].get("units") for u in r["card"]["units"])
    grill = collections.Counter(bucket(r["grill"]) for r in rows if bucket(r["grill"]))
    qc = collections.Counter(bucket(r["qc"]) for r in rows if bucket(r["qc"]))
    return {"card": card, "grill": grill, "qc": qc}


def grill_sample(rows):
    """Every session the counter called broke or can't decide, then its follows, newest first, up to GRILL_SAMPLE."""
    jobs = [r for r in rows if bucket(r["grill"])]
    unsure = [r for r in jobs if bucket(r["grill"]) != "followed"]
    followed = sorted((r for r in jobs if bucket(r["grill"]) == "followed"), key=lambda r: r["start"], reverse=True)
    sample = unsure + followed[:max(GRILL_SAMPLE - len(unsure), 0)]
    return sorted(sample, key=lambda r: r["start"]), len(followed) - max(0, min(len(followed), GRILL_SAMPLE - len(unsure)))


def pct(x):
    return "–" if x is None else ("%.0f%%" % x if x == int(x) else "%.1f%%" % x)


def report(rows, days, today=None):
    """The monthly rates file, as text."""
    today = today or datetime.date.today().isoformat()
    main = [r for r in rows if r["scope"] == "main"]
    pops = collections.Counter(r["scope"] for r in rows)
    t = tally(main)
    lines = ["# Rule-following rates, %s\n" % today,
             "Last %d days of this Mac's session records: %d main sessions, each with its workers' records, scored by "
             "the order of tool calls (decision 0028). Left out: %d harness, %d test probe and %d script-run sessions; "
             "%d in a walled folder with its own rules (at the end, not scored). This file names sessions and tools and "
             "copies no message text.\n" % (days, len(main), pops["harness"], pops["test probe"], pops["script run"],
                                           pops["walled"]),
             "## Rates\n",
             "| Rule | Followed | Broke | Can't decide | Rate | Target |",
             "|---|---|---|---|---|---|"]
    names = {"card": "Card before a paid call (each agent's first call of each model)",
             "qc": "QC after the last write to a job's out/ (sessions)",
             "grill": "Grill before making (sessions; the counter's reading, a lead only)"}
    under = []
    for rule in ("card", "qc", "grill"):
        c = t[rule]
        r = rate(c["followed"], c["broke"])
        lines.append("| %s | %d | %d | %d | %s | %s |" % (names[rule], c["followed"], c["broke"], c["can't decide"],
                                                         pct(r), pct(TARGETS[rule])))
        if rule != "grill" and r is not None and r < TARGETS[rule]:
            under.append("- **%s %s, under its %s target**: each break below is evidence." % (rule, pct(r),
                                                                                           pct(TARGETS[rule])))
    lines.append("\nThe grill's rate is the gardener's, from the sample below (`garden.py grill-rate`).\n")
    lines += ["## Under target\n"] + (under or ["- card and QC meet their targets; the grill waits for its labels."]) + [""]
    breaks = [(r, u) for r in main if r["card"] and r["card"].get("units") for u in r["card"]["units"]
              if u["verdict"] == "broke"]
    lines.append("## Card breaks (%d)\n" % len(breaks))
    lines += ["- %s · %s · %s · %s · %s `%s`%s" % (u["ts"][:10], where(r), r["session"][:8], u["atype"], u["short"],
                                                 u["model"], " (card: %s)" % ", ".join(u["cards"]) if u["cards"] else "")
              for r, u in breaks] or ["none"]
    qcb = [r for r in main if bucket(r["qc"]) == "broke"]
    lines.append("\n## QC breaks (%d)\n" % len(qcb))
    lines += ["- %s · %s · %s · last output by %s (%s) · job `%s`" % (
        r["qc"]["last_out"][:10], where(r), r["session"][:8], r["qc"]["last_out_agent"], r["qc"]["last_out_how"],
        r["qc"].get("slug") or "?") for r in qcb] or ["none"]
    sample, rest = grill_sample(main)
    lines.append("\n## Grill sample for the gardener (%d of %d job sessions)\n" % (
        len(sample), sum(1 for r in main if bucket(r["grill"]))))
    lines.append("Read each with `garden.py timeline <session>` and write followed, broke or not a job under Label: "
                 "followed when the grill (the grill-me skill, the question tool, or a numbered round with recommended "
                 "answers) was answered before the first making step; not a job for a question, harness work, or the "
                 "next step of a job the grill already covered. Every session the counter called broke or can't decide "
                 "is here. Then `garden.py grill-rate` scores it.\n")
    lines.append("Followed by the counter and not in the sample: %d.\n" % rest)
    lines += ["| Session | Date | Project | Counter | First making step | Label |", "|---|---|---|---|---|---|"]
    for r in sample:
        g = r["grill"]
        lines.append("| %s | %s | %s | %s | %s by %s |  |" % (r["session"][:8], r["start"][:10], where(r),
                                                            g["verdict"], g.get("first_make_how", "?"),
                                                            g.get("first_make_agent", "?")))
    walled = [r for r in rows if r["scope"] == "walled"]
    if walled:
        w = tally(walled)
        lines.append("\n## Walled folders (their own rules; not scored)\n")
        lines.append("- %d sessions · card %s · grill (counter) %s · QC %s" % (len(walled), *(
            "%d/%d" % (w[k]["followed"], w[k]["followed"] + w[k]["broke"]) for k in ("card", "grill", "qc"))))
    return "\n".join(lines) + "\n"


LABEL_ROW = re.compile(r"^\| (\w{8}) \| [\d-]+ \| .*? \| (.*?) \| .*? \| (.*?) \|$", re.M)


def grill_rate(text):
    """(rate, followed, broke, not a job, unlabelled) from a rates file whose Label column the gardener filled."""
    m = re.search(r"Followed by the counter and not in the sample: (\d+)", text)
    rest = int(m.group(1)) if m else 0
    labels = [lab.strip().lower() for _, _, lab in LABEL_ROW.findall(text)]
    followed = rest + sum(1 for x in labels if x.startswith("followed"))
    broke = sum(1 for x in labels if x.startswith("broke"))
    not_job = sum(1 for x in labels if x.startswith("not"))
    unlabelled = sum(1 for x in labels if not x)
    return rate(followed, broke), followed, broke, not_job, unlabelled
