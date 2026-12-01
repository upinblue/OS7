#!/usr/bin/env python3
"""
Leonardo on OS/7: the ONE token file, turned into what each toolkit can read.

    python3 build/lib/leonardo.py write     regenerate every output below
    python3 build/lib/leonardo.py verify    exit 1 if any output is stale
    python3 build/lib/leonardo.py show      the values and the contrast table

THE SOURCE is brand/leonardo/leonardo.tokens.json, a verbatim copy of
upinblue/leonardo's tokens at the tag named in LEONARDO_VERSION below. It is
never edited here: a new Leonardo release is copied over it and this file is
run again.

THE OUTPUTS, and why there are four of them. No two toolkits on this desktop
read the same format, and every one of them has to wear the same colours:

  gtk-3.0/gtk.css         a block of @define-color between two markers; the
                          rest of the file is hand-written and names only these
  os7-theme/gtk-4.0/os7-classic.css
                          the whole file: libadwaita's own colour names, light,
                          then dark under @media (prefers-color-scheme: dark).
                          It is also what colours Mutter's frames around X11
                          and XWayland windows - mutter-x11-frames is a GTK 4
                          client - so it is the title bar of every OS/7 app
  src/OS7.Ui/Theme/Tokens.axaml
                          the whole file: colours per theme variant, spacing,
                          radii, densities, sizes, the type roles, motion
  src/OS7.Ui/Theme/FluentPalette.axaml
                          the whole file: Avalonia's Fluent theme with its two
                          palettes filled from the same tokens

GNOME Shell's stylesheet has no variables at all, so gnome-shell.css stays
hand-written and installer/testing/check-gui-tokens.py requires every colour
literal in it to be one of these tokens.

This replaces the hand-kept pair (gtk.css and Tokens.axaml, held equal by a
check) that the Windows 2000 palette lived in until 2026-12-01. That pair was
docs/GUI-APPS-PLAN.md G9's open question 2 - "which file is the source?" - and
the answer is: neither; a third one, and both are generated from it.

WHAT IS DELIBERATELY NOT GENERATED. Leonardo's status colours
(theme.*.statusCritical and friends) carry $extensions.platforms = web and
presentation: the native outputs do not contain them and the platform's own
error/warning/success colours stay. On this desktop that is libadwaita's and
Fluent's. The web-only focus and accent-state colours are skipped for the
same reason. Leonardo: "A token with $extensions.platforms exists only in the
outputs it names."
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import palette  # noqa: E402  - the one WCAG ratio in this repository

REPO = os.path.dirname(os.path.dirname(HERE))

# The tag of upinblue/leonardo the token file was copied from, and its commit.
# Fetched 2026-12-01 with `gh api repos/upinblue/leonardo/contents/...?ref=v0.1.1`.
LEONARDO_VERSION = "v0.1.1"
LEONARDO_COMMIT = "43df43345ef208f486dbf5412c9029dd7b2fa3d1c7"

TOKENS_REL = "brand/leonardo/leonardo.tokens.json"
GTK3_REL = "build/packages/os7-desktop-theme/tree/usr/share/themes/OS7-Classic/gtk-3.0/gtk.css"
GTK4_REL = "build/packages/os7-desktop-theme/tree/usr/share/os7-theme/gtk-4.0/os7-classic.css"
AXAML_REL = "src/OS7.Ui/Theme/Tokens.axaml"
FLUENT_REL = "src/OS7.Ui/Theme/FluentPalette.axaml"
LOGO_REL = "src/OS7.Ui/Brand/UpInBlue.axaml"
CS_REL = "src/OS7.Ui/Theme/LeonardoTokens.cs"
# up in blue's marks, from Leonardo's brand/ folder, verbatim. The ONE place a
# logo enters the applications; the geometry below is their path data, joined.
WORDMARK_SVG = "brand/upinblue/upinblue-wordmark-brand.svg"
SHORTFORM_SVG = "brand/upinblue/upinblue-shortform-brand.svg"

BEGIN = "/* BEGIN leonardo.py - generated, do not edit between these markers */"
END = "/* END leonardo.py */"

# ---------------------------------------------------------------------------
# The OS/7 dialect.
#
# Leonardo has a dialect per platform and none for a Linux desktop. Two facts
# decide this one, both recorded in docs/SESSION-LEONARDO-DESKTOP.md:
#
#   THE TYPEFACE. Leonardo: "Native apps use the system typeface of their
#   platform", and Inter is the typeface of standalone web and documents. On
#   OS/7 the platform is OS/7's own desktop, and since 2026-12-01 its system
#   typeface IS Inter (fonts-inter, from the pinned archive), so the native
#   rule and the Inter rule land on the same face rather than fighting.
#
#   THE METRICS. A desktop application in epx, not a web page in rem: the
#   Windows column's sizes, line heights and weights, which are also the ones
#   Leonardo's Fluent grid was drawn against. Display roles use Inter Display
#   the way Windows uses Segoe UI Variable Display.
# ---------------------------------------------------------------------------
FONT_TEXT = "Inter"
FONT_DISPLAY = "Inter Display"
FONT_MONO = "Cascadia Mono"
# Fallbacks matter more for Avalonia than for GTK: fontconfig substitutes in
# silence, Avalonia does not, and an application that cannot find its face
# must still draw.
FALLBACK = "DejaVu Sans, Liberation Sans, sans-serif"
FALLBACK_MONO = "DejaVu Sans Mono, Liberation Mono, monospace"

ROLES = ["placeName", "view", "section", "body", "meta"]
ROLE_KEY = {"placeName": "place_name", "view": "view", "section": "section",
            "body": "body", "meta": "meta"}
# Avalonia's FontWeight names for the CSS numbers Leonardo uses.
WEIGHT_NAME = {300: "Light", 350: "SemiLight", 400: "Normal", 600: "SemiBold"}

# The theme colours every output carries, in Leonardo's own order.
THEME_COLOURS = ["accent", "onAccent", "link", "selection", "surface", "surfaceAlt",
                 "textPrimary", "textSecondary", "textTertiary", "strokeSubtle",
                 "strokeStrong", "chart"]
PALETTE_COLOURS = ["depth", "near", "brand", "far", "haze", "sky", "white"]

# (what, ground token, ink token, floor). WCAG 2.x: 4.5:1 for text, 3:1 for a
# non-text boundary a user has to see. Asked of BOTH variants. A failure here
# is a failure of the build, because a palette that reads badly is not a
# palette this product ships.
CONTRAST_RULES = [
    ("primary text on the content surface", "surface", "textPrimary", 4.5),
    ("primary text on the window ground", "surfaceAlt", "textPrimary", 4.5),
    ("secondary text on the content surface", "surface", "textSecondary", 4.5),
    ("secondary text on the window ground", "surfaceAlt", "textSecondary", 4.5),
    ("tertiary (meta) text on the content surface", "surface", "textTertiary", 4.5),
    ("tertiary (meta) text on the window ground", "surfaceAlt", "textTertiary", 4.5),
    ("text on an accent fill", "accent", "onAccent", 4.5),
    ("a link on the content surface", "surface", "link", 4.5),
    ("primary text on a selected row", "selection", "textPrimary", 4.5),
    ("an accent mark on the content surface (non-text)", "surface", "accent", 3.0),
    ("a strong stroke on the content surface (non-text)", "surface", "strokeStrong", 3.0),
]


# ---------------------------------------------------------------------------
# Reading the token file
# ---------------------------------------------------------------------------
def load(repo=REPO):
    with open(os.path.join(repo, TOKENS_REL), encoding="utf-8") as handle:
        return json.load(handle)


def node(tokens, dotted):
    here = tokens
    for part in dotted.split("."):
        here = here[part]
    return here


def value(tokens, dotted, _depth=0):
    """A token's $value with {references} resolved."""
    if _depth > 8:
        raise ValueError(f"reference loop at {dotted}")
    raw = node(tokens, dotted)["$value"]
    if isinstance(raw, str):
        ref = re.fullmatch(r"\{([\w.]+)\}", raw)
        if ref:
            return value(tokens, ref.group(1), _depth + 1)
    return raw


def platforms(tokens, dotted):
    return node(tokens, dotted).get("$extensions", {}).get("platforms")


def colour(tokens, dotted):
    raw = value(tokens, dotted)
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", raw):
        raise ValueError(f"{dotted} is not a #rrggbb colour: {raw!r}")
    return raw.lower()


def theme(tokens, variant, name):
    dotted = f"theme.{variant}.{name}"
    if platforms(tokens, dotted):
        raise ValueError(f"{dotted} is restricted to {platforms(tokens, dotted)} "
                         "and must not reach a native output")
    return colour(tokens, dotted)


def px(tokens, dotted):
    raw = value(tokens, dotted)
    if not (isinstance(raw, dict) and raw.get("unit") == "px"):
        raise ValueError(f"{dotted} is not a px dimension: {raw!r}")
    return raw["value"]


def ms(tokens, dotted):
    raw = value(tokens, dotted)
    if not (isinstance(raw, dict) and raw.get("unit") == "ms"):
        raise ValueError(f"{dotted} is not a duration in ms: {raw!r}")
    return raw["value"]


def role(tokens, name):
    """The OS/7 dialect of a type role: the Windows column's metrics, Inter's faces."""
    w = tokens["typography"][name]["windows"]
    face = FONT_DISPLAY if "Display" in w["fontFamily"] else FONT_TEXT
    return {"family": face, "size": w["fontSize"], "line": w["lineHeight"],
            "weight": w["fontWeight"], "tertiary": w.get("color") == "textTertiary"}


def snake(name):
    return re.sub(r"(?<=[a-z])([A-Z])", r"_\1", name).lower()


def contrast(a, b):
    def rgb(h):
        return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    return palette.ratio(rgb(a), rgb(b))


def contrast_table(tokens):
    rows = []
    for variant in ("light", "dark"):
        for what, ground, ink, floor in CONTRAST_RULES:
            g, i = theme(tokens, variant, ground), theme(tokens, variant, ink)
            rows.append((variant, what, g, i, contrast(g, i), floor))
    return rows


# ---------------------------------------------------------------------------
# GTK 3: the palette block inside gtk.css
# ---------------------------------------------------------------------------
def gtk3_block(tokens):
    # BEGIN is a whole comment of its own, so the explanation opens a second
    # one. It did not, once: the lines below stood outside any comment and
    # GTK 3 rejected the file at line 31 ("Expected a valid selector") - found
    # by verify-theme-package.sh, which asks GTK's own parser.
    lines = [BEGIN,
             f"/* Leonardo {LEONARDO_VERSION}, light. brand/leonardo/leonardo.tokens.json",
             " * via build/lib/leonardo.py. GTK 3 gets the light variant only: it has no",
             " * colour-scheme media query, and an application that asks for dark gets",
             " * Adwaita's own dark rather than a half-recoloured one. */"]
    for name in PALETTE_COLOURS:
        lines.append(f"@define-color leo_palette_{snake(name):<14} {colour(tokens, f'palette.{name}')};")
    for name in THEME_COLOURS:
        lines.append(f"@define-color leo_{snake(name):<22} {theme(tokens, 'light', name)};")
    lines.append(END)
    return "\n".join(lines)


def splice(text, block, where):
    start, end = text.find(BEGIN), text.find(END)
    if start < 0 or end < 0 or end < start:
        raise ValueError(f"{where}: the generated-block markers are missing")
    return text[:start] + block + text[end + len(END):]


# ---------------------------------------------------------------------------
# GTK 4 / libadwaita: the whole of os7-classic.css
# ---------------------------------------------------------------------------
GTK4_HEADER = f"""/* =========================================================================
 * OS/7 - GTK 4 / libadwaita colours, from Leonardo.
 *
 * GENERATED by build/lib/leonardo.py from brand/leonardo/leonardo.tokens.json
 * (upinblue/leonardo {LEONARDO_VERSION}). Do not edit: change the generator and run
 * `python3 build/lib/leonardo.py write`. check-gui-tokens.py requires this file
 * to be that output byte for byte.
 *
 * THE ONLY LEVER libadwaita honours is @define-color in the user's own
 * ~/.config/gtk-4.0/gtk.css, which /usr/libexec/os7-theme-user-setup links
 * here. So this file carries colours and nothing else. Shape stays
 * libadwaita's - which, with Leonardo, is no longer a concession: Leonardo is
 * flat, radius-led and drawn on the same grid.
 *
 * IT IS ALSO EVERY OS/7 APPLICATION'S TITLE BAR. Mutter draws the frame of an
 * X11 or XWayland window - every Avalonia window - through mutter-x11-frames,
 * a GTK 4 client that reads this file like any other (docs/GUI-APPS-PLAN.md
 * G8a). headerbar_* below is that title bar.
 *
 * NOT HERE: error, warning, success and destructive. Leonardo leaves status
 * colours to the platform on every native target, so libadwaita's stay.
 * ========================================================================= */
"""


def gtk4_colours(tokens, variant):
    t = lambda n: theme(tokens, variant, n)  # noqa: E731
    return [
        ("window_bg_color", t("surfaceAlt")),
        ("window_fg_color", t("textPrimary")),
        ("view_bg_color", t("surface")),
        ("view_fg_color", t("textPrimary")),
        ("headerbar_bg_color", t("surfaceAlt")),
        ("headerbar_fg_color", t("textPrimary")),
        ("headerbar_border_color", t("strokeSubtle")),
        ("headerbar_backdrop_color", t("surfaceAlt")),
        ("sidebar_bg_color", t("surfaceAlt")),
        ("sidebar_fg_color", t("textPrimary")),
        ("sidebar_backdrop_color", t("surfaceAlt")),
        ("sidebar_border_color", t("strokeSubtle")),
        ("secondary_sidebar_bg_color", t("surfaceAlt")),
        ("secondary_sidebar_fg_color", t("textPrimary")),
        ("secondary_sidebar_backdrop_color", t("surfaceAlt")),
        ("secondary_sidebar_border_color", t("strokeSubtle")),
        ("card_bg_color", t("surface")),
        ("card_fg_color", t("textPrimary")),
        ("dialog_bg_color", t("surfaceAlt")),
        ("dialog_fg_color", t("textPrimary")),
        ("popover_bg_color", t("surface")),
        ("popover_fg_color", t("textPrimary")),
        ("thumbnail_bg_color", t("surface")),
        ("thumbnail_fg_color", t("textPrimary")),
        ("accent_bg_color", t("accent")),
        ("accent_fg_color", t("onAccent")),
        # accent_color is the accent used AS TEXT (links, a selected label).
        # Leonardo's link colour is the accent's darker sibling exactly for
        # that job: brand blue as text is 4.9:1, near is 8.6:1.
        ("accent_color", t("link")),
    ]


def gtk4_css(tokens):
    def block(variant, indent):
        pad = " " * indent
        width = max(len(n) for n, _ in gtk4_colours(tokens, variant))
        return "\n".join(f"{pad}@define-color {n:<{width}} {v};"
                         for n, v in gtk4_colours(tokens, variant))
    return (GTK4_HEADER + "\n/* Light: the default. */\n" + block("light", 0) + "\n\n"
            "/* Dark: when the user picks it in Settings > Appearance, which sets\n"
            " * org.gnome.desktop.interface color-scheme. */\n"
            "@media (prefers-color-scheme: dark) {\n" + block("dark", 2) + "\n}\n")


# ---------------------------------------------------------------------------
# Avalonia: Tokens.axaml and FluentPalette.axaml
# ---------------------------------------------------------------------------
AXAML_HEADER = f"""<!--
  GENERATED by build/lib/leonardo.py from brand/leonardo/leonardo.tokens.json
  (upinblue/leonardo {LEONARDO_VERSION}). Do not edit: change the generator and run
  `python3 build/lib/leonardo.py write`. installer/testing/check-gui-tokens.py
  requires this file to be that output byte for byte, and no colour to be
  written anywhere else under src/.
{{what}}-->
"""

TOKENS_WHAT = """
  OS/7's design system takes every value from here: colours per theme variant
  (Light and Dark, chosen by the desktop's color-scheme through Fluent), the
  palette, Leonardo's spacing, radii, densities and sizes, the five type roles
  and the motion vocabulary's durations and curves.

  Naming: Leonardo's token path in snake case with a leo_ prefix, so
  theme.*.textSecondary is leo_text_secondary and space.l is leo_space_l. A
  _brush suffix is the SolidColorBrush over the colour of the same name.

  The type roles are the OS/7 dialect (build/lib/leonardo.py): Leonardo's
  Windows metrics in Inter and Inter Display, because Inter is this desktop's
  system typeface.
"""

FLUENT_WHAT = """
  Avalonia's Fluent theme, with both palettes filled from Leonardo. Fluent is
  the platform layer here (Leonardo: "use platform components first"); its
  shapes, focus visuals and states are Fluent's own and are not restyled.
  Only the colours are Leonardo's. Status colours (ErrorText) are deliberately
  left to Fluent.
"""


def axaml_colours(tokens, variant, indent):
    pad = " " * indent
    out = []
    for name in THEME_COLOURS:
        key = f"leo_{snake(name)}"
        out.append(f'{pad}<Color x:Key="{key}">{theme(tokens, variant, name)}</Color>')
    for name in THEME_COLOURS:
        key = f"leo_{snake(name)}"
        out.append(f'{pad}<SolidColorBrush x:Key="{key}_brush" Color="{{StaticResource {key}}}" />')
    # A SELECTED LIST ROW IS LEONARDO'S SELECTION, not Fluent's accent at a
    # fraction of its opacity. Fluent paints the selected ListBoxItem with
    # these three brushes (rest, pointer over, pressed); on a machine the
    # first version of this file left a row a saturated mid-blue that is no
    # Leonardo colour (2026-12-01). Selection is haze in light and its dark
    # counterpart, with primary text on it (14.1:1 and 10.1:1).
    # up in blue's mark and the plate it stands on (Leonardo, Brand: brand on
    # sky, white on depth). The About window is their only user (G8c).
    mark, plate = (("palette.brand", "palette.sky") if variant == "light"
                   else ("palette.white", "palette.depth"))
    out.append(f'{pad}<SolidColorBrush x:Key="leo_wordmark_brush" Color="{colour(tokens, mark)}" />')
    out.append(f'{pad}<SolidColorBrush x:Key="leo_wordmark_plate_brush" Color="{colour(tokens, plate)}" />')
    for state in ("Low", "Medium", "High"):
        out.append(f'{pad}<SolidColorBrush x:Key="SystemControlHighlightListAccent{state}Brush" '
                   f'Color="{{StaticResource leo_selection}}" />')
    return out


def tokens_axaml(tokens):
    L = [AXAML_HEADER.format(what=TOKENS_WHAT).rstrip("\n").replace("{what}", ""),
         '<ResourceDictionary xmlns="https://github.com/avaloniaui"',
         '                    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"',
         '                    xmlns:sys="clr-namespace:System;assembly=System.Runtime">',
         "",
         "  <!-- Theme colours. Fluent picks the dictionary from the desktop's colour scheme. -->",
         "  <ResourceDictionary.ThemeDictionaries>",
         '    <ResourceDictionary x:Key="Light">']
    L += axaml_colours(tokens, "light", 6)
    L += ["    </ResourceDictionary>", '    <ResourceDictionary x:Key="Dark">']
    L += axaml_colours(tokens, "dark", 6)
    L += ["    </ResourceDictionary>", "  </ResourceDictionary.ThemeDictionaries>", "",
          "  <!-- The blue scale. For the brand, never for status. -->"]
    for name in PALETTE_COLOURS:
        L.append(f'  <Color x:Key="leo_palette_{snake(name)}">{colour(tokens, f"palette.{name}")}</Color>')
    for name in PALETTE_COLOURS:
        key = f"leo_palette_{snake(name)}"
        L.append(f'  <SolidColorBrush x:Key="{key}_brush" Color="{{StaticResource {key}}}" />')

    L += ["", "  <!-- Grid: a base of 4, layout in steps of 8. -->"]
    for n in ("xs", "s", "m", "l", "xl"):
        L.append(f'  <sys:Double x:Key="leo_space_{n}">{px(tokens, f"space.{n}")}</sys:Double>')
    for n in ("xs", "s", "m", "l", "xl"):
        v = px(tokens, f"space.{n}")
        L.append(f'  <Thickness x:Key="leo_inset_{n}">{v}</Thickness>')
    L.append(f'  <Thickness x:Key="leo_page_margin">{px(tokens, "space.l")}</Thickness>')
    for n in ("s", "m", "l"):
        L.append(f'  <CornerRadius x:Key="leo_radius_{n}">{px(tokens, f"radius.{n}")}</CornerRadius>')
    for n in ("compact", "standard", "comfortable"):
        L.append(f'  <sys:Double x:Key="leo_density_{n}">{px(tokens, f"density.{n}")}</sys:Double>')
    L.append(f'  <sys:Double x:Key="leo_size_icon">{px(tokens, "size.icon")}</sys:Double>')
    L.append(f'  <sys:Double x:Key="leo_size_status_dot">{px(tokens, "size.statusDot")}</sys:Double>')

    L += ["", "  <!-- Type: the OS/7 dialect (Leonardo's Windows metrics, Inter's faces). -->",
          f'  <FontFamily x:Key="leo_font">{FONT_TEXT}, {FALLBACK}</FontFamily>',
          f'  <FontFamily x:Key="leo_font_display">{FONT_DISPLAY}, {FONT_TEXT}, {FALLBACK}</FontFamily>',
          f'  <FontFamily x:Key="leo_font_mono">{FONT_MONO}, {FALLBACK_MONO}</FontFamily>']
    for r in ROLES:
        m, k = role(tokens, r), ROLE_KEY[r]
        fam = "leo_font_display" if m["family"] == FONT_DISPLAY else "leo_font"
        L.append(f'  <StaticResource x:Key="leo_type_{k}_family" ResourceKey="{fam}" />')
        L.append(f'  <sys:Double x:Key="leo_type_{k}_size">{m["size"]}</sys:Double>')
        L.append(f'  <sys:Double x:Key="leo_type_{k}_line_height">{m["line"]}</sys:Double>')
        L.append(f'  <FontWeight x:Key="leo_type_{k}_weight">{WEIGHT_NAME[m["weight"]]}</FontWeight>')

    L += ["", "  <!-- Motion. Arriving decelerates, leaving accelerates; only opacity is linear. -->"]
    for n in ("fade", "short", "normal", "long"):
        v = ms(tokens, f"motion.duration.{n}")
        L.append(f'  <sys:TimeSpan x:Key="leo_motion_{n}">0:0:{v / 1000:.3f}</sys:TimeSpan>')
    L.append(f'  <sys:TimeSpan x:Key="leo_motion_stagger_step">0:0:{ms(tokens, "motion.stagger.step") / 1000:.3f}</sys:TimeSpan>')
    L.append(f'  <sys:TimeSpan x:Key="leo_motion_arrive_hold">0:0:{ms(tokens, "motion.arrive.hold") / 1000:.3f}</sys:TimeSpan>')
    for n in ("enter", "exit", "move"):
        x1, y1, x2, y2 = value(tokens, f"motion.easing.{n}")
        L.append(f'  <SplineEasing x:Key="leo_easing_{n}" X1="{x1}" Y1="{y1}" X2="{x2}" Y2="{y2}" />')
    L += ["", "</ResourceDictionary>", ""]
    return "\n".join(L)


def fluent_palette(tokens, variant):
    t = lambda n: theme(tokens, variant, n)  # noqa: E731
    return [
        ("Accent", t("accent")),
        ("RegionColor", t("surfaceAlt")),
        ("AltHigh", t("surface")),
        ("BaseHigh", t("textPrimary")),
        ("BaseMediumHigh", t("textSecondary")),
        ("BaseMedium", t("textTertiary")),
        ("BaseMediumLow", t("strokeStrong")),
        ("BaseLow", t("strokeSubtle")),
        ("ListLow", t("strokeSubtle")),
        ("ListMedium", t("selection")),
        # THE CHROME FAMILY, and leaving it out was measured, not assumed: an
        # empty ListBox drew Fluent's own #f2f2f2 (ChromeMediumLow) - a grey
        # that is no Leonardo token, on a window that was otherwise all
        # Leonardo (Xvfb, 2026-12-01). Fluent's light defaults run
        # Low/MediumLow #f2f2f2, Medium #e6e6e6, High #cccccc, AltLow #171717,
        # Gray #767676; these are their Leonardo counterparts by role.
        ("ChromeLow", t("surfaceAlt")),
        ("ChromeMediumLow", t("surface")),
        ("ChromeMedium", t("strokeSubtle") if variant == "light" else t("surfaceAlt")),
        ("ChromeHigh", t("strokeStrong")),
        ("ChromeAltLow", t("textPrimary")),
        ("ChromeGray", t("textTertiary")),
        # WHAT STANDS ON AN ACCENT FILL. Fluent draws the accent button's
        # label, a checked box's tick and a switch's knob in ChromeWhite -
        # white in both variants. On Leonardo's dark accent (far, #7fb2f0)
        # white is 2.20:1, which fails even the 3:1 a tick needs; Leonardo's
        # onAccent there is depth, 7.89:1. Seen on a machine 2026-12-01: the
        # Containers window's "Set up the engine..." in dark mode.
        ("ChromeWhite", t("onAccent")),
    ]


def fluent_axaml(tokens):
    L = [AXAML_HEADER.format(what=FLUENT_WHAT).rstrip("\n").replace("{what}", ""),
         '<FluentTheme xmlns="https://github.com/avaloniaui"',
         '             xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml">',
         "  <FluentTheme.Palettes>"]
    for variant, key in (("light", "Light"), ("dark", "Dark")):
        L.append(f'    <ColorPaletteResources x:Key="{key}"')
        for name, v in fluent_palette(tokens, variant):
            L.append(f'                           {name}="{v}"')
        L[-1] += " />"
    L += ["  </FluentTheme.Palettes>", "</FluentTheme>", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------
# up in blue's logo, for the About windows (GUI-APPS-PLAN G8c)
# ---------------------------------------------------------------------------
LOGO_WHAT = """
  up in blue's wordmark and short form, as Avalonia geometry, for the About
  window every OS/7 application has (docs/GUI-APPS-PLAN.md G8c).

  NOT A REDRAWING. Leonardo: "NEVER rebuild, retype, distort, rotate or
  recolor the logo" and "Only the files in brand/ are used". Each geometry is
  the path data of brand/upinblue/upinblue-{wordmark,shortform}-brand.svg -
  Leonardo's own files at v0.1.1 - joined in document order, frame included,
  under the even-odd rule those paths declare (F0). A Viewbox scales it; it is
  never stretched, because the Viewbox keeps the aspect ratio.

  THE COLOURS ARE LEONARDO'S ALLOWED COMBINATIONS, AND ONLY THOSE: brand on
  white or sky, white on depth or brand, depth on light surfaces. So the mark
  stands on a plate: in the light variant the plate is the window ground,
  which IS palette.sky (leonardo.py refuses to generate this file if that
  stops being true), and the mark is palette.brand; in the dark variant the
  plate is palette.depth and the mark white. leo_wordmark_brush and
  leo_wordmark_plate_brush are those two pairs, in Tokens.axaml.

  Below 120 px wide the wordmark must give way to the short form "uib"
  (Leonardo, Brand). The About window draws it at 160.
"""


def svg_paths(repo, rel):
    import re as _re
    with open(os.path.join(repo, rel), encoding="utf-8") as handle:
        text = handle.read()
    box = _re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', text)
    paths = _re.findall(r'<path\b[^>]*\bd="([^"]+)"', text)
    if not box or not paths:
        raise ValueError(f"{rel}: no viewBox or no paths")
    if 'fill-rule="evenodd"' not in text:
        raise ValueError(f"{rel}: the paths no longer declare evenodd")
    return float(box.group(1)), float(box.group(2)), paths


def logo_axaml(tokens, repo=REPO):
    if theme(tokens, "light", "surfaceAlt") != colour(tokens, "palette.sky"):
        raise ValueError("the light window ground is no longer palette.sky, so brand on it "
                         "is no longer one of Leonardo's allowed combinations")
    L = [AXAML_HEADER.format(what=LOGO_WHAT).rstrip("\n").replace("{what}", ""),
         '<ResourceDictionary xmlns="https://github.com/avaloniaui"',
         '                    xmlns:x="http://schemas.microsoft.com/winfx/2006/xaml"',
         '                    xmlns:sys="clr-namespace:System;assembly=System.Runtime">']
    for key, rel in (("uib_wordmark", WORDMARK_SVG), ("uib_shortform", SHORTFORM_SVG)):
        w, h, paths = svg_paths(repo, rel)
        L.append(f"  <!-- {rel}: viewBox {w:g} x {h:g}, {len(paths)} paths -->")
        L.append(f'  <StreamGeometry x:Key="{key}">F0 {" ".join(paths)}</StreamGeometry>')
        L.append(f'  <sys:Double x:Key="{key}_aspect">{w / h:.6f}</sys:Double>')
    L += ["</ResourceDictionary>", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------
# The same values for C#: code that builds a window has no XAML to name a
# resource in, and a number typed there is a value nobody generated.
# ---------------------------------------------------------------------------
def tokens_cs(tokens):
    def block(name, prefix, keys):
        lines = [f"\tpublic static class {name}", "\t{"]
        for k in keys:
            lines.append(f"\t\tpublic const double {k[0].upper() + k[1:]} = {px(tokens, f'{prefix}.{k}')};")
        lines.append("\t}")
        return lines

    L = ["// GENERATED by build/lib/leonardo.py from brand/leonardo/leonardo.tokens.json",
         f"// (upinblue/leonardo {LEONARDO_VERSION}). Do not edit: change the generator and run",
         "// `python3 build/lib/leonardo.py write`. installer/testing/check-gui-tokens.py",
         "// requires this file to be that output byte for byte.",
         "//",
         "// Leonardo's dimensions for code that builds controls without XAML - the",
         "// dialogs, the About window. XAML names the same values as leo_* resources",
         "// in Tokens.axaml; both come from one file.",
         "namespace OS7.Ui;",
         "",
         "public static class LeonardoTokens",
         "{"]
    L += block("Space", "space", ["xs", "s", "m", "l", "xl"])
    L += block("Radius", "radius", ["s", "m", "l"])
    L += block("Density", "density", ["compact", "standard", "comfortable"])
    L += block("Size", "size", ["icon", "statusDot"])
    L += ["}", ""]
    return "\n".join(L)


# ---------------------------------------------------------------------------
# The commands
# ---------------------------------------------------------------------------
def outputs(tokens, repo=REPO):
    """(repo-relative path, the text it must hold). gtk.css is spliced."""
    gtk3_path = os.path.join(repo, GTK3_REL)
    with open(gtk3_path, encoding="utf-8") as handle:
        gtk3 = handle.read()
    return [
        (GTK3_REL, splice(gtk3, gtk3_block(tokens), GTK3_REL)),
        (GTK4_REL, gtk4_css(tokens)),
        (AXAML_REL, tokens_axaml(tokens)),
        (FLUENT_REL, fluent_axaml(tokens)),
        (LOGO_REL, logo_axaml(tokens, repo)),
        (CS_REL, tokens_cs(tokens)),
    ]


def contrast_failures(tokens):
    return [r for r in contrast_table(tokens) if r[4] < r[5]]


def write(repo=REPO):
    tokens = load(repo)
    bad = contrast_failures(tokens)
    if bad:
        for variant, what, g, i, r, floor in bad:
            print(f"!!! {variant}: {what}: {i} on {g} = {r:.2f}:1 < {floor}:1")
        return 1
    for rel, text in outputs(tokens, repo):
        with open(os.path.join(repo, rel), "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        print(f"    wrote {rel}")
    return 0


def verify(repo=REPO):
    """The stale outputs and the failing contrast rows, as two lists."""
    tokens = load(repo)
    stale = []
    for rel, text in outputs(tokens, repo):
        path = os.path.join(repo, rel)
        if not os.path.exists(path):
            stale.append(rel)
            continue
        with open(path, encoding="utf-8") as handle:
            if handle.read() != text:
                stale.append(rel)
    return stale, contrast_failures(tokens)


def all_colours(tokens):
    """Every colour a native output may carry - what gnome-shell.css is held to."""
    found = {colour(tokens, f"palette.{n}") for n in PALETTE_COLOURS}
    for variant in ("light", "dark"):
        found |= {theme(tokens, variant, n) for n in THEME_COLOURS}
    return found


def show():
    tokens = load()
    print(f"  Leonardo {LEONARDO_VERSION} ({LEONARDO_COMMIT[:12]})")
    for variant in ("light", "dark"):
        print(f"  theme.{variant}")
        for n in THEME_COLOURS:
            print(f"    {n:14} {theme(tokens, variant, n)}")
    print("  type roles (OS/7 dialect)")
    for r in ROLES:
        m = role(tokens, r)
        print(f"    {r:10} {m['family']:13} {m['size']}/{m['line']} weight {m['weight']}")
    print("  contrast")
    for variant, what, g, i, r, floor in contrast_table(tokens):
        print(f"    {'ok  ' if r >= floor else 'FAIL'} {variant:5} {r:5.2f}:1 (>= {floor}) {what}")


def main(argv):
    if len(argv) < 2 or argv[1] not in ("write", "verify", "show"):
        print(__doc__)
        return 2
    if argv[1] == "write":
        return write()
    if argv[1] == "verify":
        stale, bad = verify()
        for rel in stale:
            print(f"    STALE {rel}")
        for variant, what, g, i, r, floor in bad:
            print(f"    CONTRAST {variant}: {what}: {r:.2f}:1 < {floor}:1")
        return 1 if stale or bad else 0
    show()
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
