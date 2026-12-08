#!/usr/bin/env python3
"""Render an HTML page the way an artifact shows it, then slice it to look at.

python3 render_page.py <page.html> [--out DIR] [--desktop 1280] [--phone 390] [--themes light,dark] [--height 1400]

Wraps the page in the artifact skeleton (doctype, viewport, reset), forces each theme, renders the full height
at desktop width and at a true phone width (inside a frame: headless Chrome won't make a window narrower than
about 500 px, so a plain narrow window lays the page out wider than a phone). Reports the page height and
anything that runs past the phone screen outside its own scroll box, writes report.md, and cuts every render
into screen-high slices under DIR/slices/. Exits 1 when something runs past the phone screen.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
SKEL = ('<!doctype html><html><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        '<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top);padding-bottom:env(safe-area-inset-bottom)}'
        'body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%%}[hidden]{display:none!important}</style>'
        '<script>document.documentElement.setAttribute("data-theme","%s")</script></head><body>%s</body></html>')
# measures the framed page: its height, and every element past the screen edge that no scroll box holds
PROBE = ('<!doctype html><html><head><meta charset="utf-8"></head><body style="margin:0">'
         '<iframe id="f" src="%s" style="border:0;width:%dpx;height:900px"></iframe><pre id="out">waiting</pre><script>'
         'document.getElementById("f").addEventListener("load",function(){var f=this;setTimeout(function(){'
         'var d=f.contentDocument,w=f.contentWindow,iw=w.innerWidth,bad=[];'
         'function boxed(e){for(var p=e.parentElement;p&&p!==d.body;p=p.parentElement){var o=w.getComputedStyle(p).overflowX;if(o==="auto"||o==="scroll"||o==="hidden")return true;}return false;}'
         'd.querySelectorAll("body *").forEach(function(e){var r=e.getBoundingClientRect();if(r.width&&r.right>iw+1&&!boxed(e))bad.push(e.tagName.toLowerCase()+(typeof e.className==="string"&&e.className?"."+e.className.split(" ").join("."):"")+" (right edge "+Math.round(r.right)+" px)");});'
         'document.getElementById("out").textContent=JSON.stringify({w:iw,h:d.documentElement.scrollHeight,sw:d.documentElement.scrollWidth,over:bad.slice(0,15),n:bad.length});},800)});'
         '</script></body></html>')
FRAME = ('<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:#888}'
         'iframe{border:0;display:block;width:%dpx;height:%dpx}</style></head><body><iframe src="%s"></iframe></body></html>')


def chrome(*args, out=None):
    tmp = tempfile.mkdtemp(prefix="render_page_")
    cmd = [CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
           "--user-data-dir=" + tmp, "--virtual-time-budget=10000", *args]
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=240).stdout
    finally:
        shutil.rmtree(tmp, ignore_errors=True)  # its own Chrome profile only


def probe(page, width, work):
    p = os.path.join(work, "probe_%d.html" % width)
    open(p, "w").write(PROBE % ("file://" + page, width))
    dom = chrome("--window-size=1400,1000", "--dump-dom", "file://" + p)
    m = re.search(r'<pre id="out">(.*?)</pre>', dom, re.S)
    return json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&").replace("&gt;", ">").replace("&lt;", "<"))


def shoot(page, width, height, png, work):
    from PIL import Image
    if width >= 600:
        chrome("--window-size=%d,%d" % (width, height), "--screenshot=" + png, "file://" + page)
    else:
        f = os.path.join(work, "frame_%d.html" % width)
        open(f, "w").write(FRAME % (width, height, "file://" + page))
        chrome("--window-size=%d,%d" % (max(600, width + 50), height), "--screenshot=" + png, "file://" + f)
    im = Image.open(png).convert("RGB")
    im.crop((0, 0, width, min(height, im.size[1]))).save(png)


def main():
    ap = argparse.ArgumentParser(description="Render an HTML page at desktop and phone width, light and dark, and slice it.")
    ap.add_argument("page")
    ap.add_argument("--out")
    ap.add_argument("--desktop", type=int, default=1280)
    ap.add_argument("--phone", type=int, default=390)
    ap.add_argument("--themes", default="light,dark")
    ap.add_argument("--height", type=int, default=1400, help="slice height in px")
    a = ap.parse_args()
    src = os.path.abspath(a.page)
    stem = os.path.splitext(os.path.basename(src))[0]
    folder = os.path.dirname(src)
    out = a.out or os.path.join(os.path.dirname(folder) if os.path.basename(folder) == "out" else folder, "qc", stem)
    os.makedirs(os.path.join(out, "slices"), exist_ok=True)
    body = open(src, encoding="utf-8").read()
    work = tempfile.mkdtemp(prefix="render_page_work_")
    slicer = os.path.join(os.path.dirname(os.path.abspath(__file__)), "slices.py")
    lines, fail = ["# Page render: %s" % os.path.basename(src), ""], False
    try:
        for theme in a.themes.split(","):
            page = os.path.join(work, "%s_%s.html" % (stem, theme))
            open(page, "w", encoding="utf-8").write(SKEL % (theme, body))
            for label, width in (("desktop", a.desktop), ("phone", a.phone)):
                p = probe(page, width, work)
                h = min(p["h"] + 20, 60000)
                png = os.path.join(out, "%s_%s.png" % (label, theme))
                shoot(page, width, h, png, work)
                subprocess.run([sys.executable, slicer, png, "--height", str(a.height), "--out", os.path.join(out, "slices")], capture_output=True, check=True)
                over = p["n"] if label == "phone" else 0
                fail |= bool(over)
                lines.append("- **%s, %s, %d px:** %d px tall%s" % (label, theme, width, p["h"],
                             "" if not over else " · **FAIL: %d elements run past the screen:** %s" % (over, "; ".join(p["over"]))))
    finally:
        shutil.rmtree(work, ignore_errors=True)  # its own work folder only
    lines += ["", "Look at every slice in `slices/`, in order, to the last one." + (" Fix what runs past the phone screen first." if fail else "")]
    open(os.path.join(out, "report.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[2:]))
    print("report:", os.path.join(out, "report.md"))
    sys.exit(1 if fail else 0)


if __name__ == "__main__":
    main()
