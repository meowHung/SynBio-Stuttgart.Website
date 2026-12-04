"""Shared by every module: the paths, Build B's render.py (imported unchanged and
adjusted by assignment), reading data/, and the parts of B the fusion switched off."""

import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent      # tools/
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))
import render as r  # noqa: E402  (Build B's generator, unchanged)

ROOT = TOOLS.parent         # the repository root
SRC = ROOT                  # sources live at the root (TECH.md §2)
SITE = ROOT / "dist"        # output, git-ignored; never written into the sources
STATIC = ROOT / "static"    # copied to dist/ byte for byte (TECH.md §6)
ARCHIVES = re.compile(r"^projects/(dentozym|brobiotics_old)/")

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
# decisions that switch off parts of B (FUSION.md §3)
# ---------------------------------------------------------------------------
r.gloss_start = lambda base="": r.GLOSS.update(active=False)    # F28: no glossary links in the text
r.line_figure = lambda slug, caption="": ""                     # F20: line figures after team review

# outreach event types beyond B's four: an exchange with another iGEM team (2026-11-26)
r.OUTREACH_PIXELS["exchange"] = "exchange"

# Since 2026-12-04 the kind of event is free text (Hung: not limited to a fixed list; Pages CMS
# dropdowns can't take new values). Its words choose the pixel picture; a kind no rule knows gets
# the general event picture (a calendar page), never silently the school one.
OUTREACH_WORDS = [
    ("girls-day", ("girls",)),
    ("school", ("school", "schule", "pupil", "class")),
    ("study-day", ("study", "studien", "open day", "information day", "infotag")),
    ("science-day", ("science", "wissenschaft", "fair", "museum", "festival")),
    ("exchange", ("exchange", "meetup", "meet-up", "igem", "team", "conference", "jamboree")),
]


def outreach_picture(kind):
    k = str(kind or "").strip().lower()
    if k in r.OUTREACH_PIXELS:                 # the old keys (school, girls-day, …)
        return r.OUTREACH_PIXELS[k]
    for picture, words in OUTREACH_WORDS:
        if any(w in k for w in words):
            return picture
    return "event"
