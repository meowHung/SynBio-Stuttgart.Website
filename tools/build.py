#!/usr/bin/env python3
"""Build the SynBioTeam website.

    python3 tools/build.py            preview: gap markers show, as in the mockup
    python3 tools/build.py --live     the same build, then tools/check.py --live: fails (exit 1)
                                      on any finding or any [GAP:/[VERIFY: marker (TECH.md §1)
    (Python 3.12 or newer; packages in tools/requirements.txt; Pillow makes photo sizes)

Reads   content/ data/ templates/ assets/ images/ media/ static/ (the repository root, TECH.md §2)
Writes  dist/                    the site: opens from disk, no server needed (git-ignored)
        overview.html            overview of every page and any copies under review (git-ignored)

This file holds the order of the build. The generator itself is in tools/generator/
(see its __init__.py): B's tools/render.py is imported unchanged for the design
machinery, and the modules there replace parts of it and render the fused pages of
docs/DESIGN.md §12. Every string on a page comes from content/ or data/.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# importing the modules applies their replacements to Build B's render.py
from generator import markdown  # noqa: E402,F401  (render.markdown_sections)
from generator.common import ARCHIVES, SITE, SRC, STATIC, r, read_yaml  # noqa: E402
from generator.design import hash_stylesheet, write_design  # noqa: E402
from generator.images import IMAGES, MEDIA  # noqa: E402
from generator.pages import (render_404, render_about, render_contact, render_contributors,  # noqa: E402
                             render_email_sent, render_glossary, render_home, render_igem, render_join,
                             render_legal, render_news_list, render_overview, render_project,
                             render_projects_page, render_team)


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


def readable_for_the_server():
    """Every folder 755 and file 644 in dist/. The web server runs as another user;
    a source file that is private on the Mac (600) kept that mode in dist/, rsync
    carried it to Strato, and the server answered 403 (2026-11-25, the .htaccess test)."""
    SITE.chmod(0o755)
    for p in SITE.rglob("*"):
        p.chmod(0o755 if p.is_dir() else 0o644)


def check_files_readable():
    """Before building: every news issue's top part and every data file must be valid YAML.
    A broken one (a missing quotation mark, a wrong indent) used to stop the build with a
    message that named no file; people edit these on GitHub and in Pages CMS (2026-12-22)."""
    import yaml
    problems = []
    for path in sorted((SRC / "content" / "news").glob("*.md")) + sorted((SRC / "data").rglob("*.yml")):
        text = path.read_text(encoding="utf-8")
        start = 0
        if path.suffix == ".md":
            if not text.startswith("---\n") or "\n---\n" not in text[4:]:
                problems.append(f"{path.relative_to(SRC)}: the top part must start and end with a line '---'")
                continue
            text, start = text[4:text.index("\n---\n", 4)], 1      # line 1 is the opening '---'
        try:
            yaml.safe_load(text)
        except yaml.YAMLError as e:
            mark = getattr(e, "problem_mark", None)
            where = f" at line {mark.line + 1 + start} or just before" if mark else ""
            problems.append(f"{path.relative_to(SRC)}: this file can't be read{where} "
                            f"({getattr(e, 'problem', None) or e}); often a missing or extra "
                            f"quotation mark, or a wrong indent")
    if problems:
        raise SystemExit("\n".join(problems))


def main():
    check_files_readable()
    if SITE.exists():
        shutil.rmtree(SITE)
    shutil.copytree(SRC / "assets", SITE / "assets", ignore=shutil.ignore_patterns(".DS_Store"))
    copy_folder(IMAGES, SITE / "assets", skip={"README.md"})    # photos and logos keep their addresses
    copy_folder(MEDIA, SITE / "media", skip={"README.md"})      # CMS uploads, at /media/ as the CMS writes them
    site = read_yaml(r.DATA / "site.yml")
    projects = read_yaml(r.DATA / "projects.yml")
    contributors = read_yaml(r.DATA / "contributors.yml")
    # the current project's team line is counted from data/team, so the projects list, the facts and
    # the Team section always agree (Hung, 2026-11-27, Q35)
    team = read_yaml(r.DATA / "team.yml")
    count = r.front_matter((r.CONTENT / "projects.md").read_text(encoding="utf-8"))[0]["current_count"]
    for p in projects:
        if p.get("current"):
            p["members"] = count.format(members=len(team["members"]), supervisors=len(team.get("professors") or []),
                                        advisors=len(team.get("advisors") or []))
    partials = {p.stem: p.read_text(encoding="utf-8").rstrip() for p in sorted((r.CONTENT / "partials").glob("*.html"))}

    # design machinery from Build B: pattern tiles, theme classes (appended to the one stylesheet), favicon
    write_design(projects)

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
    render_404(site)
    for i, p in enumerate(projects):
        render_project(site, p, projects[i - 1] if i else None, projects[i + 1] if i + 1 < len(projects) else None, partials)
    render_overview(projects)
    hash_stylesheet()
    copy_static()
    readable_for_the_server()
    pages = sorted(p.relative_to(SITE).as_posix() for p in SITE.rglob("*.html") if not ARCHIVES.match(p.relative_to(SITE).as_posix()))
    print(f"{len(pages)} pages in dist/:", ", ".join(pages))
    if "--live" in sys.argv[1:]:          # the live build: every check must pass, no gap marker may show
        import subprocess
        sys.exit(subprocess.call([sys.executable, str(HERE / "check.py"), "--live"]))


if __name__ == "__main__":
    main()
