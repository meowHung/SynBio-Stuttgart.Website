"""Markdown (TECH.md §1 item 4): standard Markdown via markdown-it-py, so text
written in Pages CMS (links, bold, numbered lists, images) renders correctly.
Raw HTML is off. The site's own rules stay: '## Heading {Label}' starts a
section with its register tab (a plain '## Heading' too, labelled with the
heading), '{{ include: name }}' inserts a partial, '| ' lines stay apart,
'[GAP: …]' paragraphs are marked, lists get the stairs.
"""

import re

from markdown_it import MarkdownIt

from .common import esc, r
from .images import picture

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
