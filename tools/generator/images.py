"""Images (TECH.md §2, switch step 2d). Two source folders, one way to name a file:
  images/  photos and logos the team manages, named from images/ ('photos/lab.jpg';
           'images/photos/lab.jpg' works too). Copied into dist/assets/, so their
           addresses stay what they were before the folders were split.
  media/   uploads from Pages CMS, named the way the CMS writes them
           ('/media/news/x.jpg'; .pages.yml: media output /media). Copied to dist/media/.
Every JPEG photo gets its phone and tablet sizes (Pillow, tools/requirements.txt),
and a photo whose data has no width and height gets them from the file, so a
CMS upload needs neither. Without Pillow, pages use the original files.
"""

import re
from urllib.parse import quote, unquote

from .common import ROOT, SITE, esc, r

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


def picture(file, alt, width=None, height=None, base="/", sizes="(min-width: 1024px) 60vw, 100vw"):
    """Replaces render.picture: <picture> with WebP and JPEG sizes, or a plain <img>.
    Takes images/ and media/ files; width and height from the file when not given.
    Without a base, addresses are written from the site root and base_page makes them
    relative to the page (from_root): B's member_figure gives no base, and its portraits
    also appear one folder down, on the current project's page."""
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
    if not str(photo.get("file") or "").strip():                 # a CMS photo field left empty: no photo
        return ""
    photo.setdefault("alt", "")                                  # check.py reports a photo without a description
    if not (photo.get("width") and photo.get("height")):
        src, _ = image_file(photo["file"])
        photo["width"], photo["height"] = image_size(src) if src.exists() else ("", "")
    return _figure(photo, **kwargs)


r.picture, r.figure = picture, figure     # B's figure(), member_figure() and news pages use these too


def from_root(page, base):
    """Addresses written from the site root (/media/…, /assets/…: how the CMS names its
    uploads) become relative to the page, so the site still opens from disk (TECH §1)."""
    def fix(m):
        return m.group(1) + re.sub(r"(^|,\s*)/(?=(?:media|assets)/)", lambda k: k.group(1) + base, m.group(2)) + '"'
    return re.sub(r'(\s(?:src|srcset|href)=")([^"]*)"', fix, page)
