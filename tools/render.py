#!/usr/bin/env python3
"""Render the SynBioTeam mockup from content/, data/ and templates/.

    python3 tools/render.py              # writes into the mockup directory
    python3 tools/render.py --previews   # also link preview images (needs Chrome)

Outputs
    home.html
    projects/<slug>.html           one per entry in data/projects.yml
    assets/patterns/<slug>.svg     pattern tiles with the project palette filled in
    assets/tokens.css              generated theme classes, one per project
    index.html                     overview of all mockup pages

Requires Python 3 and PyYAML. Optional: Pillow, for resized photos in
assets/img/ (without it the pages use the original files).
Content is never written here: every string comes from content/ or data/.
"""

import html
import re
import sys
from pathlib import Path
from urllib.parse import quote

try:
    import yaml
except ImportError:  # pragma: no cover
    sys.exit("PyYAML is required: pip install pyyaml")

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"


GAP_RE = re.compile(r"^\[(GAP|VERIFY):")
SECTION_RE = re.compile(r"^##\s+(.*?)\s*\{(.*?)\}\s*$")
INCLUDE_RE = re.compile(r"^\{\{\s*include:\s*([a-z0-9-]+)\s*\}\}$")
EM_RE = re.compile(r"\*([^*]+)\*")


# --------------------------------------------------------------------------
# small helpers
# --------------------------------------------------------------------------

def esc(value):
    return html.escape(str(value), quote=True)


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def fill(template, values):
    """Replace {{key}} slots. Unknown slots are an error, not a silent blank."""
    def sub(match):
        key = match.group(1).strip()
        if key not in values:
            raise KeyError(f"no value for slot {{{{{key}}}}}")
        return str(values[key])
    return re.sub(r"\{\{([a-z0-9_]+)\}\}", sub, template)


def front_matter(text):
    """Split a Markdown file into (metadata dict, body)."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 3)
    return yaml.safe_load(text[4:end]) or {}, text[end + 5:]


def inline(text):
    """Escape, then turn *emphasis* into <em>. Used on body text only."""
    return EM_RE.sub(r"<em>\1</em>", esc(text))


# --------------------------------------------------------------------------
# glossary (DESIGN.md §12e)
# --------------------------------------------------------------------------

GLOSS = {"active": False, "seen": set(), "base": "", "n": 0, "terms": None, "pattern": None}


def gloss_start(base=""):
    """Turn on term linking for one page: the first occurrence of each term on
    the page becomes a button that opens a small card (native popover)."""
    if GLOSS["terms"] is None:
        terms = read_yaml(DATA / "glossary.yml")
        forms = sorted(((f, t) for t in terms for f in t["match"]), key=lambda x: -len(x[0]))
        GLOSS["terms"] = {f.lower(): t for f, t in forms}
        GLOSS["pattern"] = re.compile(
            r"(?<![\w-])(" + "|".join(re.escape(f) for f, _ in forms) + r")(?![\w-])", re.I)
    GLOSS.update(active=True, seen=set(), base=base)


def gloss_stop():
    GLOSS["active"] = False


def glossify(html_text):
    """Link glossary terms in already escaped HTML, outside tags, links,
    buttons and headings; each term once per page."""
    if not GLOSS["active"]:
        return html_text
    out, depth = [], 0
    for part in re.split(r"(<[^>]+>)", html_text):
        if part.startswith("<"):
            tag = re.match(r"</?\s*([a-z0-9]+)", part)
            if tag and tag.group(1) in ("a", "button", "h1", "h2", "h3", "summary"):
                depth += -1 if part.startswith("</") else 1
            out.append(part)
            continue
        if depth > 0:
            out.append(part)
            continue
        def repl(m):
            term = GLOSS["terms"][m.group(1).lower()]
            if term["slug"] in GLOSS["seen"]:
                return m.group(0)
            GLOSS["seen"].add(term["slug"])
            GLOSS["n"] += 1
            pid = f'g-{term["slug"]}-{GLOSS["n"]}'
            return (
                f'<button type="button" class="gloss" popovertarget="{pid}">{m.group(0)}</button>'
                f'<span class="gloss__card" id="{pid}" popover>'
                f'<span class="gloss__term">{esc(term["en"])}</span>'
                f'<span class="gloss__de" lang="de">{esc(term["de"])}</span>'
                f'<span class="gloss__def">{esc(term["en_text"])}</span>'
                f'<span class="gloss__def" lang="de">{esc(term["de_text"])}</span>'
                f'<a class="gloss__all" href="{GLOSS["base"]}glossary.html#{term["slug"]}">All terms, English and German</a>'
                f'</span>'
            )
        out.append(GLOSS["pattern"].sub(repl, part))
    return "".join(out)


def markdown_sections(body, partials):
    """Parse the body into [(heading, label, html)] blocks.

    Recognised: '## Heading {Label}', blank-line separated paragraphs,
    '[GAP: …]' / '[VERIFY: …]' lines, and '{{ include: name }}'.
    Text before the first heading becomes a note on the page.
    """
    sections, note, current = [], [], None

    def flush(buf, target):
        text = " ".join(buf).strip()
        if not text:
            return
        if all(line.startswith("- ") for line in buf):          # list
            items = "".join(f"<li>{glossify(inline(line[2:]))}</li>" for line in buf)
            target.append(f'<ul class="stairs">{items}</ul>')
            return
        if all(line.startswith("| ") for line in buf):          # lines kept apart (addresses)
            target.append("<p>" + "<br>".join(inline(line[2:]) for line in buf) + "</p>")
            return
        if GAP_RE.match(text):
            target.append(f'<p class="gap">{inline(text)}</p>')
        else:
            target.append(f"<p>{glossify(inline(text))}</p>")

    buf = []
    target = note
    for line in body.splitlines():
        stripped = line.strip()
        heading = SECTION_RE.match(stripped)
        include = INCLUDE_RE.match(stripped)
        if heading:
            flush(buf, target)
            buf = []
            current = {"heading": heading.group(1), "label": heading.group(2), "html": []}
            sections.append(current)
            target = current["html"]
        elif include:
            flush(buf, target)
            buf = []
            name = include.group(1)
            if name not in partials:
                raise KeyError(f"unknown partial: {name}")
            target.append(partials[name])
        elif stripped:
            buf.append(stripped)
        else:
            flush(buf, target)
            buf = []
    flush(buf, target)
    return note, sections


# --------------------------------------------------------------------------
# generated assets
# --------------------------------------------------------------------------

def write_patterns(projects, out_dir):
    """Fill {ground}/{a}/{b}/{c} in each pattern template with the palette.

    Returns {slug: data-uri}. The files are written as well, so the tiles can
    be used on their own, but the CSS uses the data URI: Chrome resolves a
    relative url() inside a custom property against the document, not against
    the stylesheet, and the project pages sit one directory deeper.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    tiles = {}
    for project in projects:
        slug = project["slug"]
        source = TEMPLATES / "patterns" / f"{slug}.svg"
        if not source.exists():
            print(f"  ! no pattern template for {slug}")
            continue
        svg = source.read_text(encoding="utf-8")
        palette = project["palette"]
        for key in ("ground", "a", "b", "c"):
            svg = svg.replace("{" + key + "}", palette[key])
        left = re.findall(r"\{[a-z]+\}", svg)
        if left:
            raise ValueError(f"{slug}.svg still has placeholders: {sorted(set(left))}")
        (out_dir / f"{slug}.svg").write_text(svg, encoding="utf-8")
        minified = re.sub(r"<!--.*?-->", "", svg, flags=re.S)
        minified = re.sub(r"\s+", " ", minified).strip()
        tiles[slug] = "data:image/svg+xml," + quote(minified, safe="/:=',.-_() ")
    return tiles


STEP = 8  # px, the step unit of the motif (DESIGN.md §2)


def _stair_depths(rnd, count, low, high):
    """Depths in steps for an irregular stair: neighbours differ by 1 or 2
    steps, never 0, like the torn edges (DESIGN.md §11.1)."""
    depths = [rnd.randint(low, high)]
    for _ in range(count - 1):
        options = [d for d in range(low, high + 1) if 1 <= abs(d - depths[-1]) <= 2]
        depths.append(rnd.choice(options))
    return depths


def _split(rnd, count, minimum=5, margin=18):
    """Split 100 % into `count` irregular widths, each at least `minimum` %.
    No cut lies within `margin` % of either side, so the stair never crosses
    the stepped-in sides (up to 48 px on a tongue at least ~270 px wide)."""
    while True:
        cuts = sorted(rnd.sample(range(margin, 100 - margin), count - 1))
        widths = [b - a for a, b in zip([0] + cuts, cuts + [100])]
        if min(widths) >= minimum:
            return [0] + cuts + [100]


def _side_steps(rnd):
    """Insets (px) of one side, from the straight part to the torn end:
    2 or 3 steps of 1 or 2 units, so the tongue narrows towards its tip."""
    insets, total = [], 0
    for _ in range(rnd.randint(2, 3)):
        total += rnd.choice((1, 1, 2)) * STEP
        insets.append(total)
    return insets


def tongue_shapes(slug):
    """Two clip-path polygons for the paper tongue that carries the logo
    (DESIGN.md §11.8). Seeded by the slug, so every project has its own,
    fixed shape and re-rendering never changes it.

    --tongue        light theme: hangs from the top edge. Its top is straight
                    and hidden under the paper of the edge; the sides step in
                    over the lower half; the tip is an irregular stair.
    --tongue-island dark theme: the same, plus a stepped top edge, so it
                    reads as a loose scrap.

    The outline is walked clockwise. Step heights are multiples of 8 px; run
    widths are percentages because the tongue's width follows the logo.
    """
    import random
    rnd = random.Random(f"tongue:{slug}")

    def rx(px):  # x measured from the right edge
        return f"calc(100% - {px}px)" if px else "100%"

    def by(px):  # y measured from the bottom edge
        return f"calc(100% - {px}px)" if px else "100%"

    # sides: stairs between 45 % and 92 % of the height, narrowing downwards
    ins_r, ins_l = _side_steps(rnd), _side_steps(rnd)

    def heights(n):
        return [f"{round(45 + 47 * (i + 1) / (n + 1))}%" for i in range(n)]

    right = []  # walking down the right side
    prev = 0
    for inset, y in zip(ins_r, heights(len(ins_r))):
        right += [(rx(prev), y), (rx(inset), y)]
        prev = inset

    left = []   # walking up the left side
    prev = ins_l[-1]
    hs = heights(len(ins_l))
    for i in range(len(ins_l) - 1, -1, -1):
        outer = ins_l[i - 1] if i else 0
        left += [(f"{prev}px", hs[i]), (f"{outer}px" if outer else "0", hs[i])]
        prev = outer

    # tip: irregular stair, walked right to left
    count = rnd.randint(9, 12)
    xs = _split(rnd, count)
    depths = _stair_depths(rnd, count, 0, 5)
    xr = [rx(ins_r[-1])] + [f"{v}%" for v in reversed(xs[1:-1])] + [f"{ins_l[-1]}px"]
    tip = []
    for i, d in enumerate(reversed(depths)):
        tip += [(xr[i], by(d * STEP)), (xr[i + 1], by(d * STEP))]

    hanging = [("0", "0"), ("100%", "0")] + right + tip + left

    # island top: irregular stair walked left to right, first and last run
    # inset by one step, the side corners stepping down to the full width
    count = rnd.randint(9, 12)
    xs = _split(rnd, count)
    tdepths = _stair_depths(rnd, count, 0, 3)
    xt = [f"{STEP}px"] + [f"{v}%" for v in xs[1:-1]] + [rx(STEP)]
    corner_l = (tdepths[0] + 2) * STEP
    corner_r = (tdepths[-1] + 2) * STEP
    top = [("0", f"{corner_l}px"), (f"{STEP}px", f"{corner_l}px")]
    for i, d in enumerate(tdepths):
        top += [(xt[i], f"{d * STEP}px"), (xt[i + 1], f"{d * STEP}px")]
    top += [(rx(STEP), f"{corner_r}px"), ("100%", f"{corner_r}px")]

    island = top + right + tip + left

    def css(points):
        return "polygon(" + ", ".join(f"{a} {b}" for a, b in points) + ")"

    return css(hanging), css(island)


def torn_square(slug, grow=0):
    """Clip-path for a quilt tile: a square whose four sides are irregular
    stairs, 0–16 px deep (DESIGN.md §3.6). Seeded by the slug like the tongue.

    grow: steps by which every side moves outwards. grow=1 is the hover
    state: the tear opens by one step, like the homepage strip (§11.4).
    Both states have the same number of points, so clip-path can step
    between them.
    """
    import random
    rnd = random.Random(f"tile:{slug}")
    sides = []
    for _ in range(4):
        count = rnd.randint(4, 6)
        sides.append((_split(rnd, count, minimum=8, margin=10),
                      [d - grow for d in _stair_depths(rnd, count, 0, 2)]))

    def near(px):            # px from the start edge (may be negative)
        return f"{px}px"

    def far(px):             # px in from the far edge (may be negative)
        if px == 0:
            return "100%"
        return f"calc(100% - {px}px)" if px > 0 else f"calc(100% + {-px}px)"

    def pos(kind, value, flip):
        """kind: 'start' (px from start), 'end' (px from end), 'pct'."""
        if kind == "pct":
            return f"{100 - value}%" if flip else f"{value}%"
        if (kind == "start") != flip:
            return near(value)
        return far(value)

    points = []
    for i, (xs, ds) in enumerate(sides):
        prev_last = sides[(i - 1) % 4][1][-1] * STEP
        next_first = sides[(i + 1) % 4][1][0] * STEP
        along = [("start", prev_last)] + [("pct", x) for x in xs[1:-1]] + [("end", next_first)]
        flip = i in (2, 3)   # bottom runs right to left, left runs bottom to top
        for k, d in enumerate(ds):
            depth = d * STEP
            for kind, value in (along[k], along[k + 1]):
                a = pos(kind, value, flip)
                if i == 0:
                    points.append((a, near(depth)))       # top
                elif i == 1:
                    points.append((far(depth), a))        # right
                elif i == 2:
                    points.append((a, far(depth)))        # bottom
                else:
                    points.append((near(depth), a))       # left
    return "polygon(" + ", ".join(f"{x} {y}" for x, y in points) + ")"


def logo_parts():
    """The pictogram of the team logo, found by position and colour instead of
    fixed coordinates, so a corrected logo file can simply replace the old one:
    the piece = the path filled with the accent purple; the ring = the dark
    subpaths that start no more than 1000 units (100 logo px) left of it."""
    svg = (ROOT / "assets" / "SynBio_logo.svg").read_text(encoding="utf-8")
    paths = re.findall(r'<path\b([^>]*)>', svg)
    def attr(tag, name):
        m = re.search(name + r'="([^"]*)"', tag)
        return m.group(1) if m else ""
    piece = next(attr(t, "d") for t in paths if attr(t, "fill").upper() == "#9588FC")
    dark = [attr(t, "d") for t in paths if attr(t, "fill").upper() != "#9588FC"]
    subs = [sub for d in dark for sub in re.split(r"(?=M)", d) if sub.strip()]
    starts = [float(re.match(r"M\s*(-?[\d.]+)", sub).group(1)) for sub in subs]
    # the ring starts at most ~100 logo px left of the accent piece; the divider
    # line between wordmark and pictogram lies further left and stays out
    piece_x = float(re.match(r"M\s*(-?[\d.]+)", piece.strip()).group(1))
    edge = piece_x - 1000
    ring = " ".join(sub for sub, x in zip(subs, starts) if x >= edge)
    if not ring:
        raise ValueError("logo_parts: no pictogram found in assets/SynBio_logo.svg")
    return " ".join(ring.split()), " ".join(piece.split())


def logo_ring():
    """The pictogram of the team logo (pixel ring + accent piece), cut out of
    assets/SynBio_logo.svg so it always matches the logo. Used once, large,
    in the footer (DESIGN.md §12)."""
    ring, piece = logo_parts()
    return (
        '<svg class="footer-ring" viewBox="1340 155 250 255" aria-hidden="true" focusable="false">'
        '<g transform="translate(0,567) scale(0.1,-0.1)">'
        f'<path class="footer-ring__ring" d="{ring}"/>'
        f'<path class="footer-ring__piece" d="{piece}"/>'
        '</g></svg>'
    )


MEDAL_STEPS = {"Bronze": 1, "Silver": 2, "Gold": 3}


def nominations(project):
    """iGEM award nominations, shown next to the medal (e.g. ARALEX 2025)."""
    return [str(a) for a in (project.get("awards") or []) if str(a).lower().startswith("nominated")]


def medal_mark(medal):
    """A pixel stair of 1–3 cells for bronze/silver/gold. Decorative: the
    medal is always written out next to it."""
    steps = MEDAL_STEPS.get(str(medal))
    if not steps:
        return ""
    cells = "".join(
        f'<rect x="{i * 4}" y="{8 - i * 4}" width="4" height="{4 + i * 4}"/>' for i in range(steps)
    )
    return f'<svg class="medal" viewBox="0 0 12 12" aria-hidden="true">{cells}</svg>'


def write_tokens(projects, tiles, out_path):
    """One theme class per project: palette, pattern tile, page accent and
    the shape of the paper tongue in the torn header."""
    lines = [
        "/* Generated by tools/render.py. Do not edit by hand.",
        "   One class per project (DESIGN.md §3.5). Inside a theme class the",
        "   project's tone 'a' replaces the purple accent, --pattern holds",
        "   the pattern tile for the torn header, and --tongue/--tongue-island",
        "   are the stepped outlines of the paper tongue that carries the logo",
        "   (DESIGN.md §11.8). */",
        "",
    ]
    for project in projects:
        slug, palette = project["slug"], project["palette"]
        hanging, island = tongue_shapes(slug)
        lines += [
            f".theme-{slug} {{",
            f"  --p-ground: {palette['ground']};",
            f"  --p-a: {palette['a']};",
            f"  --p-b: {palette['b']};",
            f"  --p-c: {palette['c']};",
            f'  --pattern: url("{tiles[slug]}");   /* assets/patterns/{slug}.svg */',
            "  --accent: var(--p-a);",
            "  --accent-ink: var(--ink);   /* no coloured text on a project page */",
            f"  --tongue: {hanging};",
            f"  --tongue-island: {island};",
            f"  --tile: {torn_square(slug)};",
            f"  --tile-open: {torn_square(slug, grow=1)};",
            "}",
            "",
        ]
    out_path.write_text("\n".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------
# pages
# --------------------------------------------------------------------------

def nav_html(site, current=None):
    out = []
    for item in site["nav"]:
        href = item["href"]
        mark = ' aria-current="page"' if item["label"] == current else ""
        out.append(f'        <li><a href="{esc(href)}"{mark}>{esc(item["label"])}</a></li>')
    return "\n".join(out)


START_ANGLE = 340  # degrees clockwise from north: the left end of the accent piece


def watermark_svg():
    """The scroll watermark (DESIGN.md §2c): the logo pictogram as a grid of
    16px cells. Cells are written in fill order (see below). assets/watermark.js
    fills the first k cells, k proportional to how far the page is scrolled."""
    import math
    rows = [l for l in (TEMPLATES / "watermark.txt").read_text(encoding="utf-8").splitlines()
            if l and not l.startswith(";")]
    size = 16
    cy, cx = len(rows) / 2, len(rows[0]) / 2
    ring, piece = [], []
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in "#o":
                angle = math.degrees(math.atan2(c + 0.5 - cx, -(r + 0.5 - cy))) % 360
                (piece if ch == "o" else ring).append((angle, r, c))
    # One continuous sweep, clockwise, over the whole pictogram: it starts at
    # the left end of the accent piece (top), runs over the piece, down the
    # right side, along the bottom and up the left side to the ring's open end.
    # Ring and piece are sorted together, so no cell is skipped.
    piece_cells = {(r, c) for _, r, c in piece}
    cells = sorted(ring + piece, key=lambda t: (t[0] - START_ANGLE) % 360)
    rects = "".join(
        f'<rect{" class=\"p\"" if (r, c) in piece_cells else ""} x="{c * size}" y="{r * size}" width="{size}" height="{size}"/>'
        for _, r, c in cells
    )
    w, h = len(rows[0]) * size, len(rows) * size
    return (f'<svg class="wm" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'aria-hidden="true" focusable="false">{rects}</svg>')


def base_page(site, *, title, description, base, body_class, content, nav_current=None, preview=None):
    template = (TEMPLATES / "base.html").read_text(encoding="utf-8")
    icons = (TEMPLATES / "icons.svg").read_text(encoding="utf-8").rstrip()
    nav = nav_html(site, nav_current)
    if base:   # relative links in the nav point into the mockup root
        nav = re.sub(r'href="(?!https?:|#)', f'href="{base}', nav)
    socials = "\n".join(
        f'          <li><a href="{esc(s["href"])}">'
        f'<svg class="icon" aria-hidden="true"><use href="#i-{esc(s["icon"])}"/></svg>'
        f'{esc(s["label"])}</a></li>'
        for s in site["socials"]
    )
    legal = "\n".join(
        f'          <li><a href="{"" if re.match(r"https?:|#", item["href"]) else base}{esc(item["href"])}">'
        f'{esc(item["label"])}</a></li>'
        for item in site["legal"]
    )
    address = "<br>".join(
        esc(part) for part in [site["legal_name"], site["institute"]] + list(site["address"])
    )
    og = ""
    if preview and (ROOT / "assets" / "previews" / f"{preview}.png").exists():
        # relative in the mockup; must become an absolute URL on the live site
        og = (f'  <meta property="og:title" content="{esc(title)}">\n'
              f'  <meta property="og:description" content="{esc(description)}">\n'
              f'  <meta property="og:image" content="{base}assets/previews/{preview}.png">\n'
              f'  <meta name="twitter:card" content="summary_large_image">\n')
    return fill(template, {
        "og": og,
        "title": esc(title),
        "description": esc(description),
        "base": base,
        "body_class": f' class="{body_class}"' if body_class else "",
        "icons": icons,
        "nav": nav,
        "content": content,
        "address": address,
        "email": esc(site["email"]),
        "socials": socials,
        "legal": legal,
        "copyright_year": esc(site["copyright_year"]),
        "footer_ring": logo_ring(),
        "watermark": watermark_svg(),
    })



def register_tab(number, name, meta=""):
    """Section head on the homepage (DESIGN.md §2a): an index tab with a
    number and a name sitting on a rule that ends in one real fact."""
    meta_html = f'<span class="regtab__meta">{esc(meta)}</span>' if meta else ""
    return (
        '    <div class="wrap"><div class="regtab">'
        f'<span class="regtab__tab"><span class="regtab__num">{number:02d}</span>'
        f'<span class="regtab__name">{esc(name)}</span></span>'
        f'{meta_html}</div></div>'
    )


IMAGE_WIDTHS = (480, 960, 1600)

try:  # optional: without Pillow the pages use the original files
    from PIL import Image as _PIL
except ImportError:  # pragma: no cover
    _PIL = None


def responsive(file):
    """Resized copies of a photo for srcset (DESIGN.md §13a).

    Writes assets/img/<name>-<width>.jpg and .webp for every width in
    IMAGE_WIDTHS up to the original width, and only when the source is newer.
    Returns [(width, jpg, webp), …] relative to assets/, or None if Pillow is
    missing or the file is not a photo (SVG, logo PNG with transparency)."""
    src = ROOT / "assets" / file
    if _PIL is None or src.suffix.lower() not in (".jpg", ".jpeg") or not src.exists():
        return None
    out_dir = ROOT / "assets" / "img"
    out_dir.mkdir(exist_ok=True)
    stem = src.stem.replace(" ", "-")
    variants = []
    with _PIL.open(src) as im:
        im = im.convert("RGB")
        widths = [w for w in IMAGE_WIDTHS if w < im.width] + [min(im.width, IMAGE_WIDTHS[-1])]
        for w in sorted(set(widths)):
            full = w >= im.width                     # full size: the original JPEG is used as is
            jpg = src if full else out_dir / f"{stem}-{w}.jpg"
            webp = out_dir / f"{stem}-{w}.webp"
            fresh = webp.exists() and webp.stat().st_mtime >= src.stat().st_mtime and (full or jpg.exists())
            if not fresh:
                small = im if full else im.resize((w, round(im.height * w / im.width)), _PIL.LANCZOS)
                if not full:
                    small.save(jpg, "JPEG", quality=82, optimize=True, progressive=True)
                small.save(webp, "WEBP", quality=80, method=6)
            variants.append((w, file if full else f"img/{jpg.name}", f"img/{webp.name}"))
    return variants


def picture(file, alt, width, height, base="", sizes="(min-width: 1024px) 60vw, 100vw"):
    """<picture> with WebP and JPEG srcsets, or a plain <img> as fallback."""
    v = responsive(file)
    if not v:
        return (f'<img src="{base}assets/{esc(file)}" alt="{esc(alt)}" '
                f'width="{esc(width)}" height="{esc(height)}" loading="lazy">')
    webp = ", ".join(f"{base}assets/{w2} {w}w" for w, _, w2 in v)
    jpg = ", ".join(f"{base}assets/{j} {w}w" for w, j, _ in v)
    fallback = next((j for w, j, _ in v if w == 960), v[-1][1])
    return (f'<picture><source type="image/webp" srcset="{webp}" sizes="{sizes}">'
            f'<img src="{base}assets/{fallback}" srcset="{jpg}" sizes="{sizes}" alt="{esc(alt)}" '
            f'width="{esc(width)}" height="{esc(height)}" loading="lazy"></picture>')


def figure(photo, *, cls, base="", indent="        "):
    """A photo with caption. cls: 'pic--framed' (picture frame, one per
    screen-height block) or 'pic--notch' (stepped corner)."""
    def part(text, cls):
        if not text:
            return ""
        gap = " gap" if str(text).startswith("[") else ""
        return f'<span class="{cls}{gap}">{esc(text)}</span>'
    caption = part(photo.get("caption", ""), "pic__title") + part(photo.get("credit", ""), "pic__credit")
    sizes = "(min-width: 1024px) 33vw, 100vw" if ("side" in cls or "band" in cls or "intro" in cls or "log" in cls) \
        else "(min-width: 1024px) 66vw, 100vw"
    img = picture(photo["file"], photo["alt"], photo["width"], photo["height"], base=base, sizes=sizes)
    return (
        f'{indent}<figure class="pic {cls}">\n'
        f'{indent}  <div class="pic__frame">{img}</div>\n'
        f'{indent}  <figcaption class="label">{caption}</figcaption>\n'
        f'{indent}</figure>'
    )


def pixel_art(name, cell=6):
    """An 8x8 pixel picture from templates/pixel-art.txt as inline SVG
    (DESIGN.md §9a). Decorative: the text next to it carries the meaning."""
    text = (TEMPLATES / "pixel-art.txt").read_text(encoding="utf-8")
    m = re.search(r"\[" + re.escape(name) + r"\]\n((?:[#.]{8}\n?){8})", text)
    if not m:
        raise KeyError(f"no pixel art named {name}")
    rows = m.group(1).split()
    rects = "".join(
        f'<rect x="{c * cell}" y="{r * cell}" width="{cell}" height="{cell}"/>'
        for r, line in enumerate(rows) for c, ch in enumerate(line) if ch == "#"
    )
    size = 8 * cell
    return (f'<svg class="pixel-art" viewBox="0 0 {size} {size}" width="{size}" height="{size}" '
            f'aria-hidden="true" focusable="false">{rects}</svg>')


def icon(name):
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{esc(name)}"/></svg>'


def what_items(items, indent="          "):
    """The "What we do" list: icon, term, text."""
    return "\n".join(
        f'{indent}<div><dt>{icon(i["icon"]) if i.get("icon") else ""}<span>{esc(i["term"])}</span></dt>'
        f'<dd>{glossify(inline(i["text"]))}'
        + (f' <a class="go" href="{esc(i["link"]["href"])}">{esc(i["link"]["label"])} '
           f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>' if i.get("link") else "")
        + '</dd></div>'
        for i in items
    )


FACT_ICONS = {"Year": "calendar", "Result": "medal", "Team": "team", "Organism": "organism", "Field": "field"}


def write_favicon(out_path):
    """assets/favicon.svg: the logo pictogram, cut from the logo file like the
    footer ring. Ink ring and purple piece; the ring turns light in dark mode."""
    ring, piece = logo_parts()
    out_path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="1335 150 260 265">'
        '<style>.r{fill:#131613}.p{fill:#9588FC}'
        '@media (prefers-color-scheme: dark){.r{fill:#ECEBE4}}</style>'
        '<g transform="translate(0,567) scale(0.1,-0.1)">'
        f'<path class="r" d="{ring}"/><path class="p" d="{piece}"/>'
        '</g></svg>\n', encoding="utf-8")


def igem_year_columns(projects):
    """"Our iGEM years": one column per project with a three-step pixel stair,
    filled up to the medal (1 bronze, 2 silver, 3 gold); unfilled steps stay
    as outline, so every column shows the full scale (DESIGN.md §6a)."""
    year_cols = []
    for project in sorted(projects, key=lambda p: p["year"]):
        medal = project.get("medal")
        steps = MEDAL_STEPS.get(str(medal), 0)
        if project.get("current"):
            word, cls = "In progress", "years__col--open"
        elif steps:
            word, cls = f"{medal}", ""
        else:
            word, cls = "[not confirmed]", "years__col--open"
        # a stair of three rising steps: filled up to the medal, the rest as outline
        cells = "".join(
            f'<rect class="{"on" if i < steps else "off"}" x="{i * 16 + 0.5}" y="{48 - (i + 1) * 16 + 0.5}" '
            f'width="15" height="{(i + 1) * 16 - 1}"/>'
            for i in range(3))
        cells = f'<svg class="years__stair" viewBox="0 0 48 48" width="48" height="48">{cells}</svg>'
        year_cols.append(
            f'          <li class="years__col {cls}">'
            f'<span class="years__bar" aria-hidden="true">{cells}</span>'
            f'<span class="years__year">{esc(project["year"])}</span>'
            f'<span class="years__name">{esc(project.get("short") or project["name"])}</span>'
            f'<span class="years__medal{" gap" if word.startswith("[") else ""}">{esc(word)}</span>'
            + "".join(f'<span class="years__award">{esc(n)}</span>' for n in nominations(project))
            + '</li>'
        )
    return "\n".join(year_cols)


def sponsor_grid_items(sponsors, base=""):
    """Sponsor list items: logo plate, name, category, link (DESIGN.md §12)."""
    sponsor_items = []
    for sponsor in sponsors:
        label = sponsor.get("short") or sponsor["name"]
        if sponsor.get("individual"):
            plate = '<div class="sponsor-logo"><span class="label">Individual patron</span></div>'
            link = ""
        else:
            plate = (
                f'<div class="sponsor-logo"><img src="{base}assets/sponsors/{esc(sponsor["logo"])}" '
                f'alt="{esc(sponsor["name"])} logo" loading="lazy"></div>'
            )
            link = (
                f'\n            <a class="go" href="{esc(sponsor["url"])}">Visit {esc(label)} '
                f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-up-right"/></svg></a>'
            )
        sponsor_items.append(
            f'          <li>\n            {plate}\n'
            f'            <div><h3>{esc(sponsor["name"])}</h3>'
            f'<p class="label">{esc(sponsor["category"])}</p></div>{link}\n          </li>'
        )
    return "\n".join(sponsor_items)


def medal_line(project):
    """Medal stair plus word, and any nominations, as label lines."""
    medal = project.get("medal")
    if not medal:
        return ""
    text = f"{medal} medal" if not str(medal).startswith("[") else str(medal)
    return f'<p class="label meta">{medal_mark(medal)}{esc(text)}</p>' + "".join(
        f'<p class="label meta meta--award">{esc(n)}</p>' for n in nominations(project))


def project_rows(projects, base=""):
    """The full project list (projects.html): year with step marker, name,
    summary, medal, wiki link. The current project says "In progress"."""
    rows = []
    for project in projects:
        name = project["name"]   # the full name; the short form is for the pager
        # The list shows the medal only. Awards are named on the project page,
        # where there is room to say what they were for.
        if project.get("current"):
            meta_line = '<p class="label meta">In progress</p>'
        else:
            meta_line = medal_line(project)
        if project.get("wiki"):
            link = (
                f'<a class="go" href="{esc(project["wiki"])}">iGEM wiki '
                f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-up-right"/></svg></a>'
            )
        elif project.get("current"):
            link = '<span class="label">Wiki from the 2027 season</span>'
        else:
            link = '<span class="gap">[wiki link]</span>'
        rows.append(
            f'          <li class="project">\n'
            f'            <span class="year theme-{esc(project["slug"])}">'
            f'<span class="pmark" aria-hidden="true"></span>{esc(project["year"])}</span>\n'
            f'            <div><h3><a href="{base}projects/{esc(project["slug"])}.html">{esc(name)}</a></h3>'
            f'<p>{inline(project["summary"])}</p>{meta_line}</div>\n'
            f'            {link}\n'
            f'          </li>'
        )
    return "\n".join(rows)


def project_index_rows(projects):
    """The compact project index on the homepage (2026-11-18): one line per
    project, year, name and medal. No summary; that is on projects.html."""
    rows = []
    for project in projects:
        medal = project.get("medal")
        steps = MEDAL_STEPS.get(str(medal), 0)
        word = f"{medal}" if steps else (str(medal) if medal else "")
        mark = medal_mark(medal) if steps else ""
        rows.append(
            f'        <li class="index__row">'
            f'<span class="index__year theme-{esc(project["slug"])}">'
            f'<span class="pmark" aria-hidden="true"></span>{esc(project["year"])}</span>'
            f'<a class="index__name" href="projects/{esc(project["slug"])}.html">{esc(project["name"])}</a>'
            f'<span class="index__medal label{" gap" if word.startswith("[") else ""}">{mark}{esc(word)}</span></li>'
        )
    return "\n".join(rows)


def quilt_tiles(projects):
    """Project quilt (DESIGN.md §3.6), newest first."""
    return "\n".join(
        f'          <li><a class="tile theme-{esc(project["slug"])}" href="projects/{esc(project["slug"])}.html">'
        f'<span class="tile__pattern" aria-hidden="true"></span>'
        f'<span class="tile__plate"><span class="tile__year">{esc(project["year"])}</span>'
        f'<span class="tile__name">{esc(project.get("short") or project["name"])}</span></span></a></li>'
        for project in sorted(projects, key=lambda p: -p["year"]))


def project_numbers(projects):
    years = [p["year"] for p in projects]
    return {"project_count": len(projects), "first_year": min(years), "last_year": max(years)}


def render_home(site, projects, sponsors, out_dir):
    """The homepage as an overview (2026-11-18): intro, current project, then
    five short sections that each lead into a subpage. DESIGN.md §6b."""
    gloss_start("")
    meta, body = front_matter((CONTENT / "home.md").read_text(encoding="utf-8"))
    _, sections = markdown_sections(body, {})
    about_prose = "\n".join("          " + line for line in sections[0]["html"]) if sections else ""

    current = next(p for p in projects if p["slug"] == site["current_project"])
    past = [p for p in projects if p["slug"] != current["slug"]]

    numbers = {**project_numbers(projects), "sponsor_count": len(sponsors)}
    news_meta, _ = front_matter((CONTENT / "news.md").read_text(encoding="utf-8"))
    news = load_news(projects)
    numbers["issue_count"] = len(news)
    tabs = tabs_for(meta, ["about", "projects", "igem", "news", "sponsors"], numbers)

    content = fill((TEMPLATES / "home.html").read_text(encoding="utf-8"), {
        **tabs,
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta["eyebrow"]),
        "statement": esc(meta["statement"]),
        "lede": esc(meta["lede"]),
        "intro_photo": figure(meta["intro_photo"], cls="pic--framed intro__photo", indent="      "),
        "current_slug": esc(current["slug"]),
        "current_href": f'projects/{esc(current["slug"])}.html',
        "current_year": esc(current["year"]),
        "current_name": esc(current["name"]),
        "current_summary": inline(current["summary"]),
        "section_about": esc(meta["sections"]["about"]),
        "section_projects": esc(meta["sections"]["projects"]),
        "section_igem": esc(meta["sections"]["igem"]),
        "section_sponsors": esc(meta["sections"]["sponsors"]),
        "about_prose": about_prose,
        "project_index": project_index_rows(past),
        "sponsors": sponsor_grid_items(sponsors),
        "igem_quote": esc(meta["igem"]["quote"]),
        "igem_quote_source": esc(meta["igem"]["quote_source"]),
        "projects_text": inline(meta["projects_text"]),
        "sponsors_text": inline(meta["sponsors_text"]),
        "news_heading": esc(news_meta["home_heading"]),
        "news": news_rows(news[: news_meta.get("home_count", 1)], news_meta["types"], empty=news_meta.get("empty", "")),
        "igem_link_href": esc(meta["igem"]["link"]["href"]),
        "igem_link_label": esc(meta["igem"]["link"]["label"]),
    })

    page = base_page(
        site,
        preview="home",
        title=meta["title"],
        description=meta["description"],
        base="",
        body_class="",
        content=content,
        nav_current=None,
    )
    gloss_stop()
    (out_dir / "home.html").write_text(page, encoding="utf-8")


def render_about(site, out_dir):
    """about.html: the long page (2026-11-18). Who we are, what we do, the lab,
    the university, and the way to the team page. DESIGN.md §12f."""
    gloss_start("")
    meta, body = front_matter((CONTENT / "about.md").read_text(encoding="utf-8"))
    _, sections = markdown_sections(body, {})
    who_prose = "\n".join("          " + line for line in sections[0]["html"]) if sections else ""
    numbers = {"programme_count": len(meta["programmes"]), "what_count": len(meta["what"])}
    lab_photos = meta["lab"]["photos"]
    values = {
        **page_values(meta),
        **tabs_for(meta, ["who", "what", "lab", "campus", "people"], numbers),
        **{f"section_{k}": esc(v) for k, v in meta["sections"].items()},
        "who_prose": who_prose,
        "photo": figure(meta["photo"], cls="pic--framed team-photo"),
        "programmes": "\n".join(f"            <li>{esc(p)}</li>" for p in meta["programmes"]),
        "what": what_items(meta["what"], indent="        "),
        "lab_text": inline(meta["lab"]["text"]),
        "lab_photos": "\n".join([
            figure(lab_photos[0], cls="pic--framed collage__main"),
            figure(lab_photos[1], cls="pic--framed pic--quiet collage__side"),
            figure(lab_photos[2], cls="pic--framed pic--quiet collage__side"),
        ]),
        "campus_text": inline(meta["campus"]["text"]),
        "campus_link_href": esc(meta["campus"]["link"]["href"]),
        "campus_link_label": esc(meta["campus"]["link"]["label"]),
        "campus_photos": "\n".join(figure(ph, cls="pic--notch band__item") for ph in meta["campus"]["photos"]),
        "people_text": esc(meta["people"]["text"]),
        "people_href": esc(meta["people"]["link"]["href"]),
        "people_label": esc(meta["people"]["link"]["label"]),
    }
    content = fill((TEMPLATES / "about.html").read_text(encoding="utf-8"), values)
    gloss_stop()
    write_page(site, "about", meta, content, out_dir, nav_current="About")


def render_projects_page(site, projects, out_dir):
    """projects.html (2026-11-18): the quilt and the full list, newest first."""
    meta, _ = front_matter((CONTENT / "projects.md").read_text(encoding="utf-8"))
    ordered = sorted(projects, key=lambda p: -p["year"])
    values = {
        **page_values(meta),
        **tabs_for(meta, ["all"], project_numbers(projects)),
        "section_all": esc(meta["sections"]["all"]),
        "quilt": quilt_tiles(projects),
        "projects": project_rows(ordered),
    }
    content = fill((TEMPLATES / "projects.html").read_text(encoding="utf-8"), values)
    write_page(site, "projects", meta, content, out_dir, nav_current="Projects")


def facts_html(project):
    rows = [("Year", f'iGEM {project["year"]}')]
    medal = project.get("medal")
    awards = [str(a) for a in (project.get("awards") or [])]
    results = []
    if medal:
        results.append(f"{medal} medal" if not str(medal).startswith("[") else str(medal))
    results += awards
    if results:
        rows.append(("Result", results))
    if project.get("members"):
        rows.append(("Team", str(project["members"])))
    if project.get("organism"):
        rows.append(("Organism", str(project["organism"])))
    if project.get("field"):
        rows.append(("Field", str(project["field"])))
    out = []
    for term, value in rows:
        values = value if isinstance(value, list) else [value]
        lines = "".join(
            f'<span class="{"line gap" if str(v).startswith("[") else "line"}">{inline(v)}</span>'
            for v in values
        )
        ic = icon(FACT_ICONS[term]) if term in FACT_ICONS else ""
        out.append(f'          <div><dt class="label">{ic}<span>{esc(term)}</span></dt><dd>{lines}</dd></div>')
    return "\n".join(out)


OUTREACH_PIXELS = {"school": "school", "girls-day": "girls-day", "science-day": "science-day", "study-day": "study-day"}


def outreach_section(events, number, flyer=None):
    """The outreach log on a project page (DESIGN.md §12c): one row per event,
    date, pixel picture, title, place, text and an optional framed photo."""
    rows = []
    for e in events:
        def val(key, cls):
            v = str(e.get(key) or "")
            return f'<span class="{cls}{" gap" if v.startswith("[") else ""}">{esc(v)}</span>' if v else ""
        photo = figure(e["photo"], cls="pic--framed pic--quiet log__photo", base="../", indent="          ") \
            if e.get("photo") else ""
        rows.append(
            f'        <li class="log__row">\n'
            f'          {val("date", "log__date")}\n'
            f'          {pixel_art(OUTREACH_PIXELS.get(e["type"], "school"))}\n'
            f'          <div class="log__body"><h3>{esc(e["title"])}</h3>{val("place", "log__place")}'
            f'{val("text", "log__text")}</div>\n'
            + (photo + "\n" if photo else "")
            + '        </li>'
        )
    flyer_html = ""
    if flyer:
        flyer_html = (
            f'      <p class="more"><a class="go" href="../assets/{esc(flyer["file"])}">{esc(flyer["label"])} '
            f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-down"/></svg></a> '
            f'<span class="label">{esc(flyer["note"])}</span></p>\n'
        )
    count = len(events)
    return (
        f'  <section class="section" id="outreach" aria-labelledby="outreach-title">\n'
        + register_tab(number, "Outreach", f'{count} event{"s" if count != 1 else ""}') + "\n"
        f'    <div class="wrap">\n'
        f'      <h2 id="outreach-title">Out and about</h2>\n'
        f'      <ol class="log">\n' + "\n".join(rows) + '\n      </ol>\n'
        + flyer_html +
        f'    </div>\n  </section>'
    )


def game_section(game, number):
    """The "Play" section of a project page (DESIGN.md §14). Title, how-to and
    controls come from data/projects.yml; the code is assets/games/<id>.js."""
    gid = esc(game["id"])
    return f"""  <section class="section" id="play" aria-labelledby="game-title">
{register_tab(number, "Play", "best score of this visit only")}
    <div class="wrap grid">
      <div class="col-main prose">
        <h2 id="game-title">{esc(game["title"])}</h2>
        <p id="game-how">{inline(game["how"])}</p>
        <p class="label">Controls: {esc(game["controls"])}</p>
      </div>
      <div class="col-main">
        <div class="gamebox pic pic--framed" data-game="{gid}">
          <div class="gamebox__hud"><span class="label">Score <b data-score>0</b></span><span class="label">Best this visit <b data-best>0</b></span></div>
          <div class="pic__frame gamebox__stage">
            <canvas tabindex="0" role="img" aria-label="Game: {esc(game["title"])}" aria-describedby="game-how"></canvas>
            <div class="gamebox__overlay">
              <p class="gamebox__msg">Starts only when you press Play. No sound.</p>
              <button class="gamebox__start" type="button">Play</button>
            </div>
          </div>
          <p class="sr-only" data-live aria-live="polite"></p>
          <noscript><p class="gap">The game needs JavaScript.</p></noscript>
        </div>
      </div>
    </div>
    <script src="../assets/games/engine.js" defer></script>
    <script src="../assets/games/{gid}.js" defer></script>
  </section>"""


def line_figure(slug, caption="Illustration, not measured data."):
    """The line figure of a project (DESIGN.md §9c), or "" if there is none.

    The SVG is inlined, not referenced, so it inherits the page's theme class:
    --accent is the project's own tone on a project page.
    """
    path = TEMPLATES / "figures" / f"{slug}.svg"
    if not path.exists():
        return ""
    svg = re.sub(r"<!--.*?-->\s*", "", path.read_text(encoding="utf-8"), flags=re.S).strip()
    body = "\n".join("          " + line for line in svg.splitlines())
    return (f'        <figure class="fig-block">\n{body}\n'
            f'          <figcaption class="label">{esc(caption)}</figcaption>\n'
            f'        </figure>')


def render_project(site, project, previous, following, partials, out_dir):
    gloss_start("../")
    path = CONTENT / "projects" / f"{project['slug']}.md"
    meta, body = front_matter(path.read_text(encoding="utf-8"))
    note, sections = markdown_sections(body, partials)

    blocks = []
    if note:
        blocks.append(
            '  <section class="section note" aria-label="About this page">\n'
            '    <div class="wrap grid">\n'
            '      <div class="col-main prose note__body">\n'
            + "\n".join("        " + line for line in note)
            + "\n      </div>\n    </div>\n  </section>"
        )
    # Every numbered section of the page, in order: (anchor, label, builder).
    # Outreach goes before "Next" when the project has events; the game comes
    # last. Numbers, register tabs and "On this page" all follow this list.
    def md_block(section, anchor):
        def build(number):
            ident = f"{anchor}-title"
            # The approach section opens with its line figure (DESIGN.md §9c),
            # if templates/figures/<slug>.svg exists.
            head = [f'        <h2 id="{ident}">{esc(section["heading"])}</h2>']
            if section["label"] == "Approach":
                head.append(line_figure(project["slug"]))
            return (
                f'  <section class="section" id="{anchor}" aria-labelledby="{ident}">\n'
                + register_tab(number, section["label"]) + "\n"
                f'    <div class="wrap grid">\n'
                f'      <div class="col-main prose">\n'
                + "\n".join(h for h in head if h) + "\n"
                + "\n".join("        " + line for line in section["html"])
                + "\n      </div>\n    </div>\n  </section>"
            )
        return build

    entries = [(f"s{i + 1}", sec["label"], md_block(sec, f"s{i + 1}")) for i, sec in enumerate(sections)]
    events = [e for e in read_yaml(DATA / "outreach.yml") if e["project"] == project["slug"]]
    if events:
        at = next((i for i, sec in enumerate(sections) if sec["label"] == "Next"), len(entries))
        entries.insert(at, ("outreach", "Outreach",
                            lambda n: outreach_section(events, n, project.get("flyer"))))
    if project.get("game"):
        entries.append(("play", "Play", lambda n: game_section(project["game"], n)))
    blocks += [build(n) for n, (_, _, build) in enumerate(entries, start=1)]
    extra = 0   # numbering is taken from `entries`

    links = []
    if project.get("wiki"):
        links.append(
            f'          <li><a class="go" href="{esc(project["wiki"])}">iGEM wiki {esc(project["year"])} '
            f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-up-right"/></svg></a></li>'
        )
    if project.get("archive"):
        archive = str(project["archive"])
        href = archive if archive.startswith("http") else "../../../../" + archive
        label = "Archived copy" if archive.startswith("http") else "Local archive of the wiki"
        icon = "i-arrow-up-right"
        links.append(
            f'          <li><a class="go" href="{esc(href)}">{label} '
            f'<svg class="icon" aria-hidden="true"><use href="#{icon}"/></svg></a></li>'
        )
    if not links:
        links.append('          <li><span class="gap">[iGEM wiki: follows when the season starts]</span></li>')

    sources = "\n".join(
        (
            f'          <li><a href="{esc(s["url"])}">{inline(s["label"])}</a></li>'
            if s.get("url")
            else f'          <li>{inline(s["label"])}</li>'
        )
        for s in project["sources"]
    )

    pager = []
    if previous:
        pager.append(
            f'      <a class="go pager__prev" href="{esc(previous["slug"])}.html">'
            f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-left"/></svg>'
            f'<span><span class="label">{esc(previous["year"])}</span>'
            f'{esc(previous.get("short") or previous["name"])}</span></a>'
        )
    if following:
        pager.append(
            f'      <a class="go pager__next" href="{esc(following["slug"])}.html">'
            f'<span><span class="label">{esc(following["year"])}</span>'
            f'{esc(following.get("short") or following["name"])}</span>'
            f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>'
        )

    logo = project["logo"]
    label = "Current project, iGEM {}".format(project["year"]) if project.get("current") \
        else "iGEM {}".format(project["year"])
    content = fill((TEMPLATES / "project.html").read_text(encoding="utf-8"), {
        "name": esc(project["name"]),
        "header_label": esc(label),
        "logo_file": esc(logo["file"]),
        "logo_alt": esc(logo["alt"]),
        "logo_width": esc(logo["width"]),
        "logo_height": esc(logo["height"]),
        "statement": esc(project["statement"]),
        "facts": facts_html(project),
        "sections": "\n\n".join(blocks),
        "links": "\n".join(links),
        "sources": sources,
        "pager": "\n".join(pager),
        "toc": "\n".join(
            f'        <li><a href="#{anchor}"><span class="toc__num">{n:02d}</span>{esc(name)}</a></li>'
            for n, (anchor, name) in enumerate(
                [(a, label) for a, label, _ in entries]
                + [("documentation", "Documentation"), ("sources", "Sources")],
                start=1)
        ),
        "tab_docs": register_tab(len(entries) + 1, "Documentation",
                                 "iGEM wiki" + (" and archive" if project.get("archive") else "") if project.get("wiki") else ""),
        "tab_sources": register_tab(len(entries) + 2, "Sources",
                                    f'{len(project["sources"])} source' + ("s" if len(project["sources"]) != 1 else "")),
    })

    page = base_page(
        site,
        preview=f"project-{project['slug']}",
        title=f'{project["name"]} – SynBioTeam Stuttgart',
        description=f'{project["name"]}, iGEM {project["year"]}: {project["summary"]}',
        base="../",
        body_class=f'theme-{project["slug"]}',
        content=content,
        nav_current="Projects",
    )
    gloss_stop()
    (out_dir / f'{project["slug"]}.html').write_text(page, encoding="utf-8")


def render_index(projects, out_dir):
    rows = "\n".join(
        f'      <li><a href="projects/{esc(p["slug"])}.html"><span class="label">{esc(p["year"])}</span> {esc(p["name"])}</a> '
        f'<a href="projects/{esc(p["slug"])}.html?theme=dark">dark</a></li>'
        for p in projects
    )
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>SynBioTeam mockups</title>
  <link rel="stylesheet" href="mockup.css">
</head>
<body>
<main id="main" class="wrap section">
  <h1 class="statement">SynBioTeam mockups</h1>
  <p class="label">Generated by tools/render.py. Open each page to check hover, mobile widths and dark mode.</p>

  <h2>Homepage</h2>
  <ul class="linklist">
    <li><a href="home.html">home.html</a> <a href="home.html?theme=dark">dark</a></li>
    <li><a href="about.html">about.html</a> <a href="about.html?theme=dark">dark</a></li>
    <li><a href="projects.html">projects.html</a> <a href="projects.html?theme=dark">dark</a></li>
  </ul>

  <h2>More pages</h2>
  <ul class="linklist">
    <li><a href="igem.html">igem.html</a> <a href="igem.html?theme=dark">dark</a></li>
    <li><a href="sponsor.html">sponsor.html</a> <a href="sponsor.html?theme=dark">dark</a></li>
    <li><a href="news.html">news.html</a> <a href="news.html?theme=dark">dark</a></li>
    <li><a href="404.html">404.html</a></li>
    <li><a href="glossary.html">glossary.html</a> <a href="glossary.html?theme=dark">dark</a></li>
    <li><a href="impressum.html">impressum.html</a> <a href="privacy.html">privacy.html</a></li>
  </ul>

  <h2>Team (under About), Join and Contact</h2>
  <ul class="linklist">
    <li><a href="team.html">team.html</a> <a href="team.html?theme=dark">dark</a></li>
    <li><a href="join.html">join.html</a> <a href="join.html?theme=dark">dark</a></li>
    <li><a href="contact.html">contact.html</a> <a href="contact.html?theme=dark">dark</a></li>
  </ul>

  <h2>Project pages</h2>
  <ul class="linklist">
{rows}
  </ul>
</main>
</body>
</html>
"""
    (out_dir / "index.html").write_text(page, encoding="utf-8")


# --------------------------------------------------------------------------

def form_html(fields, button, indent="        "):
    """A mockup form (DESIGN.md §12, Form). Not connected: the submit button is
    disabled for sending and the form says so. Labels above fields, no
    placeholder text standing in for labels."""
    rows = []
    for f in fields:
        fid = esc(f["id"])
        req = " required" if f.get("required") else ""
        mark = '' if f.get("required") else ' <span class="field__opt">optional</span>'
        hint = f'<span class="field__hint" id="{fid}-hint">{esc(f["hint"])}</span>' if f.get("hint") else ""
        described = f' aria-describedby="{fid}-hint"' if f.get("hint") else ""
        auto = f' autocomplete="{esc(f["autocomplete"])}"' if f.get("autocomplete") else ""
        if f["type"] == "textarea":
            control = f'<textarea id="{fid}" name="{fid}" rows="6"{req}{described}></textarea>'
        elif f["type"] == "file":
            control = (f'<input id="{fid}" name="{fid}" type="file" '
                       f'accept=".pdf,.doc,.docx,.txt,.jpg,.jpeg,.png"{described}>')
        else:
            control = f'<input id="{fid}" name="{fid}" type="{esc(f["type"])}"{auto}{req}{described}>'
        wide = " field--wide" if f["type"] in ("textarea", "file") else ""
        rows.append(f'{indent}  <div class="field{wide}"><label for="{fid}">{esc(f["label"])}{mark}</label>{control}{hint}</div>')
    return (
        f'{indent}<form class="form" action="#" method="post" onsubmit="return false">\n'
        + "\n".join(rows) + "\n"
        f'{indent}  <div class="form__actions"><button class="button" type="submit">{esc(button)}</button>'
        f'<span class="gap">[Mockup: sending is not connected yet]</span></div>\n'
        f'{indent}</form>'
    )


def render_form_page(site, name, out_dir):
    """Join and Contact: the same frame, different blocks (templates/<name>.html)."""
    meta, _ = front_matter((CONTENT / f"{name}.md").read_text(encoding="utf-8"))
    values = {
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta["eyebrow"]),
        "statement": esc(meta["statement"]),
        "lede": esc(meta["lede"]),
        "photo": figure(meta["photo"], cls="pic--framed intro__photo", indent="      "),
        "email": esc(site["email"]),
    }
    numbers = {}
    if name == "join":
        w, st, ap = meta["with_us"], meta["steps"], meta["apply"]
        numbers["what_count"] = len(w["what"])
        numbers["faq_count"] = len(meta["faq"]["items"])
        values.update({
            "with_us_heading": esc(w["heading"]),
            "with_us_text": inline(w["text"]),
            "what": what_items(w["what"], indent="        "),
            "steps_heading": esc(st["heading"]),
            "steps": "\n".join(
                f'        <li class="climb__step"><span class="climb__num">{n + 1:02d}</span>'
                f'<strong>{esc(i["term"])}</strong>'
                f'<span{" class=\"gap\"" if str(i["text"]).startswith("[") else ""}>{inline(i["text"])}</span></li>'
                for n, i in enumerate(st["items"])),
            "faq_heading": esc(meta["faq"]["heading"]),
            "faq": "\n".join(
                f'        <details class="faq__item"><summary>{esc(i["q"])}</summary>'
                f'<div class="faq__answer"><p{" class=\"gap\"" if str(i["a"]).startswith("[") else ""}>'
                f'{inline(i["a"])}</p></div></details>'
                for i in meta["faq"]["items"]),
            "apply_heading": esc(ap["heading"]),
            "apply_intro": inline(ap["intro"]),
            "privacy": inline(ap["privacy"]),
            "note": esc(ap["note"]),
            "form": form_html(ap["fields"], ap["button"]),
        })
        order = ["with_us", "steps", "faq", "apply"]
    else:
        ro, ms = meta["routes"], meta["message"]
        routes = []
        for i in ro["items"]:
            link = i["link"]
            go = (f'<a class="go" href="{esc(link["href"])}">{esc(link["label"])} '
                  f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>')
            if link.get("gap"):
                go += f' <span class="gap">{esc(link["gap"])}</span>'
            routes.append(
                f'        <li class="route"><p class="label">{esc(i["kicker"])}</p>'
                f'<h3>{esc(i["term"])}</h3><p>{inline(i["text"])}</p><p class="route__go">{go}</p></li>')
        values.update({
            "routes_heading": esc(ro["heading"]),
            "routes": "\n".join(routes),
            "message_heading": esc(ms["heading"]),
            "privacy": inline(ms["privacy"]),
            "form": form_html(ms["fields"], ms["button"]),
            "address": "<br>".join(esc(x) for x in [site["legal_name"], site["institute"]] + list(site["address"])),
            "socials": "\n".join(
                f'            <li><a href="{esc(x["href"])}"><svg class="icon" aria-hidden="true">'
                f'<use href="#i-{esc(x["icon"])}"/></svg>{esc(x["label"])}</a></li>' for x in site["socials"]),
        })
        order = ["routes", "message"]
    for n, key in enumerate(order, start=1):
        tab = meta["tabs"][key]
        values[f"tab_{key}"] = register_tab(n, tab["name"], tab.get("meta", "").format(**numbers))
    content = fill((TEMPLATES / f"{name}.html").read_text(encoding="utf-8"), values)
    page = base_page(site, title=meta["title"], description=meta["description"], base="",
                     body_class="", content=content, nav_current=name.capitalize(), preview=name)
    (out_dir / f"{name}.html").write_text(page, encoding="utf-8")


FRAME_VARIANTS = "abcde"
STAIR_CORNERS = ("tl", "bl", "br")


def member_figure(member, index):
    """Portrait in one of five frames (DESIGN.md §12b). The variant follows the
    position: (2*i + 1) mod 5 never repeats for a neighbour on the left or above
    in a grid of four."""
    variant = FRAME_VARIANTS[(2 * index + 1) % 5]
    corner = f" frame--{STAIR_CORNERS[index % 3]}" if variant == "b" else ""
    if member.get("photo") and member.get("consent"):
        inner = picture(member["photo"], f'Portrait of {member["name"]}', 800, 1000,
                        sizes="(min-width: 1024px) 25vw, 50vw")
    else:
        inner = f'<span class="frame__placeholder">{pixel_art("person", cell=10)}</span>'
    return f'<div class="frame frame--{variant}{corner}"><div class="frame__inner">{inner}</div></div>'


def render_team(site, out_dir):
    meta, _ = front_matter((CONTENT / "team.md").read_text(encoding="utf-8"))
    data = read_yaml(DATA / "team.yml")
    areas, members = data["areas"], data["members"]

    cards = []
    for i, m in enumerate(members):
        items = "".join(
            f'<li>{icon(areas[a]["icon"])}<span>{esc(areas[a]["name"])}</span></li>' for a in m["areas"])
        cards.append(
            f'        <li class="member">{member_figure(m, i)}'
            f'<h3>{esc(m["name"])}</h3><p class="member__prog">{esc(m["programme"])}</p>'
            f'<ul class="member__areas" aria-label="Areas">{items}</ul></li>'
        )

    head = "".join(
        f'<th scope="col">{icon(a["icon"])}<span>{esc(a["name"])}</span></th>' for a in areas.values())
    body = []
    for m in members:
        cells = "".join(
            '<td><span class="cell cell--on"><span class="sr-only">yes</span></span></td>' if key in m["areas"]
            else '<td><span class="cell"><span class="sr-only">no</span></span></td>'
            for key in areas)
        body.append(f'          <tr><th scope="row">{esc(m["name"])}</th>{cells}</tr>')
    counts = "".join(
        f'<td>{sum(1 for m in members if key in m["areas"])}</td>' for key in areas)
    body.append(f'          <tr class="matrix__total"><th scope="row">People</th>{counts}</tr>')

    advisors = "\n".join(
        f'        <li class="advisor">{pixel_art("person", cell=4)}'
        f'<span><strong class="gap">{esc(a["name"])}</strong><span class="gap">{esc(a["role"])}</span></span></li>'
        for a in data.get("advisors", []))

    numbers = {"member_count": len(members), "area_count": len(areas)}
    values = {
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta["eyebrow"]),
        "statement": esc(meta["statement"]),
        "lede": esc(meta["lede"]),
        "note": esc(meta["note"]),
        "photo": figure(meta["photo"], cls="pic--framed intro__photo", indent="      "),
        "members_heading": esc(meta["members"]["heading"]),
        "members_text": inline(meta["members"]["text"]),
        "members": "\n".join(cards),
        "areas_heading": esc(meta["areas"]["heading"]),
        "areas_caption": esc(meta["areas"]["caption"]),
        "matrix_head": head,
        "matrix_body": "\n".join(body),
        "advisors_heading": esc(meta["advisors"]["heading"]),
        "advisors_text": esc(meta["advisors"]["text"]),
        "advisors": advisors,
    }
    for n, key in enumerate(["members", "areas", "advisors"], start=1):
        tab = meta["tabs"][key]
        values[f"tab_{key}"] = register_tab(n, tab["name"], tab.get("meta", "").format(**numbers))
    content = fill((TEMPLATES / "team.html").read_text(encoding="utf-8"), values)
    page = base_page(site, title=meta["title"], description=meta["description"], base="",
                     body_class="", content=content, nav_current="About", preview="team")
    (out_dir / "team.html").write_text(page, encoding="utf-8")


def page_values(meta):
    """Fields every simple page shares: eyebrow, statement, lede."""
    return {
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta.get("eyebrow", [])),
        "statement": esc(meta.get("statement", "")),
        "lede": esc(meta.get("lede", "")),
    }


def tabs_for(meta, order, numbers):
    return {
        f"tab_{key}": register_tab(n, meta["tabs"][key]["name"], meta["tabs"][key].get("meta", "").format(**numbers))
        for n, key in enumerate(order, start=1)
    }


def write_page(site, name, meta, content, out_dir, *, base="", nav_current=None, body_class=""):
    page = base_page(site, title=meta["title"], description=meta["description"], base=base,
                     body_class=body_class, content=content, nav_current=nav_current,
                     preview="news" if name.startswith("news/") else name)
    (out_dir / f"{name}.html").write_text(page, encoding="utf-8")


def render_igem(site, projects, out_dir):
    gloss_start("")
    meta, _ = front_matter((CONTENT / "igem.md").read_text(encoding="utf-8"))
    home, _ = front_matter((CONTENT / "home.md").read_text(encoding="utf-8"))
    steps = "\n".join(
        f'        <li class="climb__step">{pixel_art(st["pixel"]) if st.get("pixel") else ""}'
        f'<span class="climb__num">{i + 1:02d}</span>'
        f'<strong>{esc(st["term"])}</strong><span>{glossify(inline(st["text"]))}</span></li>'
        for i, st in enumerate(home["igem"]["steps"]))
    villages = "\n".join(
        f'        <li><strong>{esc(v["name"])}</strong><span>{esc(v["text"])}</span></li>' for v in meta["villages"])
    years = [p["year"] for p in projects]
    numbers = {"village_count": len(meta["villages"]), "project_count": len(projects),
               "first_year": min(years), "last_year": max(years)}
    values = {**page_values(meta), **tabs_for(meta, ["steps", "villages", "years"], numbers),
              "quote": esc(meta["quote"]), "quote_source": esc(meta["quote_source"]),
              "link_href": esc(meta["link"]["href"]), "link_label": esc(meta["link"]["label"]),
              "steps_heading": esc(home["igem"]["steps_title"]), "steps": steps,
              "villages_heading": esc(meta["villages_heading"]), "villages_text": esc(meta["villages_text"]),
              "villages_href": esc(meta["villages_link"]["href"]), "villages_label": esc(meta["villages_link"]["label"]),
              "villages": villages,
              "years_heading": esc(meta["years_heading"]), "years_note": esc(home["igem"]["years_note"]),
              "years": igem_year_columns(projects)}
    content = fill((TEMPLATES / "igem.html").read_text(encoding="utf-8"), values)
    gloss_stop()
    write_page(site, "igem", meta, content, out_dir, nav_current="iGEM")


def render_sponsor(site, sponsors, out_dir):
    meta, _ = front_matter((CONTENT / "sponsor.md").read_text(encoding="utf-8"))
    offer = "\n".join(
        f'        <li class="route"><h3>{esc(i["term"])}</h3>'
        f'<p{" class=\"gap\"" if str(i["text"]).startswith("[") else ""}>{esc(i["text"])}</p></li>'
        for i in meta["offer"]["items"])
    f = meta["form"]
    press = meta["press"]
    values = {**page_values(meta),
              **tabs_for(meta, ["offer", "current", "press", "form"],
                         {"sponsor_count": len(sponsors), "press_count": len(press["items"])}),
              "press_heading": esc(press["heading"]), "press_text": inline(press["text"]),
              "press": "\n".join(
                  f'        <li><a class="go" href="assets/{esc(i["file"])}" download>{esc(i["label"])} '
                  f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-down"/></svg></a>'
                  f'<span class="label">{esc(i["note"])}</span></li>'
                  for i in press["items"]),
              "photo": figure(meta["photo"], cls="pic--framed intro__photo", indent="      "),
              "offer_heading": esc(meta["offer"]["heading"]), "offer": offer,
              "current_heading": esc(meta["current_heading"]), "sponsors": sponsor_grid_items(sponsors),
              "form_heading": esc(f["heading"]), "form_intro": inline(f["intro"]), "privacy": inline(f["privacy"]),
              "form": form_html(f["fields"], f["button"]), "email": esc(site["email"])}
    content = fill((TEMPLATES / "sponsor.html").read_text(encoding="utf-8"), values)
    write_page(site, "sponsor", meta, content, out_dir)


def load_news(projects):
    """content/news/*.md: issues in file order (01, 02, …), returned newest first.
    Files starting with "_" (the template, _template.md) are never published."""
    names = {p["slug"]: p["name"] for p in projects}
    items = []
    paths = [p for p in sorted((CONTENT / "news").glob("*.md")) if not p.name.startswith("_")]
    for number, path in enumerate(paths, start=1):
        meta, body = front_matter(path.read_text(encoding="utf-8"))
        items.append({**meta, "slug": path.stem, "issue": number, "body": body,
                      "project_name": names.get(meta.get("project"), "")})
    return list(reversed(items))


def news_rows(items, types, base="", indent="        ", empty=""):
    if not items and empty:                      # no issue yet: one quiet line instead of an empty list
        return (f'{indent}<li class="log__row news-row"><div class="log__body">'
                f'<span class="log__text">{esc(empty)}</span></div></li>')
    rows = []
    for n in items:
        date, title, summary = str(n.get("date", "")), str(n["title"]), str(n.get("summary", ""))
        gap = lambda v: " gap" if v.startswith("[") else ""
        rows.append(
            f'{indent}<li class="log__row news-row news-row--{esc(n["type"])}">'
            f'<span class="log__date{gap(date)}">{esc(date)}</span>'
            f'<div class="log__body"><p class="news-kicker label">'
            f'<span class="news-kicker__type">{esc(types.get(n["type"], n["type"]))}</span>'
            f'<span>Issue {n["issue"]:02d}</span>'
            f'<span class="news-kicker__for">{esc(n.get("audience", ""))}</span></p>'
            f'<h3><a href="{base}news/{esc(n["slug"])}.html"{" class=\"gap\"" if title.startswith("[") else ""}>{esc(title)}</a></h3>'
            f'<span class="log__place">{esc(n["project_name"])}</span>'
            f'<span class="log__text{gap(summary)}">{esc(summary)}</span></div></li>')
    return "\n".join(rows)


def render_news(site, projects, out_dir):
    """News from the lab (DESIGN.md §12d): a list page and one page per issue,
    with a newsletter masthead, an "In short" box, an optional line figure and
    glossary links in the text."""
    meta, _ = front_matter((CONTENT / "news.md").read_text(encoding="utf-8"))
    types = meta["types"]
    items = load_news(projects)
    content = fill((TEMPLATES / "news.html").read_text(encoding="utf-8"),
                   {**page_values(meta), "items": news_rows(items, types, empty=meta.get("empty", ""))})
    write_page(site, "news", meta, content, out_dir, nav_current="News")
    (out_dir / "news").mkdir(exist_ok=True)
    ordered = sorted(items, key=lambda n: n["issue"])
    for idx, n in enumerate(ordered):
        gloss_start("../")
        _, sections = markdown_sections(n["body"], {})
        body = "\n".join(
            f'      <section class="news-part"><p class="label">{esc(sec["label"])}</p><h2>{esc(sec["heading"])}</h2>\n'
            + "\n".join("        " + line for line in sec["html"]) + "\n      </section>"
            for sec in sections)
        gloss_stop()
        short = "".join(
            f'<li{" class=\"gap\"" if str(x).startswith("[") else ""}>{esc(x)}</li>' for x in n.get("in_short", []))
        figure_html = ""
        if n.get("figure"):
            svg = (TEMPLATES / "figures" / f'{n["figure"]}.svg').read_text(encoding="utf-8")
            svg = re.sub(r"<!--.*?-->\s*", "", svg, flags=re.S)
            figure_html = (f'      <figure class="news-figure">{svg}'
                           f'<figcaption class="label">{esc(n.get("figure_caption", ""))}</figcaption></figure>')
        photo_html = figure(n["photo"], cls="pic--framed pic--quiet news-photo", base="../", indent="      ") \
            if n.get("photo") else ""
        prev_n = ordered[idx - 1] if idx > 0 else None
        next_n = ordered[idx + 1] if idx + 1 < len(ordered) else None
        pager = ""
        if prev_n:
            pager += (f'<a class="go news-pager__prev" href="{esc(prev_n["slug"])}.html"><svg class="icon" aria-hidden="true"><use href="#i-arrow-left"/></svg>'
                      f'Issue {prev_n["issue"]:02d}</a>')
        if next_n:
            pager += (f'<a class="go news-pager__next" href="{esc(next_n["slug"])}.html">Issue {next_n["issue"]:02d}'
                      f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-right"/></svg></a>')
        date = str(n.get("date", ""))
        values = {
            "issue": f'{n["issue"]:02d}', "type": esc(types.get(n["type"], n["type"])), "type_key": esc(n["type"]),
            "audience": esc(n.get("audience", "")),
            "title": esc(n["title"]), "title_cls": "gap" if str(n["title"]).startswith("[") else "",
            "date": esc(date), "date_cls": "gap" if date.startswith("[") else "",
            "project": esc(n.get("project", "")), "project_name": esc(n["project_name"]),
            "summary": esc(n.get("summary", "")), "summary_cls": "gap" if str(n.get("summary", "")).startswith("[") else "",
            "in_short": short, "figure": figure_html, "photo": photo_html, "body": body, "pager": pager,
        }
        content = fill((TEMPLATES / "news-item.html").read_text(encoding="utf-8"), values)
        item_meta = {"title": f'{n["title"]} – News from the lab', "description": str(n.get("summary", ""))}
        write_page(site, f'news/{n["slug"]}', item_meta, content, out_dir, base="../", nav_current="News")
    return items


def render_404(site, out_dir):
    """404: the pixel ring with one cell fallen out of it (DESIGN.md §12d)."""
    meta, _ = front_matter((CONTENT / "404.md").read_text(encoding="utf-8"))
    rows = [l for l in (TEMPLATES / "watermark.txt").read_text(encoding="utf-8").splitlines()
            if l and not l.startswith(";")]
    size = 12
    cells = [(r, c, ch) for r, line in enumerate(rows) for c, ch in enumerate(line) if ch in "#o"]
    gone = (24, 10)            # one cell of the bottom edge
    rects = "".join(
        f'<rect class="{"piece" if ch == "o" else "ring"}" x="{c * size}" y="{r * size}" width="{size}" height="{size}"/>'
        for r, c, ch in cells if (r, c) != gone)
    fallen = f'<rect class="fallen" x="{(gone[1] + 3) * size}" y="{(gone[0] + 4) * size}" width="{size}" height="{size}"/>'
    w, h = len(rows[0]) * size, (len(rows) + 6) * size
    ring = (f'<svg class="ring404" viewBox="0 0 {w} {h}" aria-hidden="true" focusable="false">'
            f'{rects}{fallen}</svg>')
    links = "\n".join(
        f'          <li><a class="go" href="{esc(l["href"])}">{esc(l["label"])} '
        f'<svg class="icon" aria-hidden="true"><use href="#i-arrow-right"/></svg></a></li>' for l in meta["links"])
    content = fill((TEMPLATES / "404.html").read_text(encoding="utf-8"),
                   {**page_values(meta), "links": links, "ring": ring})
    write_page(site, "404", meta, content, out_dir)


def write_previews(site, projects):
    """Link preview images (Open Graph, 1200x630) for every page, written to
    assets/previews/ (DESIGN.md §13b). Optional: runs only with --previews and
    needs Google Chrome (path from $CHROME or the macOS default). Each card is
    a small HTML page using the site's own CSS, photographed headless."""
    import os, shutil, subprocess, tempfile
    chrome = os.environ.get("CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not os.path.exists(chrome) and not shutil.which(chrome):
        print("previews: skipped, Chrome not found (set $CHROME)")
        return
    out = ROOT / "assets" / "previews"
    out.mkdir(parents=True, exist_ok=True)
    jobs = []
    for name, md in (("home", "home"), ("about", "about"), ("projects", "projects"), ("team", "team"), ("join", "join"), ("contact", "contact"),
                     ("igem", "igem"), ("sponsor", "sponsor"), ("news", "news"), ("404", "404")):
        meta, _ = front_matter((CONTENT / f"{md}.md").read_text(encoding="utf-8"))
        jobs.append((name, meta.get("statement", ""), "SynBioTeam, University of Stuttgart", None))
    for p in projects:
        jobs.append((f'project-{p["slug"]}', p["statement"], f'{p["name"]}, iGEM {p["year"]}', p["slug"]))
    root = ROOT.as_uri()
    ring = watermark_svg().replace('class="wm"', 'class="pv__ring"')
    with tempfile.TemporaryDirectory() as tmp:
        for name, title, kicker, slug in jobs:
            art = (f'<div class="pv__pattern"></div>' if slug else ring)
            html_doc = f"""<!doctype html><html><head><meta charset="utf-8">
<link rel="stylesheet" href="{root}/mockup.css"><link rel="stylesheet" href="{root}/assets/tokens.css">
<style>
html,body{{margin:0;width:1200px;height:630px;overflow:hidden;background:#F4F3EE;color:#131613}}
.pv{{position:relative;width:1200px;height:630px;box-sizing:border-box;padding:56px 64px;display:flex;flex-direction:column;justify-content:space-between}}
.pv__logo{{height:120px;width:auto;margin:-36px -26px;align-self:flex-start}}
.pv__kicker{{font-family:var(--f-mono);font-size:22px;color:#5A5F5A}}
.pv__title{{font-family:var(--f-sans);font-size:60px;line-height:1.05;font-weight:500;letter-spacing:-.02em;max-width:15ch;margin:12px 0 0}}
.pv__pattern{{position:absolute;right:0;top:0;bottom:0;width:430px;background:var(--p-ground) var(--pattern) 0 0/240px 240px repeat;clip-path:var(--tongue-island)}}
.pv__ring{{shape-rendering:crispEdges;position:absolute;right:-60px;top:50%;transform:translateY(-50%);width:440px;height:auto}}
.pv__ring rect{{fill:#E6E5DE}} .pv__ring rect.p{{fill:#9588FC}}
.pv__bar{{position:absolute;left:0;right:0;bottom:0;height:16px;background:#131613}}
</style></head><body class="{f'theme-{slug}' if slug else ''}"><div class="pv">
<img class="pv__logo" src="{root}/assets/SynBio_logo.svg" alt="">
<div><div class="pv__kicker">{esc(kicker)}</div><h1 class="pv__title">{esc(title)}</h1></div>
{art}<div class="pv__bar"></div></div></body></html>"""
            src = os.path.join(tmp, f"{name}.html")
            with open(src, "w", encoding="utf-8") as fh:
                fh.write(html_doc)
            subprocess.run([chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                            "--allow-file-access-from-files", f"--screenshot={out / (name + '.png')}",
                            "--window-size=1200,630", f"file://{src}"],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
    print(f"previews: {len(jobs)} in assets/previews/")


def render_glossary(site, out_dir):
    """glossary.html: every term, English and German side by side, A to Z."""
    meta, _ = front_matter((CONTENT / "glossary.md").read_text(encoding="utf-8"))
    terms = sorted(read_yaml(DATA / "glossary.yml"), key=lambda t: t["en"].lower())
    rows = "\n".join(
        f'        <li class="glossary__row" id="{esc(t["slug"])}">'
        f'<div class="glossary__col"><p class="label">English</p><h2>{esc(t["en"])}</h2><p>{esc(t["en_text"])}</p></div>'
        f'<div class="glossary__col" lang="de"><p class="label">Deutsch</p><h2>{esc(t["de"])}</h2><p>{esc(t["de_text"])}</p></div></li>'
        for t in terms)
    content = fill((TEMPLATES / "glossary.html").read_text(encoding="utf-8"),
                   {**page_values(meta), "rows": rows, "count": str(len(terms))})
    write_page(site, "glossary", meta, content, out_dir)


def render_legal(site, out_dir):
    """Legal notice and privacy policy (DESIGN.md §12d). Copied unchanged from
    the old site into content/legal/; plain sections, no register tabs."""
    for name, src in (("impressum", "impressum"), ("privacy", "privacy")):
        meta, body = front_matter((CONTENT / "legal" / f"{src}.md").read_text(encoding="utf-8"))
        _, sections = markdown_sections(body, {})
        blocks = "\n".join(
            f'    <section class="legal__section" aria-labelledby="l{i}"><h2 id="l{i}">{esc(sec["heading"])}</h2>\n'
            + "\n".join("      " + line for line in sec["html"]) + "\n    </section>"
            for i, sec in enumerate(sections, start=1))
        updated = f'<p class="label">{esc(meta["updated"])}</p>' if meta.get("updated") else ""
        content = fill((TEMPLATES / "legal.html").read_text(encoding="utf-8"),
                       {"statement": esc(meta["statement"]), "note": esc(meta.get("note", "")),
                        "updated": updated, "sections": blocks})
        write_page(site, name, meta, content, out_dir)


def main():
    site = read_yaml(DATA / "site.yml")
    projects = read_yaml(DATA / "projects.yml")
    sponsors = read_yaml(DATA / "sponsors.yml")

    partials = {
        path.stem: path.read_text(encoding="utf-8").rstrip()
        for path in sorted((CONTENT / "partials").glob("*.html"))
    }

    out_projects = ROOT / "projects"
    out_projects.mkdir(exist_ok=True)

    tiles = write_patterns(projects, ROOT / "assets" / "patterns")
    print(f"patterns: {len(tiles)} ({', '.join(tiles)})")

    write_tokens(projects, tiles, ROOT / "assets" / "tokens.css")
    print("tokens:   assets/tokens.css")

    if "--previews" in sys.argv:
        write_previews(site, projects)

    write_favicon(ROOT / "assets" / "favicon.svg")
    print("favicon:  assets/favicon.svg")

    render_home(site, projects, sponsors, ROOT)
    print("page:     home.html")

    for name in ("join", "contact"):
        render_form_page(site, name, ROOT)
        print(f"page:     {name}.html")

    render_team(site, ROOT)
    print("page:     team.html")

    render_about(site, ROOT)
    render_projects_page(site, projects, ROOT)
    print("page:     about.html, projects.html")

    render_igem(site, projects, ROOT)
    render_sponsor(site, sponsors, ROOT)
    render_news(site, projects, ROOT)
    render_404(site, ROOT)
    render_legal(site, ROOT)
    render_glossary(site, ROOT)
    print("page:     igem.html, sponsor.html, news.html (+ news/), 404.html")

    for index, project in enumerate(projects):
        previous = projects[index - 1] if index > 0 else None
        following = projects[index + 1] if index + 1 < len(projects) else None
        render_project(site, project, previous, following, partials, out_projects)
        print(f'page:     projects/{project["slug"]}.html')

    render_index(projects, ROOT)
    print("page:     index.html")

    old = ROOT / "brobiotics.html"
    if old.exists():
        old.unlink()
        print("removed:  brobiotics.html (now projects/brobiotics.html)")


if __name__ == "__main__":
    main()
