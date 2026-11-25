#!/usr/bin/env python3
"""Build the SynBioTeam website.

    python3 tools/build.py            preview: gap markers show, as in the mockup
    python3 tools/build.py --live     the same build, then tools/check.py --live: fails (exit 1)
                                      on any finding or any [GAP:/[VERIFY: marker (TECH.md §1)
    (Python 3.12 or newer; packages in tools/requirements.txt; Pillow makes photo sizes)

Reads   content/ data/ templates/ assets/ images/ media/ static/ (the repository root, TECH.md §2)
Writes  dist/                    the site: opens from disk, no server needed (git-ignored)
        overview.html            overview of every page and any copies under review (git-ignored)

B's tools/render.py is imported unchanged for the design machinery (pattern tiles,
theme classes, torn edges and tongues, watermark, favicon, footer ring, pixel art,
photos, medal stairs, games, news). The page renderers below implement the fused
page structures of docs/DESIGN.md §12. Every string on a page comes from
content/ or data/; this file holds layout only.
"""

import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote, unquote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import render as r  # noqa: E402  (Build B's generator, unchanged)

ROOT = HERE.parent          # the repository root
SRC = ROOT                  # sources live at the root (TECH.md §2)
SITE = ROOT / "dist"        # output, git-ignored; never written into the sources
STATIC = ROOT / "static"    # copied to dist/ byte for byte (TECH.md §6)
ARCHIVES = re.compile(r"^projects/(aralex|dentozym|brobiotics_old)/")

r.ROOT, r.CONTENT, r.DATA, r.TEMPLATES = SITE, SRC / "content", SRC / "data", SRC / "templates"
esc, fill, front_matter, read_yaml = r.esc, r.fill, r.front_matter, r.read_yaml

_read_yaml = r.read_yaml
PARTS = {"team": "members"}   # data/team/ holds the members of data/team.yml; the rest stays in the file


def read_data(path):
    """read_yaml, but a list kept as one file per entry (data/<name>/*.yml, TECH §2,
    so Pages CMS can edit it as a collection) is put back together in the order of
    each entry's `order`. Replaces render's read_yaml, so Build B's code reads the
    folders too and every page sees the same data as before the split."""
    path = Path(path)
    folder = path.with_suffix("")
    if path.parent != r.DATA or not folder.is_dir():
        return _read_yaml(path)
    entries = [_read_yaml(f) for f in sorted(folder.glob("*.yml"))]
    entries.sort(key=lambda e: e.get("order", float("inf")))
    for e in entries:
        e.pop("order", None)
    if folder.name in PARTS:
        base = _read_yaml(path) if path.exists() else {}
        base[PARTS[folder.name]] = entries
        return base
    return entries


r.read_yaml = read_data
read_yaml = read_data


# ---------------------------------------------------------------------------
# Markdown (TECH.md §1 item 4): standard Markdown via markdown-it-py, so text
# written in Pages CMS (links, bold, numbered lists, images) renders correctly.
# Raw HTML is off. The site's own rules stay: '## Heading {Label}' starts a
# section with its register tab (a plain '## Heading' too, labelled with the
# heading), '{{ include: name }}' inserts a partial, '| ' lines stay apart,
# '[GAP: …]' paragraphs are marked, lists get the stairs.
# ---------------------------------------------------------------------------
from markdown_it import MarkdownIt  # noqa: E402

MD = MarkdownIt("commonmark", {"html": False})
SECTION_ANY = re.compile(r"^##\s+(.*?)(?:\s*\{(.*?)\})?\s*$")


def md_block(lines):
    """One blank-line-separated chunk of Markdown as one HTML block."""
    text = " ".join(lines).strip()
    if all(line.startswith("| ") for line in lines):            # lines kept apart (addresses)
        return "<p>" + "<br>".join(MD.renderInline(line[2:]) for line in lines) + "</p>"
    out = MD.render("\n".join(lines)).strip()
    out = re.sub(r">\s*\n\s*<", "><", out).replace("\n", " ")    # one line, like the rest of the page
    out = out.replace("<ul>", '<ul class="stairs">')               # every list gets the stairs
    if r.GAP_RE.match(text):
        return out.replace("<p>", '<p class="gap">', 1)
    return r.glossify(out)


def markdown_sections(body, partials):
    """Replaces render's markdown_sections: the same sections and note, with the
    paragraphs, lists and inline text rendered by markdown-it-py."""
    sections, note = [], []
    target, buf = note, []

    def flush():
        nonlocal buf
        if any(line.strip() for line in buf):
            target.append(md_block([line.strip() for line in buf if line.strip()]))
        buf = []

    for line in body.splitlines():
        stripped = line.strip()
        heading = SECTION_ANY.match(stripped)
        include = r.INCLUDE_RE.match(stripped)
        if heading:
            flush()
            current = {"heading": heading.group(1), "label": heading.group(2) or heading.group(1), "html": []}
            sections.append(current)
            target = current["html"]
        elif include:
            flush()
            if include.group(1) not in partials:
                raise KeyError(f"unknown partial: {include.group(1)}")
            target.append(partials[include.group(1)])
        elif stripped:
            buf.append(stripped)
        else:
            flush()
    flush()
    return note, sections


r.markdown_sections = markdown_sections


# ---------------------------------------------------------------------------
# decisions that switch off parts of B (FUSION.md §3)
# ---------------------------------------------------------------------------
r.gloss_start = lambda base="": r.GLOSS.update(active=False)    # F28: no glossary links in the text
r.line_figure = lambda slug, caption="": ""                     # F20: line figures after team review


# ---------------------------------------------------------------------------
# Images (TECH.md §2, switch step 2d). Two source folders, one way to name a file:
#   images/  photos and logos the team manages, named from images/ ('photos/lab.jpg';
#            'images/photos/lab.jpg' works too). Copied into dist/assets/, so their
#            addresses stay what they were before the folders were split.
#   media/   uploads from Pages CMS, named the way the CMS writes them
#            ('/media/news/x.jpg'; .pages.yml: media output /media). Copied to dist/media/.
# Every JPEG photo gets its phone and tablet sizes (Pillow, tools/requirements.txt),
# and a photo whose data has no width and height gets them from the file, so a
# CMS upload needs neither. Without Pillow, pages use the original files.
# ---------------------------------------------------------------------------
IMAGES = ROOT / "images"
MEDIA = ROOT / "media"
SIZES = SITE / "assets" / "img"      # the made sizes of every photo


def image_file(ref):
    """An image named in content or data → (its file in dist/, its address from the site root)."""
    rel = unquote(str(ref).strip()).lstrip("/")
    if not rel.startswith("media/"):
        rel = "assets/" + rel.removeprefix("images/")
    return SITE / rel, quote(rel)


def svg_size(svg):
    """(width, height) of an SVG, from its viewBox (or its width and height)."""
    text = svg.read_text(encoding="utf-8", errors="ignore")[:2000]
    vb = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+([\d.]+)', text)
    if vb:
        return float(vb.group(1)), float(vb.group(2))
    return float(re.search(r'\swidth="([\d.]+)', text).group(1)), float(re.search(r'\sheight="([\d.]+)', text).group(1))


def image_size(src):
    """(width, height) of an image file as it is shown: a phone photo stored on its
    side (EXIF orientation 5–8) counts as turned upright."""
    if src.suffix.lower() == ".svg":
        return tuple(round(x) for x in svg_size(src))
    if r._PIL is None:
        raise SystemExit(f"{src.relative_to(SITE).as_posix()}: no width and height in the data, and Pillow "
                         "(tools/requirements.txt) is not installed to read them from the file")
    with r._PIL.open(src) as im:
        turned = im.getexif().get(0x0112, 1) in (5, 6, 7, 8)
        return (im.height, im.width) if turned else (im.width, im.height)


def sized_copies(src, address):
    """render.responsive for images/ and media/ alike: the sizes of a JPEG photo, made
    once per build in dist/assets/img/ (same widths and quality), turned upright first.
    [(width, jpg address, webp address)] from the site root, or None (no Pillow,
    not a JPEG, or the file is missing)."""
    if r._PIL is None or src.suffix.lower() not in (".jpg", ".jpeg") or not src.exists():
        return None
    from PIL import ImageOps
    SIZES.mkdir(exist_ok=True)
    rel = src.relative_to(SITE)
    # images/ keeps B's names (lab-960.webp); a media/ upload carries its folder (media-news-x-960.webp)
    stem = (src.stem if rel.parts[0] == "assets" else "-".join(rel.with_suffix("").parts)).replace(" ", "-")
    variants = []
    with r._PIL.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        widths = [w for w in r.IMAGE_WIDTHS if w < im.width] + [min(im.width, r.IMAGE_WIDTHS[-1])]
        for w in sorted(set(widths)):
            full = w >= im.width                     # full size: the original JPEG is used as is
            jpg = src if full else SIZES / f"{stem}-{w}.jpg"
            webp = SIZES / f"{stem}-{w}.webp"
            if not (webp.exists() and (full or jpg.exists())):    # a photo used on two pages is made once
                small = im if full else im.resize((w, round(im.height * w / im.width)), r._PIL.LANCZOS)
                if not full:
                    small.save(jpg, "JPEG", quality=82, optimize=True, progressive=True)
                small.save(webp, "WEBP", quality=80, method=6)
            variants.append((w, address if full else f"assets/img/{quote(jpg.name)}", f"assets/img/{quote(webp.name)}"))
    return variants


def picture(file, alt, width=None, height=None, base="", sizes="(min-width: 1024px) 60vw, 100vw"):
    """Replaces render.picture: <picture> with WebP and JPEG sizes, or a plain <img>.
    Takes images/ and media/ files; width and height from the file when not given."""
    src, address = image_file(file)
    if not (width and height) and src.exists():
        width, height = image_size(src)
    size = f' width="{esc(width)}" height="{esc(height)}"' if width and height else ""   # check.py reports it if missing
    v = sized_copies(src, address)
    if not v:
        return f'<img src="{base}{esc(address)}" alt="{esc(alt)}"{size} loading="lazy">'
    webp = ", ".join(f"{base}{esc(w2)} {w}w" for w, _, w2 in v)
    jpg = ", ".join(f"{base}{esc(j)} {w}w" for w, j, _ in v)
    fallback = next((j for w, j, _ in v if w == 960), v[-1][1])
    return (f'<picture><source type="image/webp" srcset="{webp}" sizes="{sizes}">'
            f'<img src="{base}{esc(fallback)}" srcset="{jpg}" sizes="{sizes}" alt="{esc(alt)}"{size} loading="lazy"></picture>')


_figure = r.figure


def figure(photo, **kwargs):
    """render.figure, also for a photo given as just a file name (a CMS image field) or
    without width and height (a CMS upload): those come from the file."""
    photo = {"file": photo} if isinstance(photo, str) else dict(photo)
    photo.setdefault("alt", "")                                  # check.py reports a photo without a description
    if not (photo.get("width") and photo.get("height")):
        src, _ = image_file(photo["file"])
        photo["width"], photo["height"] = image_size(src) if src.exists() else ("", "")
    return _figure(photo, **kwargs)


r.picture, r.figure = picture, figure     # B's figure(), member_figure() and news pages use these too


def md_image(self, tokens, idx, options, env):
    """An image in Markdown text (from the CMS: ![What it shows](/media/news/x.jpg)):
    the same <picture> as everywhere, with sizes, width and height. Its addresses are
    written from the site root and made relative per page in base_page (from_root).
    An image on another server is not loaded (that would send the visitor's address
    there, which the privacy policy doesn't cover); it becomes a link to it."""
    token = tokens[idx]
    src = token.attrGet("src") or ""
    alt = self.renderInlineAsText(token.children or [], options, env)
    if re.match(r"(?i)([a-z][a-z0-9+.-]*:|//)", src):
        return f'<a href="{esc(src)}">{esc(alt or src)}</a>'
    return picture(src, alt, base="/")


MD.add_render_rule("image", md_image)


def from_root(page, base):
    """Addresses written from the site root (/media/…, /assets/…: how the CMS names its
    uploads) become relative to the page, so the site still opens from disk (TECH §1)."""
    def fix(m):
        return m.group(1) + re.sub(r"(^|,\s*)/(?=(?:media|assets)/)", lambda k: k.group(1) + base, m.group(2)) + '"'
    return re.sub(r'(\s(?:src|srcset|href)=")([^"]*)"', fix, page)

# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
GAP_RE = re.compile(r"\[(?:GAP|VERIFY|Name|Study programme|Advisor|Role|Placeholder|Mockup)\b[^\]]*\]")


def gapify(escaped):
    """Visible gap markers inside a line of text (DESIGN.md §13, Gap marker)."""
    return GAP_RE.sub(lambda m: f'<span class="gap">{m.group(0)}</span>', escaped)


def t(text):
    return gapify(r.inline(str(text)))


def para(text, indent="        "):
    text = str(text)
    if GAP_RE.fullmatch(text.strip()):
        return f'{indent}<p class="gap">{esc(text)}</p>'
    return f"{indent}<p>{t(text)}</p>"


def icon(name):
    return f'<svg class="icon" aria-hidden="true"><use href="#i-{esc(name)}"/></svg>'


def go(label, href, arrow="arrow-right"):
    return f'<a class="go" href="{esc(href)}">{esc(label)} {icon(arrow)}</a>'


GERMAN = ["Netzwerk Bioverfahrenstechnik", "Tag der Wissenschaft", "Studieninfotag",
          "Plakat Brobiotics Outreach-Events"]


def finish(page):
    """Text-level rules applied to every page (DESIGN.md §4.1):
    brobiotics* with its asterisk hidden from screen readers; German proper
    names marked lang="de" (their English name follows in the content)."""
    cut = page.index(">", page.index("<body")) + 1     # after the whole <body …> tag
    head, body = page[:cut], page[cut:]
    out, skip = [], 0
    for part in re.split(r"(<[^>]+>)", body):
        if part.startswith("<"):
            tag = re.match(r"</?\s*([a-zA-Z0-9]+)", part)
            if tag and tag.group(1).lower() in ("script", "style", "svg"):
                skip += -1 if part.startswith("</") else (0 if part.endswith("/>") else 1)
            out.append(part)
            continue
        if skip <= 0 and part.strip():
            # one inline unit, so flex containers (links with arrows) keep name and asterisk together
            part = re.sub(r"\bbrobiotics\b(?!\*)",
                          '<span class="pname">brobiotics<span class="ast" aria-hidden="true">*</span></span>', part)
            for name in GERMAN:
                part = part.replace(name, f'<span lang="de">{name}</span>')
        out.append(part)
    return head + "".join(out)


# ---------------------------------------------------------------------------
# the page frame (replaces B's base_page; B's renderers call it too)
# ---------------------------------------------------------------------------
def base_page(site, *, title, description, base, body_class, content, nav_current=None, preview=None):
    template = (r.TEMPLATES / "base.html").read_text(encoding="utf-8")
    nav = r.nav_html(site, nav_current)
    if base:
        nav = re.sub(r'href="(?!https?:|#)', f'href="{base}', nav)
    socials = "\n".join(f'          <li><a href="{esc(s["href"])}">{icon(s["icon"])}{esc(s["label"])}</a></li>'
                        for s in site["socials"])
    legal = "\n".join(f'      <li><a href="{base}{esc(i["href"])}">{esc(i["label"])}</a></li>' for i in site["legal"])
    address = "<br>".join(esc(x) for x in [site["legal_name"], site["institute"], site["department"]] + list(site["address"]))
    line = "".join(f"<span>{esc(x)}</span>" for x in site["footer_line"])
    page = fill(template, {
        "title": esc(title), "description": esc(description), "base": base,
        "body_class": f' class="{body_class}"' if body_class else "",
        "icons": (r.TEMPLATES / "icons.svg").read_text(encoding="utf-8").rstrip(),
        "nav": nav, "content": content, "address": address, "email": esc(site["email"]),
        "socials": socials, "legal": legal, "footer_line": line,
        "footer_ring": r.logo_ring(), "watermark": page_watermark(body_class),
    })
    return finish(from_root(page, base))


r.base_page = base_page


def write(site, name, meta, content, *, base="", nav_current=None, body_class=""):
    page = base_page(site, title=meta["title"], description=meta["description"], base=base,
                     body_class=body_class, content=content, nav_current=nav_current)
    path = SITE / f"{name}.html"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(page, encoding="utf-8")


# ---------------------------------------------------------------------------
# shared pieces
# ---------------------------------------------------------------------------
def logo_size(svg, height=44):
    """width and height attributes for an SVG logo, scaled to a height."""
    vw, vh = svg_size(svg)
    return round(height * vw / vh), height


def contributor_items(contributors, cta=None):
    items = []
    for s in contributors:
        if s.get("individual"):
            plate = f'<div class="contributor-logo"><span class="label">{esc(s["category"])}</span></div>'
            body = f'<div><h3>{esc(s["name"])}</h3></div>'
            link = ""
        else:
            w, h = logo_size(SITE / "assets" / "contributors" / s["logo"])
            plate = (f'<div class="contributor-logo"><img src="assets/contributors/{esc(s["logo"])}" '
                     f'alt="{esc(s["name"])} logo" width="{w}" height="{h}" loading="lazy"></div>')
            body = f'<div><h3>{esc(s["name"])}</h3><p class="label">{esc(s["category"])}</p></div>'
            link = "\n            " + go(f'Visit {s.get("short") or s["name"]}', s["url"], "arrow-up-right")
        items.append(f"          <li>\n            {plate}\n            {body}{link}\n          </li>")
    if cta:
        items.append(f'          <li class="contributor-cta">\n            <div class="contributor-logo">{go(cta["label"], cta["href"])}</div>\n          </li>')
    return "\n".join(items)


def member_cards(members, team, base="", indent="        "):
    """Portraits in B's five frames (DESIGN.md §13, Team member), placeholders without photo or consent.
    The list under the name: the person's role first (project lead), then the areas."""
    areas, roles = team["areas"], team.get("roles", {})
    cards = []
    for i, m in enumerate(members):
        tags = [roles[k] for k in m.get("roles", [])] + [areas[k] for k in m["areas"]]
        items = "".join(f'<li>{icon(x["icon"])}<span>{esc(x["name"])}</span></li>' for x in tags)
        label = "Role and areas" if m.get("roles") else "Areas"
        cards.append(f'{indent}<li class="member">{r.member_figure(m, i)}<h3>{t(m["name"])}</h3>'
                     f'<p class="member__prog">{t(m["programme"])}</p><ul class="member__areas" aria-label="{label}">{items}</ul></li>')
    return "\n".join(cards)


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


def form_html(spec, site, indent="        "):
    """A form whose fields match send-mail.php (docs/CONTENT.md §8). Not
    connected in the mockup: it says so beside the button."""
    f = site["forms"]
    fid = spec["form"]
    rows = []
    for fld in spec["fields"]:
        name = fld["name"]
        iid = f"{fid}-{name}"
        req = " required" if fld.get("required") else ""
        opt = "" if fld.get("required") else f' <span class="field__opt">{esc(f["optional"])}</span>'
        hint = f'<span class="field__hint" id="{iid}-hint">{t(fld["hint"])}</span>' if fld.get("hint") else ""
        desc = f' aria-describedby="{iid}-hint"' if fld.get("hint") else ""
        mx = f' maxlength="{fld["max"]}"' if fld.get("max") else ""
        auto = f' autocomplete="{esc(fld["autocomplete"])}"' if fld.get("autocomplete") else ""
        mode = f' inputmode="{esc(fld["inputmode"])}"' if fld.get("inputmode") else ""
        if fld["type"] == "textarea":
            control = f'<textarea id="{iid}" name="{name}" rows="6"{mx}{req}{desc}></textarea>'
        elif fld["type"] == "file":
            control = (f'<span class="file-box"><input id="{iid}" name="{name}" type="file" accept="{esc(f["accept"])}"{desc}>'
                       f'<button class="file-box__clear" type="button" hidden>{esc(f["remove_file"])}</button></span>')
        else:
            control = f'<input id="{iid}" name="{name}" type="{esc(fld["type"])}"{mx}{auto}{mode}{req}{desc}>'
        wide = " field--wide" if fld["type"] in ("textarea", "file") else ""
        rows.append(f'{indent}  <div class="field{wide}"><label for="{iid}">{esc(fld["label"])}{opt}</label>{control}{hint}</div>')
    enctype = ' enctype="multipart/form-data" data-max-upload="10485760"' if spec.get("upload") else ""
    error = esc(f["error"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>')
    return (
        f'{indent}<form class="form js-mail-form" id="{fid}Form" action="send-mail.php" method="post"{enctype} onsubmit="return false">\n'
        f'{indent}  <input type="hidden" name="form" value="{fid}">\n'
        f'{indent}  <p class="form-notice" hidden>{esc(spec["notice"])}</p>\n'
        + "\n".join(rows) + "\n"
        f'{indent}  <div class="trap" aria-hidden="true"><label>{esc(f["trap"])} '
        f'<input type="text" name="website_url" tabindex="-1" autocomplete="off"></label></div>\n'
        f'{indent}  <div class="form__actions"><button class="button" type="submit">{esc(spec["button"])}</button>'
        f'<span class="gap">{esc(f["mockup_note"])}</span></div>\n'
        f'{indent}  <p class="form-error" id="formError" role="alert" hidden>{icon("alert")}<span>{error}</span></p>\n'
        f'{indent}</form>'
    )


def current_of(site, projects):
    return next(p for p in projects if p["slug"] == site["current_project"])


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------
def render_home(site, projects, contributors):
    meta, _ = front_matter((r.CONTENT / "home.md").read_text(encoding="utf-8"))
    igem, _ = front_matter((r.CONTENT / "igem.md").read_text(encoding="utf-8"))
    news_meta, _ = front_matter((r.CONTENT / "news.md").read_text(encoding="utf-8"))
    news = r.load_news(projects)
    current = current_of(site, projects)
    past = [p for p in projects if p["slug"] != current["slug"]]
    who = meta["who"]
    numbers = {**r.project_numbers(projects), "contributor_count": len(contributors), "issue_count": len(news)}
    content = fill((r.TEMPLATES / "home.html").read_text(encoding="utf-8"), {
        **r.tabs_for(meta, ["who", "projects", "igem", "news", "contributors"], numbers),
        "statement": esc(meta["statement"]),
        "current_slug": esc(current["slug"]), "current_href": f'projects/{esc(current["slug"])}.html',
        "current_year": esc(current["year"]), "current_name": esc(current["name"]),
        "current_summary": r.inline(current["summary"]),
        "who_heading": esc(who["heading"]),
        "who_text": "\n".join(para(x) for x in who["text"]),
        "who_photo": r.figure(who["photo"], cls="pic--framed", indent="      "),
        "who_links": go(who["link"]["label"], who["link"]["href"]) + " " + go(who["team_link"]["label"], who["team_link"]["href"]),
        "projects_heading": esc(meta["projects_heading"]), "projects_text": t(meta["projects_text"]),
        "project_index": r.project_index_rows(past),
        "igem_heading": esc(meta["igem_heading"]),
        "igem_quote": esc(igem["quote"]), "igem_quote_source": esc(igem["quote_source"]),
        "igem_link_href": esc(meta["igem_link"]["href"]), "igem_link_label": esc(meta["igem_link"]["label"]),
        "news_heading": esc(news_meta["home_heading"]),
        "news": r.news_rows(news[: news_meta.get("home_count", 1)], news_meta["types"]),
        "contributors_heading": esc(meta["contributors_heading"]), "contributors_text": t(meta["contributors_text"]),
        "contributors_link": go(meta["contributors_link"]["label"], meta["contributors_link"]["href"]),
        "contributors": contributor_items(contributors),
    })
    write(site, "index", meta, content)


def render_about(site):
    meta, _ = front_matter((r.CONTENT / "about.md").read_text(encoding="utf-8"))
    team = read_yaml(r.DATA / "team.yml")
    what, campus, lab = meta["what"], meta["campus_photos"], meta["lab_photos"]
    lab_html = [r.figure(lab[0], cls="pic--framed collage__main")] + \
               [r.figure(p, cls="pic--notch collage__side") for p in lab[1:]]
    numbers = {"what_count": len(what), "lab_count": len(lab), "member_count": len(team["members"])}
    content = fill((r.TEMPLATES / "about.html").read_text(encoding="utf-8"), {
        **r.tabs_for(meta, ["what", "campus", "lab", "people"], numbers),
        "heading": esc(meta["heading"]),
        "text": "\n".join(para(x) for x in meta["text"]),
        "programmes_label": esc(meta["programmes_label"]),
        "programmes": "\n".join(f"          <li>{esc(p)}</li>" for p in meta["programmes"]),
        "synbio_line": t(meta["synbio_line"]),
        "gaps": "\n".join(para(g) for g in meta.get("gaps", [])),
        "contact_href": esc(meta["contact_link"]["href"]), "contact_label": esc(meta["contact_link"]["label"]),
        "photo": r.figure(meta["photo"], cls="pic--framed", indent="      "),
        "what_heading": esc(meta["what_heading"]),
        "what": "\n".join(
            f'        <div><dt>{icon(i["icon"])}<span>{esc(i["term"])}</span></dt><dd>{t(i["text"])}</dd></div>' for i in what),
        "goal": esc(meta["goal"]), "goal_href": esc(meta["goal_link"]["href"]), "goal_label": esc(meta["goal_link"]["label"]),
        "campus_heading": esc(meta["campus_heading"]), "campus_text": t(meta["campus_text"]),
        "campus_href": esc(meta["campus_link"]["href"]), "campus_label": esc(meta["campus_link"]["label"]),
        "band_class": f"band--{len(campus)}",
        "campus_photos": "\n".join(r.figure(p, cls="pic--notch band__item") for p in campus),
        "lab_heading": esc(meta["lab_heading"]),
        "collage_class": f"collage--{len(lab)}", "lab_photos": "\n".join(lab_html),
        "people_heading": esc(meta["people_heading"]), "people_text": t(meta["people_text"]),
        "people_href": esc(meta["people_link"]["href"]), "people_label": esc(meta["people_link"]["label"]),
        "people": member_cards(team["members"][: meta["people_preview"]], team),
    })
    write(site, "about", meta, content, nav_current="About")


def project_rows(projects, page_label):
    rows = []
    letterings, marks = read_yaml(r.DATA / "lettering.yml")["names"], lettering_marks()
    for p in projects:
        team = [f'<p class="project__team"><b>Team</b> {t(p.get("members") or "")}</p>']
        if p.get("team_names"):
            team.append(f'<p class="project__team">{esc(", ".join(p["team_names"]))}</p>')
        if p.get("supervisors"):
            team.append(f'<p class="project__team"><b>Supervisors</b> {esc(", ".join(p["supervisors"]))}</p>')
        meta_line = '<p class="label meta">In progress</p>' if p.get("current") else r.medal_line(p)
        if p.get("wiki"):
            link = go("iGEM wiki", p["wiki"], "arrow-up-right")
        elif p.get("current"):
            link = '<span class="label">Wiki from the 2027 season</span>'
        else:
            link = '<span class="gap">[wiki link]</span>'
        # under the wiki link: the project's own page on this site (round 10)
        page = (f'<a class="go" href="projects/{esc(p["slug"])}.html">{esc(page_label)}'
                f'<span class="sr-only">, {esc(p["name"])}</span> {icon("arrow-right")}</a>')
        # the name in its logo's lettering (D52); a project whose logo has no lettering keeps the site's type
        name = logo_lettering(p, letterings[p["slug"]], marks) if p["slug"] in letterings else esc(p["name"])
        rows.append(
            f'        <li class="project">\n'
            f'          <div class="project__id theme-{esc(p["slug"])}"><span class="year"><span class="pmark" aria-hidden="true"></span>{esc(p["year"])}</span></div>\n'
            f'          <div><h3><a href="projects/{esc(p["slug"])}.html">{name}</a></h3>'
            f'<p>{r.inline(p["summary"])}</p>{"".join(team)}{meta_line}</div>\n'
            f'          <div class="project__links">{link}{page}</div>\n'
            f'        </li>')
    return "\n".join(rows)


def render_projects_page(site, projects, out="projects", body_class=""):
    meta, _ = front_matter((r.CONTENT / "projects.md").read_text(encoding="utf-8"))
    current = current_of(site, projects)
    ordered = sorted(projects, key=lambda p: -p["year"])
    content = fill((r.TEMPLATES / "projects.html").read_text(encoding="utf-8"), {
        **r.tabs_for(meta, ["all"], r.project_numbers(projects)),
        "statement": esc(meta["statement"]), "lede": esc(meta["lede"]),
        "current_href": f'projects/{esc(current["slug"])}.html', "current_name": esc(current["name"]),
        "heading": esc(meta["heading"]), "projects": project_rows(ordered, meta["page_link"]),
    })
    write(site, out, meta, content, nav_current="Projects", body_class=body_class)


def render_project(site, project, previous, following, partials):
    _, body = front_matter((r.CONTENT / "projects" / f'{project["slug"]}.md').read_text(encoding="utf-8"))
    note, sections = r.markdown_sections(body, partials)
    pmeta, _ = front_matter((r.CONTENT / "projects.md").read_text(encoding="utf-8"))
    team = read_yaml(r.DATA / "team.yml")
    link = f'<p class="more">{go(pmeta["team_link"]["label"], pmeta["team_link"]["href"])}</p>'
    for sec in sections:      # the current team on the current project's page (About 04 People, 2026-11-18)
        if sec["label"] == "Team" and project.get("current"):
            sec["html"] += [f'<ul class="members members--section">\n{member_cards(team["members"][: pmeta["team_preview"]], team)}\n        </ul>', link]
    if project.get("team_names") and not any(s["label"] == "Team" for s in sections):
        html = [f'<p class="label">{t(project.get("members") or "")}</p>',
                '<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["team_names"]) + "</ul>"]
        if project.get("supervisors"):
            html += [f'<p class="label">{esc(pmeta["supervisors_label"])}</p>',
                     '<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["supervisors"]) + "</ul>"]
        sections.append({"heading": pmeta["team_heading"], "label": "Team", "html": html})
    blocks = []
    if note:
        blocks.append('  <section class="section note" aria-label="About this page">\n    <div class="wrap grid">\n'
                      '      <div class="col-main prose note__body">\n'
                      + "\n".join("        " + line for line in note) + "\n      </div>\n    </div>\n  </section>")
    entries = []
    for i, sec in enumerate(sections):
        anchor = f"s{i + 1}"

        def build(n, sec=sec, anchor=anchor):
            return (f'  <section class="section" id="{anchor}" aria-labelledby="{anchor}-title">\n'
                    + r.register_tab(n, sec["label"]) + "\n"
                    f'    <div class="wrap grid">\n      <div class="col-main prose">\n'
                    f'        <h2 id="{anchor}-title">{esc(sec["heading"])}</h2>\n'
                    + "\n".join("        " + line for line in sec["html"])
                    + "\n      </div>\n    </div>\n  </section>")
        entries.append(build)
    # outreach log only for events with a real date (F33)
    events = [e for e in read_yaml(r.DATA / "outreach.yml")
              if e["project"] == project["slug"] and not str(e.get("date", "")).startswith("[")]
    if events:
        at = next((i for i, s in enumerate(sections) if s["label"] == "Next"), len(entries))
        entries.insert(at, lambda n: r.outreach_section(events, n, project.get("flyer")))
    if project.get("game"):
        entries.append(lambda n: r.game_section(project["game"], n))
    blocks += [build(n) for n, build in enumerate(entries, start=1)]

    links = []
    if project.get("wiki"):
        wiki_label = f'iGEM wiki {project["year"]}'
        links.append(f'          <li>{go(wiki_label, project["wiki"], "arrow-up-right")}</li>')
    if project.get("archive"):
        a = str(project["archive"])
        href = a if a.startswith("http") else "../" + a
        links.append(f'          <li>{go("Archived copy" if a.startswith("http") else "Local archive of the wiki", href, "arrow-up-right")}</li>')
    if project.get("flyer") and not events:
        fl = project["flyer"]
        links.append(f'          <li><a class="go" href="../assets/{esc(fl["file"])}" download>{esc(fl["label"])} {icon("arrow-down")}</a> '
                     f'<span class="label">{esc(fl["note"])}</span></li>')
    if not project.get("wiki"):
        links.append('          <li><span class="gap">[iGEM wiki: follows when the season starts]</span></li>')
    sources = "\n".join(f'          <li><a href="{esc(s["url"])}">{t(s["label"])}</a></li>' if s.get("url")
                        else f'          <li>{t(s["label"])}</li>' for s in project["sources"])
    pager = []
    if previous:
        pager.append(f'      <a class="go pager__prev" href="{esc(previous["slug"])}.html">{icon("arrow-left")}'
                     f'<span><span class="label">{esc(previous["year"])}</span>{esc(previous.get("short") or previous["name"])}</span></a>')
    if following:
        pager.append(f'      <a class="go pager__next" href="{esc(following["slug"])}.html">'
                     f'<span><span class="label">{esc(following["year"])}</span>{esc(following.get("short") or following["name"])}</span>{icon("arrow-right")}</a>')
    logo = project["logo"]
    label = f'Current project, iGEM {project["year"]}' if project.get("current") else f'iGEM {project["year"]}'
    n_src = len(project["sources"])
    content = fill((r.TEMPLATES / "project.html").read_text(encoding="utf-8"), {
        "name": esc(project["name"]), "header_label": esc(label),
        "logo_file": esc(logo["file"]), "logo_alt": esc(logo["alt"]),
        "logo_width": esc(logo["width"]), "logo_height": esc(logo["height"]),
        "statement": esc(project["statement"]), "facts": r.facts_html(project),
        "sections": "\n\n".join(blocks),
        "tab_docs": r.register_tab(len(entries) + 1, "Sources", f'{n_src} source{"s" if n_src != 1 else ""}'),
        "links": "\n".join(links), "sources": sources, "pager": "\n".join(pager),
    })
    meta = {"title": f'{project["name"]} – SynBioTeam Stuttgart',
            "description": f'{project["name"]}, iGEM {project["year"]}: {project["summary"]}'}
    write(site, f'projects/{project["slug"]}', meta, content, base="../",
          nav_current="Projects", body_class=f'theme-{project["slug"]}')


def igem_years(projects, meta):
    """Our iGEM years (DESIGN.md §13): one column per year, each a link to its
    project page: a medal stair of three 24px steps filled up to the medal, the
    year with the project's step marker, name, medal, nominations. No logo:
    the name says which project it is (round 7)."""
    cols = []
    for p in sorted(projects, key=lambda x: x["year"]):
        steps = r.MEDAL_STEPS.get(str(p.get("medal")), 0)
        word = meta["in_progress"] if p.get("current") else (str(p["medal"]) if steps else "[not confirmed]")
        cells = "".join(f'<rect class="{"on" if i < steps else "off"}" x="{i * 24 + 0.5}" y="{72 - (i + 1) * 24 + 0.5}" '
                        f'width="23" height="{(i + 1) * 24 - 1}"/>' for i in range(3))
        awards = "".join(f'<span class="years__award">{esc(n)}</span>' for n in r.nominations(p))
        cols.append(
            f'        <li class="years__col theme-{esc(p["slug"])}{" years__col--open" if not steps else ""}">'
            f'<a class="years__link" href="projects/{esc(p["slug"])}.html">'
            f'<svg class="years__stair" viewBox="0 0 72 72" width="72" height="72" aria-hidden="true">{cells}</svg>'
            f'<span class="years__year"><span class="pmark" aria-hidden="true"></span>{esc(p["year"])}</span>'
            f'<span class="years__name">{esc(p.get("short") or p["name"])}</span>'
            f'<span class="years__medal{" gap" if word.startswith("[") else ""}">{esc(word)}</span>{awards}</a></li>')
    count = {k: sum(1 for p in projects if str(p.get("medal")) == k) for k in ("Gold", "Silver", "Bronze")}
    nominated = sum(len(r.nominations(p)) for p in projects)
    summary = meta["years_summary"].format(gold=count["Gold"], silver=count["Silver"], bronze=count["Bronze"], nominations=nominated)
    return "\n".join(cols), summary


def render_igem(site, projects, out="igem", body_class=""):
    meta, _ = front_matter((r.CONTENT / "igem.md").read_text(encoding="utf-8"))
    steps = "\n".join(
        f'        <li class="climb__step">{r.pixel_art(s["pixel"])}<span class="climb__num">{i + 1:02d}</span>'
        f'<strong>{esc(s["term"])}</strong><span>{t(s["text"])}</span></li>' for i, s in enumerate(meta["steps"]))
    villages = "\n".join(
        f'        <li>{(r.TEMPLATES / "villages" / (v["slug"] + ".svg")).read_text(encoding="utf-8").strip()}'
        f'<strong>{esc(v["name"])}</strong><span>{esc(v["text"])}</span></li>' for v in meta["villages"])
    years = [p["year"] for p in projects]
    numbers = {"village_count": len(meta["villages"]), "project_count": len(projects),
               "first_year": min(years), "last_year": max(years)}
    tabs = r.tabs_for(meta, ["steps", "villages", "years"], numbers)
    cols, summary = igem_years(projects, meta)
    content = fill((r.TEMPLATES / "igem.html").read_text(encoding="utf-8"), {
        **tabs,
        "statement": esc(meta["statement"]), "quote": esc(meta["quote"]), "quote_source": esc(meta["quote_source"]),
        "link_href": esc(meta["link"]["href"]), "link_label": esc(meta["link"]["label"]),
        "steps_heading": esc(meta["steps_heading"]), "steps": steps,
        "villages_heading": esc(meta["villages_heading"]), "villages_text": esc(meta["villages_text"]),
        "villages_href": esc(meta["villages_link"]["href"]), "villages_label": esc(meta["villages_link"]["label"]),
        "villages": villages, "villages_credit": esc(meta["villages_credit"]),
        "years_heading": esc(meta["years_heading"]), "years_note": esc(meta["years_note"]),
        "years": cols, "years_summary": esc(summary),
    })
    write(site, out, meta, content, nav_current="iGEM", body_class=body_class)


def render_team(site, out="team", body_class=""):
    meta, _ = front_matter((r.CONTENT / "team.md").read_text(encoding="utf-8"))
    data = read_yaml(r.DATA / "team.yml")
    areas, members = data["areas"], data["members"]
    tabs = r.tabs_for(meta, ["members", "advisors"], {"member_count": len(members), "area_count": len(areas)})
    content = fill((r.TEMPLATES / "team.html").read_text(encoding="utf-8"), {
        **tabs,
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta["eyebrow"]),
        "statement": esc(meta["statement"]), "lede": esc(meta["lede"]), "note": esc(meta["note"]),
        "members_heading": esc(meta["members"]["heading"]), "members_text": t(meta["members"]["text"]),
        "members": member_cards(members, data),
        "advisors_heading": esc(meta["advisors"]["heading"]), "advisors_text": esc(meta["advisors"]["text"]),
        "advisors": advisor_items(data),
    })
    write(site, out, meta, content, nav_current="About", body_class=body_class)


def advisor_items(data):
    return "\n".join(f'        <li class="advisor">{r.pixel_art("person", cell=4)}<span><strong>{t(a["name"])}</strong>'
                     f'<span>{t(a["role"])}</span></span></li>' for a in data.get("advisors", []))


def intro_values(meta):
    return {"statement": esc(meta["statement"]), "lede": t(meta.get("lede", "")),
            "jump_href": esc(meta["jump"]["href"]), "jump_label": esc(meta["jump"]["label"])}


def render_join(site):
    meta, _ = front_matter((r.CONTENT / "join.md").read_text(encoding="utf-8"))
    ap = meta["apply"]
    faq = "\n".join(f'        <details class="faq__item"><summary>{esc(i["q"])}</summary>'
                    f'<div class="faq__answer">{para(i["a"], indent="")}</div></details>' for i in meta["faq"]["items"])
    content = fill((r.TEMPLATES / "join.html").read_text(encoding="utf-8"), {
        **intro_values(meta), **r.tabs_for(meta, ["faq", "apply"], {"faq_count": len(meta["faq"]["items"])}),
        "faq_heading": esc(meta["faq"]["heading"]), "faq": faq,
        "apply_heading": esc(ap["heading"]), "apply_intro": esc(ap["intro"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>'),
        "form": form_html(ap, site), "email": esc(site["email"]), "privacy": t(ap["privacy"]),
    })
    write(site, "join", meta, content, nav_current="Join")


def render_contact(site):
    meta, _ = front_matter((r.CONTENT / "contact.md").read_text(encoding="utf-8"))
    ms = meta["message"]
    routes = "\n".join(
        f'        <li class="route"><p class="label">{esc(i["kicker"])}</p><h3>{esc(i["term"])}</h3>'
        f'<p>{t(i["text"])}</p><p class="route__go">{go(i["link"]["label"], i["link"]["href"])}</p></li>'
        for i in meta["routes"]["items"])
    content = fill((r.TEMPLATES / "contact.html").read_text(encoding="utf-8"), {
        **intro_values(meta), **r.tabs_for(meta, ["routes", "message"], {}),
        "routes_heading": esc(meta["routes"]["heading"]), "routes": routes,
        "message_heading": esc(ms["heading"]), "form": form_html(ms, site),
        "address": "<br>".join(esc(x) for x in [site["legal_name"], site["institute"], site["department"]] + list(site["address"])),
        "email": esc(site["email"]), "privacy": t(ms["privacy"]),
        "socials": "\n".join(f'            <li><a href="{esc(x["href"])}">{icon(x["icon"])}{esc(x["label"])}</a></li>' for x in site["socials"]),
    })
    write(site, "contact", meta, content, nav_current="Contact")


def render_contributors(site, contributors, out="contributors", body_class=""):
    meta, _ = front_matter((r.CONTENT / "contributors.md").read_text(encoding="utf-8"))
    f, press = meta["form"], meta["press"]
    content = fill((r.TEMPLATES / "contributors.html").read_text(encoding="utf-8"), {
        **intro_values(meta),
        **r.tabs_for(meta, ["offer", "form", "current", "press"],
                     {"contributor_count": len(contributors), "press_count": len(press["items"])}),
        "offer_heading": esc(meta["offer"]["heading"]), "offer_text": t(meta["offer"]["text"]), "offer_gap": esc(meta["offer"]["gap"]),
        "form_heading": esc(f["heading"]),
        "form_intro": esc(f["intro"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>'),
        "form": form_html(f, site), "email": esc(site["email"]), "privacy": t(f["privacy"]),
        "current_heading": esc(meta["current_heading"]), "contributors": contributor_items(contributors, cta=meta["cta"]),
        "press_heading": esc(press["heading"]), "press_text": t(press["text"]),
        "press": "\n".join(f'        <li><a class="go" href="assets/{esc(i["file"])}" download>{esc(i["label"])} {icon("arrow-down")}</a>'
                           f'<span class="label">{t(i["note"])}</span></li>' for i in press["items"]),
    })
    write(site, out, meta, content, body_class=body_class)


def render_email_sent(site):
    meta, _ = front_matter((r.CONTENT / "email-sent.md").read_text(encoding="utf-8"))
    content = fill((r.TEMPLATES / "email-sent.html").read_text(encoding="utf-8"), {
        "statement": esc(meta["statement"]), "note": esc(meta["note"]), "edit_prefix": esc(meta["edit_prefix"]),
        "edit_href": esc(meta["edit_link"]["href"]), "edit_label": esc(meta["edit_link"]["label"])})
    write(site, "email-sent", meta, content)


def render_news_list(site, projects):
    """news.html again, after B's render_news: the list gets its own (visually
    hidden) h2, so the headings don't jump from h1 to the rows' h3."""
    meta, _ = front_matter((r.CONTENT / "news.md").read_text(encoding="utf-8"))
    content = fill((r.TEMPLATES / "news-list.html").read_text(encoding="utf-8"), {
        **r.page_values(meta), "list_heading": esc(meta["list_heading"]),
        "items": r.news_rows(r.load_news(projects), meta["types"])})
    write(site, "news", meta, content, nav_current="News")


def render_glossary(site):
    meta, _ = front_matter((r.CONTENT / "glossary.md").read_text(encoding="utf-8"))
    terms = sorted(read_yaml(r.DATA / "glossary.yml"), key=lambda x: x["en"].lower())
    rows = "\n".join(f'      <li class="glossary__row" id="{esc(x["slug"])}"><div class="glossary__col">'
                     f'<h2>{esc(x["en"])}</h2><p>{esc(x["en_text"])}</p></div></li>' for x in terms)
    content = fill((r.TEMPLATES / "glossary.html").read_text(encoding="utf-8"),
                   {"statement": esc(meta["statement"]), "lede": t(meta["lede"]), "rows": rows})
    write(site, "glossary", meta, content)


def render_legal(site):
    for name in ("impressum", "datenschutz", "credits"):
        meta, body = front_matter((r.CONTENT / "legal" / f"{name}.md").read_text(encoding="utf-8"))
        _, sections = r.markdown_sections(body, {})
        blocks = "\n".join(
            f'    <section class="legal__section" aria-labelledby="l{i}"><h2 id="l{i}">{esc(s["heading"])}</h2>\n'
            + "\n".join("      " + gapify(line) for line in s["html"]) + "\n    </section>"
            for i, s in enumerate(sections, start=1))
        after = ""
        if meta.get("after_link"):
            after = f'    <p class="more">{go(meta["after_link"]["label"], meta["after_link"]["href"])}</p>'
        updated = f'<p class="label">{esc(meta["updated"])}</p>' if meta.get("updated") else ""
        content = fill((r.TEMPLATES / "legal.html").read_text(encoding="utf-8"),
                       {"statement": esc(meta["statement"]), "note": esc(meta.get("note", "")),
                        "updated": updated, "sections": blocks, "after": after})
        write(site, name, meta, content)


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
    out = ["\n/* the paper tongue's torn rim (tools/build.py, tongue_detail; DESIGN.md §11.7) */"]
    for p in projects:
        _, _, rim, rim_island = tongue_detail(p["slug"])
        out.append(f'.theme-{p["slug"]} {{ --tongue-rim: {rim}; --tongue-rim-island: {rim_island}; }}')
    return "\n".join(out) + "\n"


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


def copy_folder(folder, dest_root, skip=()):
    """Every file of a source folder into dist/, byte for byte. Never allowed to
    overwrite a file that is already there (a generated one, or one from another folder)."""
    if not folder.exists():
        return
    for src in sorted(folder.rglob("*")):
        rel = src.relative_to(folder)
        if src.is_dir() or src.name == ".DS_Store" or rel.as_posix() in skip:
            continue
        dest = dest_root / rel
        if dest.exists():
            raise SystemExit(f"{folder.name}/{rel.as_posix()} would overwrite "
                             f"dist/{dest.relative_to(SITE).as_posix()}: rename one of them")
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)


def copy_static():
    """static/ goes to dist/ byte for byte (TECH.md §6): the archived wikis,
    send-mail.php with PHPMailer, .htaccess, robots.txt. Never parsed."""
    copy_folder(STATIC, SITE)


# ---------------------------------------------------------------------------
# the overview of all pages (overview.html at the root, git-ignored)
# ---------------------------------------------------------------------------
def render_overview(projects):
    o = read_yaml(SRC / "data" / "overview.yml")

    def li(label, href, dark=True):
        d = f' <a href="dist/{href}?theme=dark">dark</a>' if dark else ""
        return f'    <li><a href="dist/{href}">{esc(label)}</a>{d}</li>'
    pages = "\n".join(li(p["label"], p["href"]) for p in o["pages"])
    proj = "\n".join(li(f'{p["year"]} {p["name"]}', f'projects/{p["slug"]}.html') for p in projects)
    pairs = "\n".join(
        f'    <li><span class="label">{esc(v["id"])}</span> {esc(v["what"])}: '
        f'<a href="dist/{v["href"]}">{esc(o["pair_labels"][0])}</a> / <a href="dist/{v["href2"]}">{esc(o["pair_labels"][1])}</a></li>' for v in o.get("pairs") or [])
    # the copies section only while there are copies to review
    copies = (f'  <h2>{esc(o["pairs_heading"])}</h2>\n  <p class="label">{esc(o["pairs_note"])}</p>\n'
              f'  <ul class="linklist">\n{pairs}\n  </ul>\n') if pairs else ""
    prov = "\n".join(f"    <li>{esc(x)}</li>" for x in o["provisional"] or [])
    # the provisional section only while something is provisional
    provisional = (f'  <h2>{esc(o["provisional_heading"])}</h2>\n  <ul class="linklist">\n{prov}\n  </ul>\n') if prov else ""
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(o["title"])}</title>
  <link rel="icon" href="dist/assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="dist/assets/site.css">
</head>
<body>
<main id="main" class="wrap section">
  <h1 class="statement">{esc(o["title"])}</h1>
  <p class="lede">{esc(o["lede"])}</p>
  <h2>{esc(o["pages_heading"])}</h2>
  <ul class="linklist">
{pages}
  </ul>
  <h2>{esc(o["projects_heading"])}</h2>
  <ul class="linklist">
{proj}
  </ul>
{copies}{provisional}</main>
</body>
</html>
"""
    (ROOT / "overview.html").write_text(page, encoding="utf-8")


# ---------------------------------------------------------------------------
def main():
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(SRC / "assets", SITE / "assets", ignore=shutil.ignore_patterns(".DS_Store"))
    copy_folder(IMAGES, SITE / "assets", skip={"README.md"})    # photos and logos keep their addresses
    copy_folder(MEDIA, SITE / "media", skip={"README.md"})      # CMS uploads, at /media/ as the CMS writes them
    site = read_yaml(r.DATA / "site.yml")
    projects = read_yaml(r.DATA / "projects.yml")
    contributors = read_yaml(r.DATA / "contributors.yml")
    partials = {p.stem: p.read_text(encoding="utf-8").rstrip() for p in sorted((r.CONTENT / "partials").glob("*.html"))}

    # design machinery from Build B: pattern tiles, theme classes (appended to the one stylesheet), favicon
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
    r.write_favicon(SITE / "assets" / "favicon.svg")

    render_home(site, projects, contributors)
    render_about(site)
    render_projects_page(site, projects)
    render_team(site)
    render_igem(site, projects)
    render_join(site)
    render_contact(site)
    render_contributors(site, contributors)
    render_email_sent(site)
    render_glossary(site)
    render_legal(site)
    r.render_news(site, projects, SITE)
    render_news_list(site, projects)
    r.render_404(site, SITE)
    for i, p in enumerate(projects):
        render_project(site, p, projects[i - 1] if i else None, projects[i + 1] if i + 1 < len(projects) else None, partials)
    render_overview(projects)
    hash_stylesheet()
    copy_static()
    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html") if not ARCHIVES.match(p.relative_to(SITE).as_posix()))
    print(f"{len(pages)} pages in dist/:", ", ".join(pages))
    if "--live" in sys.argv[1:]:          # the live build: every check must pass, no gap marker may show
        import subprocess
        sys.exit(subprocess.call([sys.executable, str(HERE / "check.py"), "--live"]))


if __name__ == "__main__":
    main()
