#!/usr/bin/env python3
"""The automatic part of docs/REVIEW.md, run over the built pages.

    python3 tools/check.py [--live] [path/to/send-mail.php]      (default: static/send-mail.php)

--live (used by build.py --live): every [GAP:/[VERIFY: marker on a page is a finding too.

Checks every page in dist/ and the stylesheet, and that the archived wikis in
dist/ are byte-identical to tools/archives.sha256 (TECH §6). Prints one line per finding and
a summary; exit code 1 if anything that must not ship was found. Gap markers
are counted, not failed (the mockup shows them on purpose). Standard library only.
"""
import hashlib
import html
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent   # the repository root
SITE = ROOT / "dist"
CSS = next(iter(sorted((SITE / "assets").glob("site*.css"))), SITE / "assets" / "site.css")   # site.<hash>.css since step 2c
ARCHIVES = re.compile(r"^projects/(dentozym|brobiotics_old)/")   # the archived iGEM wikis (TECH §6)

BANNED = re.compile(r"\b(empower\w*|unlock\w*|seamless\w*|leverag\w*|harness\w*|cutting-edge|innovative|next-generation|"
                    r"state-of-the-art|game-changing|world-class|ultra-sensitive|journey|passionate|revolutioni[sz]\w*|supercharg\w*|unleash\w*)\b", re.I)
BANNED_OK = ["most innovative reactor"]                                   # ANTIPATTERNS §8
EXCLAIM_OK = ["Join our research group!", "as soon as possible!",
              "A confirmation Mail has been sent to your Mailbox!"]        # ANTIPATTERNS §8
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
GLYPH_ARROWS = re.compile(r"[→►▶]|──|&rarr;|&#9662;")
LEFTOVERS = re.compile(r"\bwf-|wireframe|--wf|\bpill\b|Share Tech|Plus Jakarta|Space Grotesk|JetBrains|#8E82FE|#7B6EED|#6455DC", re.I)
GERMAN = ["Tag der Wissenschaft", "Studieninfotag", "Netzwerk Bioverfahrenstechnik"]

# Newsletter text is the writers' own: exclamation marks, the banned words, emoji, typed arrows and
# dots or bullets are only noted there and never stop the build (Hung, 2026-12-22; ANTIPATTERNS §8). It shows on the
# issue pages and as rows in the news list and on the home page.
NEWS_ROW = re.compile(r'<li class="log__row news-row\b.*?</li>', re.S)

findings, notes, gaps = [], [], Counter()


def add(page, what):
    findings.append(f"{page}: {what}")


def check_wording(doc, report):
    """Exclamation marks, banned words, emoji, dots or bullets and typed arrows; report(message) for each."""
    text = visible_text(doc)
    for m in BANNED.finditer(text):
        ctx = text[max(0, m.start() - 40): m.end() + 40]
        if not any(ok in ctx for ok in BANNED_OK):
            report(f'banned word "{m.group(0)}"')
    for m in re.finditer(r"[^.!?\n]{0,60}!", text):
        if not any(ok in text[max(0, m.start() - 20): m.end() + 5] for ok in EXCLAIM_OK):
            report(f'exclamation mark: "…{m.group(0).strip()[-50:]}"')
    if EMOJI.search(text):
        report("emoji")
    if re.search(r"[·•]", text):
        report("middle dot or bullet used as separator")
    if GLYPH_ARROWS.search(re.sub(r"<(script|style)\b.*?</\1>", "", doc, flags=re.S)):
        report("text-glyph arrow")


def target_of(page, path):
    """The file an address on a page points to; one starting with / is read from dist/
    (the 404 page writes its addresses from the site root, since Apache serves it at any depth)."""
    path = unquote(path)
    return (SITE / path.lstrip("/")).resolve() if path.startswith("/") else (page.parent / path).resolve()


def visible_text(doc):
    body = doc.split("<body", 1)[1]
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def form_contract(php):
    """{form: (page, [field names])} from send-mail.php's $FORMS, read as text."""
    text = Path(php).read_text(encoding="utf-8")
    out = {}
    for name, page, block in re.findall(r"'(\w+)'\s*=>\s*\[\s*(?://[^\n]*\s*)?'page'\s*=>\s*'([^']+)'.*?'fields'\s*=>\s*\[(.*?)\]\s*,\s*\]", text, re.S):
        out[name] = (page, re.findall(r"'(\w+)'\s*=>\s*\[", block))
    return out


def php_choices(php):
    """{field: [choices]} from send-mail.php's $CHOICES (the dropdowns), read as text."""
    block = re.search(r"\$CHOICES\s*=\s*\[(.*?)\];", Path(php).read_text(encoding="utf-8"), re.S)
    if not block:
        return {}
    return {name: [a or b for a, b in re.findall(r'"([^"]*)"|\'([^\']*)\'', values)]
            for name, values in re.findall(r"'(\w+)'\s*=>\s*\[(.*?)\]", block.group(1), re.S)}


CHOICES = {}
LENGTHS = {}      # {form: {field: max length}} from send-mail.php; the pages must allow the same


def php_lengths(php):
    """{form: {field: max length}} from send-mail.php's $FORMS, read as text."""
    text = Path(php).read_text(encoding="utf-8")
    out = {}
    for name, block in re.findall(r"'(\w+)'\s*=>\s*\[\s*(?://[^\n]*\s*)?'page'\s*=>\s*'[^']+'.*?'fields'\s*=>\s*\[(.*?)\]\s*,\s*\]", text, re.S):
        out[name] = {f: int(n) for f, n in re.findall(r"'(\w+)'\s*=>\s*\[\s*'(?:[^'\\]|\\.)*'\s*,\s*(\d+)", block)}
    return out


def check_pages(contract):
    # our pages only: the archived wikis are other teams' sites, kept as they are
    pages = sorted(p for p in SITE.rglob("*.html") if not ARCHIVES.match(p.relative_to(SITE).as_posix()))
    for page in pages:
        rel = str(page.relative_to(SITE))
        doc = page.read_text(encoding="utf-8")
        text = visible_text(doc)
        # gap markers and the placeholders of the mockup ([Name], [Study programme], …): the live build stops on any
        gaps[rel] = len(re.findall(r"\[(?:GAP|VERIFY|Name|Study programme|Advisor|Role|Institute|Placeholder|Mockup)\b", text))
        if rel.startswith("news/"):                                # an issue: noted, never blocking
            check_wording(doc, lambda what: notes.append(f"{rel}: {what}"))
        else:
            check_wording(NEWS_ROW.sub(" ", doc), lambda what: add(rel, what))
        if re.search(r'\sstyle="', doc):
            add(rel, "inline style attribute")
        tags = " ".join(re.findall(r"<[^>]+>", doc))           # class names and attributes, not visible text
        if LEFTOVERS.search(tags):
            add(rel, f"wireframe leftover: {LEFTOVERS.search(tags).group(0)}")
        h1 = len(re.findall(r"<h1\b", doc))
        if h1 != 1:
            add(rel, f"{h1} <h1> elements")
        levels = [int(x) for x in re.findall(r"<h([1-6])\b", doc)]
        for a, b in zip(levels, levels[1:]):
            if b > a + 1:
                add(rel, f"heading level skips h{a} → h{b}")
                break
        for img in re.findall(r"<img\b[^>]*>", doc):
            if " alt=" not in img:
                add(rel, f"img without alt: {img[:60]}")
            if " width=" not in img or " height=" not in img:          # the page would jump while it loads
                add(rel, f"img without width and height: {img[:60]}")
        for pic in re.findall(r"<picture>.*?</picture>", doc, re.S):
            if 'alt=""' in pic:                                       # photos (CMS uploads too) need a description
                src = re.search(r'<img\b[^>]*\ssrc="([^"]+)"', pic)
                add(rel, "photo without a description (alt): " + (src.group(1) if src else pic[:60]))
        for tag in re.findall(r"<(?:img|source)\b[^>]*>", doc):       # every image address, srcset included
            urls = re.findall(r'\ssrc="([^"]+)"', tag)
            urls += [u.split()[0] for s in re.findall(r'\ssrcset="([^"]+)"', tag) for u in s.split(",") if u.strip()]
            for url in urls:
                if url.startswith("data:"):
                    continue
                if re.match(r"(?i)([a-z][a-z0-9+.-]*:|//)", url):
                    add(rel, f"image from another server (privacy policy): {url[:60]}")
                elif not target_of(page, html.unescape(url)).exists():
                    add(rel, f"missing image {url}")
        og = re.search(r'<meta property="og:image" content="([^"]*)"', doc)      # messengers need the full address
        own = re.match(r"https://[^/]+/(.+)", og.group(1)) if og else None
        if not own or not (SITE / own.group(1)).is_file():
            add(rel, f"link-preview image must be a full https:// address of a file in dist/: {og.group(1) if og else 'missing'}")
        ids = Counter(re.findall(r'\sid="([^"]+)"', doc))
        for i, n in ids.items():
            if n > 1:
                add(rel, f'duplicate id "{i}" ×{n}')
        for href in re.findall(r'\shref="([^"]+)"', doc):
            if re.match(r"(https?:|mailto:|tel:|data:)", href):
                continue
            path, _, frag = html.unescape(href).partition("#")
            path = path.split("?")[0]
            if path == "":
                if frag and f'id="{frag}"' not in doc:
                    add(rel, f"anchor #{frag} missing")
                continue
            target = target_of(page, path)                        # a CMS file name may hold %20
            if not target.exists():
                add(rel, f"broken link {href}")
            elif frag and target.suffix == ".html" and f'id="{frag}"' not in target.read_text(encoding="utf-8"):
                add(rel, f"anchor {href} missing in target")
        for name in GERMAN:
            if name in text and f'<span lang="de">{name}</span>' not in doc:
                add(rel, f'German name "{name}" without lang="de"')
        for form in re.findall(r"<form\b.*?</form>", doc, re.S):
            fid = re.search(r'name="form" value="(\w+)"', form)
            if not fid:
                add(rel, "form without hidden form field")
                continue
            fid = fid.group(1)
            names = [n for n in re.findall(r'\sname="(\w+)"', form) if n not in ("form", "website_url", "attachment")]
            if "website_url" not in form:
                add(rel, f"{fid}: honeypot website_url missing")
            if 'action="send-mail.php"' not in form or 'method="post"' not in form:
                add(rel, f"{fid}: action or method wrong")
            for name, body in re.findall(r'<select\b[^>]*\sname="(\w+)"[^>]*>(.*?)</select>', form, re.S):
                offered = [html.unescape(v) for v in re.findall(r'<option value="([^"]+)"', body)]
                if CHOICES and offered != CHOICES.get(name):
                    add(rel, f"{fid}: dropdown {name} offers {offered}, send-mail.php accepts {CHOICES.get(name)}")
            if contract and fid not in contract:
                add(rel, f"{fid}: send-mail.php has no form of that name")
            elif contract:
                back, want = contract[fid]
                if names != want:
                    add(rel, f"{fid}: fields {names} != send-mail.php {want}")
                if back != rel:                                # where send-mail.php sends the visitor back on an error
                    add(rel, f"{fid}: send-mail.php returns to {back}, the form is on {rel}")
                for tag in re.findall(r"<(?:input|textarea)\b[^>]*>", form):   # a longer text than the server allows is refused on sending
                    name, mx = re.search(r'\sname="(\w+)"', tag), re.search(r'\smaxlength="(\d+)"', tag)
                    server = LENGTHS.get(fid, {}).get(name.group(1)) if name else None
                    if mx and server and int(mx.group(1)) != server:
                        add(rel, f"{fid}: {name.group(1)} allows {mx.group(1)} characters, send-mail.php {server}")
    return pages


def check_css():
    css = CSS.read_text(encoding="utf-8")
    own = css.split("Project theme classes, generated", 1)[0]      # the generated block may hold palette hex
    own = own.split("Copies under review", 1)[0]                    # copies break rules on purpose until decided
    # the project lettering (D52) is the one documented exception to the type rules:
    # it is checked like the rest, except for weights and font sizes
    start, end = "Project lettering (D52)", "end of project lettering"
    lettering = own[own.index(start): own.index(end)] if start in own else ""
    own = own.replace(lettering, "") if lettering else own

    def clean(text):
        text = re.sub(r":root[^{]*\{[^}]*\}", "", text)              # token blocks may hold hex
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        return re.sub(r'url\("data:[^"]*"\)', "url()", text)
    body, lettering = clean(own), clean(lettering.split("*/", 1)[-1])
    rules = [(r"#[0-9a-fA-F]{3,8}\b", "raw hex outside the tokens"), (r"rgba?\(", "rgba()"),
             (r"box-shadow|text-shadow", "shadow"), (r"gradient\(", "gradient"),
             (r"backdrop-filter|blur\(", "blur"), (r"transition:\s*all", "transition: all"),
             (r"@media[^{]*max-width", "max-width media query"),
             (r"border-radius:(?!\s*(?:var\(--radius\)|0\b))", "radius other than 0")]
    weight = [(r"font-weight:\s*(?:[1-3]00|[7-9]00)\b(?!\s+\d)", "weight outside 400/500/600")]
    for text, checks in ((body, rules + weight), (lettering, rules)):
        for pattern, what in checks:
            for m in re.finditer(pattern, text):
                add("site.css", f"{what}: {text[max(0, m.start() - 30): m.end() + 20].strip()!r}")
    sizes = set(re.findall(r"font-size:\s*([^;}]+)", body))
    allowed = {"var(--t-display)", "var(--t-h1)", "var(--t-h2)", "var(--t-h3)", "var(--t-body)", "var(--t-small)",
               "var(--t-label)", "var(--t-year)", "11px", "22px", "inherit"}
    for s in sorted(sizes - allowed):
        add("site.css", f"font size off the scale: {s.strip()}")
    if body.count("!important"):
        add("site.css", f"!important ×{body.count('!important')} (reduced-motion override)")


def check_lettering():
    """The lettering fonts are subsets (tools/subset_lettering.py): they must hold every
    letter the names in data/lettering.yml draw, and every font the stylesheet loads must exist."""
    try:
        import yaml
    except ImportError:
        return
    src = ROOT
    data = yaml.safe_load((src / "data" / "lettering.yml").read_text(encoding="utf-8"))
    want = {" "} | {c for spec in data["names"].values() for part in spec["parts"] for c in str(part.get("text", ""))}
    manifest = src / "fonts" / "lettering" / "subset-chars.txt"
    have = set(manifest.read_text(encoding="utf-8").rstrip("\n")) if manifest.exists() else set()
    if want - have:
        add("lettering", f"font subsets lack {''.join(sorted(want - have))!r}: run tools/subset_lettering.py")
    for url in re.findall(r'url\("(fonts/lettering/[^"]+)"\)', CSS.read_text(encoding="utf-8")):
        if not (SITE / "assets" / url).exists():
            add("lettering", f"missing font file {url}")


def check_archives():
    """Every file of the archived wikis in dist/ matches tools/archives.sha256, and
    no file is missing or added (an accidental edit must not ship)."""
    manifest = ROOT / "tools" / "archives.sha256"
    if not manifest.exists():
        add("archives", "tools/archives.sha256 is missing")
        return
    want = dict(reversed(line.split("  ", 1)) for line in manifest.read_text(encoding="utf-8").splitlines() if line)
    have = {p.relative_to(SITE).as_posix() for p in SITE.rglob("*") if p.is_file() and ARCHIVES.match(p.relative_to(SITE).as_posix())
            and p.name != ".DS_Store"}
    for rel in sorted(set(want) - have):
        add("archives", f"missing {rel}")
    for rel in sorted(have - set(want)):
        add("archives", f"not in the manifest: {rel}")
    for rel in sorted(have & set(want)):
        if hashlib.sha256((SITE / rel).read_bytes()).hexdigest() != want[rel]:
            add("archives", f"changed: {rel}")


def check_news_sources():
    """A news issue shows only what comes after a '## heading': text written above the
    first heading (easy to do in the CMS) never reaches the page (Q23, decided B). It
    stays in the repository, but nobody would notice, so it is a finding: the live
    build stops until the issue starts with a heading."""
    for path in sorted((ROOT / "content" / "news").glob("*.md")):
        if path.name.startswith("_"):                              # the template, never published
            continue
        text = path.read_text(encoding="utf-8")
        front = re.match(r"---\n.*?\n---\n", text, re.S)            # the front matter: title, date, …
        body = text[front.end():] if front else text
        before = []
        for line in body.splitlines():
            if re.match(r"##\s", line.strip()):
                break
            if line.strip():
                before.append(line.strip())
        if before:
            add(f"content/news/{path.name}", f"text before the first ## heading is not shown on the page: "
                f"start the issue with a heading (\"{before[0][:50]}\")")


PLACEHOLDER = re.compile(r"\[([^\]\n]+)\](?!\()")        # [anything], but not a Markdown link [text](url)


def check_placeholders():
    """Text in square brackets in what people write (news issues; outreach, team and
    contributor entries) is an unfilled placeholder, like "[title of the issue]" in the
    newsletter template. The page check only knows [GAP:, [VERIFY: and a few mockup words,
    so such a placeholder would go live (found 2026-12-22). Live build only: the preview
    may show them. Returns the findings for main() to add when --live."""
    out = []

    def walk(value):
        if isinstance(value, str):
            yield value
        elif isinstance(value, dict):
            for v in value.values():
                yield from walk(v)
        elif isinstance(value, list):
            for v in value:
                yield from walk(v)

    try:
        import yaml
    except ImportError:
        return out
    sources = [p for p in sorted((ROOT / "content" / "news").glob("*.md")) if not p.name.startswith("_")]
    for folder in ("outreach", "team", "contributors"):
        sources += [p for p in sorted((ROOT / "data" / folder).glob("*.yml")) if not p.name.startswith("_")]
    for path in sources:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            front = re.match(r"---\n(.*?)\n---\n", text, re.S)
            data = yaml.safe_load(front.group(1)) if front else {}
            strings = list(walk(data)) + [text[front.end():] if front else text]
        else:
            data = yaml.safe_load(text) or {}
            # entries that never reach a page may keep their notes: a hidden or undated event,
            # a member without consent
            folder = path.parent.name
            if folder == "outreach" and (data.get("hidden") or not str(data.get("date") or "").strip()):
                continue
            if folder == "team" and not data.get("consent"):
                continue
            strings = list(walk(data))
        for s in strings:
            for m in PLACEHOLDER.finditer(s):
                out.append((f"{path.relative_to(ROOT)}", f'placeholder in square brackets: "{m.group(0)[:60]}" (replace it before publishing)'))
    return out


def check_apply_versions(contract):
    """The three versions of Join's section 02 (content/apply/*.yml): the one chosen in
    join.md must exist, and every version with a form must match send-mail.php (fields in
    order, dropdown choices), also the ones not shown now, so switching never breaks a form."""
    try:
        import yaml
    except ImportError:
        return
    folder = ROOT / "content" / "apply"
    join = (ROOT / "content" / "join.md").read_text(encoding="utf-8")
    chosen = re.search(r"^apply:\s*([\w-]+)", join, re.M)
    if not chosen or not (folder / f"{chosen.group(1)}.yml").exists():
        add("content/join.md", f"apply: {chosen.group(1) if chosen else '?'} is not one of {sorted(p.stem for p in folder.glob('*.yml'))}")
    for path in sorted(folder.glob("*.yml")):
        spec = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not spec.get("fields"):
            continue
        names = [f["name"] for f in spec["fields"] if f["name"] != "attachment"]
        if not contract or spec["form"] not in contract:
            add(f"content/apply/{path.name}", f'form "{spec["form"]}" is not in send-mail.php')
            continue
        if names != contract[spec["form"]][1]:
            add(f"content/apply/{path.name}", f"fields {names} != send-mail.php {contract[spec['form']][1]}")
        for f in spec["fields"]:
            server = LENGTHS.get(spec["form"], {}).get(f["name"])
            if f.get("max") and server and f["max"] != server:
                add(f"content/apply/{path.name}", f'{f["name"]} allows {f["max"]} characters, send-mail.php {server}: '
                    f"change both (docs/JOIN-FORM.md)")
            if f["type"] == "select" and CHOICES and list(f["options"]) != CHOICES.get(f["name"]):
                add(f"content/apply/{path.name}", f'dropdown {f["name"]} offers {f["options"]}, send-mail.php accepts {CHOICES.get(f["name"])}')


def check_cms():
    """.pages.yml (Pages CMS) repeats some lists of the data: the team's areas and roles, the
    projects. They must agree, or the CMS offers a value
    the build stops on (or leaves one out). Needs PyYAML; skipped without it."""
    try:
        import yaml
    except ImportError:
        return
    path = ROOT / ".pages.yml"
    if not path.exists():
        return
    cms = {c["name"]: c for c in yaml.safe_load(path.read_text(encoding="utf-8"))["content"]}

    def values(collection, field):
        for f in cms[collection]["fields"]:
            if f["name"] == field:
                return {(v.get("value", v.get("name")) if isinstance(v, dict) else v) for v in f["options"]["values"]}
        return set()

    def compare(what, have, want):
        if have != want:
            add(".pages.yml", f"{what}: CMS offers {sorted(have)}, the data has {sorted(want)}")

    team = yaml.safe_load((ROOT / "data" / "team.yml").read_text(encoding="utf-8"))
    compare("team areas", values("team", "areas"), set(team["areas"]))
    compare("team roles", values("team", "roles"), set(team.get("roles", {})))
    slugs = {yaml.safe_load(p.read_text(encoding="utf-8"))["slug"] for p in (ROOT / "data" / "projects").glob("*.yml")}
    compare("outreach projects", values("outreach", "project"), slugs)
    # the kind of event is free text (2026-12-04): every picture its words can choose must exist
    pictures = set(re.findall(r"^\[([a-z-]+)\]$", (ROOT / "templates" / "pixel-art.txt").read_text(encoding="utf-8"), re.M))
    from generator.common import OUTREACH_WORDS
    for picture in sorted({p for p, _ in OUTREACH_WORDS} | {"event"}) :
        if picture not in pictures:
            add("templates/pixel-art.txt", f'no pixel picture "{picture}" for the outreach log')
    for f in cms["outreach"]["fields"]:
        if f["name"] == "type" and f["type"] != "string":
            add(".pages.yml", "outreach: the kind of event must stay free text (type: string)")
    for c in cms.values():
        if not (ROOT / c["path"]).is_dir():
            add(".pages.yml", f'{c["name"]}: folder {c["path"]} does not exist')


def check_permissions():
    """The web server runs as another user: every file in dist/ must be readable for
    everyone, every folder enterable (a private file came back as 403 on Strato)."""
    import stat
    for p in sorted([SITE] + list(SITE.rglob("*"))):
        mode = p.stat().st_mode
        need = stat.S_IROTH | stat.S_IXOTH if p.is_dir() else stat.S_IROTH
        if mode & need != need:
            add("permissions", f"not readable for the web server: {p.relative_to(ROOT).as_posix()} ({stat.filemode(mode)})")


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    live = "--live" in sys.argv[1:]
    default = ROOT / "static" / "send-mail.php"
    php = args[0] if args else (str(default) if default.exists() else None)
    contract = form_contract(php) if php else None
    CHOICES.update(php_choices(php) if php else {})
    LENGTHS.update(php_lengths(php) if php else {})
    pages = check_pages(contract)
    check_css()
    check_lettering()
    check_archives()
    check_news_sources()
    check_cms()
    check_apply_versions(contract)
    check_permissions()
    if live:
        for page, n in sorted(gaps.items()):
            if n:
                add(page, f"{n} gap/verify marker{'s' if n > 1 else ''}: the live site must not show them")
        for source, message in check_placeholders():
            add(source, message)
    for n in notes:
        print(f"note, does not stop the build: {n}")
    for f in findings:
        print(f)
    print(f"\n{len(pages)} pages, {len(findings)} findings")
    print("gap and verify markers per page: " + ", ".join(f"{p} {n}" for p, n in sorted(gaps.items()) if n))
    if contract:
        print("send-mail.php fields: " + "; ".join(f"{k} ({page}): {', '.join(v)}" for k, (page, v) in contract.items()))
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    main()
