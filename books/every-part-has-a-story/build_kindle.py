#!/usr/bin/env python3
"""Build the Kindle ebook: build/every-part-has-a-story.epub

Diagrams are rendered for e-ink: about 1.3x text (min 18 px), black text, 1.6x strokes; labels that would
overflow are shrunk back to fit (never below original size). Two passes (fit, then static screenshot).
Source SVGs are unchanged.

Steps: SVG diagrams -> PNG (headless Chrome), cover, chapters -> EPUB (pandoc).
Run from anywhere:  python3 build_kindle.py
Needs: google-chrome, and pandoc on PATH, under build/tools/, or under ../traffic-speeds/build/tools/.
"""
import glob, os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

BOOK = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.join(BOOK, "build")
PNG = os.path.join(BUILD, "png")
MD = os.path.join(BUILD, "md")
OUT = os.path.join(BUILD, "every-part-has-a-story-family-edition.epub")

TITLE = "Every Part Has a Story: Family Edition"
SUBTITLE = "A short novel about a robot arm, a camera, a cloud, and three people who needed each other"
AUTHOR = "Mayank Bairagi"
SCALE = 2          # PNG pixels per SVG unit; 2 keeps text sharp on e-ink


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
    local = sorted(glob.glob(os.path.join(BUILD, "tools", "pandoc-*", "bin", "pandoc"))
                   + glob.glob(os.path.join(BOOK, "..", "traffic-speeds", "build", "tools", "pandoc-*", "bin", "pandoc")))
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
<rect width="{w}" height="{h}" fill="#fff"/>
<rect x="60" y="60" width="{w-120}" height="{h-120}" fill="none" stroke="#222" stroke-width="6"/>
<text x="800" y="560" font-size="150" font-weight="bold" text-anchor="middle" fill="#111">Every Part</text>
<text x="800" y="740" font-size="150" font-weight="bold" text-anchor="middle" fill="#111">Has a Story</text>
<line x1="300" y1="860" x2="1300" y2="860" stroke="#222" stroke-width="5"/>
<text x="800" y="980" font-size="56" text-anchor="middle" fill="#333">A short novel about a robot arm, a camera,</text>
<text x="800" y="1060" font-size="56" text-anchor="middle" fill="#333">a cloud, and three people who needed each other</text>
<g stroke="#222" stroke-width="5" fill="#e6e6e6">
<rect x="150" y="1350" width="380" height="150" rx="14"/><rect x="610" y="1350" width="380" height="150" rx="14" fill="#fff"/><rect x="1070" y="1350" width="380" height="150" rx="14"/>
<line x1="530" y1="1425" x2="610" y2="1425"/><line x1="990" y1="1425" x2="1070" y2="1425"/>
</g>
<text x="340" y="1442" font-size="54" text-anchor="middle" fill="#111">arm</text>
<text x="800" y="1442" font-size="54" text-anchor="middle" fill="#111">camera</text>
<text x="1260" y="1442" font-size="54" text-anchor="middle" fill="#111">cloud</text>
<text x="800" y="1720" font-size="48" font-style="italic" text-anchor="middle" fill="#444">Robotics · edge AI · a story for every part</text>
<text x="800" y="1800" font-size="48" font-style="italic" text-anchor="middle" fill="#444">Family Edition</text>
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
blockquote { margin: 0.8em 0.6em; padding-left: 0.6em; border-left: 3px solid #999; font-size: 0.9em; }
"""

FRONT = """# About This Book

This is the Family Edition: a work of fiction that uses the real first names of the family and friends who inspired it. The partner companies also carry their real names. The events, dialogue, personalities and company details are invented; the customer and car maker are fictional. It is a private copy, not for publishing. The story imagines how three partners, a motion-control dealer, an edge-AI company and a cloud platform architect, might build something together for one auto-parts plant.

Some sections begin with a **Watch first** note linking a short YouTube video, for readers new to manufacturing or machine learning. The full list is at the end of the book.

## The Cast

- **Mayank Bairagi**: software architect, just out of a big mapping company. Builds the cloud platform.
- **Nitin Vaishnav**: Mayank's sister's husband. Runs Shreyansh Automation in Gurugram, dealer for the motion brand Leadshine. Brings the robot arm and the customer.
- **Vikas Hazrati**: Mayank's old boss, co-founder of Klyff in Toronto. Brings the edge AI.
- **Rajni**: Mayank's sister, Nitin's wife.
- **Ritu**: Mayank's wife, in Mumbai.
- **Meera Iyer**: Klyff's field engineer in Delhi.
- **Harpreet Kaur Sandhu**: owner of Manesar Precision Components.
- **Bhupinder Singh**: Harpreet's maintenance head.
- **Sonu Yadav**: night-shift operator, 23.
- **Mr. Ishikawa**: supplier-quality auditor at Sakura Motors India.
- **Mrs. Batra**: Nitin's accountant.
"""


def watch_list():
    """The README's watch-list table, as an appendix with live links taken from the chapters."""
    links = {}
    for path in sorted(glob.glob(os.path.join(BOOK, "[0-9][0-9]-*.md"))):
        ch = int(os.path.basename(path)[:2])
        for title, url in re.findall(r"\[([^\]]+)\]\((https://www\.youtube\.com/[^)]+)\)", open(path).read()):
            links.setdefault(ch, []).append(f"- [{title}]({url})")
    out = "# Watch List\n\nAll the videos linked in the book, by chapter. They were checked to exist in December 2026; links can change over time.\n"
    for ch in sorted(links):
        out += f"\n**Chapter {ch}**\n\n" + "\n".join(links[ch]) + "\n"
    return out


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
    files = [write(os.path.join(MD, "00-about.md"), FRONT)]
    for path in chapters:
        text = open(path).read()
        text = re.sub(r"\]\(diagrams/([^)]+)\.svg\)", r"](png/\1.png)", text)
        for ref in re.findall(r"\]\(png/([^)]+\.png)\)", text):
            if not os.path.exists(os.path.join(PNG, ref)):
                sys.exit(f"{path}: missing diagram {ref}")
        text = re.sub(r"\[([^\]]+)\]\(\d\d-[^)]+\.md\)", r"\1", text)
        files.append(write(os.path.join(MD, os.path.basename(path)), text + "\n"))
    files.append(write(os.path.join(MD, "99-watch-list.md"), watch_list()))

    css = write(os.path.join(BUILD, "kindle.css"), CSS)
    subprocess.run(
        [pandoc, "-f", "gfm", "-t", "epub3", "-o", OUT, "--toc", "--toc-depth=1",
         "--split-level=1", "--resource-path", BUILD, "--css", css,
         "--epub-cover-image", cover,
         "--metadata", f"title={TITLE}", "--metadata", f"subtitle={SUBTITLE}",
         "--metadata", f"author={AUTHOR}", "--metadata", "lang=en-IN"] + files,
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
