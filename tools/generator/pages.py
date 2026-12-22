"""One renderer per page (DESIGN.md §12): each reads its text from content/ and its
facts from data/ and fills its template. Plus overview.html, the list of every page."""

import re

from .common import ROOT, SITE, SRC, esc, fill, front_matter, outreach_picture, r, read_yaml
from .design import lettering_marks, logo_lettering
from .parts import (contributor_items, current_of, form_html, gapify, go, icon, member_cards, shown,
                    para, t, write)


# ---------------------------------------------------------------------------
# pages
# ---------------------------------------------------------------------------
def render_404(site):
    """B's 404 page (render.render_404) with every address written from the site root:
    Apache serves it for any missing address at any depth (ErrorDocument 404 /404.html),
    where relative addresses would point one folder too deep (no stylesheet, broken
    links). So it is styled only when served; opened from disk its addresses lead nowhere."""
    r.render_404(site, SITE)
    page = SITE / "404.html"
    text = page.read_text(encoding="utf-8")
    assert "srcset=" not in text, "404.html: srcset needs rewriting too"
    text = re.sub(r'(\s(?:href|src)=")(?![a-zA-Z][a-zA-Z0-9+.-]*:|/|#)', r"\1/", text)
    page.write_text(text, encoding="utf-8")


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
        **r.tabs_for(meta, ["who", "news", "projects", "igem", "contributors"], numbers),   # News second (Hung, 2026-11-26)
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
        "news": r.news_rows(news[: news_meta.get("home_count", 1)], news_meta["types"], empty=news_meta.get("empty", "")),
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
        "text": "\n".join(para(x.replace("{member_count}", str(numbers["member_count"]))) for x in meta["text"]),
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
        "people": member_cards(shown(team["members"])[: meta["people_preview"]], team),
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
        if p.get("instructors"):
            team.append(f'<p class="project__team"><b>Instructors</b> {esc(", ".join(p["instructors"]))}</p>')
        if p.get("advisors"):
            team.append(f'<p class="project__team"><b>Advisors</b> {esc(", ".join(p["advisors"]))}</p>')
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
            # the count, the first portraits, then the supervisors (the professors) and advisors from data/team.yml (Hung, 2026-11-27)
            profs, advisors = team.get("professors") or [], team.get("advisors") or []
            count = project["members"]          # counted in build.py from data/team (Q35)
            def names(people):
                return '<ul class="names">' + "".join(f'<li>{esc(p["name"])}</li>' for p in people) + "</ul>"
            people = []
            for label, group in ((pmeta["supervisors_label"], profs), (pmeta["instructors_label"], advisors)):   # the current team's advisors are its instructors (Hung, 2026-12-01)
                if group:
                    people += [f'<p class="label">{esc(label)}</p>', names(group)]
            sec["html"] += [f'<p class="label">{esc(count)}</p>',
                            f'<ul class="members members--section">\n{member_cards(shown(team["members"])[: pmeta["team_preview"]], team)}\n        </ul>',
                            *people, link]
    # past teams: one or two group photos, the count, the names (if given, with consent) and the supervisors
    if (project.get("team_names") or project.get("supervisors")) and not any(s["label"] == "Team" for s in sections):
        html = []
        photos = [p for p in project.get("team_photos") or [] if p.get("file")]
        if photos:
            figs = "\n".join(zoomable(r.figure(p, cls="pic--framed team-photos__item", base="../", indent="          "), p, site["zoom"])
                             for p in photos[:2])
            html.append(f'<div class="team-photos team-photos--{len(photos[:2])}">\n{figs}\n        </div>')
        html.append(f'<p class="label">{t(project.get("members") or "")}</p>')
        if project.get("team_names"):
            html.append('<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["team_names"]) + "</ul>")
        if project.get("supervisors"):
            html += [f'<p class="label">{esc(pmeta["supervisors_label"])}</p>',
                     '<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["supervisors"]) + "</ul>"]
        if project.get("instructors"):
            html += [f'<p class="label">{esc(pmeta["instructors_label"])}</p>',
                     '<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["instructors"]) + "</ul>"]
        if project.get("advisors"):
            html += [f'<p class="label">{esc(pmeta["advisors_label"])}</p>',
                     '<ul class="names">' + "".join(f"<li>{esc(n)}</li>" for n in project["advisors"]) + "</ul>"]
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
    # outreach log only for events with a real date (F33); an empty date from Pages CMS counts as none
    # (2026-12-22: the CMS form promises "An event without a date is not shown")
    def dated(e):
        d = str(e.get("date") or "").strip()
        return bool(d) and not d.startswith("[")
    events = [e for e in read_yaml(r.DATA / "outreach.yml")
              if e["project"] == project["slug"] and dated(e)
              and not e.get("hidden")]      # hidden: true keeps an event in the data but off the site (Hung, 2026-12-01)
    if events:
        at = next((i for i, s in enumerate(sections) if s["label"] == "Next"), len(entries))
        entries.insert(at, lambda n: outreach_section(events, n, project.get("flyer"), site["zoom"]))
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


def event_photos(e):
    """An event's photos: `photos:` (a list, as Pages CMS writes it) and an older single
    `photo:`, at most two; an empty entry (a CMS field left blank) is no photo."""
    single = e.get("photo")                                   # the older key; also forgiven as a list
    photos = list(e.get("photos") or []) + (list(single) if isinstance(single, list) else [single] if single else [])
    photos = [p for p in photos if (p.get("file") if isinstance(p, dict) else p)]
    if len(photos) > 2:
        raise SystemExit(f'data/outreach: "{e.get("title")}" has {len(photos)} photos; an event shows one or two')
    return photos


def zoomable(figure_html, photo, zoom):
    """A photo with the button that shows it large (assets/zoom.js; Hung, 2026-11-26)."""
    alt = photo.get("alt", "") if isinstance(photo, dict) else ""
    label = f'{zoom["open"]}: {alt}' if alt else zoom["open"]
    button = (f'<button class="pic__zoom" type="button" aria-label="{esc(label)}" '
              f'data-close="{esc(zoom["close"])}">{icon("expand")}</button>')
    return figure_html.replace('<div class="pic__frame">', '<div class="pic__frame">' + button, 1)


def outreach_section(events, number, flyer=None, zoom=None):
    """B's render.outreach_section (DESIGN.md §12c), with one or two photos per event
    (Hung, 2026-11-26): beside the text on wide screens, under it on phones."""
    rows = []
    for e in events:
        def val(key, cls):
            v = str(e.get(key) or "")
            return f'<span class="{cls}{" gap" if v.startswith("[") else ""}">{esc(v)}</span>' if v else ""
        photos = event_photos(e)
        figures = "\n".join(zoomable(r.figure(p, cls="pic--framed pic--quiet log__photo", base="../", indent="            "), p, zoom)
                            if zoom else r.figure(p, cls="pic--framed pic--quiet log__photo", base="../", indent="            ")
                            for p in photos)
        block = (f'          <div class="log__photos log__photos--{len(photos)}">\n{figures}\n          </div>\n') if photos else ""
        rows.append(
            f'        <li class="log__row">\n'
            f'          {val("date", "log__date")}\n'
            f'          {r.pixel_art(outreach_picture(e.get("type")))}\n'
            f'          <div class="log__body"><h3>{esc(e["title"])}</h3>{val("place", "log__place")}'
            f'{val("text", "log__text")}</div>\n'
            + block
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
        + r.register_tab(number, "Outreach", f'{count} event{"s" if count != 1 else ""}') + "\n"
        f'    <div class="wrap">\n'
        f'      <h2 id="outreach-title">Out and about</h2>\n'
        f'      <ol class="log">\n' + "\n".join(rows) + '\n      </ol>\n'
        + flyer_html +
        f'    </div>\n  </section>')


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
    professors = data.get("professors") or []
    tabs = r.tabs_for(meta, ["members", "professors", "advisors"],
                      {"member_count": len(members), "area_count": len(areas), "professor_count": len(professors)})
    content = fill((r.TEMPLATES / "team.html").read_text(encoding="utf-8"), {
        **tabs,
        "eyebrow": "".join(f"<li>{esc(e)}</li>" for e in meta["eyebrow"]),
        "statement": esc(meta["statement"]), "lede": esc(meta["lede"]), "note": f'      <p class="gap">{esc(meta["note"])}</p>' if meta.get("note") else "",
        "members_heading": esc(meta["members"]["heading"]), "members_text": t(meta["members"]["text"]),
        "members": member_cards(shown(members), data),
        "advisors_heading": esc(meta["advisors"]["heading"]), "advisors_text": esc(meta["advisors"]["text"]),
        "professors_heading": esc(meta["professors"]["heading"]), "professors_text": t(meta["professors"]["text"]),
        "professors": people_items(professors),
        "advisors": people_items(data.get("advisors", [])),
    })
    write(site, out, meta, content, nav_current="About", body_class=body_class)


def people_items(people):
    """Professors and advisors: a pixel figure, the name, the institute (data/team.yml)."""
    return "\n".join(f'        <li class="advisor">{r.pixel_art("person", cell=4)}<span><strong>{t(a["name"])}</strong>'
                     f'<span>{t(a.get("institute", ""))}</span></span></li>' for a in people)


def intro_values(meta):
    return {"statement": esc(meta["statement"]), "lede": t(meta.get("lede", "")),
            "jump_href": esc(meta["jump"]["href"]), "jump_label": esc(meta["jump"]["label"])}


def render_join(site):
    meta, _ = front_matter((r.CONTENT / "join.md").read_text(encoding="utf-8"))
    # section 02 in one of three versions (content/apply/ongoing-project|new-project|closed.yml), chosen in join.md
    version = r.CONTENT / "apply" / f'{meta["apply"]}.yml'
    if not version.exists():
        raise SystemExit(f'content/join.md: apply: "{meta["apply"]}"; use one of: '
                         f'{", ".join(sorted(p.stem for p in (r.CONTENT / "apply").glob("*.yml")))} (content/apply/)')
    ap = read_yaml(version)
    privacy = (f'<div class="aside-block">\n          <p class="label">{esc(ap["privacy_label"])}</p>\n'
               f'          <p>{t(ap["privacy"])}</p>\n        </div>') if ap.get("fields") else ""
    faq = "\n".join(f'        <details class="faq__item"><summary>{esc(i["q"])}</summary>'
                    f'<div class="faq__answer">{para(i["a"], indent="")}</div></details>' for i in meta["faq"]["items"])
    content = fill((r.TEMPLATES / "join.html").read_text(encoding="utf-8"), {
        **intro_values(meta), **r.tabs_for(meta, ["faq", "apply"], {"faq_count": len(meta["faq"]["items"])}),
        "faq_heading": esc(meta["faq"]["heading"]), "faq": faq,
        "apply_heading": esc(ap["heading"]), "apply_intro": esc(ap["intro"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>'),
        "form": form_html(ap, site) if ap.get("fields") else "", "email": esc(site["email"]), "privacy_block": privacy,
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
        "offer_heading": esc(meta["offer"]["heading"]), "offer_text": t(meta["offer"]["text"]).replace("{email}", f'<a href="mailto:{esc(site["email"])}">{esc(site["email"])}</a>'),
        "offer_gap": f'\n          <p class="gap">{esc(meta["offer"]["gap"])}</p>' if meta["offer"].get("gap") else "",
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
        "items": r.news_rows(r.load_news(projects), meta["types"], empty=meta.get("empty", ""))})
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
        # an empty "note:" (YAML null) means no note, not the word "None"
        note = f'      <p class="gap legal__note">{esc(meta["note"])}</p>' if meta.get("note") else ""
        content = fill((r.TEMPLATES / "legal.html").read_text(encoding="utf-8"),
                       {"statement": esc(meta["statement"]), "note": note,
                        "updated": updated, "sections": blocks, "after": after})
        write(site, name, meta, content)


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
