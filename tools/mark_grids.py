#!/usr/bin/env python3
"""The watermark on a project page: the project's own mark as a cell grid
(DESIGN.md §2c; round 12 copy B, chosen in round 13).

Rasterises the marks traced in templates/lettering-marks.svg (octagon,
tooth, drop) and an asterisk for brobiotics* onto a grid 25 cells tall, and
writes templates/watermarks/<slug>.txt in the format of watermark.txt
('#' cell, '.' empty). No dependencies. Run again only if a mark changes.

usage: python3 tools/mark_grids.py      (from the repository root)
"""
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKS = ROOT / "templates" / "lettering-marks.svg"
OUT = ROOT / "templates" / "watermarks"
ROWS = 25          # cells, like the team pictogram (25 x 26)
SAMPLES = 4        # sub-samples per cell side; a cell is on at >= 50 % coverage


def flatten(d):
    """SVG path (absolute M L H V C Q A Z) → list of closed polygons."""
    toks = re.findall(r"[MLHVCQAZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    polys, cur, pos, i, cmd = [], [], (0.0, 0.0), 0, None

    def num():
        nonlocal i
        i += 1
        return float(toks[i - 1])

    while i < len(toks):
        if re.match(r"[MLHVCQAZ]", toks[i]):
            cmd = toks[i]
            i += 1
        if cmd == "M":
            if cur:
                polys.append(cur)
            pos = (num(), num()); cur = [pos]; cmd = "L"
        elif cmd == "L":
            pos = (num(), num()); cur.append(pos)
        elif cmd == "H":
            pos = (num(), pos[1]); cur.append(pos)
        elif cmd == "V":
            pos = (pos[0], num()); cur.append(pos)
        elif cmd == "C":
            p1, p2, p3 = (num(), num()), (num(), num()), (num(), num())
            p0 = pos
            for k in range(1, 25):
                t = k / 24
                cur.append(tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e
                                 for a, b, c, e in zip(p0, p1, p2, p3)))
            pos = p3
        elif cmd == "Q":
            p1, p2 = (num(), num()), (num(), num())
            p0 = pos
            for k in range(1, 25):
                t = k / 24
                cur.append(tuple((1 - t) ** 2 * a + 2 * (1 - t) * t * b + t * t * c for a, b, c in zip(p0, p1, p2)))
            pos = p2
        elif cmd == "A":   # endpoint → centre parametrisation (SVG 1.1, F.6.5), rotation 0
            rx, ry, _rot, large, sweep = num(), num(), num(), num(), num()
            x2, y2 = num(), num()
            x1, y1 = pos
            dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
            lam = dx * dx / (rx * rx) + dy * dy / (ry * ry)
            if lam > 1:
                rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
            num_ = rx * rx * ry * ry - rx * rx * dy * dy - ry * ry * dx * dx
            co = math.sqrt(max(0.0, num_ / (rx * rx * dy * dy + ry * ry * dx * dx)))
            if large == sweep:
                co = -co
            cxp, cyp = co * rx * dy / ry, -co * ry * dx / rx
            cx, cy = cxp + (x1 + x2) / 2, cyp + (y1 + y2) / 2
            a1 = math.atan2((dy - cyp) / ry, (dx - cxp) / rx)
            a2 = math.atan2((-dy - cyp) / ry, (-dx - cxp) / rx)
            da = a2 - a1
            if sweep and da < 0:
                da += 2 * math.pi
            if not sweep and da > 0:
                da -= 2 * math.pi
            for k in range(1, 49):
                a = a1 + da * k / 48
                cur.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
            pos = (x2, y2)
        elif cmd == "Z":
            if cur:
                polys.append(cur)
            cur = []
            cmd = None
    if cur:
        polys.append(cur)
    return polys


def winding(x, y, poly):
    w = 0
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if y1 <= y < y2 and (x2 - x1) * (y - y1) - (x - x1) * (y2 - y1) > 0:
            w += 1
        elif y2 <= y < y1 and (x2 - x1) * (y - y1) - (x - x1) * (y2 - y1) < 0:
            w -= 1
    return w


def inside(x, y, polys, rule):
    if rule == "evenodd":
        return sum(1 for p in polys if winding(x, y, p) != 0) % 2 == 1
    return sum(winding(x, y, p) for p in polys) != 0


def grid(polys, rule="nonzero"):
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    x0, y0, w, h = min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)
    cell = h / ROWS
    cols = max(1, round(w / cell))
    x0 -= (cols * cell - w) / 2               # centre the shape on the columns
    rows = []
    for r in range(ROWS):
        line = ""
        for c in range(cols):
            hits = sum(inside(x0 + (c + (i + 0.5) / SAMPLES) * cell, y0 + (r + (j + 0.5) / SAMPLES) * cell, polys, rule)
                       for i in range(SAMPLES) for j in range(SAMPLES))
            line += "#" if hits * 2 >= SAMPLES * SAMPLES else "."
        rows.append(line)
    while rows and "#" not in rows[0]:      # a thin tip can leave empty rows
        rows.pop(0)
    while rows and "#" not in rows[-1]:
        rows.pop()
    return rows


def asterisk():
    """Six blunt arms, like the asterisk of the brobiotics* wordmark."""
    polys, half_w, half_l = [], 2.0, 12.5
    for deg in (0, 60, 120):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = [(-half_w, -half_l), (half_w, -half_l), (half_w, half_l), (-half_w, half_l)]
        polys.append([(12.5 + x * ca - y * sa, 12.5 + x * sa + y * ca) for x, y in pts])
    return polys


def symbol_paths(sym):
    svg = MARKS.read_text(encoding="utf-8")
    body = re.search(rf'<symbol id="{sym}"(.*?)</symbol>', svg, re.S).group(1)
    return re.findall(r' d="([^"]+)"', body)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = {
        "brobiotics": ("asterisk of the brobiotics* wordmark (drawn, not traced)", asterisk(), "nonzero"),
        "tagc": ("lt-octagon (TAGC)", [p for d in symbol_paths("lt-octagon") for p in flatten(d)], "evenodd"),
        "dentozym": ("lt-tooth (DentoZym)", flatten(symbol_paths("lt-tooth")[0]), "nonzero"),
        "lac-man": ("lt-drop (LAC-MAN), without the lettering inside", flatten(symbol_paths("lt-drop")[0]), "nonzero"),
    }
    for slug, (what, polys, rule) in jobs.items():
        rows = grid(polys, rule)
        head = [f"; Watermark mark (DESIGN §2c): {what}, {len(rows[0])} x {len(rows)} cells.",
                "; Made by tools/mark_grids.py from templates/lettering-marks.svg. '#' cell, '.' empty."]
        (OUT / f"{slug}.txt").write_text("\n".join(head + rows) + "\n", encoding="utf-8")
        print(slug, f"{len(rows[0])}x{len(rows)}", sum(l.count("#") for l in rows), "cells")
        print("\n".join(rows))


if __name__ == "__main__":
    main()
