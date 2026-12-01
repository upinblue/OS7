#!/usr/bin/env python3
"""
OS/7's colours have one source, and it is Leonardo's. No VM, no Docker, no
.NET - seconds.

    ./check-gui-tokens.py              the rule
    ./check-gui-tokens.py --self-test  plant each defect and require it caught

WHY IT EXISTS. docs/GUI-APPS-PLAN.md G9 says every OS/7 application takes its
colours from one source and defines none of its own. Until 2026-12-01 that
was two hand-kept files carrying the Windows 2000 palette, held equal by this
check. Since then the source is brand/leonardo/leonardo.tokens.json - up in
blue's design language, copied verbatim from upinblue/leonardo - and the
desktop's four colour files are GENERATED from it by build/lib/leonardo.py.
The failure this guards against is still the one that made it: not a crash,
but five surfaces that are almost the same blue, and nothing that ever says so.

WHAT IT HOLDS:

  1. every generated output is byte for byte what leonardo.py makes now -
     gtk.css's palette block, os7-classic.css, Tokens.axaml, FluentPalette.axaml;
  2. Leonardo's contrast table passes in both variants (text 4.5:1, a
     non-text mark 3:1);
  3. no colour is written anywhere under src/ outside the two generated files;
  4. gtk.css names colours only through the generated block - no literal
     outside it;
  5. every colour literal in gnome-shell.css - which has no variables at all -
     is a Leonardo token value, and its comment names the token;
  6. the dconf desktop and greeter colours are palette.depth.

WHAT THIS IS NOT. It does not say a surface LOOKS right; a machine does
that (docs/SESSION-LEONARDO-DESKTOP.md). It says there is one palette.

PROVEN TO FIRE. OS7_SCAN_ROOT points the src/ scan at another tree and
OS7_REPO_ROOT the whole check at a copy, so --self-test plants each defect in
a copy and requires this file to go red on it. A rule that has never failed
is a rule nobody has tested.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REAL_REPO = os.path.dirname(os.path.dirname(HERE))
REPO = os.environ.get("OS7_REPO_ROOT", REAL_REPO)
SRC = os.environ.get("OS7_SCAN_ROOT", os.path.join(REPO, "src"))

sys.path.insert(0, os.path.join(REPO, "build", "lib"))
import leonardo  # noqa: E402

THEME = os.path.join(REPO, "build", "packages", "os7-desktop-theme", "tree")
GTK3 = os.path.join(REPO, leonardo.GTK3_REL)
SHELL = os.path.join(THEME, "usr", "share", "themes", "OS7-Classic", "gnome-shell", "gnome-shell.css")
# The taskbar's colours live in OS/7's own extension: a custom stylesheet is
# the only kind that beats the window list's (see that file). Same rule.
SHELL_EXT = os.path.join(THEME, "usr", "share", "gnome-shell", "extensions", "os7-shell@os7", "stylesheet.css")
DCONF = os.path.join(THEME, "etc", "dconf", "db", "os7.d", "00-os7-classic")
GREETER = os.path.join(THEME, "usr", "share", "gdm", "dconf", "95-os7-login-screen")
GENERATED_AXAML = {"Tokens.axaml", "FluentPalette.axaml", "UpInBlue.axaml"}

# `Transparent` is the absence of a colour, not a colour.
ALLOWED_NAMES = {"Transparent"}
HEX_LITERAL = re.compile(r"#[0-9a-fA-F]{3,8}\b")

FAILS = []


def check(ok, what, detail=""):
    print(f"      {'ok  ' if ok else 'FAIL'}  {what}" + (f"   [{detail}]" if detail else ""))
    if not ok:
        FAILS.append(what)


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def blank(match):
    return re.sub(r"[^\n]", " ", match.group(0))


def strip_comments(path, text):
    """
    Blank out comments, keeping line numbers. NOT cosmetic: this repository
    writes its reasoning into the code, and that prose contains things that
    look exactly like colours - `BUILD-NOTES #151` is a trap number. A colour
    NAMED in prose is not a colour USED.
    """
    if path.endswith(".axaml"):
        return re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", blank, text, flags=re.S)
    if path.endswith(".css"):
        return text
    return re.sub(r"//[^\n]*", blank, text)


def source_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in ("bin", "obj")]
        for name in sorted(filenames):
            if name.endswith((".cs", ".axaml")) and name not in GENERATED_AXAML:
                yield os.path.join(dirpath, name)


def run(scan_root):
    del FAILS[:]
    tokens = leonardo.load(REPO)
    print(f"OS/7 colours - one source: Leonardo {leonardo.LEONARDO_VERSION}")

    print()
    print("  1. The generated files are what leonardo.py makes")
    stale, bad = leonardo.verify(REPO)
    for rel in (leonardo.GTK3_REL, leonardo.GTK4_REL, leonardo.AXAML_REL, leonardo.FLUENT_REL,
                leonardo.LOGO_REL, leonardo.CS_REL):
        check(rel not in stale, f"{rel} is current",
              "" if rel not in stale else "run: python3 build/lib/leonardo.py write")

    print()
    print("  2. Leonardo's contrast table, both variants")
    rows = leonardo.contrast_table(tokens)
    check(not bad, f"{len(rows)} pairings clear their floor",
          "; ".join(f"{v} {w} {r:.2f}:1" for v, w, g, i, r, f in bad))

    print()
    print("  3. No colour is written anywhere else under src/")
    offenders, named = [], []
    for path in source_files(scan_root):
        text = strip_comments(path, read(path))
        for number, line in enumerate(text.splitlines(), start=1):
            if not re.search(r"&#x?[0-9A-Fa-f]+;", line):
                for literal in HEX_LITERAL.findall(line):
                    offenders.append(f"{os.path.relpath(path, REPO)}:{number} {literal}")
            for match in re.finditer(
                    r'(?:Background|Foreground|Stroke|Fill|BorderBrush|Color)\s*=\s*"(\w+)"', line):
                if match.group(1) not in ALLOWED_NAMES:
                    named.append(f"{os.path.relpath(path, REPO)}:{number} {match.group(0)}")
    check(not offenders, "no hex colour literal outside the generated files",
          "; ".join(offenders[:5]))
    check(not named, "no named colour outside the generated files", "; ".join(named[:5]))

    print()
    print("  4. gtk.css names colours only through the generated block")
    gtk3 = strip_comments(GTK3, read(GTK3))
    start, end = gtk3.find("@define-color leo_"), gtk3.rfind("@define-color leo_")
    end = gtk3.find("\n", end)
    outside = gtk3[:start] + gtk3[end:] if start >= 0 else gtk3
    literals = HEX_LITERAL.findall(outside)
    check(start >= 0, "gtk.css carries the generated leo_ palette")
    check(not literals, "no colour literal in gtk.css outside that block", ", ".join(literals[:5]))

    print()
    print("  5. The Shell's stylesheets: every literal is a Leonardo token")
    allowed = leonardo.all_colours(tokens)
    for label, path in (("gnome-shell.css", SHELL), ("os7-shell@os7/stylesheet.css", SHELL_EXT)):
        shell_raw = read(path)
        shell = strip_comments(path, shell_raw)
        found = HEX_LITERAL.findall(shell)
        foreign = sorted({lit.lower() for lit in found} - allowed)
        check(bool(found) and not foreign,
              f"{label}: colours, and none that leonardo.py does not produce", ", ".join(foreign))
        unnamed = []
        for number, (code, raw) in enumerate(zip(shell.splitlines(), shell_raw.splitlines()), start=1):
            if HEX_LITERAL.search(code) and not re.search(r"/\*\s*(theme\.(light|dark)|palette)\.\w+\s*\*/", raw):
                unnamed.append(str(number))
        check(not unnamed, f"{label}: each literal names its token beside it",
              "lines " + ", ".join(unnamed[:8]) if unnamed else "")

    print()
    print("  6. The desktop and the login screen stand on palette.depth")
    depth = leonardo.colour(tokens, "palette.depth")
    dconf = read(DCONF)
    greeter = read(GREETER)
    for key in ("primary-color", "secondary-color"):
        got = re.findall(rf"^{key}='(#[0-9a-fA-F]{{6}})'", dconf, flags=re.M)
        check(got and all(g.lower() == depth for g in got),
              f"00-os7-classic {key} is depth ({depth}) everywhere it is set", ", ".join(got))
    got = re.findall(r"^background-color='(#[0-9a-fA-F]{6})'", greeter, flags=re.M)
    check(got == [depth] or [g.lower() for g in got] == [depth],
          f"the greeter's background-color is depth ({depth})", ", ".join(got))
    return FAILS


# ---------------------------------------------------------------------------
# --self-test
# ---------------------------------------------------------------------------
COPY = ["brand", "build/lib", "build/packages/os7-desktop-theme", "src"]


def planted_copy(work):
    root = os.path.join(work, "repo")
    for rel in COPY:
        shutil.copytree(os.path.join(REAL_REPO, rel), os.path.join(root, rel),
                        ignore=shutil.ignore_patterns("bin", "obj", "__pycache__"))
    os.makedirs(os.path.join(root, "installer", "testing"), exist_ok=True)
    return root


def edit(path, old, new):
    text = read(path)
    assert old in text, f"the planting did not take: {old!r} not in {path}"
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text.replace(old, new, 1))


def red(root):
    return subprocess.run([sys.executable, os.path.abspath(__file__)],
                          env={**os.environ, "OS7_REPO_ROOT": root,
                               "OS7_SCAN_ROOT": os.path.join(root, "src")},
                          capture_output=True, text=True).returncode != 0


def self_test():
    print("OS/7 GUI tokens - does the rule FIRE?")
    print()
    view = "src/OS7.App.SoftwareUpdate/Views/MainWindow.axaml"
    shell = "build/packages/os7-desktop-theme/tree/usr/share/themes/OS7-Classic/gnome-shell/gnome-shell.css"
    gtk3 = leonardo.GTK3_REL
    plants = [
        ("a clean copy passes (the CONTROL)", None),
        ("a hex colour planted in a view", (view, '<Grid Grid.Row="5"', '<Grid Background="#ff00ff" Grid.Row="5"')),
        ("a named colour planted in a view", (view, '<Grid Grid.Row="5"', '<Grid Background="Red" Grid.Row="5"')),
        ("a generated Tokens.axaml edited by hand", (leonardo.AXAML_REL, "#1b6ce0", "#1b6ce1")),
        ("a token file whose text colour fails contrast",
         ("brand/leonardo/leonardo.tokens.json", '"$value": "#5E6878"', '"$value": "#A0A8B4"')),
        ("a literal in gtk.css outside the generated block",
         (gtk3, "* { transition: none; }", "* { transition: none; color: #123456; }")),
        ("a non-Leonardo colour in gnome-shell.css",
         (shell, "background-color: #141926;            /* theme.dark.surfaceAlt */",
          "background-color: #000000;            /* theme.dark.surfaceAlt */")),
        ("a non-Leonardo colour in the taskbar's stylesheet",
         ("build/packages/os7-desktop-theme/tree/usr/share/gnome-shell/extensions/os7-shell@os7/stylesheet.css",
          "background-color: #1e3a66;            /* theme.dark.selection */",
          "background-color: #3584e4;            /* theme.dark.selection */")),
        ("a desktop background that is not depth",
         ("build/packages/os7-desktop-theme/tree/etc/dconf/db/os7.d/00-os7-classic",
          "primary-color='#0a1a33'", "primary-color='#000000'")),
    ]
    results = []
    for what, plant in plants:
        work = tempfile.mkdtemp(prefix="os7-gui-tokens-")
        try:
            root = planted_copy(work)
            if plant:
                edit(os.path.join(root, plant[0]), plant[1], plant[2])
                results.append((f"{what} is caught", red(root)))
            else:
                results.append((what, not red(root)))
        finally:
            shutil.rmtree(work, ignore_errors=True)
    for what, ok in results:
        print(f"      {'ok  ' if ok else 'FAIL'}  {what}")
    bad = [w for w, ok in results if not ok]
    print()
    print(f"  {len(results) - len(bad)} ok, {len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(self_test())
    failures = run(SRC)
    print()
    if failures:
        print(f"  FAILED: {len(failures)}")
        for failure in failures:
            print(f"    {failure}")
        sys.exit(1)
    print("  all ok")
    sys.exit(0)
