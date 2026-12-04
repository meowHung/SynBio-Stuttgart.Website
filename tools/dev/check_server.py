#!/usr/bin/env python3
"""Check an uploaded copy of the site from outside (TECH.md §4): every page by its
clean address and by .html, the redirects, the archives, the 404 page at any depth,
the blocked files. One line per check; exit code 1 if any check fails.

    python3 tools/dev/check_server.py BASE_URL [DIST]
        BASE_URL  https://igem-stuttgart.de/htatest-site   the test folder
                  https://igem-stuttgart.de                  after the switch
        DIST      the build that was uploaded (default dist/; dist-htatest/ for the test);
                  each answer's <title> is compared with the page that should answer

Only reads public addresses, with a plain User-Agent. Standard library only.
Run it with /usr/bin/python3 (Apple's, uses the Mac's certificates): the python.org
Python fails every HTTPS address until its "Install Certificates.command" has run.
"""
import html
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urljoin, urlparse

UA = "Mozilla/5.0 (site check)"
ARCHIVES = re.compile(r"^projects/(dentozym|brobiotics_old)/")
results = []


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None                     # report redirects instead of following them


OPENER = urllib.request.build_opener(NoRedirect)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with OPENER.open(req, timeout=30) as resp:
            return resp.status, resp.headers, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read()


def title_of(data):
    m = re.search(rb"<title>(.*?)</title>", data, re.S)
    return html.unescape(m.group(1).decode("utf-8", "replace")).strip() if m else ""


def record(ok, what, got):
    results.append(ok)
    print(f"{'ok  ' if ok is True else 'WARN' if ok == 'warn' else 'FAIL'}  {what:58} {got}")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    base = sys.argv[1].rstrip("/")
    dist = Path(sys.argv[2] if len(sys.argv) > 2 else "dist")
    root = urlparse(base)
    prefix = root.path                                  # "" or "/htatest-site"

    def page_title(file):
        return title_of((dist / file).read_bytes())

    def expect_page(path, file, status=200):
        code, _, body = fetch(base + path)
        want = page_title(file)
        got = title_of(body)
        record(code == status and got == want, f"{path} → {status} {file}", f"{code} {got[:40]}")
        return body

    def expect_redirect(path, target):
        code, headers, _ = fetch(base + path)
        loc = headers.get("Location", "")
        where = urlparse(urljoin(base + path, loc))
        ok = code == 301 and where.netloc == root.netloc and where.path == prefix + target
        if ok and where.scheme != root.scheme:
            ok = "warn"                                  # works, but one more hop through http
        record(ok, f"{path} → 301 {target}", f"{code} {loc}")

    def expect_status(path, test, label):
        code, headers, _ = fetch(base + path)
        record(test(code), f"{path} → {label}", f"{code} {headers.get('Content-Type', '')}")
        return code, headers

    # every page by its clean address (200, the right page) and by .html (301 to the clean one)
    pages = sorted(p.relative_to(dist).as_posix() for p in dist.rglob("*.html")
                   if not ARCHIVES.match(p.relative_to(dist).as_posix()) and p.name != "404.html")
    for file in pages:
        clean = "/" if file == "index.html" else "/" + file[:-5]
        expect_page(clean, file)
        expect_redirect("/" + file, clean)
    expect_redirect("/index", "/")

    # a trailing slash, and pages that share their name with a folder
    expect_redirect("/about/", "/about")
    expect_redirect("/projects/", "/projects")
    expect_redirect("/projects/aralex/", "/projects/aralex")
    expect_redirect("/news/", "/news")

    # the archived wikis: served as they are, no redirect
    for name in ("dentozym", "brobiotics_old"):
        index = dist / "projects" / name / f"index_{name}.html"
        if index.exists():
            expect_page(f"/projects/{name}/index_{name}.html", index.relative_to(dist).as_posix())
            other = next((p for p in sorted((dist / "projects" / name).rglob("*")) if p.is_file() and p.suffix != ".html"), None)
            if other:
                expect_status("/" + other.relative_to(dist).as_posix(), lambda c: c == 200, "200 (archive file)")

    # the removed ARALEX wiki copy (2026-12-04): its addresses go to the project page
    for old in ("projects/aralex/index_aralex.html", "projects/aralex/results.html",
                "projects/aralex/assets/teams/5829/images/alex-icon.webp"):
        expect_redirect("/" + old, "/projects/aralex")

    # old Build A addresses
    for old, new in (("LOTP/index_LOTP", "lutp"), ("TAGC/index_TAGC", "tagc"), ("PhyCoVi/index_PhyCoVi", "phycovi"),
                     ("lac-man/index_lac-man", "lac-man"), ("tardisun/index_tardisun", "tardisun"),
                     ("brobiotics/index_brobiotics", "brobiotics")):
        expect_redirect(f"/projects/{old}.html", f"/projects/{new}")
    expect_redirect("/sponsor", "/contributors")
    expect_redirect("/sponsor.html", "/contributors")
    # addresses of the site that was online until the switch (old checkout, Sept 2026)
    for old, new in (("BDO/index_BDO.html", "/projects/lutp"), ("AGBC/index_AGBC.html", "/projects/tagc"),
                     ("VNOO/index_VNOO.html", "/projects/phycovi"), ("aralex/index_aralex.html", "/projects/aralex"),
                     ("brobiotics/index_brobiotics.html", "/projects/brobiotics"),
                     ("dentozym/index_dentozym.html", "/projects/dentozym"), ("lac-man/index_lac-man.html", "/projects/lac-man"),
                     ("tardisun/index_tardisun.html", "/projects/tardisun"), ("brobiotics.html", "/projects/brobiotics"),
                     ("project2.html", "/projects"), ("project3.html", "/projects")):
        expect_redirect("/" + old, new)

    # the 404 page, also deep down, with a stylesheet that loads
    for path in ("/does-not-exist", "/projects/does-not/exist/deep"):
        body = expect_page(path, "404.html", status=404)
        css = re.search(rb'<link rel="stylesheet" href="([^"]+)"', body)
        if css:
            url = urljoin(base + path, css.group(1).decode())
            code, _, _ = fetch(url)
            record(code == 200, f"  its stylesheet loads", f"{code} {urlparse(url).path}")
        else:
            record(False, "  its stylesheet loads", "no stylesheet link in the answer")

    # the stylesheet and a font, with the right types
    css = next((dist / "assets").glob("site.*.css"))
    expect_status(f"/assets/{css.name}", lambda c: c == 200, "200 text/css")
    font = next((dist / "assets" / "fonts").rglob("*.woff2"), None)
    if font:
        expect_status("/" + font.relative_to(dist).as_posix(), lambda c: c == 200, "200 (font)")

    # security headers (static/.htaccess), on a page and on an error page
    wanted = {
        "Strict-Transport-Security": "max-age=31536000",
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "SAMEORIGIN",
        "Content-Security-Policy": "frame-ancestors 'self'",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    }
    for path in ("/", "/does-not-exist"):
        _, headers, _ = fetch(base + path)
        for name, value in wanted.items():
            got = headers.get(name) if headers else None
            record(got == value, f"{path} header {name}", got or "missing")

    # www → the address without www, same path (only for the real domain)
    if root.netloc == "igem-stuttgart.de":
        for path in ("/about", "/projects/aralex/"):
            code, headers, _ = fetch(f"https://www.igem-stuttgart.de{prefix}{path}")
            loc = headers.get("Location", "") if headers else ""
            want = f"https://igem-stuttgart.de{prefix}{path}"
            record(code == 301 and loc == want, f"www{prefix}{path} → 301 without www", f"{code} {loc}")

    # never served
    expect_status("/.git/config", lambda c: c == 404, "404")
    expect_status("/.htaccess", lambda c: c in (403, 404), "403 or 404")
    expect_status("/mail-config.php", lambda c: c in (403, 404), "403 or 404")

    failed = sum(1 for x in results if x is False)
    warned = sum(1 for x in results if x == "warn")
    print(f"\n{len(results)} checks, {failed} failed, {warned} warnings  ({base})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
