#!/usr/bin/env python3
"""
The OS/7 brand — docs/BRAND-PLAN.md BR1–BR8, as code.

    brand.py write      regenerate every derived file from the master: the two
                        beside it in brand/, and the copies the image consumes
    brand.py verify     each of those is what the master makes, byte for byte
    brand.py show       the tokens, and the contrast numbers BR4 was decided on

ONE SOURCE. brand/os7-wordmark.svg is the mark (BR1). This module reads it,
validates that it still has the four shapes it is supposed to have, and derives
everything else from them: the white variant for the Setup field, the tile for
icon sizes, the login screen's lockup, and the copy of the tile that LOGO=os7
names in the image. Nothing derived is ever edited by hand; `write` regenerates
it and installer/testing/check-brand.py requires the result byte for byte
(BR6).

It sits beside palette.py and imports it, because the one colour the brand
shares with the product's screens - the Setup field - must not be spelled a
second time. palette.py's FIELD is the field; this file does not know the
number.

No dependencies beyond the standard library, for the same reason palette.py
has none: it runs in the build container and on either host.
"""
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import palette  # noqa: E402
import brand_raster  # noqa: E402
import leonardo  # noqa: E402  - the desktop's ground, from Leonardo's tokens

REPO = os.path.dirname(os.path.dirname(HERE))
BRAND_DIR = os.path.join(REPO, "brand")

MASTER_NAME = "os7-wordmark.svg"
WHITE_NAME = "os7-wordmark-white.svg"
TILE_NAME = "os7-tile.svg"

# ---------------------------------------------------------------------------
# The tokens (BR4). Two inks, and the two grounds they were decided against.
# ---------------------------------------------------------------------------
ORANGE = "#ff6912"                  # up in blue's orange - DECISIONS.md "Branding"
INK = "#ffffff"                     # the mark on the Setup field
DARK = "#0a0d12"                    # the website's page colour, the orange's home ground
FIELD = palette.hexc(palette.FIELD)  # #0057ad, from the one place it lives
# The login screen's ground since 2026-12-01: Leonardo's palette.depth, read
# from brand/leonardo/leonardo.tokens.json rather than spelled here.
DEPTH = leonardo.colour(leonardo.load(), "palette.depth")   # #0a1a33

TOKENS = {"orange": ORANGE, "ink": INK, "dark": DARK, "field": FIELD, "depth": DEPTH}

# (name, ground, ink, floor, must_pass). The third row is REQUIRED TO FAIL: it
# is the measurement that made the white variant necessary, and if the field
# ever changed so that orange cleared 4.5:1 on it, the rule would need
# re-deciding and the check should say so rather than quietly pass.
CONTRAST_RULES = [
    ("orange on the dark ground", DARK, ORANGE, 4.5, True),
    ("white on the Setup field", FIELD, INK, 7.0, True),
    ("orange on the Setup field", FIELD, ORANGE, 4.5, False),
    # The login screen on Leonardo's depth: orange clears the floor there, so
    # BR4's rule ("decided by the ground") gives the mark its own colour back.
    ("orange on the login ground (Leonardo depth)", DEPTH, ORANGE, 4.5, True),
    ("white on the login ground (up in blue's wordmark)", DEPTH, INK, 4.5, True),
]

# The tile (BR5): the website's favicon geometry, kept to the digit so that the
# tile here and the favicon there are one shape. check-brand.py recomputes
# where these put the 7's centre and requires (32, 32) within 0.05.
TILE_SIZE = 64
TILE_RADIUS = 12
TILE_SCALE = 0.664
TILE_TX = -65.07
TILE_TY = 9.16

# ---------------------------------------------------------------------------
# The consumers in the image (BRAND-PLAN §4): what `write` writes there and
# what check-brand.py and check-image.py hold. Repository-relative.
#
#   "tile"    a byte copy of brand/os7-tile.svg - the icon LOGO=os7 names,
#             which hook 0035 also rasterises into the interim boot splash
#   "lockup"  render_login_lockup() over the master and the vendor file -
#             what the login screen draws
#
# The two ubuntu-logo-text files arrived from the quality-of-life work
# (BUILD-NOTES #169) on the same day as this list, written as a fifth mark: a
# <text> in DejaVu Sans on the old tile. gnome-control-center reads those two
# paths for Settings > About and never LOGO=, and their own comment said they
# meant to show "what upstream GNOME would have shown from LOGO=" - which is
# the tile. So they are the tile, byte for byte, and os7-desktop-theme's preinst
# keeps the account of the diversion that the old file's comment carried.
# ---------------------------------------------------------------------------
CONSUMERS = [
    ("the app icon LOGO=os7 names",
     "build/config/includes.chroot/usr/share/icons/hicolor/scalable/apps/os7.svg",
     "tile"),
    ("the login screen's mark",
     "build/packages/os7-desktop-theme/tree/usr/share/pixmaps/os7-logo-login.svg",
     "lockup"),
    ("Settings > About, light style (gnome-control-center hard-codes the path)",
     "build/packages/os7-desktop-theme/tree/usr/share/pixmaps/ubuntu-logo-text.svg",
     "tile"),
    ("Settings > About, dark style (gnome-control-center hard-codes the path)",
     "build/packages/os7-desktop-theme/tree/usr/share/pixmaps/ubuntu-logo-text-dark.svg",
     "tile"),
    ("up in blue's wordmark in the image, verbatim from brand/upinblue/",
     "build/packages/os7-desktop-theme/tree/usr/share/pixmaps/upinblue-logo.svg",
     "vendor"),
]

# The vendor mark: up in blue's wordmark, white, from Leonardo's brand/ folder
# (upinblue/leonardo v0.1.1), copied verbatim - Leonardo: "Only the files in
# brand/ are used" and "NEVER rebuild, retype, distort ... or recolor the
# logo". White is one of the three combinations it allows: white on depth.
VENDOR_REL = "brand/upinblue/upinblue-wordmark-white.svg"

# The lockup's geometry. The natural size is what gnome-shell's LoginDialog
# draws (load_file_sync at -1, -1 times the scale factor - read out of
# libshell-18.so for an earlier file), so LOCKUP_WIDTH IS the pixels drawn.
#
# 240 px and not the 216 it was: Leonardo's wordmark has a MINIMUM size,
# 120 px wide on screen, below which the short form "uib" must be used. The
# wordmark is 520 of the 880 viewBox units, so 240 px draws it at 141.8 px.
# At 216 px it would have been 127.6 - legal, but with nothing to spare.
LOCKUP_WIDTH, LOCKUP_HEIGHT = 240, 108
LOCKUP_VIEW_W, LOCKUP_VIEW_H = 880, 396
LOCKUP_SCALE = 2.7           # the OS/7 wordmark: cap height 48 -> 129.6 units
LOCKUP_CAP_FOOT = 180        # where its cap line's foot lands
VENDOR_VIEW = (476, 119)     # upinblue-wordmark-*.svg's viewBox, checked on read
VENDOR_WIDTH = 520           # viewBox units
VENDOR_TOP = 246             # 66 units below the OS/7 foot: Leonardo's clear
                             # space is 2x the stroke (15 units here) or 6 % of
                             # the logo width (31); this is more than either
VENDOR_MIN_PX = 120          # Leonardo, Brand: the wordmark's minimum on screen

# ---------------------------------------------------------------------------
# The boot splash (BRAND-PLAN BR8): the mark as Plymouth sprites, rendered by
# brand_raster.py from the master's four shapes, into the theme directory the
# os7-console package ships on BOTH architectures.
#
# Each shape is its own sprite on a canvas the size of the whole mark, so the
# script places all four at one point and animates them one by one without
# knowing where any shape sits inside the mark.
#
# SCALE 3 is the native size: 510x216 px, which the script scales DOWN to about
# a quarter of the screen width (Plymouth's Image.Scale is bilinear; scaling up
# would blur, scaling down does not). 2560 px wide is the first width at which
# the mark would be drawn at more than native size, and it is then capped.
#
# The progress bar and the password field are the same frame: 20 blocks in the
# Windows 2000 idiom while the machine boots, bullets in their place while it
# asks for the disk passphrase. Its geometry is integer pixels at native size,
# and the four numbers the script needs to lay blocks and bullets out are
# required by check-brand.py to agree with the ones here.
# ---------------------------------------------------------------------------
SPLASH_REL = "build/packages/os7-console/tree/usr/share/plymouth/themes/os7"
SPLASH_SCALE = 3
BAR_FRAME = 3          # the frame's line, px
BAR_PAD = 3            # between the frame and the blocks
BLOCKS = 20
BLOCK_W, BLOCK_H, BLOCK_GAP = 22, 18, 3
BAR_W = 2 * (BAR_FRAME + BAR_PAD) + BLOCKS * BLOCK_W + (BLOCKS - 1) * BLOCK_GAP   # 509
BAR_H = 2 * (BAR_FRAME + BAR_PAD) + BLOCK_H                                      # 30
BULLET, BULLET_GAP = 12, 6
BULLET_INSET = (BAR_H - BULLET) // 2                                             # 9

# What os7.script must say, by name — check-brand.py reads the script for these.
SPLASH_LAYOUT = {
    "block_count": BLOCKS,
    "block_inset": BAR_FRAME + BAR_PAD,
    "block_pitch": BLOCK_W + BLOCK_GAP,
    "bullet_inset": BULLET_INSET,
    "bullet_pitch": BULLET + BULLET_GAP,
}

START_TAG = re.compile(r"<svg\b[^>]*>", re.S)
SVG_NS = "{http://www.w3.org/2000/svg}"


# ---------------------------------------------------------------------------
# Reading the master
# ---------------------------------------------------------------------------
def read_text(path):
    # newline="" so that the bytes compared later are the bytes on disk.
    with open(path, encoding="utf-8", newline="") as handle:
        return handle.read()


def write_text(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def master_path(brand_dir=BRAND_DIR):
    return os.path.join(brand_dir, MASTER_NAME)


def normalise_d(d):
    """A path's `d` with its whitespace collapsed - the geometry, not the layout."""
    return " ".join(d.split())


def strip_ns(tag):
    return tag[len(SVG_NS):] if tag.startswith(SVG_NS) else tag


def shapes_of(text):
    """
    The shapes of a mark, in document order, with their group's paint
    attributes folded in and every `d` normalised:

        [(tag, {attribute: value}), ...]

    This is what two copies of the mark are compared by. It deliberately
    ignores comments, the <title>, width/height and anything outside the
    groups - those may differ between the master and a consumer without the
    MARK differing. Groups nest in the vendor's file, so it descends.
    """
    root = ET.fromstring(text)
    out = []

    def walk(node, paint):
        for child in node:
            tag = strip_ns(child.tag)
            if tag == "g":
                walk(child, {**paint, **child.attrib})
            elif tag in ("ellipse", "path", "rect", "circle", "polygon", "line"):
                attrs = dict(paint)
                for key, value in child.attrib.items():
                    attrs[key] = normalise_d(value) if key == "d" else value
                out.append((tag, attrs))

    for group in root:
        if strip_ns(group.tag) == "g":
            walk(group, dict(group.attrib))
    return out


def view_box(text):
    """The root's viewBox as four floats."""
    root = ET.fromstring(text)
    return [float(v) for v in root.attrib["viewBox"].split()]


def validate_master(text):
    """
    The master has exactly the shapes BR1 says it has: a stroked O and S, a
    filled slash and 7. Returns them as a dict by name. Raises ValueError with
    a sentence when it does not - the generators refuse rather than derive a
    file from something that is not the mark.
    """
    shapes = shapes_of(text)
    if len(shapes) != 4:
        raise ValueError(f"the master has {len(shapes)} shapes, not the four of BR1")
    tags = [tag for tag, _ in shapes]
    if tags != ["ellipse", "path", "path", "path"]:
        raise ValueError(f"the master's shapes are {tags}, not ellipse, path, path, path")
    o, s, slash, seven = shapes
    for name, (_, attrs) in (("O", o), ("S", s)):
        if attrs.get("fill") != "none" or attrs.get("stroke") != ORANGE:
            raise ValueError(f"the {name} is not stroked in {ORANGE}")
    for name, (_, attrs) in (("slash", slash), ("7", seven)):
        if attrs.get("fill") != ORANGE or "stroke" in attrs:
            raise ValueError(f"the {name} is not filled in {ORANGE}")
    return {"O": o[1], "S": s[1], "slash": slash[1], "7": seven[1]}


def split_master(text):
    """
    -> (head, shapes_block)

    head is everything up to and including </title>; shapes_block is everything
    after the master's own comment up to </svg>. The derived files keep the
    head and the block and replace the comment, so that a derived file is the
    master with one colour changed and nothing else - which is what makes the
    byte-for-byte rule mean something.
    """
    start = START_TAG.search(text)
    if not start:
        raise ValueError("no <svg> start tag")
    title_end = text.index("</title>", start.end()) + len("</title>")
    comment_start = text.index("<!--", title_end)
    comment_end = text.index("-->", comment_start) + len("-->")
    block = text[comment_end:text.rindex("</svg>")]
    return text[:title_end], block.lstrip("\n")


# ---------------------------------------------------------------------------
# The derived files
# ---------------------------------------------------------------------------
GENERATED = """<!--
  GENERATED by build/lib/brand.py from {source}. Do not edit this file:
  change the master and run `python3 build/lib/brand.py write`.
  installer/testing/check-brand.py requires it to be that output byte for byte.

{what}
-->
"""


def generated_comment(what, source="os7-wordmark.svg"):
    return GENERATED.format(what=what.rstrip("\n"), source=source)


WHITE_WHAT = """\
  THE WHITE VARIANT (BRAND-PLAN BR4): the wordmark's geometry, unchanged, with
  the orange replaced by white. It exists because the mark is drawn for a dark
  ground and the login screen stands on the Setup field, #0057ad, where orange
  is 2.5:1 and unreadable; white there is above 7:1. These are the two inks the
  mark has. Where the ground is dark, use the master; where it is the field,
  use this."""

TILE_WHAT = """\
  THE TILE (BRAND-PLAN BR5): the 7 from the wordmark, the same polygon, scaled
  by {scale} into a {size}-unit tile with a {radius}-unit corner and reversed
  out of the brand orange. It is the mark at icon size - the favicon on the
  website, and what LOGO=os7 in /etc/os-release names on the image, where it
  lives as a byte copy at usr/share/icons/hicolor/scalable/apps/os7.svg and is
  also rasterised by hook 0035 into plymouth's bgrt fallback until the boot
  splash has a theme of its own (BR8).

  It is the 7 alone and not the wordmark because the wordmark is 2.4 times as
  wide as it is tall: rendered into a 16px favicon it would be about six pixels
  of cap height, which is illegible. A tile with one figure on it is the shape
  that survives that size, and the 7 is the half of "OS/7" nothing else in a
  browser tab or an icon grid looks like."""

LOCKUP_WHAT = """\
  THE LOGIN SCREEN'S MARK (BRAND-PLAN BR4, BR6): the OS/7 wordmark, and up in
  blue's wordmark beneath it, on the greeter's ground - Leonardo's depth,
  {depth}, set in /usr/share/gdm/dconf/95-os7-login-screen beside the key that
  names this file. The only thing that decides that it is shown at all is that
  key: /org/gnome/login-screen/logo. docs/BUILD-NOTES.md #110.

  WHY ORANGE. BR4 decides the ink by the ground. On the Setup field, #0057ad,
  orange is {orange_on_field}:1 and the mark had to be white; on depth it is
  {orange_on_depth}:1, above the 4.5:1 floor, so the mark wears its own colour.

  UP IN BLUE'S WORDMARK is upinblue-wordmark-white.svg from brand/upinblue/
  (Leonardo's brand folder), its {n} paths verbatim under one transform - white
  on depth is {ink_on_depth}:1 and one of the three combinations Leonardo
  allows. It is {vendor_px:.1f} px wide at this file's natural size, above
  Leonardo's 120 px minimum for the wordmark; below that the short form "uib"
  would be required instead. No opacity, no rule beside it: Leonardo forbids
  effects on the logo, and separates by space rather than by lines.

  THE SIZE IS NOT A GUESS. gnome-shell's LoginDialog._updateLogoTexture loads
  this file at natural size (-1, -1) times the HiDPI scale factor - so width
  and height here ARE the pixels drawn, with the viewBox fixing nothing but
  the aspect ratio.

  THE OS/7 WORDMARK is the master's four shapes under one transform: scale
  {scale}, so cap height 48 becomes {cap:g} units, with the cap line's foot on
  y={foot}, centred.

  WHY THIS COMMENT IS INSIDE THE <svg> ELEMENT: because a comment above it
  blanked this very screen on a real machine (#111). GdkPixbuf decides whether
  a file is an image by sniffing a 256-byte prefix; `<svg` past byte 256 and
  load_file_sync throws inside LoginDialog, which then does not exist."""


def render_white(master_text):
    validate_master(master_text)
    head, block = split_master(master_text)
    return (head + "\n" + generated_comment(WHITE_WHAT) + "\n"
            + block.replace(ORANGE, INK) + "</svg>\n")


def render_tile(master_text):
    seven = validate_master(master_text)["7"]["d"]
    size, radius = TILE_SIZE, TILE_RADIUS
    what = TILE_WHAT.format(scale=TILE_SCALE, size=size, radius=radius)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" '
        f'width="{size}" height="{size}"\n'
        '     role="img" aria-label="OS/7">\n'
        '  <title>OS/7</title>\n'
        + generated_comment(what) +
        f'  <rect width="{size}" height="{size}" rx="{radius}" fill="{ORANGE}"/>\n'
        f'  <path transform="translate({TILE_TX}, {TILE_TY}) scale({TILE_SCALE})" '
        f'fill="{INK}"\n'
        f'        d="{seven}"/>\n'
        '</svg>\n'
    )


def vendor_paths(vendor_text):
    """
    The vendor mark's <path> elements, in document order and byte for byte.

    The file is checked to be the shape this lockup was laid out for - its
    viewBox and a single white group - so a different file in brand/upinblue/
    fails here rather than being drawn at the wrong size.
    """
    box = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', vendor_text)
    if not box or (float(box.group(1)), float(box.group(2))) != VENDOR_VIEW:
        raise ValueError(f"the vendor file's viewBox is not 0 0 {VENDOR_VIEW[0]} {VENDOR_VIEW[1]}")
    if '<g fill="#FFFFFF">' not in vendor_text:
        raise ValueError('the vendor file is not the white wordmark (no <g fill="#FFFFFF">)')
    paths = re.findall(r"<path\b[^>]*/>", vendor_text)
    if not paths:
        raise ValueError("the vendor file has no <path> elements")
    return paths


def lockup_transform(master_text):
    """Where the wordmark goes in the lockup: centred, cap foot on LOCKUP_CAP_FOOT."""
    shapes = validate_master(master_text)
    _, _, width, _ = view_box(master_text)
    o = shapes["O"]
    cap_foot = float(o["cy"]) + float(o["ry"]) + float(o["stroke-width"]) / 2
    tx = (LOCKUP_VIEW_W - width * LOCKUP_SCALE) / 2
    ty = LOCKUP_CAP_FOOT - cap_foot * LOCKUP_SCALE
    return tx, ty


def vendor_px():
    """The wordmark's width on screen at the lockup's natural size."""
    return VENDOR_WIDTH / LOCKUP_VIEW_W * LOCKUP_WIDTH


def render_login_lockup(master_text, vendor_text):
    shapes = validate_master(master_text)
    paths = vendor_paths(vendor_text)
    tx, ty = lockup_transform(master_text)
    o = shapes["O"]
    cap = (float(o["cy"]) + float(o["ry"]) + float(o["stroke-width"]) / 2
           - (float(o["cy"]) - float(o["ry"]) - float(o["stroke-width"]) / 2))
    if vendor_px() < VENDOR_MIN_PX:
        raise ValueError(f"up in blue's wordmark would be {vendor_px():.1f} px, "
                         f"below Leonardo's {VENDOR_MIN_PX} px minimum")
    what = LOCKUP_WHAT.format(
        depth=DEPTH,
        orange_on_field=f"{contrast(FIELD, ORANGE):.2f}",
        orange_on_depth=f"{contrast(DEPTH, ORANGE):.2f}",
        ink_on_depth=f"{contrast(DEPTH, INK):.2f}",
        vendor_px=vendor_px(), scale=LOCKUP_SCALE,
        cap=cap * LOCKUP_SCALE, foot=LOCKUP_CAP_FOOT, n=len(paths))
    transform = f'transform="translate({tx:g} {ty:g}) scale({LOCKUP_SCALE})"'
    vscale = VENDOR_WIDTH / VENDOR_VIEW[0]
    vx = (LOCKUP_VIEW_W - VENDOR_WIDTH) / 2
    vendor = "\n".join(f"    {p}" for p in paths)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" version="1.1"\n'
        f'     width="{LOCKUP_WIDTH}" height="{LOCKUP_HEIGHT}" '
        f'viewBox="0 0 {LOCKUP_VIEW_W} {LOCKUP_VIEW_H}">\n'
        '  <title>OS/7 - up in blue</title>\n'
        + generated_comment(what, source="os7-wordmark.svg and upinblue-wordmark-white.svg") +
        '\n'
        '  <!-- OS/7, the product: the wordmark, in its own orange (BR4). -->\n'
        f'  <g {transform} fill="none" stroke="{ORANGE}" '
        f'stroke-width="{o["stroke-width"]}" stroke-linecap="{o["stroke-linecap"]}">\n'
        f'    <ellipse cx="{o["cx"]}" cy="{o["cy"]}" rx="{o["rx"]}" ry="{o["ry"]}"/>\n'
        f'    <path d="{shapes["S"]["d"]}"/>\n'
        '  </g>\n'
        f'  <g {transform} fill="{ORANGE}">\n'
        f'    <path d="{shapes["slash"]["d"]}"/>\n'
        f'    <path d="{shapes["7"]["d"]}"/>\n'
        '  </g>\n'
        '\n'
        '  <!-- up in blue, the maker: upinblue-wordmark-white.svg, its paths verbatim. -->\n'
        f'  <g transform="translate({vx:g} {VENDOR_TOP}) scale({vscale:.6g})" fill="{INK}">\n'
        f'{vendor}\n'
        '  </g>\n'
        '</svg>\n'
    )


DERIVED = [
    (WHITE_NAME, render_white),
    (TILE_NAME, render_tile),
]


def _scaled(points, s):
    return [(x * s, y * s) for x, y in points]


def splash_sprites(master_text):
    """
    name -> (width, height, rows): every PNG the boot splash theme ships, from
    the master's four shapes and the bar geometry above. Pure function of the
    master; brand_raster.py does the pixels.
    """
    shapes = validate_master(master_text)
    _, _, vw, vh = view_box(master_text)
    s = SPLASH_SCALE
    w, h = int(round(vw * s)), int(round(vh * s))
    orange, ink = hex_to_rgb(ORANGE), hex_to_rgb(INK)

    o = shapes["O"]
    ring = brand_raster.ellipse_ring(float(o["cx"]) * s, float(o["cy"]) * s,
                                     float(o["rx"]) * s, float(o["ry"]) * s,
                                     float(o["stroke-width"]) * s)
    spine = [_scaled(p, s) for p, _ in brand_raster.parse_path(shapes["S"]["d"])]
    s_loops = [brand_raster.stroke_outline(p, float(shapes["S"]["stroke-width"]) * s)
               for p in spine]
    slash = [_scaled(p, s) for p, _ in brand_raster.parse_path(shapes["slash"]["d"])]
    seven = [_scaled(p, s) for p, _ in brand_raster.parse_path(shapes["7"]["d"])]

    def sprite(loops, width, height, colour):
        cov = brand_raster.fill(loops, width, height)
        return width, height, brand_raster.to_rgba(cov, width, height, colour)

    f = BAR_FRAME
    frame = [brand_raster.rect(0, 0, BAR_W, BAR_H),
             brand_raster.rect(f, f, BAR_W - f, BAR_H - f)[::-1]]
    return {
        "o.png": sprite(ring, w, h, orange),
        "s.png": sprite(s_loops, w, h, orange),
        "slash.png": sprite(slash, w, h, orange),
        "seven.png": sprite(seven, w, h, orange),
        "frame.png": sprite(frame, BAR_W, BAR_H, ink),
        "block.png": sprite([brand_raster.rect(0, 0, BLOCK_W, BLOCK_H)],
                            BLOCK_W, BLOCK_H, orange),
        "bullet.png": sprite([brand_raster.rect(0, 0, BULLET, BULLET)],
                             BULLET, BULLET, ink),
    }


def sprite_matches(path, want):
    """Does the PNG at `path` decode to exactly these pixels? (False when absent or unreadable.)"""
    if not os.path.exists(path):
        return False
    try:
        with open(path, "rb") as handle:
            got = brand_raster.decode_png(handle.read())
    except (ValueError, OSError, Exception):  # zlib.error is not a ValueError
        return False
    return got == want


def write_sprites(repo_root, master_text):
    """
    Write each sprite whose PIXELS differ from what is on disk. A file whose
    pixels already match is left alone, so running `write` on a host whose zlib
    compresses differently does not rewrite eight binaries for nothing.
    """
    written = []
    for name, want in splash_sprites(master_text).items():
        path = os.path.join(repo_root, SPLASH_REL, name)
        if sprite_matches(path, want):
            continue
        width, height, rows = want
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as handle:
            handle.write(brand_raster.encode_png(width, height, rows))
        written.append(name)
    return written


def render_consumer(kind, master_text, vendor_text):
    if kind == "tile":
        return render_tile(master_text)
    if kind == "lockup":
        return render_login_lockup(master_text, vendor_text)
    if kind == "vendor":
        return vendor_text
    raise ValueError(f"unknown consumer kind {kind!r}")


# ---------------------------------------------------------------------------
# Geometry questions the check asks (BR1's "the weight is one number")
# ---------------------------------------------------------------------------
def path_points(d):
    """Every coordinate pair in a path of M/L/C/Z commands, in order."""
    numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", d)]
    return list(zip(numbers[0::2], numbers[1::2]))


def bbox(points):
    xs = [x for x, _ in points]
    ys = [y for _, y in points]
    return min(xs), min(ys), max(xs), max(ys)


def tile_centre(d):
    """Where the tile's transform puts the 7's bounding-box centre."""
    x0, y0, x1, y1 = bbox(path_points(d))
    cx = TILE_TX + TILE_SCALE * (x0 + x1) / 2
    cy = TILE_TY + TILE_SCALE * (y0 + y1) / 2
    return cx, cy


def hex_to_rgb(value):
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def contrast(ground, ink):
    return palette.ratio(hex_to_rgb(ground), hex_to_rgb(ink))


# ---------------------------------------------------------------------------
# The commands
# ---------------------------------------------------------------------------
def write(brand_dir=BRAND_DIR, repo_root=REPO):
    master = read_text(master_path(brand_dir))
    vendor = read_text(os.path.join(repo_root, VENDOR_REL))
    for name, render in DERIVED:
        write_text(os.path.join(brand_dir, name), render(master))
        print(f"    wrote brand/{name}")
    for _, rel, kind in CONSUMERS:
        write_text(os.path.join(repo_root, rel), render_consumer(kind, master, vendor))
        print(f"    wrote {rel}")
    written = write_sprites(repo_root, master)
    print(f"    splash sprites in {SPLASH_REL}: "
          + (", ".join(written) + " written" if written else "all already the master's pixels"))


def verify(brand_dir=BRAND_DIR, repo_root=REPO):
    """
    Each derived file - in brand/ and in the image's tree - is byte for byte
    what the master makes. Returns the list of stale ones.
    """
    master = read_text(master_path(brand_dir))
    vendor_path = os.path.join(repo_root, VENDOR_REL)
    vendor = read_text(vendor_path) if os.path.exists(vendor_path) else None
    stale = []

    def compare(path, label, wanted):
        if not os.path.exists(path):
            print(f"    FAIL {label}: missing")
            stale.append(label)
            return
        same = read_text(path) == wanted
        print(f"    {'ok  ' if same else 'FAIL'} {label}: "
              f"{'is' if same else 'is NOT'} the master's output")
        if not same:
            stale.append(label)

    for name, render in DERIVED:
        compare(os.path.join(brand_dir, name), f"brand/{name}", render(master))
    for _, rel, kind in CONSUMERS:
        if kind == "lockup" and vendor is None:
            print(f"    FAIL {rel}: the vendor file is missing at {vendor_path}")
            stale.append(rel)
            continue
        compare(os.path.join(repo_root, rel), rel, render_consumer(kind, master, vendor))
    for name, want in splash_sprites(master).items():
        label = f"{SPLASH_REL}/{name}"
        same = sprite_matches(os.path.join(repo_root, SPLASH_REL, name), want)
        print(f"    {'ok  ' if same else 'FAIL'} {label}: "
              f"{'decodes to' if same else 'does NOT decode to'} the master's pixels")
        if not same:
            stale.append(label)
    return stale


def show():
    print("  tokens")
    for name, value in TOKENS.items():
        print(f"    {name:8} {value}")
    print("  contrast (BR4)")
    for name, ground, ink, floor, must_pass in CONTRAST_RULES:
        r = contrast(ground, ink)
        verdict = "passes" if r >= floor else "fails"
        wanted = "and must" if must_pass else "and must NOT"
        print(f"    {name}: {ink} on {ground} = {r:.2f}:1, floor {floor}:1 - {verdict}, {wanted}")
    master = read_text(master_path())
    tx, ty = lockup_transform(master)
    print("  lockup")
    print(f"    wordmark at translate({tx:g} {ty:g}) scale({LOCKUP_SCALE}), "
          f"natural size {LOCKUP_WIDTH}x{LOCKUP_HEIGHT}")
    print(f"    up in blue's wordmark {vendor_px():.1f} px wide (Leonardo minimum {VENDOR_MIN_PX})")


def main(argv):
    if len(argv) < 2 or argv[1] not in ("write", "verify", "show"):
        print(__doc__)
        return 2
    if argv[1] == "write":
        write()
        return 0
    if argv[1] == "verify":
        return 1 if verify() else 0
    show()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
