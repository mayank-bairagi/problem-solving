#!/usr/bin/env python3
"""Build the Kindle ebook: build/can-we-trust-this-result.epub

Steps: SVG diagrams -> PNG (headless Chrome, enlarged for e-ink), cover, chapters -> EPUB (pandoc).
Run from anywhere:  python3 build_kindle.py
Needs: google-chrome, and pandoc on PATH, under build/tools/, or under ../traffic-speeds/build/tools/.

Kindle legibility: the source SVGs are 1040 px wide with 13-15 px labels, which come out tiny on a
6-inch screen. For the ebook only, each diagram is rendered with larger text (about 1.3x, at least
18 px), near-black text, and thicker strokes. Any label that would then overflow its box (or the
canvas) is shrunk back until it fits, never below its original size. The source SVGs are unchanged.
"""
import glob, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

BOOK = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(BOOK, "build")
PNG = os.path.join(BUILD, "png")
MD = os.path.join(BUILD, "md")
OUT = os.path.join(BUILD, "can-we-trust-this-result.epub")

TITLE = "Can We Trust This Result?"
SUBTITLE = "Event sourcing, CQRS, workflows and regulated software through one phone health check"
AUTHOR = "Mayank Bairagi"
SCALE = 2          # PNG pixels per SVG unit; 2 keeps text sharp on e-ink
TOOL_DIRS = [os.path.join(BUILD, "tools"), os.path.join(BOOK, "..", "traffic-speeds", "build", "tools")]

# Runs inside Chrome on the inline SVG: enlarge, darken, thicken, then shrink labels that overflow.
FIT_JS = r"""
const svg = document.querySelector('svg');
const W = svg.viewBox.baseVal.width;
const boxes = [...svg.querySelectorAll('rect')].map(r => ({
  x: +r.getAttribute('x') || 0, y: +r.getAttribute('y') || 0,
  w: +r.getAttribute('width'), h: +r.getAttribute('height')})).filter(b => b.w < W * 0.97);
for (const t of svg.querySelectorAll('text')) {
  const fs = parseFloat(t.getAttribute('font-size')) || 15;
  let nf = fs >= 19 ? fs * 1.15 : Math.max(fs * 1.3, 18);
  t.setAttribute('font-size', nf);
  const fill = (t.getAttribute('fill') || '').toLowerCase();
  if (fill === '#444' || fill === '#444444' || fill === '#111') t.setAttribute('fill', '#000');
  const x = +t.getAttribute('x'), y = +t.getAttribute('y');
  let best = null;
  for (const b of boxes)
    if (x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h + 4 && (!best || b.w * b.h < best.w * best.h)) best = b;
  const a = t.getAttribute('text-anchor') || 'start';
  const L = best ? best.x : 0, R = best ? best.x + best.w : W, pad = best ? 14 : 6;
  const avail = (a === 'middle' ? 2 * Math.min(x - L, R - x) : a === 'end' ? x - L : R - x) - pad;
  const w = t.getBBox().width;
  if (w > avail) { nf = Math.max(fs, nf * avail / w * 0.98); t.setAttribute('font-size', nf.toFixed(1)); }
  t.replaceWith(t.cloneNode(true));   // fresh node: Chrome re-lays out the glyphs at the new size
}
for (const e of svg.querySelectorAll('line, rect, polygon, path')) {
  const sw = parseFloat(e.getAttribute('stroke-width'));
  if (sw) e.setAttribute('stroke-width', Math.min(sw * 1.6, sw + 2));
}
const bb = svg.getBBox(), H = svg.viewBox.baseVal.height;
if (bb.y + bb.height + 10 > H) {
  const nh = Math.ceil(bb.y + bb.height + 10);
  svg.setAttribute('viewBox', `0 0 ${W} ${nh}`); svg.setAttribute('height', nh);
  const bg = svg.querySelector('rect'); if (bg && +bg.getAttribute('width') >= W) bg.setAttribute('height', nh);
}
"""


def find_pandoc():
    local = []
    for d in TOOL_DIRS:
        local += sorted(glob.glob(os.path.join(d, "pandoc-*", "bin", "pandoc")))
    exe = local[-1] if local else shutil.which("pandoc")
    if not exe:
        sys.exit("pandoc not found: install it or unpack a release under build/tools/")
    return exe


def chrome_png(src_html, out_png, width, height, scale):
    with tempfile.TemporaryDirectory(dir=BUILD) as profile:
        subprocess.run(
            ["google-chrome", "--headless=new", "--no-sandbox", "--hide-scrollbars",
             f"--user-data-dir={profile}", f"--force-device-scale-factor={scale}",
             f"--window-size={width},{height}", "--virtual-time-budget=5000",
             "--disable-gpu", "--run-all-compositor-stages-before-draw",
             f"--screenshot={out_png}", "file://" + src_html],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)


def svg_to_png(svg):
    name = os.path.splitext(os.path.basename(svg))[0]
    out = os.path.join(PNG, name + ".png")
    if os.path.exists(out) and os.path.getmtime(out) >= max(os.path.getmtime(svg), os.path.getmtime(__file__)):
        return out
    src = open(svg).read()
    m = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', src)
    if not m:
        sys.exit(f"no viewBox in {svg}")
    w, h = int(float(m.group(1))), int(float(m.group(2)))
    src = re.sub(r"<svg ", f'<svg width="{w}" height="{h}" ', src, count=1)
    # Pass 1: run the fitting script and capture the adjusted SVG.
    html = os.path.join(PNG, name + ".fit.html")
    with open(html, "w") as f:
        f.write(f'<!DOCTYPE html><html><body style="margin:0;background:#fff">{src}'
                f'<script>{FIT_JS}</script></body></html>')
    with tempfile.TemporaryDirectory(dir=BUILD) as profile:
        dom = subprocess.run(
            ["google-chrome", "--headless=new", "--no-sandbox", f"--user-data-dir={profile}",
             f"--window-size={w},{h}", "--dump-dom", "file://" + html],
            check=True, capture_output=True, text=True, timeout=120).stdout
    os.remove(html)
    fitted = dom[dom.index("<svg"):dom.rindex("</svg>") + 6]
    h = int(float(re.search(r'viewBox="0 0 [\d.]+ ([\d.]+)"', fitted).group(1)))
    # Pass 2: screenshot the static, fitted SVG (no script, so no half-painted frames).
    static = os.path.join(PNG, name + ".html")
    with open(static, "w") as f:
        f.write(f'<!DOCTYPE html><html><body style="margin:0;background:#fff">{fitted}</body></html>')
    chrome_png(static, out, w, h, SCALE)
    os.remove(static)
    return out


def make_cover():
    w, h = 1600, 2560
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Helvetica, Arial, sans-serif">
<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="5" markerHeight="5" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>
<rect width="{w}" height="{h}" fill="#fff"/>
<rect x="60" y="60" width="{w-120}" height="{h-120}" fill="none" stroke="#222" stroke-width="6"/>
<text x="800" y="560" font-size="150" font-weight="bold" text-anchor="middle" fill="#111">Can We Trust</text>
<text x="800" y="740" font-size="150" font-weight="bold" text-anchor="middle" fill="#111">This Result?</text>
<line x1="300" y1="860" x2="1300" y2="860" stroke="#222" stroke-width="5"/>
<text x="800" y="980" font-size="56" text-anchor="middle" fill="#333">Event sourcing, CQRS, workflows and</text>
<text x="800" y="1060" font-size="56" text-anchor="middle" fill="#333">regulated software through one</text>
<text x="800" y="1140" font-size="56" text-anchor="middle" fill="#333">phone health check</text>
<g stroke="#222" stroke-width="5" fill="#e6e6e6">
<rect x="200" y="1400" width="340" height="130" rx="14"/><rect x="630" y="1400" width="340" height="130" rx="14" fill="#fff"/><rect x="1060" y="1400" width="340" height="130" rx="14"/>
<line x1="540" y1="1465" x2="624" y2="1465" marker-end="url(#a)"/><line x1="970" y1="1465" x2="1054" y2="1465" marker-end="url(#a)"/>
</g>
<text x="370" y="1482" font-size="48" text-anchor="middle" fill="#111">check</text>
<text x="800" y="1482" font-size="48" text-anchor="middle" fill="#111">events</text>
<text x="1230" y="1482" font-size="48" text-anchor="middle" fill="#111">proof</text>
<text x="800" y="1700" font-size="44" font-style="italic" text-anchor="middle" fill="#444">DDD · Event Sourcing · CQRS · Sagas · Temporal</text>
<text x="800" y="1770" font-size="44" font-style="italic" text-anchor="middle" fill="#444">IEC 62304 · ISO 14971 · Principal engineering</text>
<text x="800" y="2300" font-size="70" text-anchor="middle" fill="#111">{AUTHOR}</text>
</svg>'''
    src = os.path.join(BUILD, "cover.svg")
    open(src, "w").write(svg)
    html = os.path.join(BUILD, "cover.html")
    open(html, "w").write(f'<body style="margin:0"><img src="file://{src}" width="{w}" height="{h}"></body>')
    out = os.path.join(BUILD, "cover.png")
    chrome_png(html, out, w, h, 1)
    os.remove(html)
    return out


CSS = """
body { line-height: 1.4; }
h1 { page-break-before: always; margin-top: 1em; }
h2 { margin-top: 1.4em; }
img { width: 100%; max-width: 100%; height: auto; display: block; margin: 0.8em auto; }
table { border-collapse: collapse; width: 100%; margin: 0.8em 0; font-size: 0.85em; }
th, td { border: 1px solid #777; padding: 0.25em 0.4em; vertical-align: top; text-align: left; }
th { background: #e6e6e6; }
pre { font-size: 0.72em; line-height: 1.25; white-space: pre-wrap; word-wrap: break-word;
      border-left: 3px solid #999; padding-left: 0.6em; margin: 0.8em 0; }
code { font-size: 0.9em; }
blockquote { margin: 0.8em 1em; font-style: italic; }
"""

PART1 = """# Part I: The Story

One use case, told concept by concept. Checkwell, a fictional preventive-health startup, lets anyone run a 60-second health check on their phone. An AI model gives a respiratory risk level, and a clinician reviews every high-risk result before the user is told. Every chapter serves one question: what did we tell this person, why, and can we prove it?

Each chapter ends with a table mapping its ideas to *Designing Data-Intensive Applications* (Martin Kleppmann, 1st edition), questions to check yourself, and an interview conversation.

Tip: on most Kindles you can double-tap or press and hold a diagram to open it full screen and zoom in.
"""

PART2 = """# Part II: Technology Deep Dives

Part I explained why each technique is there. Part II goes back over event sourcing and workflow engines at interview depth: how they work inside, the topics interviewers ask about with their follow-ups, and rapid-fire questions.

Snippets are illustrative and have not been compiled or run. Defaults, limits and version-specific behaviour should be checked against the documentation for the version you use.
"""

PART3 = """# Part III: Interview Sprint

The whole book again in one chapter, through a credits wallet: every idea at hello-world size, with one picture each, a cheat sheet and a mock panel. Read it the day before the interview.
"""


def main():
    os.makedirs(PNG, exist_ok=True)
    shutil.rmtree(MD, ignore_errors=True)
    os.makedirs(MD)
    pandoc = find_pandoc()

    svgs = sorted(glob.glob(os.path.join(BOOK, "diagrams", "*.svg")))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(svg_to_png, svgs))
    print(f"diagrams: {len(svgs)} PNG in {PNG}")
    cover = make_cover()

    chapters = sorted(glob.glob(os.path.join(BOOK, "[0-9][0-9]-*.md")))
    files = []
    for path in chapters:
        num = int(os.path.basename(path)[:2])
        if num == 1:
            files.append(write(os.path.join(MD, "00-part1.md"), PART1))
        if num == 9:
            files.append(write(os.path.join(MD, "08z-part2.md"), PART2))
        if num == 11:
            files.append(write(os.path.join(MD, "10z-part3.md"), PART3))
        text = open(path).read()
        text = re.sub(r"\]\(diagrams/([^)]+)\.svg\)", r"](png/\1.png)", text)
        for ref in re.findall(r"\]\(png/([^)]+\.png)\)", text):
            if not os.path.exists(os.path.join(PNG, ref)):
                sys.exit(f"{path}: missing diagram {ref}")
        text = re.sub(r"\[([^\]]+)\]\(\d\d-[^)]+\.md\)", r"\1", text)
        files.append(write(os.path.join(MD, os.path.basename(path)), text + "\n"))

    css = write(os.path.join(BUILD, "kindle.css"), CSS)
    subprocess.run(
        [pandoc, "-f", "gfm", "-t", "epub3", "-o", OUT, "--toc", "--toc-depth=1",
         "--split-level=1", "--resource-path", BUILD, "--css", css,
         "--epub-cover-image", cover,
         "--metadata", f"title={TITLE}", "--metadata", f"subtitle={SUBTITLE}",
         "--metadata", f"author={AUTHOR}", "--metadata", "lang=en-GB"] + files,
        check=True)
    print(f"wrote {OUT} ({os.path.getsize(OUT) / 1e6:.1f} MB, {len(chapters)} chapters)")
    shutil.copy2(OUT, os.path.join(BOOK, os.path.basename(OUT)))   # committed copy, for Send to Kindle
    print(f"copied to {os.path.join(BOOK, os.path.basename(OUT))}")


def write(path, text):
    with open(path, "w") as f:
        f.write(text)
    return path


if __name__ == "__main__":
    main()
