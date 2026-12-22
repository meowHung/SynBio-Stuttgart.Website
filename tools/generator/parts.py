"""What every page is made of: text helpers (gap markers, links with arrows), the
page frame that replaces B's base_page, and shared blocks (contributor plates,
member cards, forms)."""

import re

from .common import SITE, esc, fill, r
from .design import page_watermark
from .images import from_root, image_file, image_size, svg_size


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
GAP_RE = re.compile(r"\[(?:GAP|VERIFY|Name|Study programme|Advisor|Role|Institute|Placeholder|Mockup)\b[^\]]*\]")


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
        if s.get("individual") or not s.get("logo"):
            # a person, or a company without a logo (optional in Pages CMS): the category on the plate
            plate = f'<div class="contributor-logo"><span class="label">{esc(s["category"])}</span></div>'
            body = f'<div><h3>{esc(s["name"])}</h3></div>'
            link = ""
            if not s.get("individual") and s.get("url"):
                link = "\n            " + go(f'Visit {s.get("short") or s["name"]}', s["url"], "arrow-up-right")
        else:
            # a bare file name is in images/contributors/; a CMS upload is /media/contributors/<file>
            logo = str(s["logo"])
            src, address = image_file(logo if "/" in logo else f"contributors/{logo}")
            if src.suffix.lower() == ".svg":
                w, h = logo_size(src)
            else:                                                    # a PNG or JPG from the CMS
                vw, vh = image_size(src) if src.exists() else (44, 44)
                w, h = round(44 * vw / vh), 44
            plate = (f'<div class="contributor-logo"><img src="/{esc(address)}" '       # made relative per page (from_root)
                     f'alt="{esc(s["name"])} logo" width="{w}" height="{h}" loading="lazy"></div>')
            body = f'<div><h3>{esc(s["name"])}</h3><p class="label">{esc(s["category"])}</p></div>'
            # the website is optional in Pages CMS (2026-12-22: a save without it stopped every build)
            link = ("\n            " + go(f'Visit {s.get("short") or s["name"]}', s["url"], "arrow-up-right")) if s.get("url") else ""
        items.append(f"          <li>\n            {plate}\n            {body}{link}\n          </li>")
    if cta:
        items.append(f'          <li class="contributor-cta">\n            <div class="contributor-logo">{go(cta["label"], cta["href"])}</div>\n          </li>')
    return "\n".join(items)


def shown(members):
    """The members whose card may appear (Q25, decided A, 2026-11-26): a real person only
    with consent (name and photo); without it they are left off every page, but still
    counted. A placeholder ("[Name]") is no real person: it shows in the preview, and
    the live check stops it (tools/check.py)."""
    return [m for m in members if m.get("consent") or str(m.get("name", "")).startswith("[")]


def member_cards(members, team, base="", indent="        "):
    """Portraits in B's five frames (DESIGN.md §13, Team member), placeholders without photo or consent.
    The list under the name: the person's role first (project lead), then the areas."""
    areas, roles = team["areas"], team.get("roles", {})
    cards = []
    for i, m in enumerate(members):
        for key, known, what in [(k, roles, "role") for k in m.get("roles") or []] + \
                                [(k, areas, "area") for k in m.get("areas") or []]:
            if key not in known:                 # the files are edited by hand: say what is wrong, and where
                wrong = f'an empty "- " line under {what}s' if key is None else f'unknown {what} "{key}"'
                raise SystemExit(f'data/team/{m.get("slug", "?")}.yml: {wrong}; '
                                 f'use one of: {", ".join(known)} (data/team.yml)')
        tags = [roles[k] for k in m.get("roles") or []] + [areas[k] for k in m.get("areas") or []]
        items = "".join(f'<li>{icon(x["icon"])}<span>{esc(x["name"])}</span></li>' for x in tags)
        label = "Role and areas" if m.get("roles") else "Areas"
        cards.append(f'{indent}<li class="member">{r.member_figure(m, i)}<h3>{t(m["name"])}</h3>'
                     f'<p class="member__prog">{programme_line(m, team)}</p><ul class="member__areas" aria-label="{label}">{items}</ul></li>')
    return "\n".join(cards)


def programme_line(m, team):
    """The line under a member's name: the study programme, and the semester where the
    file gives one, as worded in data/team.yml → programme_line ("…, 5th semester")."""
    sem = m.get("semester")
    if sem is None or str(sem).strip() == "":                          # null or '' : not shown
        return t(m["programme"])
    if isinstance(sem, bool) or not str(sem).strip().isdigit() or int(sem) < 1:   # edited by hand: say what is wrong
        raise SystemExit(f'data/team/{m.get("slug", "?")}.yml: semester "{sem}" is not a number; '
                         f"write the semester of study as a number (5 or '5'), or leave it empty")
    sem = int(sem)
    nth = f"{sem}{'th' if 10 <= sem % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(sem % 10, 'th')}"
    return t(team["programme_line"].replace("{programme}", str(m["programme"])).replace("{nth}", nth))


def form_html(spec, site, indent="        "):
    """A form whose fields match send-mail.php (docs/CONTENT.md §8; check.py compares
    them). assets/form.js sends it in the background; without JavaScript it is a
    normal form post and send-mail.php redirects."""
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
        elif fld["type"] == "select":                                  # a dropdown: the first entry asks to choose
            choices = "".join(f'<option value="{esc(o)}">{esc(o)}</option>' for o in fld["options"])
            control = (f'<select id="{iid}" name="{name}"{req}{desc}>'
                       f'<option value="">{esc(f["choose"])}</option>{choices}</select>')
        elif fld["type"] == "file":
            control = (f'<span class="file-box"><input id="{iid}" name="{name}" type="file" accept="{esc(f["accept"])}"{desc}>'
                       f'<button class="file-box__clear" type="button" hidden>{esc(f["remove_file"])}</button></span>')
        else:
            control = f'<input id="{iid}" name="{name}" type="{esc(fld["type"])}"{mx}{auto}{mode}{req}{desc}>'
        wide = " field--wide" if fld["type"] in ("textarea", "file") or fld.get("wide") else ""
        rows.append(f'{indent}  <div class="field{wide}"><label for="{iid}">{esc(fld["label"])}{opt}</label>{control}{hint}</div>')
    enctype = (f' enctype="multipart/form-data" data-max-upload="10485760" data-too-big="{esc(f["too_big"])}"'
               if spec.get("upload") else "")
    error = esc(f["error"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>')
    return (
        f'{indent}<form class="form js-mail-form" id="{fid}Form" action="send-mail.php" method="post"{enctype} data-sending="{esc(f["sending"])}">\n'
        f'{indent}  <input type="hidden" name="form" value="{fid}">\n'
        f'{indent}  <p class="form-notice" hidden>{esc(spec["notice"])}</p>\n'
        + "\n".join(rows) + "\n"
        f'{indent}  <div class="trap" aria-hidden="true"><label>{esc(f["trap"])} '
        f'<input type="text" name="website_url" tabindex="-1" autocomplete="off"></label></div>\n'
        f'{indent}  <div class="form__actions"><button class="button" type="submit">{esc(spec["button"])}</button></div>\n'
        f'{indent}  <p class="form-error" id="formError" role="alert" hidden>{icon("alert")}<span>{error}</span></p>\n'
        f'{indent}</form>'
    )


def current_of(site, projects):
    return next(p for p in projects if p["slug"] == site["current_project"])
