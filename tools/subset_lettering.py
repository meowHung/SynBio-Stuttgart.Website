#!/usr/bin/env python3
"""The lettering fonts as small WOFF2 subsets (DESIGN.md §4, D52).

    python3 tools/subset_lettering.py     (needs PyYAML, fontTools and brotli)

Run it after changing a name or a font in data/lettering.yml.

Reads  data/lettering.yml                 the fonts, and the letters the projects list draws
       fonts/lettering/*.ttf             the full fonts (SIL OFL), not published
Writes assets/fonts/lettering/<font>.woff2          each font cut down to those letters
       fonts/lettering/subset-chars.txt             the letters, so tools/check.py can tell
                                                    when the subsets are out of date

The full fonts weigh about 1.4 MB; the subsets a few KB each, so the projects
page stays under the 500 KB first load (REVIEW.md §9). Every font gets the
same letters (all names together): small enough, and a part may borrow another
font (TAGC's small capitals are set in Oswald).

A font whose licence reserves its name ("Reserved Font Name" in the OFL) is
published under the name in `rename`: a cut-down copy is a modified version.
The copyright and licence entries of the font stay as they are.
"""
import re
from pathlib import Path

import yaml
from fontTools import subset

SRC = Path(__file__).resolve().parent.parent   # the repository root
FULL = SRC / "fonts" / "lettering"
OUT = SRC / "assets" / "fonts" / "lettering"
NAME_IDS = (1, 3, 4, 6, 16, 18, 21, 25)     # family, unique id, full name, PostScript, typographic family, ...


def letters(names):
    """Every character the lettering draws, including text written on a mark."""
    chars = {" "}
    for spec in names.values():
        for part in spec["parts"]:
            chars.update(str(part.get("text", "")))
    return "".join(sorted(chars))


def out_name(file, font):
    if font.get("rename"):
        suffix = "" if len(font["files"]) == 1 else "-" + Path(file).stem.split("-")[-1].lower()
        return re.sub(r"[^a-z0-9]+", "-", font["rename"].lower()).strip("-") + suffix + ".woff2"
    return Path(file).stem.lower() + ".woff2"


def rename(tt, reserved, new):
    """Replace the reserved name in the font's own names, also the named instances
    of a variable font (IDs from 256); a name written without spaces stays without."""
    for rec in tt["name"].names:
        old = rec.toUnicode()
        if (rec.nameID in NAME_IDS or rec.nameID >= 256) and reserved in old:
            value = old.replace(reserved, new)
            rec.string = value.replace(" ", "") if " " not in old else value


def main():
    data = yaml.safe_load((SRC / "data" / "lettering.yml").read_text(encoding="utf-8"))
    text = letters(data["names"])
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.hinting = False                 # 28–36px headings only; hinting is most of the weight
    total = 0
    for key, font in data["fonts"].items():
        licence = (FULL / font["licence"]).read_text(encoding="utf-8")
        reserved = re.findall(r'Reserved Font Names? "([^"]+)"', licence)
        if reserved and not font.get("rename"):
            raise SystemExit(f'{key}: the licence reserves the name "{reserved[0]}"; add `rename` in lettering.yml')
        for file in font["files"]:
            tt = subset.load_font(str(FULL / file), opts)
            sub = subset.Subsetter(opts)
            sub.populate(text=text)
            sub.subset(tt)
            for name in reserved:
                rename(tt, name, font["rename"])
            out = OUT / out_name(file, font)
            subset.save_font(tt, str(out), opts)
            total += out.stat().st_size
            print(f"{key}: {file} -> {out.name} {out.stat().st_size // 1024} KB")
    (FULL / "subset-chars.txt").write_text(text + "\n", encoding="utf-8")
    print(f"{len(text)} characters, {total // 1024} KB in all")


if __name__ == "__main__":
    main()
