#!/usr/bin/env python3
"""Checks three QC checks in skills/qc/scripts/qc.py on made-up files:
- AI label (garden G3, decision 0001): „Ustvarjeno z UI“ on a still or a video frame fails; a clean picture passes.
- Delivery layout (garden G4): with --delivery, a folder holding two sizes fails; one subfolder per format passes.
- PDF (#22, decision 0012): a report and a page sheet; a page size or page count off the job's spec fails.

  python3 tests/test_qc_checks.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

QC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "qc", "scripts", "qc.py")
FONT = "/System/Library/Fonts/Supplemental/Arial.ttf"
A4, LETTER = (595.28, 841.89), (612, 792)   # points


def pdf(path, pages):
    """A PDF with one page per (width pt, height pt[, drawn]): two coloured boxes, or nothing when drawn is False."""
    objs, kids = ["<< /Type /Catalog /Pages 2 0 R >>", None], []
    for page in pages:
        w, h = page[0], page[1]
        body = "" if len(page) > 2 and not page[2] else (
            "0.2 0.4 0.8 rg %d %d %d %d re f 0.9 0.7 0.1 rg %d %d %d %d re f"
            % (w // 8, h // 8, w * 3 // 4, h // 3, w // 4, h // 2, w // 2, h // 4))
        objs.append("<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body))
        objs.append("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %s %s] /Contents %d 0 R /Resources << >> >>"
                    % (w, h, len(objs)))
        kids.append(len(objs))
    objs[1] = "<< /Type /Pages /Kids [%s] /Count %d >>" % (" ".join("%d 0 R" % k for k in kids), len(kids))
    data, at = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(data))
        data += ("%d 0 obj\n%s\nendobj\n" % (i, o)).encode()
    xref = len(data)
    data += ("xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1)).encode() + "".join("%010d 00000 n \n" % a for a in at).encode()
    data += ("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)).encode()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    return path


def main():
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:
        print("SKIP: Pillow is not installed")
        return
    if not shutil.which("swiftc") or not shutil.which("ffmpeg"):
        print("SKIP: needs swiftc and ffmpeg")
        return
    tmp = tempfile.mkdtemp(prefix="qc-checks-")
    font = ImageFont.truetype(FONT, 34) if os.path.exists(FONT) else ImageFont.load_default()

    def picture(path, size, text=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        im = Image.new("RGB", size, (40, 90, 160))
        d = ImageDraw.Draw(im)
        d.ellipse((size[0] // 4, size[1] // 4, 3 * size[0] // 4, 3 * size[1] // 4), fill=(230, 200, 60))
        if text:
            d.text((30, size[1] - 70), text, font=font, fill="white")
        im.save(path)

    def report(target, *extra):
        out = os.path.join(tmp, "out-" + os.path.basename(target.rstrip("/")))
        subprocess.run([sys.executable, QC, target, "--out", out] + list(extra), capture_output=True, text=True)
        with open(os.path.join(out, "report.md"), encoding="utf-8") as f:
            return f.read()

    picture(os.path.join(tmp, "labelled.png"), (1080, 1920), "Ustvarjeno z UI")
    picture(os.path.join(tmp, "clean.png"), (1080, 1920))
    picture(os.path.join(tmp, "flat", "a.png"), (1080, 1920))
    picture(os.path.join(tmp, "flat", "b.png"), (1080, 1350))
    picture(os.path.join(tmp, "sorted", "9x16", "a.png"), (1080, 1920))
    picture(os.path.join(tmp, "sorted", "4x5", "b.png"), (1080, 1350))
    video = os.path.join(tmp, "labelled.mp4")
    subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-y", "-loop", "1", "-i", os.path.join(tmp, "labelled.png"),
                    "-t", "2", "-r", "30", "-pix_fmt", "yuv420p", "-c:v", "libx264", video], check=True)

    def pdf_run(target, out, *extra):
        """qc.py on a PDF: (exit code, report.md, files in the output folder, page renders)."""
        out = os.path.join(tmp, out)
        p = subprocess.run([sys.executable, QC, target, "--out", out] + list(extra), capture_output=True, text=True)
        md = open(os.path.join(out, "report.md"), encoding="utf-8").read() if os.path.exists(os.path.join(out, "report.md")) else ""
        pages = sorted(os.listdir(os.path.join(out, "pages"))) if os.path.isdir(os.path.join(out, "pages")) else []
        return p.returncode, md, sorted(os.listdir(out)) if os.path.isdir(out) else [], pages

    brief = pdf(os.path.join(tmp, "job", "out", "brief_v1.pdf"), [A4, A4])
    code_ok, md_ok, files_ok, pages_ok = pdf_run(brief, "pdf-ok", "--page-size", "A4", "--pages", "2")
    letter = pdf(os.path.join(tmp, "letter.pdf"), [A4, LETTER])
    code_size, md_size, _, _ = pdf_run(letter, "pdf-size", "--page-size", "A4")
    with open(os.path.join(tmp, "qc.json"), "w") as f:
        f.write('{"pdf": {"page_size": "A4", "pages": {"min": 1, "max": 4}}}')
    long_ = pdf(os.path.join(tmp, "long.pdf"), [A4] * 6)
    code_count, md_count, _, _ = pdf_run(long_, "pdf-count", "--config", os.path.join(tmp, "qc.json"))
    blank = pdf(os.path.join(tmp, "blank.pdf"), [A4, (A4[0], A4[1], False)])
    _, md_blank, _, _ = pdf_run(blank, "pdf-blank")
    wide = pdf(os.path.join(tmp, "wide.pdf"), [(A4[1], A4[0])])
    _, md_any, _, _ = pdf_run(wide, "pdf-wide", "--page-size", "A4")
    _, md_pin, _, _ = pdf_run(wide, "pdf-pin", "--page-size", "A4 portrait")
    with open(os.path.join(tmp, "broken.pdf"), "w") as f:
        f.write("not a pdf")
    code_bad, md_bad, _, _ = pdf_run(os.path.join(tmp, "broken.pdf"), "pdf-bad")
    pdf(os.path.join(tmp, "shrinks.pdf"), [A4] * 3)
    pdf_run(os.path.join(tmp, "shrinks.pdf"), "pdf-shrinks")
    pdf(os.path.join(tmp, "shrinks.pdf"), [A4])
    _, _, _, pages_left = pdf_run(os.path.join(tmp, "shrinks.pdf"), "pdf-shrinks")
    subprocess.run([sys.executable, QC, brief], capture_output=True, text=True)
    default = os.path.join(tmp, "job", "qc", "brief_v1", "report.json")
    default_path = None
    if os.path.exists(default):
        with open(default, encoding="utf-8") as f:
            default_path = json.load(f).get("path")

    checks = [
        ("a PDF on spec passes, with a report", (code_ok, "| PASS | page size |" in md_ok,
                                                 "| PASS | page count |" in md_ok) == (0, True, True)),
        ("a PDF gets a page sheet and every page rendered",
         ("pages_sheet.jpg" in files_ok, pages_ok) == (True, ["page_01.png", "page_02.png"])),
        ("a page size off the spec fails, naming the page",
         (code_size, "| FAIL | page size | page 2: Letter" in md_size) == (1, True)),
        ("a page count off qc.json's spec fails",
         (code_count, "| FAIL | page count | 6 (expected 1–4)" in md_count) == (1, True)),
        ("a blank page warns", "| WARN | blank pages | page 2:" in md_blank),
        ("a bare paper name takes either orientation", "| PASS | page size |" in md_any),
        ("a named orientation is pinned", "| FAIL | page size |" in md_pin),
        ("a file that isn't a PDF fails", (code_bad, "| FAIL | PDF |" in md_bad) == (1, True)),
        ("a shorter new version leaves no old pages behind", pages_left == ["page_01.png"]),
        ("the default report lands in the job's qc/ and names the PDF", default_path == os.path.abspath(brief)),
        ("a labelled still fails", "| FAIL | AI label |" in report(os.path.join(tmp, "labelled.png"))),
        ("a clean still passes", "| PASS | AI label |" in report(os.path.join(tmp, "clean.png"))),
        ("a labelled video fails", "| FAIL | AI label |" in report(video)),
        ("two sizes in one delivery folder fail", "| FAIL | layout |" in report(os.path.join(tmp, "flat"), "--delivery")),
        ("one subfolder per format passes", "| PASS | layout |" in report(os.path.join(tmp, "sorted"), "--delivery")),
        ("without --delivery the layout isn't judged", "layout" not in report(os.path.join(tmp, "flat"))),
    ]
    failed = [n for n, ok in checks if not ok]
    for n in failed:
        print("FAIL " + n)
    print("%d/%d QC checks passed" % (len(checks) - len(failed), len(checks)))
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
