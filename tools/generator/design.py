"""The fused build's own design pieces (DESIGN.md): the project watermark marks, the
paper tongue's finer tear and rim, the project lettering, the theme classes added to
the one stylesheet, and the stylesheet's hashed name. Build B's render.py draws the
rest (pattern tiles, tokens, torn edges, favicon, footer ring, pixel art)."""

import re

from .common import ARCHIVES, ROOT, SITE, SRC, esc, r


# ---------------------------------------------------------------------------
# Watermark marks and the paper tongue (round 12 copies B, chosen in round 13,
# FUSION §16; DESIGN §2c, §11.7)
# ---------------------------------------------------------------------------
def mark_watermark_svg(slug):
    """On a project page the watermark is the project's own mark (DESIGN §2c),
    from templates/watermarks/<slug>.txt (made by tools/mark_grids.py). Cells
    are written bottom row first, so assets/watermark.js (which fills the first
    k cells) fills the mark from the bottom up. None if the project has no mark."""
    path = SRC / "templates" / "watermarks" / f"{slug}.txt"
    if not path.exists():
        return None
    rows = [l for l in path.read_text(encoding="utf-8").splitlines() if l and not l.startswith(";")]
    size = 16
    cells = [(row, col) for row in range(len(rows) - 1, -1, -1) for col, ch in enumerate(rows[row]) if ch == "#"]
    rects = "".join(f'<rect x="{c * size}" y="{row * size}" width="{size}" height="{size}"/>' for row, c in cells)
    w, h = len(rows[0]) * size, len(rows) * size
    return (f'<svg class="wm wm--mark" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'aria-hidden="true" focusable="false">{rects}</svg>')


def page_watermark(body_class):
    """The team pictogram, or on a project page that has a mark, that mark."""
    m = re.search(r"\btheme-([a-z0-9-]+)", body_class or "")
    return (m and mark_watermark_svg(m.group(1))) or r.watermark_svg()


def tongue_detail(slug):
    """The paper tongue's outlines (DESIGN §11.7). Makes the same random draws
    as r.tongue_shapes(slug) in the same order, so each project keeps the shape
    it had; a second generator adds the finer tear. Returns four clip-paths:
      fine, fine_island  --tongue / --tongue-island: each inner run of the tip
                         (and of the dark scrap's top) split into 1–3 runs,
                         one step up or down, on the 8 px steps
      rim, rim_island    --tongue-rim / --tongue-rim-island: the torn rim, in
                         a box 16 px taller than the plate: sides one step
                         further out, each fine run 0–2 steps deeper
    """
    import random
    STEP, EXT = r.STEP, 16
    rnd = random.Random(f"tongue:{slug}")           # the main tongue's draws
    det = random.Random(f"tongue-detail:{slug}")    # the added detail

    def rx(px):
        return f"calc(100% - {px}px)" if px > 0 else "100%"

    def lx(px):
        return f"{px}px" if px > 0 else "0"

    def by(px):
        return f"calc(100% - {px}px)" if px > 0 else "100%"

    def pct(v):
        return f"{v:g}%"

    ins_r, ins_l = r._side_steps(rnd), r._side_steps(rnd)
    count = rnd.randint(9, 12)
    xs = r._split(rnd, count)
    depths = r._stair_depths(rnd, count, 0, 5)
    tcount = rnd.randint(9, 12)
    txs = r._split(rnd, tcount)
    tdepths = r._stair_depths(rnd, tcount, 0, 3)

    def heights(n):
        return [round(45 + 47 * (i + 1) / (n + 1)) for i in range(n)]

    def sides(shift, ymap):
        right, prev = [], 0
        for inset, y in zip(ins_r, heights(len(ins_r))):
            right += [(rx(prev - shift), ymap(y)), (rx(inset - shift), ymap(y))]
            prev = inset
        left, prev, hs = [], ins_l[-1], heights(len(ins_l))
        for i in range(len(ins_l) - 1, -1, -1):
            outer = ins_l[i - 1] if i else 0
            left += [(lx(prev - shift), ymap(hs[i])), (lx(outer - shift), ymap(hs[i]))]
            prev = outer
        return right, left

    def finer(cuts, ds, high):
        """Runs (x0 %, x1 %, depth) left to right; inner runs split into 1–3."""
        runs = []
        for j, d in enumerate(ds):
            a, b = cuts[j], cuts[j + 1]
            inner = 0 < j < len(ds) - 1
            k = det.choice((1, 2, 2, 3)) if inner and b - a >= 6 else 1
            marks = []
            for _ in range(50):    # cuts on half percents, every run at least 2 % wide
                marks = sorted(det.sample(range(4, (b - a) * 2 - 3), k - 1)) if k > 1 else []
                if all(q - p >= 4 for p, q in zip([0] + marks, marks + [(b - a) * 2])):
                    break
            else:
                k, marks = 1, []
            edges = [a] + [a + m / 2 for m in marks] + [b]
            keep = det.randrange(k)
            for s in range(k):
                sd = d if s == keep else min(high, max(0, d + det.choice((-1, 1))))
                runs.append((edges[s], edges[s + 1], sd))
        return runs

    tip = finer(xs, depths, 5)
    top = finer(txs, tdepths, 3)
    rim_extra = [det.choice((0, 1, 1, 2)) for _ in tip]

    def tip_points(shift, ymap_bottom, extra):
        """The tip, walked right to left, ends clamped to the side insets."""
        pts = []
        for n, (a, b, d) in enumerate(reversed(tip)):
            xr = rx(ins_r[-1] - shift) if n == 0 else pct(b)
            xl = lx(ins_l[-1] - shift) if n == len(tip) - 1 else pct(a)
            y = ymap_bottom(d * STEP - extra[len(tip) - 1 - n] * STEP)
            pts += [(xr, y), (xl, y)]
        return pts

    def top_points():
        corner_l, corner_r = (top[0][2] + 2) * STEP, (top[-1][2] + 2) * STEP
        pts = [("0", f"{corner_l}px"), (f"{STEP}px", f"{corner_l}px")]
        for n, (a, b, d) in enumerate(top):
            xa = f"{STEP}px" if n == 0 else pct(a)
            xb = rx(STEP) if n == len(top) - 1 else pct(b)
            pts += [(xa, f"{d * STEP}px"), (xb, f"{d * STEP}px")]
        return pts + [(rx(STEP), f"{corner_r}px"), ("100%", f"{corner_r}px")]

    def css(points):
        return "polygon(" + ", ".join(f"{a} {b}" for a, b in points) + ")"

    zero = [0] * len(tip)
    right, left = sides(0, pct)
    fine_tip = tip_points(0, by, zero)
    hanging = [("0", "0"), ("100%", "0")]
    fine, fine_island = css(hanging + right + fine_tip + left), css(top_points() + right + fine_tip + left)

    rim_y = lambda y: f"calc((100% - {EXT}px) * {y / 100:g})"             # noqa: E731
    r_right, r_left = sides(STEP, rim_y)
    rim_tip = tip_points(STEP, lambda px: by(EXT + px), rim_extra)
    rim, rim_island = css(hanging + r_right + rim_tip + r_left), css(top_points() + r_right + rim_tip + r_left)
    return fine, fine_island, rim, rim_island


r.tongue_shapes = lambda slug: tongue_detail(slug)[:2]   # write_tokens emits the finer tear as --tongue


def rim_tokens(projects):
    """--tongue-rim and --tongue-rim-island per project theme class."""
    out = ["\n/* the paper tongue's torn rim (tools/generator/design.py, tongue_detail; DESIGN.md §11.7) */"]
    for p in projects:
        _, _, rim, rim_island = tongue_detail(p["slug"])
        out.append(f'.theme-{p["slug"]} {{ --tongue-rim: {rim}; --tongue-rim-island: {rim_island}; }}')
    return "\n".join(out) + "\n"


# ---------------------------------------------------------------------------
# Project lettering (D52)
# ---------------------------------------------------------------------------
def lettering_marks():
    """The marks of templates/lettering-marks.svg by name: (viewBox, inner markup)."""
    svg = (r.TEMPLATES / "lettering-marks.svg").read_text(encoding="utf-8")
    return {m.group(1): (m.group(2), m.group(3).strip())
            for m in re.finditer(r'<symbol id="lt-([a-z]+)" viewBox="([^"]+)">(.*?)</symbol>', svg, re.S)}


def logo_lettering(project, spec, marks):
    """Projects list (D52): the project name in the lettering of its logo, in ink
    (data/lettering.yml). Hidden from screen readers; the real name follows as sr-only text."""
    parts = []
    for part in spec["parts"]:
        if part.get("mark"):
            box, inner = marks[part["mark"]]
            inner = inner.replace("{{text}}", esc(part.get("text", "")))
            parts.append(f'<svg class="lt-mark lt-mark--{part["mark"]}" viewBox="{box}">{inner}</svg>')
        else:
            styles = str(part.get("style", "")).split()
            attr = ' class="' + " ".join(f"lt-{s}" for s in styles) + '"' if styles else ""
            parts.append(f'<span{attr}>{esc(part["text"])}</span>')
    frame = " lt-frame" if spec.get("frame") else ""
    font = f' lt-font--{esc(spec["font"])}' if spec.get("font") else ""     # none where the whole name is a traced mark
    return (f'<span class="lettering lettering--{esc(project["slug"])}{font}{frame}" aria-hidden="true">'
            f'{"".join(parts)}</span><span class="sr-only">{esc(project["name"])}</span>')


# ---------------------------------------------------------------------------
# the stylesheet: B's theme classes added to it, then its hashed name
# ---------------------------------------------------------------------------
def write_design(projects):
    """Build B's design machinery into dist/assets/: pattern tiles, the project theme
    classes (appended to the one stylesheet, with the palette extras and the tongue's
    rim), and the favicon."""
    tiles = r.write_patterns(projects, SITE / "assets" / "patterns")
    tokens = SITE / "assets" / "tokens.css"
    r.write_tokens(projects, tiles, tokens)
    with open(SITE / "assets" / "site.css", "a", encoding="utf-8") as css:
        css.write("\n\n/* ==========================================================================\n"
                  "   Project theme classes, generated by tools/build.py (B's render.py). Do not edit.\n"
                  "   ========================================================================== */\n")
        css.write(tokens.read_text(encoding="utf-8").split("*/", 1)[1])
        css.write("\n/* marker colour and page accent where they differ from tone a\n"
                  "   (data/projects.yml palette: mark, accent, on_accent, wm) */\n")
        for p in projects:
            pal, decl = p["palette"], []
            if pal.get("mark"):
                decl.append(f'--p-mark: {pal["mark"]};')
            if pal.get("accent"):
                decl += [f'--accent: {pal["accent"]};', f'--on-accent: {pal["on_accent"]};', f'--wm-mix: {pal["wm"]}%;']
            if decl:
                css.write(f'.theme-{p["slug"]} {{ {" ".join(decl)} }}\n')
        css.write(rim_tokens(projects))
    tokens.unlink()
    write_favicon(SITE / "assets" / "favicon.svg")


def write_favicon(out_path):
    """assets/favicon.svg (DESIGN §9b): the logo pictogram on a paper tile with stepped corners.
    Search engines keep one picture for light and dark pages, and there an ink ring without a
    ground disappears on dark (Google, 2026-12-22). In a dark browser tab the tile goes away and
    the ring turns light and larger. Square, as Google asks. favicon.ico is the light version
    (tools/dev/favicon_ico.py in the notes folder)."""
    ring, piece = r.logo_parts()
    side, x, y = 312, 1309, 126.5                    # the tile, centred on the pictogram (logo units)
    s = side / 16                                    # one step
    corner = [(0, 2), (1, 2), (1, 1), (2, 1), (2, 0)]
    pts = (corner + [(16 - b, a) for a, b in [(0, 2), (1, 2), (1, 1), (2, 1), (2, 0)]]
           + [(16 - a, 16 - b) for a, b in corner] + [(b, 16 - a) for a, b in corner])
    tile = " ".join(f"{x + a * s:g},{y + b * s:g}" for a, b in pts)
    out_path.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {y} {side} {side}">'
        '<style>.t{fill:#F4F3EE}.r{fill:#131613}.p{fill:#9588FC}'
        f'@media (prefers-color-scheme:dark){{.t{{display:none}}.r{{fill:#ECEBE4}}'
        f'.m{{transform-origin:{x + side / 2:g}px {y + side / 2:g}px;transform:scale(1.18)}}}}</style>'
        f'<polygon class="t" points="{tile}"/>'
        '<g class="m"><g transform="translate(0,567) scale(0.1,-0.1)">'
        f'<path class="r" d="{ring}"/><path class="p" d="{piece}"/></g></g></svg>\n', encoding="utf-8")


def hash_stylesheet():
    """site.css becomes site.<hash>.css (TECH.md §1 item 6): the name changes whenever
    the content does, so no browser keeps an old stylesheet. Every generated page
    and the overview are pointed at the new name; the archived wikis are not touched."""
    import hashlib
    css = SITE / "assets" / "site.css"
    name = f"site.{hashlib.sha256(css.read_bytes()).hexdigest()[:10]}.css"
    css.rename(css.with_name(name))
    for page in [p for p in SITE.rglob("*.html") if not ARCHIVES.match(p.relative_to(SITE).as_posix())] + [ROOT / "overview.html"]:
        text = page.read_text(encoding="utf-8")
        if "assets/site.css" in text:
            page.write_text(text.replace("assets/site.css", f"assets/{name}"), encoding="utf-8")
    return name
