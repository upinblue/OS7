# Session — the desktop speaks Leonardo (2026-12-01)

**Owner's decision, this session:** OS/7's GUI moves from the Windows 2000 "Windows Standard"
surface to **Leonardo**, up in blue's design language (github.com/upinblue/leonardo, tag
`v0.1.1`, commit `43df43345ef2`), *including the desktop itself* — not only OS/7's own
applications. Two options were put first: Leonardo as a content layer on the classic desktop
(A), or Leonardo as the platform (B). B was chosen. Recorded in [DECISIONS.md](DECISIONS.md)
(GUI mode, Branding, open question 11 b), [GUI-APPS-PLAN.md](GUI-APPS-PLAN.md) G8b and G9, and
[BRAND-PLAN.md](BRAND-PLAN.md) BR4a.

## 1. What changed

| area | before | now |
|---|---|---|
| colour source | two hand-kept files (`gtk.css`, `Tokens.axaml`), 17 Windows 2000 constants | `brand/leonardo/leonardo.tokens.json`, verbatim; `build/lib/leonardo.py` generates the GTK 3 block, `os7-classic.css`, `Tokens.axaml`, `FluentPalette.axaml` |
| GTK 3 | 595 lines of bevels | Adwaita's shapes, Leonardo's colours, light only |
| GTK 4 / libadwaita | colours only, square, no transitions | Leonardo colours, light and `@media (prefers-color-scheme: dark)`; libadwaita's shapes |
| title bars of OS/7 apps | Mutter frame in the caption blue | the same frame (mutter-x11-frames reads `os7-classic.css`), Leonardo surface, Inter Semibold |
| Shell | `#d4d0c8` panels | always dark, Leonardo `theme.dark.*`; taskbar in `os7-shell@os7/stylesheet.css` (#206) |
| desktop, lock screen | black | `palette.depth` `#0a1a33` |
| typeface | Wine's Tahoma 9, extracted by hash, outline rule (#171) | **Inter 10.5** (14 px), `fonts-inter` 4.1+ds-1, a Depends, pinned by the snapshot |
| login screen | `#0057ad`, white OS/7 mark, rule, old vendor mark at 0.85 opacity | `depth`, OS/7 mark in **orange** (BR4: 6.03:1), up in blue's **new** wordmark white, 141.8 px (Leonardo min. 120) |
| OS/7 apps | Simple theme + `BevelBorder`, `Controls.axaml`, `Metrics.axaml` | Avalonia **Fluent** 12.1.2 with Leonardo's palettes; `OS7.Ui` adds type roles, panes, status dot, caption, grid |
| Containers "needs attention" | bold row | status dot (Fluent's error colour) beside the state's word |
| Versions V12 "now vs then" | active / inactive caption gradient | selection: front caption in the accent, the others neutral |

Kept on purpose: the theme id `OS7-Classic` and `Set-OS7Theme -Name Classic` (contracts on
installed machines and in scripts), the GNOME Classic arrangement, `os7-setup`'s text phase
(D5/D9), the OS/7 mark and its two inks, Cascadia Mono for the console and the terminal.

Logos: `brand/upinblue/` holds Leonardo's `brand/` folder at v0.1.1 with its README and
TRADEMARKS.md — **not MIT**; OS/7 is an up in blue product, which is the use those files allow.

## 2. What was measured

- `leonardo.py show`: 22 contrast pairings, light and dark, all above their floor (lowest:
  text on accent 4.92:1 light; strong stroke 3.64:1 as non-text).
- `verify-theme-package.sh` in `os7-build:amd64` against the pinned snapshot: dconf compiles
  with Inter 10.5 and depth; **GTK 3 parses `gtk.css` and GTK 4 parses `os7-classic.css`
  including the `@media` block, 0 errors each**; fontconfig resolves Inter, Inter SemiBold,
  Inter Display Light to themselves. Its first run found a generator bug — the block's
  explanation stood outside any comment, GTK 3: "Expected a valid selector" at line 31.
- `render-theme.sh`: GTK 3's own pixels are 61.45 % `surfaceAlt`, 21.74 % `surface`, 0.94 %
  accent; stock Adwaita 0.00 % of either.
- `check-gui-tokens.py` all ok, `--self-test` 9 of 9 (a clean copy passes; eight plants go red).
  `check-brand.py` 48 ok, `--self-test` 10 ok. `check-gui-logic.py --docker os7-build:amd64`
  all ok, the three apps' self-tests 57 / 70 / 71. `check-image.py --self-test` passes.
- **On a machine** — bench `leo`, a copy of `tsgui` (1.0.0.277), the four packages built from
  this tree at that version and installed with dpkg, `fonts-inter` with apt from the pinned
  snapshot: the login screen, the desktop, Software Update, Containers, Versions and Files, in
  light and in dark. Snapshot `leonardo-look`; pictures in `.vm/leo/shots/`.

The machine found four things every check above had passed (#206, #207): Fluent's `#f2f2f2`
in empty lists, Fluent's accent-blue selection, white on the dark accent (2.20:1), and taskbar
buttons the theme cannot colour. All four are fixed and were seen fixed on the machine.

### 2a. The ISO (same day)

`make build-amd64 OS7_REPO_NO_CREDENTIAL=1` produced `OS7-1.0.0.281-amd64.iso` from the dirty
tree (`reproducible=false`) on the third attempt — the first refused for the missing repository
credential, as the pin requires, the second died on snapshot.ubuntu.com's 500/503 (#138). Hook
0090 inside the build: Inter and Inter Display resolve, `font-name 'Inter 10.5'`, the desktop and
the greeter on `#0a1a33`, the greeter's precedence control, both logos loaded by GdkPixbuf.
`check-image.py amd64`: every desktop, brand and typeface question ok — including the lockup
re-rendered from the shipped vendor mark — and **5 problems, all of the medium's release
identity, none of this change**: a `preview` medium trusting only the development key, and the
repository credential absent (because the build was told to ship none). A test medium, not a
release.

### 2b. Installed from that ISO, booted, first login (same day)

Bench `leo281`: `os7lab.py install --mode Gui` from `OS7-1.0.0.281-amd64.iso` (18 Setup steps,
snapshot `installed`), booted with no medium. The TPM did not unseal on the bench (expected
there - the bench is no control for PCRs) and the passphrase was typed on the serial line. The
greeter came up on depth with the orange OS/7 mark and up in blue's white wordmark in Inter;
the first GUI login landed on the depth desktop, and with the Containers window open the
focused taskbar button read **`#1e3a66`** (`theme.dark.selection`) - the extension order from
`enabled-extensions`, nothing toggled by hand (#206). Snapshot `first-login`.

### 2c. The About window (same day, GUI-APPS-PLAN G8c)

Built in Leonardo's Build mode, with GNOME's guidance as the platform (pages and dates in G8c).
Each application has a main menu (three bars, *Main Menu*, F10) whose last item, *About
&lt;App&gt;*, opens a modal About window: name, purpose, the OS/7 version from
`Get-OS7Version` (Full), up in blue's wordmark from Leonardo's `brand/` files, the website, the
licence, *Copy Details* and *Close*. New: `src/OS7.Ui/About/` (the window and the menu),
`src/OS7.Shell/Os7Version.cs` (the one cmdlet call), and two generated files —
`src/OS7.Ui/Brand/UpInBlue.axaml` (the marks' geometry) and `src/OS7.Ui/Theme/LeonardoTokens.cs`
(Leonardo's dimensions for code). The Leonardo plugin's check flagged four typed numbers in the
first draft; that is why the C# token class exists.

Measured: `check-gui-tokens.py` all ok (now six generated files), `--self-test` 9 of 9;
`check-gui-logic.py --docker os7-build:amd64` all ok; Software Update's self-test **60** (57 + 3:
what Copy Details says with a version, with a failure, and before the answer). On `leo281`, the
machine installed from 1.0.0.281, with the three packages rebuilt at that version: F10 opened the
menu, Down and Enter the window, the version read `OS/7 1.0.0.281 (preview)` live, the wordmark
stood brand-on-sky in light and white-on-depth in dark, Copy Details showed *Copied to the
clipboard.*, and Esc closed it. Snapshot `about-window`.

Not verified: the clipboard's contents (the bench has no `wl-paste`); Ctrl+W; a screen reader
reading the window. Mutter draws a minimise button on the About window although it sets
`CanMinimize = false` — the hint does not reach it through XWayland. Versions' About window was
not opened on the machine (the code path is the shared one).

## 3. What was NOT done or NOT measured

- **Update path not exercised**: nothing ran `Update-OS7` from an older release to this theme.
  The bench's packages were installed with dpkg at a version equal to the installed one.
- **GTK 3 dark** does not exist (stated limitation). The Shell has no light variant.
- **The administrator manual** still shows the Windows 2000 look in its pictures and is typeset
  in `#0057ad` (`docs/manual/build-pdf.py`); Leonardo also governs documents. Not touched.
- **arm64**: no desktop, nothing to do; `os7-console`'s splash is unchanged.
- Leonardo's platform research step (official guidelines read on the web) was not done: there
  is no Linux row in Leonardo, and the decisions here follow GNOME's and Fluent's own components.

## 4. Traps for the next bench session

- A bench copied with `Copy-Item` loses the private key's ACL; Windows OpenSSH then ignores it,
  and every failed try earns a `PerSourcePenalties` drop. `icacls <key> /inheritance:r /grant:r
  "$env:USERNAME:(R,W)"`, then wait out the penalty.
- `tsgui` has `ssh` disabled; enable it at the console first.
- `os7lab type` lost a character in a long path once (`.bashrc` arrived as `.bashr`); read
  `/proc/<pid>/cmdline` before blaming a window.
