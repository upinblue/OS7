#!/usr/bin/env python3
"""
Ask a built ISO what it is — without booting it.

    ./installer/testing/check-image.py [arch]      (default arm64)
    ./installer/testing/check-image.py --self-test (no ISO, no Docker, ~1s)

Every other harness in this directory boots a VM, because what they check is
behaviour. Everything here is a PROPERTY OF THE IMAGE, so it is read straight out
of the squashfs in seconds — the method docs/HANDOFF.md §5 recommends for exactly
this case.

WHAT IT IS FOR. The release identity (docs/RELEASE-AND-UPDATE-PLAN.md §3) is
written by build hook 0075, which checks its own work. This checks it from
outside, on the finished artefact, after live-build has had its way with the
tree — and it checks four things the hook structurally cannot:

  * `/etc/apt/sources.list` in the SHIPPED image. The hook runs mid-build, before
    live-build rewrites apt's configuration for the binary stage. An image whose
    sources point at the live archive is not pinned, no matter what the build
    flags said (BUILD-NOTES #36), and that is invisible from inside the hook.
  * The ISO's own volume name, which lives on the medium and not in it — and
    which on arm64 is set by the re-master, AFTER live-build has been told
    something else entirely (BUILD-NOTES #40). This check is how that was found.
  * `os7-setup --version` and `--self-test`, run by CHROOTING INTO the image, so
    the binary resolves `/usr/lib/os7/release.json` against the image's root
    rather than the build container's.
  * WHETHER SECURE BOOT FIRMWARE WOULD LOAD THE MEDIUM AT ALL (added 2026-09-07).
    The signature chain is a property of the finished ISO's /EFI tree and of the
    FAT image the El Torito entry points at, so no hook can see it; and it is
    read with the IMAGE's own sbverify, because sbsigntool ships in the product
    on both architectures. `--self-test` is the other half of that rule — see
    secureboot_checks().

The rule this file exists to serve: **ask the thing itself.** A build log saying
the mirrors were pinned is a diagnostic. The sources.list in the image is the
fact.
"""

import base64
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import os7version

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# The mark's generator (docs/BRAND-PLAN.md BR6): what the image's icon and login
# mark MUST be, byte for byte, is what it renders from brand/os7-wordmark.svg.
sys.path.insert(0, os.path.join(REPO, "build", "lib"))
import brand  # noqa: E402

SNAPSHOT_HOST = "snapshot.ubuntu.com"

# Read from the image, in one container, in one pass. Anything needing a loop
# mount happens here; the checking happens in Python where a failure can say why.
PROBE = r"""
set -e
mkdir -p /mnt/iso /mnt/sq /mnt/rw /mnt/root
mount -o loop,ro /iso/ISONAME /mnt/iso
mount -t squashfs -o loop,ro /mnt/iso/casper/filesystem.squashfs /mnt/sq

# An overlay so the image can be CHROOTED INTO, not merely read.
#
# `cd /mnt/sq && ./usr/lib/os7-setup/os7-setup --version` looks equivalent and is
# not: the binary resolves /usr/lib/os7/release.json against the REAL root, so it
# reads the build container's filesystem and reports "no release manifest on this
# medium" about an image that has one. That was this script's first version, and
# it is the shape of a diagnostic that does not check the thing it claims to.
#
# squashfs is read-only, so the overlay is what makes chroot possible at all.
# This is the run-s2.sh pattern (spike S2 ran the NativeAOT binary inside the
# ISO's own root for the same reason).
mount -t tmpfs tmpfs /mnt/rw
mkdir -p /mnt/rw/up /mnt/rw/work
mount -t overlay overlay -o lowerdir=/mnt/sq,upperdir=/mnt/rw/up,workdir=/mnt/rw/work /mnt/root
mount --bind /dev /mnt/root/dev
mount -t proc proc /mnt/root/proc

# The trailing `echo` is not cosmetic. A section's command may end WITHOUT a
# newline - upinblue-logo.svg on the shipped image does, its last byte is the
# `>` of `</svg>` - and then the next `<<<marker>>>` lands on the same line as
# that `>`, parse_sections() does not recognise it, and the next section's
# lines are appended to THIS one while its own key never exists. Measured
# 2026-10-29: `cat` of that file made desktop.autostart vanish and the check
# after it fail with "<nothing read>", about a file that was fine.
# parse_sections() strips each section, so the extra line costs nothing.
emit() { printf '<<<%s>>>\n' "$1"; shift; "$@" 2>&1 || true; echo; }

emit release.json      cat /mnt/sq/usr/lib/os7/release.json
# What the image MEASURED itself to contain (hook 0075). release.json above is
# what os7-release DECLARES; since the ISO installs the packages (2026-08-28)
# the two are different files with different authors, on purpose.
emit image.json        cat /mnt/sq/usr/lib/os7/image.json
emit release.conf      cat /mnt/sq/usr/lib/os7/release.conf
emit build.conf        cat /mnt/sq/usr/lib/os7/build.conf
emit os-release        cat /mnt/sq/etc/os-release
# WHO OWNS THE OS/7 HALF. Until 2026-08-28 every one of these files was staged
# into the chroot unowned, and the update train could reach none of them (C7
# §6.1). dpkg is asked, file by file, because "the hook ran" is not the fact —
# the ownership is.
emit dpkg.os7          bash -c 'chroot /mnt/root dpkg-query -W -f="\${db:Status-Abbrev} \${Package} \${Version}\n" "os7-*" 2>/dev/null || true'
emit dpkg.owners       bash -c 'for f in /opt/microsoft/powershell/7/pwsh /usr/local/share/powershell/Modules/OS7/OS7.psd1 /usr/lib/os7-setup/os7-setup /usr/share/consolefonts/os7-console-16x32.psf.gz /usr/lib/os7/release.json /etc/apt/sources.list.d/os7.sources /etc/profile.d/95-os7-powershell.sh /usr/libexec/os7-migrate-firstboot /usr/lib/systemd/system/os7-job@.service /usr/lib/systemd/system/os7-automation.slice /usr/lib/systemd/system/os7-storage-relief.timer /usr/libexec/os7-storage-relief /etc/update-motd.d/40-os7-storage /opt/microsoft/powershell/7/powershell.config.json /usr/lib/os7/apps/versions/os7-versions /usr/share/nautilus-python/extensions/os7-versions.py /usr/lib/os7/apps/software-update/os7-software-update /usr/lib/os7/apps/containers/os7-containers /usr/libexec/os7-container-helper /usr/libexec/os7-container-helper-destroy /usr/libexec/os7-container-helper-install /usr/share/polkit-1/actions/org.os7.containers.policy /etc/update-motd.d/41-os7-update /usr/libexec/os7-update-notify /usr/lib/systemd/user/os7-update-notify.path /etc/default/grub.d/50-os7-boot-menu.cfg /etc/grub.d/06_os7_theme; do printf "%s -> %s\n" "$f" "$(chroot /mnt/root dpkg -S "$f" 2>/dev/null | cut -d: -f1 || echo UNOWNED)"; done'
emit dpkg.divert       bash -c 'chroot /mnt/root dpkg-divert --list /usr/lib/os-release 2>/dev/null || true'
emit os7.sources       bash -c 'cat /mnt/sq/etc/apt/sources.list.d/os7.sources 2>/dev/null || true'
emit os7.keyring       bash -c 'stat -c %s /mnt/sq/usr/share/keyrings/os7-archive-keyring.gpg 2>/dev/null || echo 0'
# WHICH KEYS, NOT HOW MANY BYTES. The line above has been the only thing this
# harness said about the anchor since it was written, and a medium whose anchor
# held nothing but a development key passed it. What a machine will ACCEPT is
# decided by the keys in this file, and nothing was reading them.
# gpg lives in os7-build, which is where this probe runs; the colon format is
# parsed in Python rather than by awk here, because the pairing of fpr to uid
# is the whole content and a shell quoting mistake would lose it silently.
emit os7.keyring.keys  bash -c 'gpg --batch --show-keys --with-colons /mnt/sq/usr/share/keyrings/os7-archive-keyring.gpg 2>/dev/null || true'
# THE CREDENTIAL FOR THAT SOURCE (RELEASE-PROCESS §4.2), and its MODE.
# The `machine` line is emitted and the password never is: this file is read
# into a report that gets pasted into commits and sessions.
emit os7.auth          bash -c 'sed -n "s/^machine /machine /p;s/^login /login /p" /mnt/sq/etc/apt/auth.conf.d/os7.conf 2>/dev/null || true'
emit os7.auth.mode     bash -c 'stat -c %a /mnt/sq/etc/apt/auth.conf.d/os7.conf 2>/dev/null || echo "(absent)"'
emit os7.auth.owner    bash -c 'chroot /mnt/root dpkg -S /etc/apt/auth.conf.d/os7.conf 2>/dev/null | cut -d: -f1 || echo UNOWNED'
# Q13: run-parts skips a banner script it cannot execute WITHOUT A WORD, so the
# mode is asked of the image, and the user units are asked whether anything
# wants them - a unit nothing starts is a file, not a feature.
# Q5 and BRL8: the installed menu - its wait, no memory tests, and the colour
# script, which grub-mkconfig skips WITHOUT A WORD if it is not executable. Both
# files are conffiles of os7-console, asked of dpkg, because a plain file would
# take an administrator's value away at the next update.
emit grub.menuwait    bash -c 'grep -E "^GRUB_(RECORDFAIL_TIMEOUT|DISABLE_MEMTEST)=" /mnt/sq/etc/default/grub.d/50-os7-boot-menu.cfg 2>&1; stat -c "%a theme" /mnt/sq/etc/grub.d/06_os7_theme 2>&1; echo "conffiles $(chroot /mnt/root dpkg-query -W -f="\${Conffiles}\n" os7-console 2>/dev/null | grep -c -E "50-os7-boot-menu.cfg|06_os7_theme")"'
emit update.notice     bash -c 'stat -c "%a %n" /mnt/sq/etc/update-motd.d/41-os7-update 2>&1; for u in path service; do l=/mnt/sq/usr/lib/systemd/user/graphical-session.target.wants/os7-update-notify.$u; if [ -L "$l" ]; then echo "wanted $u -> $(readlink "$l")"; else echo "NOT wanted $u"; fi; done'
emit os7.staged.debs   bash -c 'ls /mnt/sq/usr/lib/os7/packages/ 2>/dev/null || echo "(gone)"'
# The journal-flush ordering drop-in (BUILD-NOTES #109). Without it the flush
# beats zfs-mount.service on every boot, journald flushes onto the boot
# environment's root dataset, and the real /var/log then buries the journal —
# a machine with no journalctl output at all and no error anywhere.
emit journal.dropin    bash -c 'cat /mnt/sq/usr/lib/systemd/system/systemd-journal-flush.service.d/os7.conf 2>/dev/null || echo "(absent)"'
# The identity as a PERSON meets it (docs/IDENTITY-PLAN.md §6). None of these is
# derivable from os-release: the product line is OS/7's own file precisely so
# that no user-facing surface depends on a field Microsoft's agents also read
# (I1), and what is executable in update-motd.d is a property of the filesystem.
emit product           cat /mnt/sq/usr/lib/os7/product
emit issue             cat /mnt/sq/etc/issue
emit issue.net         cat /mnt/sq/etc/issue.net
emit qol.legal         bash -c 'cat /mnt/sq/etc/legal 2>/dev/null'
emit qol.pwshenv       bash -c 'grep -h "^POWERSHELL_UPDATECHECK=\|^POWERSHELL_TELEMETRY_OPTOUT=\|^export POWERSHELL_" /mnt/sq/etc/profile.d/95-os7-powershell.sh /mnt/sq/usr/lib/environment.d/60-os7-powershell.conf 2>/dev/null'
emit qol.pwshroads     bash -c 'echo "manager $(chroot /mnt/root systemd-analyze cat-config systemd/system.conf 2>/dev/null | grep "^DefaultEnvironment=" | tr "\n" " ")"; echo "pam $(grep -c -x -e POWERSHELL_UPDATECHECK=Off -e POWERSHELL_TELEMETRY_OPTOUT=1 /mnt/sq/etc/environment 2>/dev/null) path $(grep -c "^PATH=" /mnt/sq/etc/environment 2>/dev/null)"; echo "marker $(cat /mnt/sq/var/lib/os7/powershell-environment-written 2>/dev/null || echo absent)"'
emit qol.apt           bash -c 'chroot /mnt/root env -i PATH=/usr/bin:/bin apt-config dump APT::Periodic::Unattended-Upgrade 2>/dev/null; echo "esmhooks $(chroot /mnt/root env -i PATH=/usr/bin:/bin apt-config dump binary::apt::AptCli::Hooks::Upgrade 2>/dev/null | grep -c esm)"'
emit qol.masked        bash -c 'for u in apt-news.service esm-cache.service update-notifier-motd.timer update-notifier-download.timer; do if [ -e /mnt/sq/usr/lib/systemd/system/$u ]; then echo "$u $(readlink /mnt/sq/etc/systemd/system/$u 2>/dev/null || echo unmasked)"; fi; done'
emit qol.ssscache      bash -c 'echo "by $(chroot /mnt/root dpkg-divert --listpackage /usr/sbin/sss_cache 2>/dev/null)"; out=$(chroot /mnt/root /usr/sbin/sss_cache -U 2>&1); echo "rc=$? lines=$(printf "%s" "$out" | grep -c .)"'
emit motd.d            bash -c 'cd /mnt/sq/etc/update-motd.d 2>/dev/null && for f in *; do [ -f "$f" ] && printf "%s %s\n" "$f" "$(stat -c %A "$f")"; done || true'
emit motd-news         bash -c 'cat /mnt/sq/etc/default/motd-news 2>/dev/null || true'
# WHAT IS WORLD-WRITABLE IN THE SHIPPED IMAGE (BUILD-NOTES #117).
#
# Not a hygiene sweep — a regression test for a specific defect that shipped.
# live-build copies config/includes.chroot/ verbatim, and on the x64 Windows
# host Docker Desktop presents every bind-mounted path as 0777, so the modes
# `cp -a` preserved were the mount's invention. OS7-1.0.0.159-amd64.iso carried
# 27 world-writable paths, among them /usr/lib/systemd/system and
# /usr/lib/systemd/system-generators: a local user could drop in a unit or a
# generator that systemd then runs as root.
#
# Symlinks are excluded because a symlink is always 0777 and says nothing, and
# the sticky ones (/tmp, /var/tmp) are excluded because 1777 is correct there.
emit perms.worldwritable bash -c 'find /mnt/sq -xdev \( -type f -o -type d \) -perm -0002 ! -perm -1000 -printf "%M %p\n" 2>/dev/null | sed "s|/mnt/sq||" | sort'
# And the same question from the other side: does each file the authored tree
# ships carry the mode GIT records for it? The paths and the expected modes are
# git's answer, substituted in by read_image, so a file added to
# includes.chroot is covered the moment it is committed.
# stat -c %a:%F UNQUOTED, deliberately: this whole line reaches the container as
# one `bash -c` argument inside another, and a nested pair of double quotes did
# not survive the trip -- every file came back MISSING, which reads as an image
# defect and is a quoting bug in the probe. The format string has no whitespace,
# so it needs no quotes.
emit perms.includes    bash -c 'for p in INCLUDESPATHS; do if [ -L /mnt/sq/$p ]; then k=symlink; else k=file; fi; printf "%s %s %s\n" "$(stat -c %a /mnt/sq/$p 2>/dev/null || echo MISSING)" "$k" "$p"; done'
# THE SSH HOST KEYS, and the unit that makes them (BUILD-NOTES #118).
#
# Three questions, because two of them can be right while the machine is still
# unreachable: is OS/7's unit there, is it ENABLED (a unit nothing wants is a
# unit that never runs), and does the image ship no host keys of its own --
# which it must not, or every OS/7 machine in the world would share one.
emit ssh.keygen.unit   bash -c 'test -f /mnt/sq/usr/lib/systemd/system/os7-sshd-keygen.service && echo present || echo ABSENT'
emit ssh.keygen.wanted bash -c 'test -L /mnt/sq/usr/lib/systemd/system/ssh.service.wants/os7-sshd-keygen.service && test -L /mnt/sq/usr/lib/systemd/system/ssh.socket.wants/os7-sshd-keygen.service && echo enabled || echo NOT-ENABLED'
# AND THE ORDERING THAT #120 COST. Naming ssh.socket in Before= closes an
# ordering cycle (the unit is After=basic.target, basic.target is after
# sockets.target, ssh.socket is Before=sockets.target) and systemd breaks it by
# deleting the SOCKET's start job -- a machine listening on nothing. The unit
# must order itself before the SERVICES only.
emit ssh.keygen.before bash -c 'grep -E "^Before=" /mnt/sq/usr/lib/systemd/system/os7-sshd-keygen.service 2>/dev/null || echo "(none)"'
emit ssh.hostkeys      bash -c 'ls /mnt/sq/etc/ssh/ssh_host_* 2>/dev/null | wc -l'
emit sources.list      cat /mnt/sq/etc/apt/sources.list
emit sources.list.d    bash -c 'cat /mnt/sq/etc/apt/sources.list.d/*.sources 2>/dev/null || true'
emit packages.count    bash -c 'wc -l < /mnt/sq/usr/lib/os7/packages.manifest'
# The membership decisions, read out of the SHIPPED manifest. Two of them were
# made on a dependency graph and one of them was wrong about what installs the
# kernel (BUILD-NOTES #62), so they are asked of the artefact from now on.
emit packages.curated  bash -c "grep -E '^(dotnet|aspnetcore|linux-(generic|image-generic|headers|main-modules-zfs))' /mnt/sq/usr/lib/os7/packages.manifest | cut -f1 | sort || true"
# THE ARCHIVE EXCEPTION (os7-release.conf), asked of the artefact: what shipped
# at which version, which kernels /boot holds and which one the MEDIUM boots,
# and whether the exception's suite really left. Every file in sources.list.d is
# read, not only *.sources: live-build writes a config/archives source as a
# .list, and the pin check below would never have seen one left behind.
emit packages.manifest cat /mnt/sq/usr/lib/os7/packages.manifest
emit apt.files         bash -c 'ls -1 /mnt/sq/etc/apt/sources.list.d/ /mnt/sq/etc/apt/preferences.d/ 2>/dev/null || true'
emit apt.everysource   bash -c 'cat /mnt/sq/etc/apt/sources.list /mnt/sq/etc/apt/sources.list.d/* 2>/dev/null || true'
emit apt.lists         bash -c 'ls -1 /mnt/sq/var/lib/apt/lists/ 2>/dev/null || true'
emit boot.kernels      bash -c 'cd /mnt/sq/boot 2>/dev/null && ls -1 vmlinuz-* 2>/dev/null || true'
# The medium's own kernel is casper/vmlinuz-<abi> - NOT casper/vmlinuz, and not
# byte-identical to the one in /boot (measured on OS7-1.0.0.267-amd64.iso: a
# cmp against casper/vmlinuz answered DIFF for the only kernel there was). So
# it is asked by NAME, which carries the ABI.
emit casper.kernel     bash -c 'cd /mnt/iso/casper 2>/dev/null && ls -1 vmlinuz* 2>/dev/null || true'
# THE DESKTOP'S IDENTITY, asked of the SHIPPED image (amd64; empty on arm64,
# which is server-only and has no desktop at all).
#
# Every one of these was a real failure on OS7-1.0.0.109-amd64.iso, and none of
# them was visible to a build hook:
#
#   * the dconf database named no session, so GDM used Ubuntu's default and the
#     Ubuntu session mode's Yaru stylesheet beat the theme that was correctly
#     installed beside it;
#   * gnome-initial-setup was installed and ran on first login;
#   * plymouth's Ubuntu logo shipped as the boot mark.
#
# A hook could only have reported on the chroot at the moment it ran. This
# reports on the artefact.
emit desktop.dconf     bash -c 'chroot /mnt/root env -i PATH=/usr/bin:/bin DCONF_PROFILE=/etc/dconf/profile/user dconf dump /org/gnome/ 2>/dev/null || true'
emit desktop.sessions  bash -c 'ls /mnt/sq/usr/share/wayland-sessions/ 2>/dev/null || true'
emit desktop.modes     bash -c 'ls /mnt/sq/usr/share/gnome-shell/modes/ 2>/dev/null || true'
emit desktop.templates bash -c 'for t in administrator standard; do echo "== $t"; cat /mnt/sq/etc/accountsservice/user-templates/$t 2>/dev/null || echo MISSING; done'
emit qol.os7shell      bash -c 'd=/mnt/sq/usr/share/gnome-shell/extensions/os7-shell@os7; for f in metadata.json extension.js; do [ -s $d/$f ] && echo "file $f" || echo "MISSING $f"; done; grep -o "\"shell-version\"[^]]*" $d/metadata.json 2>/dev/null; echo "running $(chroot /mnt/root gnome-shell --version 2>/dev/null)"'
emit qol.langpacks     bash -c 'for l in de en fr nl it es; do for p in language-pack-$l-base language-pack-gnome-$l-base; do if chroot /mnt/root dpkg -s $p >/dev/null 2>&1; then echo "have $p"; else echo "LACK $p"; fi; done; done'
emit qol.updater       bash -c 'echo "by $(chroot /mnt/root dpkg-divert --listpackage /usr/bin/update-manager 2>/dev/null)"; echo "shim $(grep -c os7-software-update /mnt/sq/usr/bin/update-manager 2>/dev/null)"'
emit qol.menu          bash -c 'for d in update-manager gnome-language-selector info vim; do f=/usr/share/applications/$d.desktop; if [ -e /mnt/sq$f ]; then echo "SHOWN $d"; else echo "hidden $d"; fi; done; for p in sysprof gnome-shell-extension-prefs; do if chroot /mnt/root dpkg -s $p >/dev/null 2>&1; then echo "INSTALLED $p"; else echo "absent $p"; fi; done'
# THE TYPEFACE (Leonardo, 2026-12-01): which family fontconfig resolves for
# the two names the desktop and OS/7's applications ask for. %{family[0]}
# because fontconfig lists every name a face answers to.
emit desktop.interfont bash -c 'for f in "Inter" "Inter Display"; do chroot /mnt/root env -i PATH=/usr/bin:/bin fc-match -f "%{family[0]}|" "$f" 2>/dev/null; done; echo'
emit desktop.aboutlogo bash -c 'for f in ubuntu-logo-text.svg ubuntu-logo-text-dark.svg; do p=/usr/share/pixmaps/$f; if cmp -s /mnt/sq$p /mnt/sq/usr/share/icons/hicolor/scalable/apps/os7.svg; then echo "mark os7 $f"; else echo "mark OTHER $f"; fi; echo "by $(chroot /mnt/root dpkg-divert --listpackage $p 2>/dev/null || true) $f"; done'
emit desktop.debrand   bash -c 'for p in gnome-initial-setup ubuntu-report ubuntu-insights whoopsie apport apport-gtk ubuntu-docs firefox plymouth-theme-ubuntu-text; do if chroot /mnt/root dpkg -s "$p" >/dev/null 2>&1; then echo "PRESENT $p"; else echo "absent  $p"; fi; done'
emit desktop.kept      bash -c 'for p in ubuntu-desktop-minimal gnome-shell gdm3 nautilus network-manager snapd microsoft-edge-stable intune-portal code; do if chroot /mnt/root dpkg -s "$p" >/dev/null 2>&1; then echo "present $p"; else echo "MISSING $p"; fi; done'
emit desktop.pin       bash -c 'cat /mnt/sq/etc/apt/preferences.d/os7-desktop-exclusions.pref 2>/dev/null || true'
emit desktop.pinforce  bash -c 'chroot /mnt/root env -i PATH=/usr/bin:/bin apt-cache policy gnome-initial-setup firefox ubuntu-report 2>/dev/null || true'
emit desktop.logo      bash -c 'ls -l /mnt/sq/usr/share/icons/hicolor/scalable/apps/os7.svg /mnt/sq/usr/share/plymouth/themes/spinner/bgrt-fallback.png /mnt/sq/usr/share/plymouth/themes/spinner/bgrt-fallback.png.distrib 2>&1 || true'

# THE LOGIN SCREEN — the surface every check above is blind to.
#
# The greeter does not read /etc/dconf/db/os7. It reads
# /var/lib/gdm3/greeter-dconf-defaults, compiled from /usr/share/gdm/dconf by
# gdm.service's ExecStartPre, through a profile with no system-db in it at all
# — so GNOME's documented /etc/dconf/db/gdm.d/ is inert on Ubuntu and a keyfile
# put there is read by nobody (BUILD-NOTES #110). Everything `desktop.dconf`
# above proves was true of an image whose login screen said Ubuntu.
#
# And the value it has to beat is a gschema override in a package that cannot
# be removed, so PRESENCE of our keyfile answers nothing. This compiles the
# directory the way gdm does, inside the image's own root, and asks GSettings —
# the one thing that resolves an override against a dconf database — what the
# greeter would draw.
cat > /mnt/root/tmp/os7-greeter-probe.sh <<'GREETER'
#!/bin/sh
d=$(mktemp -d) || exit 0
dconf compile "$d/db" /usr/share/gdm/dconf 2>/dev/null || exit 0
printf 'file-db:%s/db\n' "$d" > "$d/profile"
get() { DCONF_PROFILE="$d/profile" gsettings get "$1" "$2" 2>/dev/null; }
echo "logo=$(get org.gnome.login-screen logo)"
echo "accent=$(get org.gnome.desktop.interface accent-color)"
echo "font=$(get org.gnome.desktop.interface font-name)"
echo "background=$(get com.ubuntu.login-screen background-color)"
echo "theme=$(readlink -f /usr/share/gnome-shell/gdm-theme.gresource)"
echo "icons=$(readlink -f /usr/share/gnome-shell/gdm-icons.gresource)"
# THE MARK, ASKED OF THE LOADER THAT WILL LOAD IT. Not rsvg-convert, which is
# what the build hook used for one build while the login screen came up EMPTY:
# gnome-shell's St.TextureCache goes through GdkPixbuf, GdkPixbuf sniffs a
# 256-byte prefix rather than parsing, and a documentation header put `<svg`
# at byte 2764. load_file_sync then THROWS inside LoginDialog, mid-construction,
# and there is no dialog to log in from. docs/BUILD-NOTES.md #111.
python3 - <<'PYPROBE' 2>/dev/null
import gi
gi.require_version("GdkPixbuf", "2.0")
from gi.repository import GdkPixbuf
for path in ("/usr/share/pixmaps/os7-logo-login.svg",
             "/usr/share/pixmaps/upinblue-logo.svg"):
    tag = path.split("/")[-1].split(".")[0]
    try:
        off = open(path, "rb").read().find(b"<svg")
        pb = GdkPixbuf.Pixbuf.new_from_file(path)
        print("%s=OK %dx%d off=%d" % (tag, pb.get_width(), pb.get_height(), off))
    except BaseException as exc:
        print("%s=FAIL %s" % (tag, " ".join(str(exc).split())[:90]))
PYPROBE
GREETER
emit desktop.greeter   bash -c 'chroot /mnt/root env -i PATH=/usr/bin:/bin:/usr/sbin:/sbin sh /tmp/os7-greeter-probe.sh 2>&1 || true'
emit desktop.greeterdir bash -c 'ls /mnt/sq/usr/share/gdm/dconf/ 2>&1 || true'
emit desktop.greeterlogo bash -c 'ls -l /mnt/sq/usr/share/pixmaps/os7-logo-login.svg /mnt/sq/usr/share/pixmaps/upinblue-logo.svg 2>&1 || true'
# THE MARKS THEMSELVES, not their listing. BRAND-PLAN BR6: the icon is a byte
# copy of brand/os7-tile.svg and the login mark is what build/lib/brand.py
# renders from the master and the vendor file - so the files are brought home
# and compared against what the repository says they must be. An image whose
# build staged an older copy, or whose tree was edited behind the generator,
# fails HERE and not on a login screen.
emit desktop.iconsvg   cat /mnt/sq/usr/share/icons/hicolor/scalable/apps/os7.svg
# THE BOOT SPLASH (BRAND-PLAN BR8), on BOTH architectures: which theme
# default.plymouth names, who owns it, and the theme's files themselves, brought
# home as base64 so the sprites can be decoded and compared with what
# build/lib/brand.py renders from the master — pixels, not bytes, for the zlib
# reason brand_raster.py gives.
emit splash.alt        bash -c 'chroot /mnt/root update-alternatives --query default.plymouth 2>&1 | grep -E "^(Status|Value):" || true'
emit splash.owner      bash -c 'chroot /mnt/root dpkg -S /usr/share/plymouth/themes/os7/os7.plymouth 2>/dev/null | cut -d: -f1'
emit splash.files      bash -c 'cd /mnt/sq/usr/share/plymouth/themes/os7 2>/dev/null && for f in *; do printf "%s %s\n" "$f" "$(base64 -w0 "$f")"; done || true'
emit desktop.loginsvg  cat /mnt/sq/usr/share/pixmaps/os7-logo-login.svg
emit desktop.vendorsvg cat /mnt/sq/usr/share/pixmaps/upinblue-logo.svg
# `grep -c` prints 0 AND exits 1 when nothing matches, so `$(grep -c … || echo 0)`
# yields TWO lines and the parser on the other side gets a row with one field.
# grep -q in an if, which answers the question that was actually asked.
emit desktop.autostart bash -c 'for f in update-notifier ubuntu-advantage-notification; do if grep -q "^Hidden=true" /mnt/sq/etc/xdg/autostart/$f.desktop 2>/dev/null; then echo "$f hidden"; else echo "$f LIVE"; fi; done'
emit desktop.relupg    bash -c 'grep -E "^Prompt=" /mnt/sq/etc/update-manager/release-upgrades 2>/dev/null || true'

# THE TERMINAL, and what it lands in.
#
# `desktop.handoff` is the one that matters and it is not a file check: it
# starts bash the way gnome-terminal will once login-shell=true, feeds it a
# PowerShell expression, and reports what answered. If the hand-off works, the
# reply is PowerShell's own version string; if it does not, bash gets the line
# and fails. -i is what puts `i` in $- and satisfies the drop-in's first guard;
# stdin being a pipe costs a job-control complaint on stderr and nothing else.
emit desktop.termlogin chroot /mnt/root env -i PATH=/usr/bin:/bin DCONF_PROFILE=/etc/dconf/profile/user dconf read /org/gnome/terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9/login-shell
emit desktop.termalt   bash -c 'readlink /mnt/sq/etc/alternatives/x-terminal-emulator 2>&1 || true'
# Q11: the face the terminal profile names, as fontconfig RESOLVES it - a name
# that resolves to nothing falls back to the default face without a word - and
# the PowerShell menu entry, validated by the image's own desktop-file-validate.
emit desktop.termfont  bash -c 'chroot /mnt/root env -i PATH=/usr/bin:/bin fc-match -f "%{family}|%{file}" "Cascadia Mono" 2>/dev/null; echo'
emit desktop.pwshentry bash -c 'f=/usr/share/applications/os7-powershell.desktop; if [ -f /mnt/sq$f ]; then grep -E "^(Name|Exec)=" /mnt/sq$f; chroot /mnt/root desktop-file-validate $f >/dev/null 2>&1 && echo "valid" || echo "INVALID: $(chroot /mnt/root desktop-file-validate $f 2>&1 | head -3 | tr "\n" " ")"; else echo MISSING; fi'
emit desktop.pwsh      bash -c 'readlink /mnt/sq/usr/bin/pwsh 2>&1; ls -d /mnt/sq/opt/microsoft/powershell/* 2>&1'
emit desktop.handoff   bash -c "printf '\$PSVersionTable.PSVersion.ToString()\nexit\n' | chroot /mnt/root env -i HOME=/root TERM=dumb PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin bash --login -i 2>/dev/null || true"

emit setup.version     chroot /mnt/root /usr/lib/os7-setup/os7-setup --version
emit setup.selftest    bash -c 'chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin /usr/lib/os7-setup/os7-setup --self-test | tail -3'

# THE BASH THE INSTALLER GENERATES, CHECKED AS BASH.
#
# os7-setup builds shell scripts and runs them in a chroot on the target. They
# are C# interpolated raw strings, so a brace in the shell collides with an
# interpolation hole and a '$' can be eaten by a quoting layer - both of which
# produce a script that COMPILES FINE and fails halfway through an install.
#
# One such bug shipped into an ISO on 2026-08-24: a /etc/shadow check whose '$'
# the shell consumed, inverting it into "the password field is empty". It would
# have failed every install, and it was found by reading the generated script.
#
# --dry-run writes every script it would run into the log, so this asks the
# SHIPPED binary for them and runs `bash -n` over each - against the image's own
# bash, which is the one that would have run them.
cat > /tmp/p.json <<'PLAN'
{"version":1,"intent":"Install","language":"en_US.UTF-8","keyboard":"us",
 "timezone":"UTC","mode":"Headless",
 "storage":{"disk":"/dev/disk/by-id/checkimage","layout":"single","efiMiB":512,
            "bpoolGiB":2,"encrypt":true,"swap":"zram"},
 "account":{"hostname":"checkimage","username":"checker","fullName":"Check"},
 "network":{"interface":"auto","kind":"Wired","method":"Static",
            "address":"10.0.2.99/24","gateway":"10.0.2.2",
            "nameservers":["10.0.2.3"],"search":["corp.example.com"]}}
PLAN
printf '%s' 'check-image-passphrase' > /tmp/p.pass
printf '%s' 'check-image-password'   > /tmp/p.pw
cp /tmp/p.json /tmp/p.pass /tmp/p.pw /mnt/root/tmp/ 2>/dev/null || true
chroot /mnt/root /usr/lib/os7-setup/os7-setup --unattend /tmp/p.json     --passphrase-file /tmp/p.pass --password-file /tmp/p.pw --dry-run     >/dev/null 2>&1 || true
emit setup.dryrun      bash -c 'cat /mnt/root/var/log/os7-setup/setup.log 2>/dev/null || true'

# THE SAME PLAN AGAIN, WITH mode=Gui.
#
# Until 2026-08-25 this file only ever ran the Headless branch, and nothing else
# reached the other one either: InstallPlan.Mode defaults to Headless and arm64
# forces it. So InstallModeStep's GUI script - the one that decides whether an
# amd64 desktop install actually comes up on a desktop - had never been parsed
# by any bash, on any host, ever. An unrun branch is not a working branch, and
# this is the cheapest place that can say so: no VM, no install, just the
# SHIPPED binary asked what it would do.
#
# The log is removed first because the second run appends to the same ring.
sed 's/"mode":"Headless"/"mode":"Gui"/' /tmp/p.json > /tmp/p.gui.json
cp /tmp/p.gui.json /mnt/root/tmp/ 2>/dev/null || true
rm -f /mnt/root/var/log/os7-setup/setup.log
chroot /mnt/root /usr/lib/os7-setup/os7-setup --unattend /tmp/p.gui.json --passphrase-file /tmp/p.pass --password-file /tmp/p.pw --dry-run >/dev/null 2>&1 || true
emit setup.dryrun.gui  bash -c 'cat /mnt/root/var/log/os7-setup/setup.log 2>/dev/null || true'
# THE Zfs MODULE'S SELF-TEST, run against the SHIPPED module and the recorded
# ZFS output shipped beside it (docs/ZFS-POWERSHELL-PLAN.md Z10).
#
# It cannot live in build hook 0060. A live-build hook may import a module by
# path and list its exports, but calling a function that needs a bundled cmdlet
# — Get-Content, ConvertFrom-Json — fails there, and BUILD-NOTES #38 is the
# measurement. This chroot is an overlay with /dev bound, which is the
# environment where #38 saw those cmdlets work.
#
# Because that environment is the one #38 says not to build on, the result is
# read in two parts: whether PowerShell got as far as producing a verdict at
# all, and what the verdict was. Only the second one can fail the image.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Zfs/Zfs.psd1 -Force; Test-ZfsModule' >/tmp/zfs.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/zfs.txt
emit zfs.selftest      bash -c 'tail -30 /tmp/zfs.txt'

# THE BACKUP LAYER'S SELF-TEST, in the same chroot and read the same way
# (docs/BACKUP-PLAN.md §9). Offline: it exercises the guard that keeps a
# snapshot policy away from the boot environments, the sanoid.conf renderer, the
# path-to-dataset resolution and the syncoid command line — none of which needs
# ZFS, sanoid or a disk.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/OS7/OS7.psd1 -Force; Test-OS7Backup' >/tmp/backup.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/backup.txt
emit backup.selftest   bash -c 'tail -30 /tmp/backup.txt'

# SET-OS7THEME'S KEYS, ASKED OF GSETTINGS IN THE IMAGE (BUILD-NOTES #172). The
# cmdlet reads the theme's keyfile with its own parser and hands gsettings what
# it makes of each group; for a relocatable group it made a schema that does
# not exist, and the cmdlet threw on every machine. Asked through the module's
# own function, so it is the module's answer that is checked and not the file.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/OS7/OS7.psd1 -Force; $p = & (Get-Module OS7) { Get-OS7ThemeKeys }; "COUNT $(@($p).Count)"; foreach ($k in $p) { $global:LASTEXITCODE = $null; $l = & gsettings list-keys $k.Schema 2>$null; if ($LASTEXITCODE -ne 0 -or @($l) -notcontains $k.Key) { "BAD $($k.Schema) $($k.Key)" } }' >/tmp/themekeys.txt 2>&1 || true
emit desktop.themekeys bash -c 'cat /tmp/themekeys.txt'

# THE Net MODULE'S SELF-TEST, in the same chroot and read the same way
# (docs/POWERSHELL-SURFACE-PLAN.md P2). Offline by construction: the netplan
# document generator is a pure function, so this needs no interface, no netplan
# and no root.
#
# It checks the module's own contract — the YAML escaping, the refusal to render
# NetworkMethod None, the line endings and the securestring handling — and NOT
# the netplan specification itself, which has exactly one owner in
# installer/testing/check-netplan-rule.py. A copy of those cases here would be a
# third place for them to drift.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Net/Net.psd1 -Force; Test-NetModule' >/tmp/net.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/net.txt
emit net.selftest      bash -c 'tail -30 /tmp/net.txt'

# THE Time MODULE'S SELF-TEST, in the same chroot and read the same way
# (docs/POWERSHELL-SURFACE-PLAN.md P2). Offline: it replays RECORDED chronyc
# output and builds its own zone tree, so it needs no chronyd, no network and
# no root -- which is what lets it run here at all.
#
# It is the check that a chrony whose CSV changed shape would fail the BUILD
# rather than a machine: the module asserts the field COUNTS (14 for tracking,
# 10 for sources), and a shifted field moves a number into `LeapStatus`, after
# which the machine reports itself synchronised on the strength of a string
# comparison.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Time/Time.psd1 -Force; Test-TimeModule' >/tmp/time.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/time.txt
emit time.selftest     bash -c 'tail -30 /tmp/time.txt'

# THE Systemd MODULE'S SELF-TEST. Offline by construction: it replays RECORDED
# systemctl and journalctl output, so it needs no PID 1 and no journal -- which
# is what lets it run here at all, in a chroot that has neither.
#
# The case it exists for is a journal MESSAGE that arrived as a BYTE ARRAY
# rather than a string. A parser that assumes a string puts `System.Object[]`
# in the message column of the one line somebody is trying to read.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Systemd/Systemd.psd1 -Force; Test-SystemdModule' >/tmp/systemd.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/systemd.txt
emit systemd.selftest  bash -c 'tail -30 /tmp/systemd.txt'

# THE Directory MODULE'S SELF-TEST. Offline by construction: everything it
# checks sits ABOVE the module's one .NET seam, so no socket is opened, no bind
# is attempted and no TLS is negotiated -- which is what lets it run in a chroot
# with no network and no domain controller.
#
# This chroot is the environment the module was SHAPED for, not merely a
# convenient one. BUILD-NOTES #38/#82: a cmdlet that has to autoload by name
# does not resolve here, and `Add-Type -AssemblyName ...` is
# Microsoft.PowerShell.Utility. The module therefore never calls Add-Type and
# reaches System.DirectoryServices.Protocols as a bare type literal, because
# the assembly ships beside pwsh. If that ever stops being true, the module
# loads and the first LDAP type reference fails -- and this is the only check
# in the repository that asks the question in the chroot where it bites.
#
# The case it exists for is BUILD-NOTES #94: SessionOptions.ProtocolVersion
# reads back 2. A connection that binds without setting 3 speaks LDAPv2, which
# Active Directory refuses, and the refusal presents as a bad password.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Directory/Directory.psd1 -Force; Test-DirectoryModule' >/tmp/directory.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/directory.txt
emit directory.selftest bash -c 'tail -30 /tmp/directory.txt'
# The Hardware module, asked to check itself. Same trade as the four above and
# one more reason: this module's fixtures include `dkms status` output in which
# a module whose build FAILED reads `added` — the same word a module nobody has
# ever tried to build reads. A parser that stopped honouring that distinction
# would make the update train's driver gate pass a machine whose network card
# is about to disappear, and it would do so silently. Better to fail the build.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Hardware/Hardware.psd1 -Force; Test-HardwareModule' >/tmp/hardware.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/hardware.txt
emit hardware.selftest bash -c 'tail -30 /tmp/hardware.txt'
# The Docker module, asked to check itself against the engine recordings it
# ships with. No engine is on the image and none is needed: the self-test
# replays recorded answers through the module's own seam, and the thing it
# guards is the API range being equal to those recordings (CONTAINERS-PLAN §3).
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Docker/Docker.psd1 -Force; Test-DockerModule' >/tmp/docker.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/docker.txt
emit docker.selftest bash -c 'tail -30 /tmp/docker.txt'
# Apt and Tailscale, the vendor-source layers (docs/VENDOR-APPS-PLAN.md §6),
# asked the same way. Neither needs its program: Apt replays recorded apt,
# apt-cache, dpkg-query and gpg output, and the tailscale CLI is not on the
# image at all - a role installs it - so Test-TailscaleModule replays the
# 1.104.5 recordings it ships with.
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Apt/Apt.psd1 -Force; Test-AptModule' >/tmp/apt.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/apt.txt
emit apt.selftest bash -c 'tail -30 /tmp/apt.txt'
chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin HOME=/root /usr/bin/pwsh -NoProfile -NonInteractive -Command 'Import-Module /usr/local/share/powershell/Modules/Tailscale/Tailscale.psd1 -Force; Test-TailscaleModule' >/tmp/tailscale.txt 2>&1 && rc=0 || rc=$?
echo "EXIT=$rc" >> /tmp/tailscale.txt
emit tailscale.selftest bash -c 'tail -30 /tmp/tailscale.txt'

# The three facts about backups that are properties of the IMAGE rather than of
# any program: the two binaries are there, the defaults file OS/7 reads its
# legal-key list out of is there, and no policy has been baked in.
emit backup.files      bash -c 'for f in /mnt/root/usr/sbin/sanoid /mnt/root/usr/sbin/syncoid /mnt/root/usr/share/sanoid/sanoid.defaults.conf /mnt/root/usr/libexec/os7-backup-replicate /mnt/root/usr/libexec/os7-backup-firstboot /mnt/root/usr/lib/systemd/system/os7-backup-replicate.timer; do [ -s "$f" ] && echo "ok $f" || echo "MISSING $f"; done; for f in /mnt/root/etc/sanoid/sanoid.conf /mnt/root/etc/os7/backup.json; do [ -e "$f" ] && echo "BAKED-IN $f" || echo "absent $f"; done'

# THE GENERATOR THAT QUIETENS THE SETUP MEDIUM, run out of the SHIPPED image.
#
# Hook 0070 checks all of this during the build. This checks it again on the
# artefact, and the two are not the same question: includes.chroot files have
# been dropped between the chroot and the binary stage before, and a generator
# without its executable bit is skipped by systemd in complete silence.
# BUILD-NOTES #79, and the same argument as the pin check above.
#
# The gate is exercised rather than read - against a copy with /proc/cmdline
# substituted for a file, and the substitution is counted, so the thing under
# test cannot quietly be a different program (BUILD-NOTES #66).
cat > /tmp/quiesce.sh <<'QSH'
G=/mnt/sq/usr/lib/systemd/system-generators/os7-setup-quiesce
[ -s "$G" ] || { echo "MISSING $G"; exit 0; }
echo "mode $(stat -c %a "$G")"
echo "units $(sed -n '/^UNITS="/,/^"$/p' "$G" | grep -cE '[A-Za-z0-9@._-]+\.(service|socket|timer|path)$')"
if sh -n "$G" 2>/dev/null; then echo "parses"; else echo "PARSE-ERROR"; fi
W=$(mktemp -d)
sed "s#/proc/cmdline#$W/cmdline#g" "$G" > "$W/gen"
chmod 0755 "$W/gen"
echo "substituted $(diff "$G" "$W/gen" | grep -c '^>')"
gate() {
    rm -rf "$W/early"; mkdir -p "$W/early"
    printf '%s\n' "$2" > "$W/cmdline"
    "$W/gen" "$W/n" "$W/early" "$W/l" >/dev/null 2>&1 || true
    echo "gate.$1 $(find "$W/early" -maxdepth 1 -type l | wc -l) $(readlink "$W/early/unattended-upgrades.service" 2>/dev/null || echo none)"
}
gate install "BOOT_IMAGE=/casper/vmlinuz boot=casper os7.setup=1 quiet"
gate live    "BOOT_IMAGE=/casper/vmlinuz boot=casper quiet splash"
gate trap    "BOOT_IMAGE=/casper/vmlinuz noos7.setup=10 quiet"
QSH
emit quiesce           bash /tmp/quiesce.sh

# WHAT THE IMAGE WOULD DO TO THE CONSOLE LOGLEVEL. `loglevel=0` on the Install
# entry is undone by this file, which is the second half of BUILD-NOTES #79 and
# the reason os7-setup takes console_loglevel itself. Read here so that a future
# image which stops shipping it is noticed rather than assumed.
emit printk.sysctl     bash -c 'grep -rh "kernel.printk" /mnt/sq/usr/lib/sysctl.d/ /mnt/sq/etc/sysctl.d/ 2>/dev/null || echo "(none)"'

# THE ZFS ARC's CEILING AS THE IMAGE LEAVES IT. No modprobe.d options at all is
# the measured state and is exactly why InstallerEnvironmentStep exists; if a
# later image starts shipping one, the step and the file have to be reconciled.
emit zfs.modprobe      bash -c 'grep -rh "zfs" /mnt/sq/etc/modprobe.d/ /mnt/sq/usr/lib/modprobe.d/ 2>/dev/null || echo "(none)"'

emit volume            bash -c 'blkid -o value -s LABEL /iso/ISONAME'
emit grub.cfg          bash -c 'cat /mnt/iso/boot/grub/grub.cfg 2>/dev/null | head -40'

# THE SECURE BOOT CHAIN ON THE MEDIUM (D1, installer/SETUP-PLAN.md §5).
#
# The chain the product decided on is Microsoft -> shim -> Canonical-signed
# GRUB -> Canonical-signed kernel, and on the INSTALLED disk it is there:
# measured 2026-09-07 out of an os7-setup install's ESP, without booting it.
# The MEDIUM is the half nobody had asked, and the answer matters most on
# amd64, where firmware ships with Secure Boot ON and therefore refuses an
# unsigned loader outright.
#
# TWO SIDES ARE READ, because firmware picks one and different firmware picks
# differently: the ISO9660 tree's /EFI/BOOT, and the FAT image the El Torito
# entry actually points at (boot/grub/efiboot.img). A medium whose two sides
# disagree boots differently depending on the machine, which is the shape of a
# defect that reproduces on one bench and nowhere else.
mkdir -p /mnt/esp
mount -o loop,ro /mnt/iso/boot/grub/efiboot.img /mnt/esp 2>/dev/null || true
emit sb.iso.efidir     bash -c 'ls -l /mnt/iso/EFI/BOOT/ 2>&1'
emit sb.esp.efidir     bash -c 'ls -l /mnt/esp/EFI/BOOT/ 2>&1'
emit sb.cfg            bash -c 'for f in /mnt/iso/EFI/BOOT/grub.cfg /mnt/esp/EFI/BOOT/grub.cfg /mnt/esp/boot/grub/grub.cfg; do if [ -f "$f" ]; then echo "== $f"; sed "s/^/    /" "$f"; else echo "== $f (absent)"; fi; done'

# The candidates are copied where the IMAGE's OWN sbverify can reach them,
# which is inside the chroot. Two reasons it has to run there and neither is
# convenience:
#
#   * sbsigntool ships IN the product (both architectures, read out of the
#     shipped package manifest), so the tool that answers is the one on the
#     medium rather than whatever the build container happens to carry.
#   * /usr/lib/shim/shim<arch>.efi.signed is an ABSOLUTE symlink into
#     /etc/alternatives. Read from the container it resolves against the
#     CONTAINER's root and answers about a file that is not the product's -
#     the same class of mistake as running os7-setup with `cd` instead of
#     chroot, which is what the header of this file is about.
mkdir -p /mnt/root/sb
for f in /mnt/iso/EFI/BOOT/*; do [ -f "$f" ] && cp "$f" "/mnt/root/sb/iso.$(basename "$f")" || true; done
for f in /mnt/esp/EFI/BOOT/*; do [ -f "$f" ] && cp "$f" "/mnt/root/sb/esp.$(basename "$f")" || true; done
# GLOBBED, because the file is /casper/vmlinuz-<abi>-generic and the name
# moves with every kernel. Naming it would have made this check answer
# "<not on the medium>" about a kernel that is there - which is the wrong
# failure and the expensive kind, since it reads as a broken medium.
for f in /mnt/iso/casper/vmlinuz*; do [ -f "$f" ] && cp "$f" /mnt/root/sb/iso.casper.vmlinuz || true; done
cat > /mnt/root/tmp/os7-sb-probe.sh <<'SBP'
#!/bin/sh
# $1 = the EFI arch suffix (x64 | aa64), $2 = the grub target (x86_64 | arm64).
# gcd<arch> is the CD-media build and grub<arch> the disk one; they differ in
# exactly one thing that decides whether a medium boots - the prefix compiled
# into them, /boot/grub against /EFI/ubuntu - so both are hashed here and the
# checking side says which one the medium is carrying.
for name in shim gcd grub; do
    case $name in
        shim) p=/usr/lib/shim/shim$1.efi.signed ;;
        gcd)  p=/usr/lib/grub/$2-efi-signed/gcd$1.efi.signed ;;
        grub) p=/usr/lib/grub/$2-efi-signed/grub$1.efi.signed ;;
    esac
    r=$(readlink -f "$p" 2>/dev/null)
    if [ -f "$r" ]; then
        echo "image $name $(sha256sum "$r" | cut -d' ' -f1) $(stat -c %s "$r") $r"
    else
        echo "image $name MISSING 0 $p"
    fi
done
for f in /sb/*; do
    [ -f "$f" ] || continue
    echo "medium $(basename "$f") $(sha256sum "$f" | cut -d' ' -f1) $(stat -c %s "$f")"
done
for f in /sb/*; do
    [ -f "$f" ] || continue
    echo "verify $(basename "$f")"
    sbverify --list "$f" 2>&1 | sed 's/^/    /'
done
SBP
emit sb.chain          bash -c 'chroot /mnt/root env -i PATH=/usr/sbin:/usr/bin:/sbin:/bin sh /tmp/os7-sb-probe.sh EFIARCH GRUBTARGET 2>&1'

# /mnt/esp on its own line and allowed to fail: an ISO with no El Torito FAT
# image never got it mounted, and that is a finding for the checking side to
# report - not a reason for this probe to exit non-zero and take every other
# answer in this run with it.
umount /mnt/esp 2>/dev/null || true
umount /mnt/root/proc /mnt/root/dev /mnt/root /mnt/rw /mnt/sq /mnt/iso
"""


def includes_modes(arch: str) -> dict[str, str]:
    """What mode each file of the authored includes tree SHOULD have, per git.

    git is the authority rather than the working tree because the working tree
    cannot be one: on the Windows host every file in it reads 0777 through
    Docker's mount and 0666 or 0777 through Python's stat, depending on which
    layer is asked. git stores one bit — 100644 or 100755 — and stores it the
    same on both hosts, which is exactly the property a cross-host build needs.

    Returns image paths (`etc/ssh/...`) mapped to octal modes.
    """
    out = subprocess.run(["git", "ls-files", "-s", "build/config/includes.chroot",
                          f"build/config/includes.chroot-{arch}"],
                         capture_output=True, text=True, cwd=REPO)
    modes = {}
    for line in out.stdout.splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        gitmode = parts[0].split()[0]
        path = parts[1]
        for prefix in (f"build/config/includes.chroot-{arch}/",
                       "build/config/includes.chroot/"):
            if path.startswith(prefix):
                modes[path[len(prefix):]] = "755" if gitmode == "100755" else "644"
                break
    return modes


def efi_arch(arch: str) -> str:
    """The suffix UEFI file names carry: BOOTX64.EFI, shimaa64.efi.signed.

    Debian's is the naming everything here has to match, because the files are
    the ARCHIVE's and not ours — shim looks for its second stage by a compiled
    -in name, so a medium that calls the file something else is a medium shim
    cannot chain from.
    """
    return "x64" if arch == "amd64" else "aa64"


def grub_target(arch: str) -> str:
    """The grub target directory name: /usr/lib/grub/<target>-efi-signed."""
    return "x86_64" if arch == "amd64" else "arm64"


def read_image(arch: str) -> dict[str, str]:
    iso = os.path.join(REPO, "out", f"os7-{arch}.iso")
    if not os.path.exists(iso):
        sys.exit(f"no {iso} — build it first")
    # The stable name is a symlink to OS7-<version>-<arch>.iso; resolve it so the
    # container sees a real file and the report names the artefact, not the alias.
    real = os.path.basename(os.path.realpath(iso))
    print(f"    reading {real}")

    probe = (PROBE.replace("ISONAME", real)
                  .replace("INCLUDESPATHS",
                           " ".join(sorted(includes_modes(arch))) or "/dev/null")
                  .replace("EFIARCH", efi_arch(arch))
                  .replace("GRUBTARGET", grub_target(arch)))
    # THE PROBE GOES IN ON STDIN, NOT ON THE COMMAND LINE, and that is a
    # Windows limit rather than a preference. `CreateProcess` refuses an
    # argument list past ~32 KB with
    #
    #     FileNotFoundError: [WinError 206] The filename or extension is too long
    #
    # and this probe crossed it. The traceback names `subprocess` and the file
    # length, which reads as a missing docker or a bad path and is neither —
    # the first twenty minutes of looking for it went to the ISO. macOS has no
    # such limit, which is why the `bash -c` form survived from the day this was
    # written until somebody ran it on the Windows host with a probe this long.
    #
    # `bash -s` reads the script from stdin and is otherwise identical, so
    # nothing about what is asked of the image changes. `-i` keeps stdin open
    # for it.
    out = subprocess.run(
        ["docker", "run", "--rm", "-i", "--privileged", "--platform", f"linux/{arch}",
         "-v", f"{os.path.join(REPO, 'out')}:/iso:ro", f"os7-build:{arch}",
         "bash", "-s"],
        # BYTES, NOT text=True, AND THAT IS THE WHOLE POINT OF THIS LINE.
        # `text=True` opens the child's stdin in TEXT mode, and on Windows text
        # mode translates every \n into \r\n on the way out. The probe then
        # reaches bash with a CR on every line and the first thing it says is
        #
        #     bash: line 1: $'\r': command not found
        #     bash: line 474: syntax error: unexpected end of file
        #
        # which reads as a corrupt image and is a corrupt PIPE. It is
        # BUILD-NOTES #70's lesson arriving through a third door: the repo
        # defends its files' line endings and this is a string that never was a
        # file. Encoding here and decoding below keeps the bytes the bytes.
        input=probe.encode("utf-8"), capture_output=True)
    if out.returncode != 0:
        sys.exit("could not read the image:\n" +
                 out.stderr.decode("utf-8", "replace")[-2000:])

    return parse_sections(out.stdout.decode("utf-8", "replace"))


def parse_sections(text: str) -> dict[str, str]:
    """Split `emit`'s `<<<key>>>` framing into a dict.

    Its own function so that --self-test reads a RECORDED probe through the
    same parser the live one goes through. Anything before the first marker is
    dropped, which is what lets a fixture carry a header explaining itself.
    """
    sections: dict[str, list[str]] = {}
    key: str | None = None
    for line in text.splitlines():
        if line.startswith("<<<") and line.endswith(">>>"):
            key = line[3:-3]
            sections[key] = []
        elif key:
            sections[key].append(line)
    return {k: "\n".join(v).strip() for k, v in sections.items()}


def bash_syntax(text: str) -> str:
    """`bash -n` over a script, returning "" when it parses or the first error.

    ON STDIN, NOT IN A FILE. `bash -n <path>` needs a path bash can open, and
    on Windows `tempfile` produces one it cannot — every generated script came
    back "No such file or directory", which reads as seven broken scripts and
    is one broken harness. Nothing here needs a file: the text is in hand.
    """
    # BYTES, NOT text=True. On Windows, Python opens the pipe in text mode and
    # turns every newline into CR-LF on the way out, so bash receives a script
    # whose every line ends in a carriage return and reports a syntax error
    # near an unexpected token, about seven scripts that are all fine. Same
    # family as BUILD-NOTES #70, arriving through a different door: the
    # encoding here is the only place that can decide it.
    rc = subprocess.run(["bash", "-n"], input=text.encode("utf-8"),
                        capture_output=True)
    if rc.returncode == 0:
        return ""
    err = rc.stderr.decode("utf-8", "replace").strip().splitlines()
    return err[0] if err else f"bash -n exited {rc.returncode}"


def generated_scripts(log: str) -> dict[str, list[str]]:
    """Pull each chroot script out of a --dry-run log.

    TargetRoot.Chroot logs "would chroot into <root> for: <what>" and then every
    line of the script prefixed with "    | ". Parsed rather than regenerated,
    so what is checked is what the SHIPPED binary would run.
    """
    scripts: dict[str, list[str]] = {}
    name: str | None = None
    cur: list[str] = []
    for line in log.splitlines():
        m = re.search(r"would chroot into \S+ for: (.+)$", line)
        if m:
            if name:
                scripts[name] = cur
            name, cur = m.group(1), []
            continue
        m = re.match(r"^.*INFO      \|(.*)$", line)
        if m and name is not None:
            cur.append(m.group(1))
        elif name is not None and " INFO " in line:
            scripts[name] = cur
            name, cur = None, []
    if name:
        scripts[name] = cur
    return scripts


def secureboot_checks(img: dict[str, str], arch: str, check) -> None:
    """Would Secure Boot firmware load this medium? (D1)

    A FUNCTION RATHER THAN A BLOCK IN main() FOR ONE REASON: on the ISO this
    was written against, every check here is red, and a block of checks whose
    GREEN path has never executed is a block that can be unsatisfiable
    without anybody noticing. Out here it can be handed the readings from a
    medium that IS assembled correctly - the installed ESP was used, which
    carries the real chain - and required to pass. That is the same rule as
    check-ps-traps.py's OS7_SCAN_ROOT: a rule is worth having once it has
    been shown both to fire and to stay quiet.
    """
    #
    # THE CHAIN IS FOUR LINKS AND THE MEDIUM IS THE ONLY ONE NOBODY CHECKED.
    # Microsoft's UEFI CA signs shim, Canonical's signs GRUB and the kernel;
    # on the INSTALLED disk all four are in place, measured 2026-09-07 out of
    # an os7-setup install's ESP with no boot at all. The medium was built by
    # grub-mkstandalone instead, which produces an image nobody has signed, so
    # firmware with Secure Boot ON refuses it - and on amd64 that is the
    # factory setting. build/lib/efi-remaster.sh says so in its own header and
    # calls it an open item; this is the check that stops it being one.
    #
    # It is deliberately not one check. "Unsigned" and "signed by the wrong
    # authority" and "the right authority, but the disk build of GRUB whose
    # prefix points at a directory this medium does not have" are three
    # different mediums, and only the first is obvious from a failed boot.
    MS_CA = "Microsoft Corporation UEFI CA 2011"
    CANONICAL_CA = "Canonical Ltd. Master Certificate Authority"

    chain_img: dict[str, tuple[str, int, str]] = {}
    chain_med: dict[str, tuple[str, int]] = {}
    verify: dict[str, str] = {}
    cur: str | None = None
    for line in img.get("sb.chain", "").splitlines():
        if line.startswith("    ") and cur:
            verify[cur] += line.strip() + " "
            continue
        f = line.split()
        cur = None
        if f[:1] == ["image"] and len(f) >= 5:
            chain_img[f[1]] = (f[2], int(f[3]), f[4])
        elif f[:1] == ["medium"] and len(f) >= 4:
            chain_med[f[1]] = (f[2], int(f[3]))
        elif f[:1] == ["verify"] and len(f) >= 2:
            cur = f[1]
            verify[cur] = ""

    cfgs: dict[str, str] = {}
    key: str | None = None
    for line in img.get("sb.cfg", "").splitlines():
        if line.startswith("== "):
            key = line[3:].strip()
            cfgs[key] = ""
        elif key is not None:
            cfgs[key] += line.strip() + " "

    def med(prefix: str, name: str):
        """(sha256, size) of one file on one side of the medium, or None.

        Case-insensitively, because the two sides do not agree on case and
        cannot: the ISO9660 tree carries the name as written and FAT hands
        back a short name in upper case for anything that fits in 8.3.
        """
        want = f"{prefix}.{name}".lower()
        for k, v in chain_med.items():
            if k.lower() == want:
                return v
        return None

    def signed_by(prefix: str, name: str, ca: str):
        want = f"{prefix}.{name}".lower()
        for k, text in verify.items():
            if k.lower() == want:
                return ca in text, " ".join(text.split())[:110] or "<sbverify said nothing>"
        return False, "<not on the medium>"

    loader = f"BOOT{efi_arch(arch).upper()}.EFI"
    grubefi = f"grub{efi_arch(arch)}.efi"
    mmefi = f"mm{efi_arch(arch)}.efi"
    img_shim = chain_img.get("shim", ("MISSING", 0, ""))
    img_gcd = chain_img.get("gcd", ("MISSING", 0, ""))
    img_grub = chain_img.get("grub", ("MISSING", 0, ""))

    # THE SOURCE FIRST. Everything below asks whether the medium carries these
    # files; this asks whether the product has them to carry. It is the check
    # that notices shim-signed or grub-efi-<arch>-signed leaving a package
    # list - which would take Secure Boot off the installed disk too, and
    # nothing else in this file would say a word about it.
    absent = [n for n, v in (("shim", img_shim), ("gcd", img_gcd), ("grub", img_grub))
              if v[0] == "MISSING"]
    check(not absent,
          "the image ships the signed loaders the medium is assembled from",
          ", ".join(f"{n} absent at {chain_img[n][2]}" for n in absent) or
          f"shim {img_shim[1]}B, gcd {img_gcd[1]}B, grub {img_grub[1]}B")

    for prefix, human in (("iso", "the ISO9660 tree"),
                          ("esp", "the El Torito FAT image")):
        ok, detail = signed_by(prefix, loader, MS_CA)
        check(ok, f"{human}'s {loader} is shim, signed by Microsoft's UEFI CA",
              detail)

        got = med(prefix, loader)
        check(bool(got) and got[0] == img_shim[0],
              "and it is the shim THIS image ships, byte for byte",
              f"medium {got[0][:16] if got else '<absent>'} vs image {img_shim[0][:16]}")

        ok, detail = signed_by(prefix, grubefi, CANONICAL_CA)
        check(ok, f"and {grubefi} beside it is GRUB, signed by Canonical",
              detail)

        # gcd, NOT grub. The two differ in the prefix compiled into them -
        # measured 2026-09-07: /boot/grub in gcd<arch>.efi.signed and
        # /EFI/ubuntu in grub<arch>.efi.signed - and /EFI/ubuntu is a
        # directory no OS/7 medium has. A medium carrying the disk build is
        # signed correctly, chains correctly, and lands at a GRUB prompt.
        got = med(prefix, grubefi)
        check(bool(got) and got[0] == img_gcd[0],
              "and it is the CD-media build (gcd), whose prefix is /boot/grub",
              "the DISK build (grub), prefix /EFI/ubuntu"
              if got and got[0] == img_grub[0] else
              f"medium {got[0][:16] if got else '<absent>'} vs gcd {img_gcd[0][:16]}")

        # Where a verification failure goes. shim launches MokManager from its
        # own directory when it cannot verify what it was asked to load; with
        # no mm<arch>.efi there the failure path is a dead end, and what the
        # operator gets is a machine that stops with nothing to act on.
        check(med(prefix, mmefi) is not None,
              f"and MokManager ({mmefi}) is beside it, so a refusal has somewhere to go",
              "absent" if med(prefix, mmefi) is None else "")

        # AND THAT GRUB CAN FIND ITS CONFIGURATION. Ubuntu's GRUB reads the
        # grub.cfg next to the binary it was loaded from ($cmdpath), which is
        # not folklore here: it is the mechanism the installed ESP already
        # depends on - /EFI/BOOT/grub.cfg is the file that names which boot
        # environment's menu is read (docs/SESSION-BOOT-ENVIRONMENTS.md).
        beside = ""
        for k, v in cfgs.items():
            if k.startswith(f"/mnt/{prefix}/EFI/BOOT/grub.cfg") and "(absent)" not in k:
                beside = v
        check(bool(beside.strip()),
              "and a grub.cfg sits beside the loader, where that GRUB looks for it",
              " ".join(beside.split())[:90] or "absent")

    iso_loader, esp_loader = med("iso", loader), med("esp", loader)
    check(bool(iso_loader) and iso_loader == esp_loader,
          "both sides of the medium carry the same loader",
          f"iso {iso_loader[0][:12] if iso_loader else '<absent>'} vs "
          f"esp {esp_loader[0][:12] if esp_loader else '<absent>'}")

    # THE LINK THAT IS ALREADY RIGHT, and it is here to prove the machinery
    # rather than to pass: the kernel on the medium comes signed out of the
    # archive, so this reads ok on the ISO that fails everything above it. A
    # block of checks that is uniformly red says nothing about which of them
    # would have caught a regression.
    ok, detail = signed_by("iso", "casper.vmlinuz", CANONICAL_CA)
    check(ok, "the kernel the medium boots is signed by Canonical", detail)

    # AND THE MENU HAS TO BE WRITTEN FOR A SIGNED GRUB. Under Secure Boot the
    # signed image refuses to load a module from disk, so every command the
    # menu uses must already be built into it. `insmod` is the one that reads
    # as harmless and is not: on firmware with Secure Boot off it works, so
    # this cannot be found by booting the bench the medium was developed on.
    menu = img.get("grub.cfg", "")
    insmods = [ln.strip() for ln in menu.splitlines() if ln.strip().startswith("insmod")]
    check(bool(menu) and not insmods,
          "the medium's menu loads no GRUB module from disk (a signed GRUB will not)",
          "; ".join(insmods) if insmods else ("<no grub.cfg on the medium>" if not menu else ""))

    # NOT A CHECK, AND NOW FOR A BETTER REASON THAN WHEN IT WAS WRITTEN.
    #
    # gcd's compiled-in prefix is /boot/grub, so a stub there inside the FAT
    # image would make the prefix resolve whatever $root starts as - a belt
    # against $cmdpath not applying on El Torito the way it does on the
    # installed ESP. It turned out not to be needed: 1.0.0.192 carries no such
    # stub and booted to Setup's welcome screen under Microsoft-keyed OVMF with
    # Secure Boot on, measured 2026-09-07. So this stays a report rather than
    # becoming a requirement - and if a firmware is ever found that needs it,
    # the line above is where its absence will already have been visible.
    fatstub = any(k.startswith("/mnt/esp/boot/grub/grub.cfg") and "(absent)" not in k
                  for k in cfgs)
    print(f"      note  the El Torito image {'carries' if fatstub else 'carries no'} "
          f"/boot/grub/grub.cfg, the stub gcd's compiled-in prefix would resolve to")


def pin_values(text: str) -> dict[str, str]:
    """KEY="value" out of a release.conf, where a value may span lines.

    The archive exception's file lists do, and the line parser main() uses for
    OS7_REPO_AUTH reads them as empty — harmless there, wrong here.
    """
    return dict(re.findall(r'^(OS7_\w+)="([^"]*)"', text, re.M))


def exception_debs(pin: dict[str, str], arch: str) -> list[tuple[str, str, str, str]]:
    """(package, version, pool path, sha256) for each pinned file of one arch.

    Name and version come from the file name, which is how the pin writes them
    down once (os7-release.conf, "The archive EXCEPTION").
    """
    debs = []
    for line in pin.get(f"OS7_ARCHIVE_EXCEPTION_DEBS_{arch}", "").splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        path, sha = parts
        name, version = path.rsplit("/", 1)[1].split("_")[:2]
        debs.append((name, version.replace("%3a", ":"), path, sha))
    return debs


def archive_exception_checks(img: dict[str, str], arch: str, check) -> None:
    """The archive exception, asked of the finished medium.

    Hook 0005 checks the chroot while live-build is still running; this checks
    what shipped. Six questions, because a medium can get any one of them wrong
    alone: the old kernel beside the new one, the -proposed source left on
    every machine, the preference left behind with it, the suite's index files,
    a live kernel that is not the installed one, and an image.json that says
    something other than what is there.
    """
    pin = pin_values(img.get("release.conf", ""))
    debs = exception_debs(pin, arch)
    leftovers = [f for f in img.get("apt.files", "").split()
                 if f.startswith("os7-archive-exception")]
    try:
        recorded = json.loads(img.get("image.json", "") or "{}").get("archive_exception")
    except ValueError:
        recorded = None

    if not debs:
        check(not leftovers and recorded is None,
              "no archive exception is declared, and the image carries none",
              ", ".join(leftovers) or ("image.json records one" if recorded else "none"))
        return

    suite = pin.get("OS7_ARCHIVE_EXCEPTION_SUITE", "")
    snapshot = pin.get("OS7_ARCHIVE_EXCEPTION_SNAPSHOT", "")
    reason = pin.get("OS7_ARCHIVE_EXCEPTION_REASON", "")
    print(f"      note  archive exception: {len(debs)} package(s) from {suite} "
          f"@ {snapshot}, for {reason}")

    check(bool(suite) and suite not in img.get("apt.everysource", ""),
          "no apt source in the shipped image names the exception suite", suite or "(no suite in the pin)")
    check(not leftovers, "the exception's source and preference left the image",
          ", ".join(leftovers) or "gone")
    stale = [l for l in img.get("apt.lists", "").split() if f"_dists_{suite}_" in l]
    check(not stale, "no apt index of the exception suite is left in the image",
          f"{len(stale)} file(s)" if stale else "none")

    manifest = {}
    for line in img.get("packages.manifest", "").splitlines():
        f = line.split("\t")
        if len(f) >= 2:
            manifest[f[0].split(":")[0]] = f[1]
    wrong = [f"{n} {manifest.get(n, 'absent')} (pin {v})" for n, v, _, _ in debs
             if manifest.get(n) != v]
    check(not wrong, f"the {len(debs)} pinned package(s) shipped at the pinned version",
          "; ".join(wrong) or ", ".join(sorted({v for _, v, _, _ in debs})))

    abis = sorted(n[len("linux-image-"):] for n, _, _, _ in debs
                  if re.match(r"linux-image-\d", n))
    if abis:
        want = [f"vmlinuz-{a}" for a in abis]
        kernels = sorted(img.get("boot.kernels", "").split())
        check(kernels == want, "/boot holds the exception's kernel and no other",
              ", ".join(kernels) or "(none)")
        live = sorted(img.get("casper.kernel", "").split())
        check(live == want, "the medium boots the exception's kernel (casper/)",
              ", ".join(live) or "no vmlinuz on the medium")

    got = {(p.get("package"), p.get("pinned"), p.get("installed"), p.get("sha256"))
           for p in (recorded or {}).get("packages", [])}
    want_pk = {(n, v, v, s) for n, v, _, s in debs}
    check(bool(recorded) and recorded.get("suite") == suite
          and recorded.get("snapshot") == snapshot and recorded.get("reason") == reason
          and got == want_pk,
          "image.json records the exception, pinned and installed alike",
          "absent" if not recorded else
          f"{len(got & want_pk)} of {len(want_pk)} package records agree")


# A pretend exception, for --self-test. It is deliberately NOT read from the
# repository's pin: the real exception is meant to be deleted one release from
# now, and the rule has to stay provable after it is.
_EXC_CONF = """\
OS7_ARCHIVE_EXCEPTION_REASON="CVE-0000-00000"
OS7_ARCHIVE_EXCEPTION_SUITE="resolute-proposed"
OS7_ARCHIVE_EXCEPTION_SNAPSHOT="20990101T000000Z"
OS7_ARCHIVE_EXCEPTION_DEBS_amd64="
pool/main/l/linux-meta/linux-image-generic_9.9.9-2.2_amd64.deb {a}
pool/main/l/linux-signed/linux-image-9.9.9-2-generic_9.9.9-2.2_amd64.deb {b}
"
""".format(a="a" * 64, b="b" * 64)


def exception_fixture() -> dict[str, str]:
    """The readings of a CORRECT medium for archive_exception_checks()."""
    debs = exception_debs(pin_values(_EXC_CONF), "amd64")
    return {
        "release.conf": _EXC_CONF,
        "apt.files": "os7.sources\nmicrosoft-prod.list\nos7-desktop-exclusions.pref",
        "apt.everysource": "deb https://snapshot.ubuntu.com/ubuntu/20990101T000000Z/ resolute main",
        "apt.lists": "snapshot.ubuntu.com_ubuntu_x_dists_resolute-updates_main_binary-amd64_Packages",
        "packages.manifest": "linux-firmware\t1\tall\n" + "\n".join(
            f"{n}\t{v}\tamd64" for n, v, _, _ in debs),
        "boot.kernels": "vmlinuz-9.9.9-2-generic",
        "casper.kernel": "vmlinuz-9.9.9-2-generic",
        "image.json": json.dumps({"archive_exception": {
            "reason": "CVE-0000-00000", "suite": "resolute-proposed",
            "snapshot": "20990101T000000Z",
            "packages": [{"package": n, "pinned": v, "installed": v, "filename": p,
                          "sha256": s} for n, v, p, s in debs]}}),
    }


def self_test() -> int:
    """Run secureboot_checks() over a RECORDED correct medium and require green.

    No ISO, no Docker, no arch: this is the half of the Secure Boot rule that
    the artefact cannot exercise, because no OS/7 medium satisfies it yet. It
    runs on either host in a second, and it is what stops the rule from being
    one nobody could ever pass.
    """
    fixture = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fixtures", "secureboot-good.probe")
    if not os.path.exists(fixture):
        print(f"      FAIL  the recorded medium is missing at {fixture}")
        return 1
    img = parse_sections(open(fixture, encoding="utf-8").read())
    bad = 0

    def check(ok, what, detail=""):
        nonlocal bad
        print(f"      {'ok  ' if ok else 'FAIL'}  {what}" + (f" — {detail}" if detail else ""))
        if not ok:
            bad += 1

    print("\n### check-image.py's own Secure Boot rule, over a recorded correct medium")
    secureboot_checks(img, "amd64", check)
    print()
    if bad:
        print(f"{bad} of the Secure Boot checks cannot be satisfied by a correct "
              f"medium — the RULE is wrong, not the image.")
        return 1
    print("The Secure Boot rule passes on a correctly assembled medium.")

    # THE ARCHIVE EXCEPTION: a control first — a correct medium must pass —
    # then one planted defect per thing a medium can get wrong, each required
    # to turn at least one check red on its own.
    print("\n### the archive-exception rule, over a correct medium")
    archive_exception_checks(exception_fixture(), "amd64", check)
    if bad:
        print(f"\n{bad} archive-exception check(s) fail on a correct medium — the RULE is wrong.")
        return 1
    planted = {
        "the -proposed source left in sources.list.d":
            ("apt.files", lambda v: v + "\nos7-archive-exception.list"),
        "the preference left in preferences.d":
            ("apt.files", lambda v: v + "\nos7-archive-exception.pref"),
        "a source line still naming the suite":
            ("apt.everysource", lambda v: v + "\ndeb https://snapshot.ubuntu.com/ubuntu/x/ resolute-proposed main"),
        "the suite's index left in /var/lib/apt/lists":
            ("apt.lists", lambda v: v + "\nsnapshot.ubuntu.com_ubuntu_x_dists_resolute-proposed_main_binary-amd64_Packages"),
        "the snapshot's kernel shipped instead":
            ("packages.manifest", lambda v: v.replace("9.9.9-2.2", "9.9.9-1.1", 1)),
        "the old kernel left beside the new one":
            ("boot.kernels", lambda v: v + "\nvmlinuz-9.9.9-1-generic"),
        "a live kernel that is not the installed one":
            ("casper.kernel", lambda v: ""),
        "image.json silent about the exception":
            ("image.json", lambda v: "{}"),
    }
    print("\n### the archive-exception rule, over eight planted defects")
    undetected = []
    for what, (key, plant) in planted.items():
        fails = 0

        def quiet(ok, _what, _detail=""):
            nonlocal fails
            fails += 0 if ok else 1
        img2 = exception_fixture()
        img2[key] = plant(img2[key])
        archive_exception_checks(img2, "amd64", quiet)
        print(f"      ok    {what}: {fails} check(s) red" if fails
              else f"      FAIL  {what}: NOT DETECTED")
        if not fails:
            undetected.append(what)
    if undetected:
        print(f"\n{len(undetected)} planted defect(s) passed the archive-exception rule.")
        return 1
    print("\nThe archive-exception rule passes a correct medium and catches all eight defects.")
    return 0


def record_secureboot(arch: str) -> int:
    """Re-record fixtures/secureboot-good.probe from a real medium.

    A verb rather than a shell recipe, for the same reason run-zfs.py has
    `capture`: the fixture is only worth what its provenance is worth, and a
    fixture reproducible by one command cannot quietly become something
    somebody assembled by hand. Run it against an ISO the checks PASS on.
    """
    img = read_image(arch)
    fixture = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "fixtures", "secureboot-good.probe")
    real = os.path.basename(os.path.realpath(os.path.join(REPO, "out", f"os7-{arch}.iso")))
    with open(fixture, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"""\
# check-image.py --self-test: the readings a CORRECTLY assembled medium
# produces, for secureboot_checks(). Recorded from {real}
# by `check-image.py --record-secureboot {arch}` — do not edit by hand.
#
# That ISO is a medium that BOOTS with Secure Boot on: Microsoft-keyed OVMF,
# shim -> gcd -> Canonical-signed kernel -> Setup's welcome screen, measured
# 2026-09-07 (docs/SESSION-SECUREBOOT-MEDIUM.md). So this is a recording of a
# real artefact and not a construction — which matters, because the job of the
# fixture is to prove the rule is satisfiable at all.
""")
        for key in ("sb.chain", "sb.cfg", "grub.cfg"):
            fh.write(f"<<<{key}>>>\n{img.get(key, '')}\n")
    print(f"    recorded {fixture} from {real}")
    return 0


def main() -> None:
    if "--self-test" in sys.argv[1:]:
        sys.exit(self_test())
    if "--record-secureboot" in sys.argv[1:]:
        rest = [a for a in sys.argv[1:] if a != "--record-secureboot"]
        sys.exit(record_secureboot(rest[0] if rest else "arm64"))
    arch = sys.argv[1] if len(sys.argv) > 1 else "arm64"
    print(f"\n### the image, asked what it is ({arch})")
    img = read_image(arch)
    bad = 0

    def check(ok, what, detail=""):
        nonlocal bad
        print(f"      {'ok  ' if ok else 'FAIL'}  {what}" + (f" — {detail}" if detail else ""))
        if not ok:
            bad += 1

    # -- the manifest -------------------------------------------------------
    # TWO FILES SINCE THE ISO INSTALLS THE PACKAGES (2026-08-28), and the split
    # is C9's: /usr/lib/os7/release.json is what os7-release DECLARES the
    # release to be; /usr/lib/os7/image.json is what hook 0075 MEASURED this
    # materialisation to contain. The declared file answers identity questions,
    # the measured one answers content questions, and the two must agree where
    # they overlap.
    try:
        rel = json.loads(img.get("release.json", ""))
    except Exception as exc:
        check(False, "release.json parses", str(exc))
        print(f"\n{bad} problem(s). The image carries no usable manifest.")
        sys.exit(1)
    try:
        imgj = json.loads(img.get("image.json", ""))
    except Exception as exc:
        check(False, "image.json parses", str(exc))
        print(f"\n{bad} problem(s). The image carries no usable measurement.")
        sys.exit(1)
    check(imgj.get("version") == rel.get("version")
          and (imgj.get("base") or {}).get("archive_snapshot")
              == (rel.get("base") or {}).get("archive_snapshot"),
          "the declared release and the measured image agree",
          f"declared {rel.get('version')}, measured {imgj.get('version')}")

    version = rel.get("version", "")
    check(bool(version) and version != "0.0.0.0", "the image knows its version", version)

    # The BUILD field, checked SEPARATELY — because "1.0.0.0" passes the line
    # above while meaning the build could not read the repository at all. Every
    # ISO built from a git WORKTREE carried exactly that until 2026-08-24, and
    # this tool looked straight at one and reported that the image knew its
    # version (BUILD-NOTES #43).
    #
    # BUILD is `git rev-list --count HEAD` (§3.3), which is at least 1 for any
    # repository that has a commit — so 0 is the "could not tell" value and can
    # never be a release. The commit is checked alongside it because build.sh
    # sets the two together: one without the other means they came from two
    # different places.
    build_field = version.split(".")[-1] if version.count(".") == 3 else ""
    commit = (rel.get("source") or {}).get("commit", "")
    check(build_field not in ("", "0") and commit not in ("", "unknown"),
          "the image knows what source it was built from",
          f"BUILD={build_field or '?'} commit={commit or '?'}")
    check(rel.get("channel") not in (None, "", "unknown"), "channel", rel.get("channel", ""))
    check(rel.get("architecture") == arch, "architecture", str(rel.get("architecture")))
    snapshot = (rel.get("base") or {}).get("archive_snapshot", "")
    check(bool(snapshot), "the archive is pinned in the manifest", snapshot)

    # Reproducibility is judged AGAINST THE CHANNEL, not absolutely.
    #
    # `reproducible: false` means the tree was dirty when this was built, which is
    # the normal state while developing and says nothing about whether the image
    # is good. On a `stable` build it means something else entirely: a release
    # nobody can rebuild, which is the failure RELEASE-AND-UPDATE-PLAN §3.1 exists
    # to prevent. Same field, and only the channel decides which it is.
    #
    # A flat FAIL here would make this tool useless on every development build,
    # which is the same as not having it.
    repro = rel.get("reproducible") is True
    src = commit or "?"
    if rel.get("channel") == "stable":
        check(repro, "a stable build is reproducible", f"commit={src}")
    elif repro:
        check(True, "built from a clean source tree", f"commit={src}")
    else:
        print(f"      note  NOT built from a clean source tree (commit={src}). Expected "
              f"on a {rel.get('channel')} build; would be fatal on a stable one.")

    comp = imgj.get("components") or {}
    check(bool(comp.get("kernel")), "kernel recorded", str(comp.get("kernel")))
    check(comp.get("zfs") not in (None, ""), "zfs recorded", str(comp.get("zfs")))
    check(comp.get("os7_module") == version, "the OS7 module carries the product version",
          str(comp.get("os7_module")))
    check(bool((comp.get("os7_setup") or {}).get("sha256")), "os7-setup hashed")

    lines = int(img.get("packages.count") or 0)
    check(lines > 200, "the package manifest is populated", f"{lines} packages")

    # -- the OS/7 half belongs to dpkg (C7, the 2026-08-28 switch) ------------
    #
    # Asked of dpkg's records in the image, never of the build log: an ISO on
    # which `dpkg -S` cannot name an owner for pwsh, the module, os7-setup, the
    # console font and the release facts is the pre-C7 image, whatever the
    # hooks printed. The staged .debs themselves must be GONE — they are build
    # inputs, and a squashfs still carrying them shipped ~150 MB for nothing.
    dpkg_os7 = img.get("dpkg.os7", "")
    meta = "os7-desktop" if arch == "amd64" else "os7-server"
    expected = ["os7-release", "os7-console", "os7-powershell", "os7-module",
                "os7-backup", "os7-automation", "os7-setup", "os7-base", meta]
    if arch == "amd64":
        # The GUI applications (GUI-APPS-PLAN). amd64 only — arm64 is
        # server-only and has no desktop, so a headless medium must NOT carry
        # them and this list is the only place that says so.
        expected += ["os7-app-softwareupdate", "os7-app-versions", "os7-app-containers"]
    for pkg in expected:
        check(f"ii  {pkg} {version}" in dpkg_os7,
              f"{pkg} is installed at {version}",
              next((l for l in dpkg_os7.splitlines() if f" {pkg} " in l), "(absent)"))
    owners = dict(
        line.split(" -> ", 1) for line in img.get("dpkg.owners", "").splitlines()
        if " -> " in line)
    for path_, owner in (
            ("/opt/microsoft/powershell/7/pwsh", "os7-powershell"),
            ("/usr/local/share/powershell/Modules/OS7/OS7.psd1", "os7-module"),
            ("/usr/lib/os7-setup/os7-setup", "os7-setup"),
            ("/usr/share/consolefonts/os7-console-16x32.psf.gz", "os7-console"),
            ("/usr/lib/os7/release.json", "os7-release"),
            ("/etc/apt/sources.list.d/os7.sources", "os7-release"),
            ("/etc/profile.d/95-os7-powershell.sh", "os7-powershell"),
            ("/usr/libexec/os7-migrate-firstboot", "os7-release"),
            # AUTOMATION-PLAN AU4: the job fence is a PACKAGED unit, which is
            # only true if the package reaches the medium. Asked of dpkg for the
            # same reason as the rest of this list — a file placed by a hook and
            # a file owned by a package look identical on a running machine, and
            # only the second one rolls back with the release.
            ("/usr/lib/systemd/system/os7-job@.service", "os7-automation"),
            ("/usr/lib/systemd/system/os7-automation.slice", "os7-automation"),
            # VERSIONS-PLAN §5: what makes the storage rule AUTOMATIC is a timer,
            # and a timer only exists on a machine if a package put it there.
            ("/usr/lib/systemd/system/os7-storage-relief.timer", "os7-backup"),
            ("/usr/libexec/os7-storage-relief", "os7-backup"),
            ("/etc/update-motd.d/40-os7-storage", "os7-backup"),
            # SESSION-QOL-SURVEY Q13: the banner line for a staged release. In a
            # PACKAGE, unlike 40-os7-storage's includes.chroot origin story,
            # because the machines it speaks to are the ones that update.
            ("/etc/update-motd.d/41-os7-update", "os7-release"),
            # BRL8: the boot menu's 30-second wait, shortened by a drop-in.
            ("/etc/default/grub.d/50-os7-boot-menu.cfg", "os7-console"),
            ("/etc/grub.d/06_os7_theme", "os7-console"),
            # BUILD-NOTES #160: without this file every pwsh invocation writes
            # ~2 MB of its own module source to the journal, and a timer running
            # four times an hour fills the disk the relief exists to protect.
            ("/opt/microsoft/powershell/7/powershell.config.json", "os7-powershell")):
        check(owners.get(path_, "").strip() == owner,
              f"dpkg -S: {path_} belongs to {owner}",
              owners.get(path_, "(not asked)").strip())

    # THE BOOT SPLASH (BRAND-PLAN BR8), both architectures. Three questions, and
    # the order is the order things go wrong in: the theme can be installed and
    # not CHOSEN (default.plymouth is an alternative, and Ubuntu's bgrt is
    # registered too), chosen and not OWNED (a file a hook copied rolls back
    # with nothing), and owned and STALE (a sprite that is not the master's).
    alt = img.get("splash.alt", "")
    check("Value: /usr/share/plymouth/themes/os7/os7.plymouth" in alt
          and "Status: auto" in alt,
          "default.plymouth is the OS/7 theme, in auto mode",
          " ".join(alt.split()) or "<update-alternatives said nothing>")
    # `dpkg -S` prints NOTHING for a path no package owns, and the `cut` after
    # it exits 0 — so an empty answer is "nobody owns it", not "not asked".
    check(img.get("splash.owner", "").strip() == "os7-console",
          "dpkg -S: the splash theme belongs to os7-console",
          img.get("splash.owner", "").strip() or "no package owns that path")
    shipped = {}
    for line in img.get("splash.files", "").splitlines():
        name, _, b64 = line.partition(" ")
        if b64:
            shipped[name] = base64.b64decode(b64)
    theme_src = os.path.join(REPO, brand.SPLASH_REL)
    for name in ("os7.plymouth", "os7.script"):
        with open(os.path.join(theme_src, name), "rb") as fh:
            want_bytes = fh.read()
        check(shipped.get(name) == want_bytes,
              f"the image's {name} is the repository's, byte for byte",
              "" if shipped.get(name) == want_bytes
              else f"{len(shipped.get(name, b''))} bytes read, {len(want_bytes)} expected")
    master_svg = brand.read_text(brand.master_path())
    for name, pixels in brand.splash_sprites(master_svg).items():
        got = None
        if name in shipped:
            try:
                got = brand.brand_raster.decode_png(shipped[name])
            except Exception as error:  # zlib.error is not a ValueError
                got = f"undecodable: {error}"
        check(got == pixels, f"the image's {name} decodes to the master's pixels",
              "" if got == pixels else ("absent" if got is None else
                                        str(got) if isinstance(got, str) else
                                        f"{got[0]}x{got[1]}, pixels differ"))
    if arch == "amd64":
        # V3: `os7-versions <path>` is the whole contract with the file manager,
        # and the extension is what makes it reachable by right-clicking. A
        # medium carrying the application and not the extension has the feature
        # in the sense that a door with no handle is a door.
        for path_, owner in (
                ("/usr/lib/os7/apps/versions/os7-versions", "os7-app-versions"),
                ("/usr/share/nautilus-python/extensions/os7-versions.py",
                 "os7-app-versions"),
                ("/usr/lib/os7/apps/software-update/os7-software-update",
                 "os7-app-softwareupdate"),
                # CT5: the window's way to root is these two files and nothing
                # else, and polkit names them by path. A medium with the window
                # and not the helpers draws a Sign in… that can never succeed.
                ("/usr/lib/os7/apps/containers/os7-containers", "os7-app-containers"),
                ("/usr/libexec/os7-container-helper", "os7-app-containers"),
                ("/usr/libexec/os7-container-helper-destroy", "os7-app-containers"),
                ("/usr/libexec/os7-container-helper-install", "os7-app-containers"),
                ("/usr/share/polkit-1/actions/org.os7.containers.policy",
                 "os7-app-containers"),
                # Q13: the desktop's half of "an update is waiting".
                ("/usr/libexec/os7-update-notify", "os7-app-softwareupdate"),
                ("/usr/lib/systemd/user/os7-update-notify.path",
                 "os7-app-softwareupdate")):
            check(owners.get(path_, "").strip() == owner,
                  f"dpkg -S: {path_} belongs to {owner}",
                  owners.get(path_, "(not asked)").strip())
        un = img.get("update.notice", "")
        check("wanted path -> ../os7-update-notify.path" in un
              and "wanted service -> ../os7-update-notify.service" in un,
              "every desktop session starts the update notifier (path and service)",
              " / ".join(l for l in un.splitlines() if "wanted" in l) or "<nothing read>")
    mw = img.get("grub.menuwait", "")
    check("GRUB_RECORDFAIL_TIMEOUT=5" in mw and "GRUB_DISABLE_MEMTEST=true" in mw
          and "755 theme" in mw and "conffiles 2" in mw,
          "the boot menu: 5 s not 30 (BRL8), no memory tests, the colour script "
          "executable - both files conffiles of os7-console (Q5)",
          " / ".join(l for l in mw.split("\n") if l.strip()) or "<not asked>")
    un = img.get("update.notice", "")
    check(un.startswith("755 "),
          "the login banner's update line is executable — run-parts skips it silently otherwise",
          un.splitlines()[0] if un else "<not asked>")

    check("os7-release" in img.get("dpkg.divert", ""),
          "/usr/lib/os-release is diverted by os7-release (UL10)",
          img.get("dpkg.divert", "")[:90])
    check("Enabled: no" in img.get("os7.sources", ""),
          "the shipped apt source is declared and OFF — nothing is published",
          " ".join(img.get("os7.sources", "").split())[-60:])
    check(int(img.get("os7.keyring") or 0) > 100,
          "the trust anchor ships", f"{img.get('os7.keyring')} bytes")

    # -- WHICH KEYS THE ANCHOR HOLDS -----------------------------------------
    #
    # Measured out of OS7-1.0.0.203-amd64.iso on 2026-09-21, which is why this
    # section exists: a PUBLISHED medium's anchor held two keys, and one of them
    # was
    #
    #     OS/7 DEVELOPMENT signing key - NOT FOR RELEASE <os7-dev@localhost>
    #
    # so every machine installed from that medium trusts a passphrase-less key
    # sitting in out/os7-gnupg on one build host. Three documents say "nothing
    # signed by that key may be published" and none of them says the key is
    # SHIPPED - which are different claims, and only the second decides what a
    # machine will accept. Until this block the only assertion about the anchor
    # was that it is larger than 100 bytes.
    #
    # THE RULE IS NOT A FINGERPRINT. A key id would have to be written down
    # somewhere, and the pin is the only place a value may live (release plan
    # 3.1) - so the rule is read off the UIDs instead: a medium that calls
    # itself anything but `development` must trust at least one key that is not
    # a development key, or it cannot verify the repository it will be pointed
    # at. What else is in there is PRINTED on every run, every time, so the
    # decision to keep or drop the development key is made against a reading
    # rather than against a memory.
    anchor = []
    fpr = None
    for line in img.get("os7.keyring.keys", "").splitlines():
        f = line.split(":")
        if f[0] == "fpr" and len(f) > 9:
            fpr = f[9]
        elif f[0] == "uid" and len(f) > 9 and fpr:
            anchor.append((fpr, f[9]))
            fpr = None
    check(bool(anchor), "the anchor's keys can be read", f"{len(anchor)} key(s)")
    for f_, uid in anchor:
        dev = "NOT FOR RELEASE" in uid.upper()
        print(f"      {'note' if dev else 'ok  '}  anchor key {f_[-16:]} — {uid}"
              + ("   [DEVELOPMENT KEY, and this medium ships it]" if dev else ""))
    channel = (rel.get("channel") or "").strip().lower()
    if channel and channel != "development":
        check(any("NOT FOR RELEASE" not in uid.upper() for _, uid in anchor),
              f"a `{channel}` medium trusts at least one non-development key",
              "; ".join(uid for _, uid in anchor) or "(the anchor is empty)")
    else:
        print(f"      note  channel is `{channel or 'unset'}` — the "
              "non-development-key rule does not apply to it")

    # -- the credential, and only when the shipped source needs one -----------
    #
    # RELEASE-PROCESS §4.2. The question the ARTEFACT can answer, which no
    # build log can: either this medium carries the credential its own apt
    # source needs, or every machine it installs cannot reach the repository
    # and nothing on it says why.
    #
    # NOT FROM THE SCHEME. That was BUILD-NOTES #143: `http(s)` does not mean
    # "requires authentication" — that is a fact about one server, and C7 §6.4
    # makes a plain unauthenticated mirror a supported deployment. The medium
    # carries the declaration instead: release.conf's OS7_REPO_AUTH. It applies
    # only when the shipped source still points at the URI that file names — a
    # build handed a different one replaced the server the declaration is
    # about, which is exactly what run-s5.py and check-os7-repo.py do.
    src_uri = next((l.split(None, 1)[1].strip()
                    for l in img.get("os7.sources", "").splitlines()
                    if l.strip().startswith("URIs:")), "")
    pin = {}
    for line in img.get("release.conf", "").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            pin[k.strip()] = v.strip().strip('"').strip("'")
    needs_auth = (pin.get("OS7_REPO_AUTH", "no") == "yes"
                  and src_uri == pin.get("OS7_REPO_URI", "")
                  and src_uri.startswith(("http://", "https://")))
    if needs_auth:
        want_host = src_uri.split("://", 1)[1].split("/", 1)[0]
        auth = img.get("os7.auth", "")
        check(f"machine {want_host}" in auth,
              f"the credential ships, keyed to {want_host} — the host apt matches on",
              " ".join(auth.split())[:70] or "(no credential in the image)")
        # 0600 IS NOT COSMETIC HERE AND apt DOES NOT ENFORCE IT. Measured
        # 2026-09-09: apt reads a 0644 auth.conf.d entry and uses it without a
        # warning, so nothing on a running machine would ever report this. And
        # the build stages onto a bind mount whose chmod a Windows host may not
        # honour (#117), after which pkg_finish's exact-0777 sweep turns the
        # file into 0644 — the one path that produces a world-readable password
        # in a signed package with every other check green.
        check(img.get("os7.auth.mode", "").strip() == "600",
              "at mode 0600 in the shipped image, asked of the squashfs",
              img.get("os7.auth.mode", "(not asked)").strip())
        check(img.get("os7.auth.owner", "").strip() == "os7-release",
              "and dpkg says os7-release owns it, so an update can replace it",
              img.get("os7.auth.owner", "(not asked)").strip())
        check("login " in auth,
              "with a login in it", next((l for l in auth.splitlines()
                                          if l.startswith("login ")), "(none)"))
    else:
        check(True, "the shipped source declares no credential requirement",
              f"OS7_REPO_AUTH={pin.get('OS7_REPO_AUTH', '(unset)')}, "
              f"URIs: {src_uri or '(none)'}")
    check(img.get("os7.staged.debs", "").strip() in ("(gone)", ""),
          "the staged .debs were consumed, not shipped",
          img.get("os7.staged.debs", "")[:80])
    # One line of config, and without it the machine has no journal AT ALL:
    # /var/log is a ZFS dataset with no mount unit, so unordered, the journal
    # flush lands on the boot environment's root dataset and zfs mount -a
    # buries it (BUILD-NOTES #109, measured on a booted machine).
    check("After=zfs-mount.service" in img.get("journal.dropin", ""),
          "the journal flush is ordered after zfs-mount.service (#109)",
          img.get("journal.dropin", "(absent)").strip().splitlines()[-1][:70])

    # -- what the image is CURATED to contain, and not to ---------------------
    #
    # CURATION-AND-DELIVERY-PLAN C2 (the .NET SDK leaves, the runtime stays) and
    # §4.2 (kernel headers leave, the prebuilt ZFS module must not). Both were
    # decided on the pinned archive's dependency graph, and §4.2's first attempt
    # changed nothing at all because live-build installs a kernel of its own
    # beside the package list — BUILD-NOTES #62. A graph is a prediction; this is
    # the artefact.
    curated = set((img.get("packages.curated") or "").split())
    check(not any(p.startswith("dotnet-sdk") for p in curated),
          "no .NET SDK in the image (C2)",
          " ".join(sorted(p for p in curated if p.startswith("dotnet-sdk"))) or "none")
    check({"dotnet-runtime-10.0", "aspnetcore-runtime-10.0"} <= curated,
          "the .NET runtime is in the image (C2)")
    check(not any(p.startswith("linux-headers") for p in curated),
          "no kernel headers in the image (§4.2)",
          " ".join(sorted(p for p in curated if p.startswith("linux-headers"))) or "none")
    check("linux-generic" not in curated,
          "linux-generic is gone, so nothing pulls the headers back (#62)")
    check("linux-image-generic" in curated, "linux-image-generic is the kernel")
    # THE ONE THAT COULD HAVE MADE THE MACHINE UNBOOTABLE. The prebuilt ZFS
    # module hangs off linux-image-generic, not off linux-generic — asserted
    # here rather than believed.
    check(any(p.startswith("linux-main-modules-zfs") for p in curated),
          "the prebuilt ZFS module survived the kernel swap (§4.2)",
          " ".join(sorted(p for p in curated if p.startswith("linux-main-modules-zfs"))))

    # -- os-release ---------------------------------------------------------
    osr = dict(
        (k, v.strip().strip('"'))
        for k, _, v in (l.partition("=") for l in img.get("os-release", "").splitlines())
        if k
    )
    product = os7version.product(version, rel.get("channel", ""))

    check(osr.get("IMAGE_ID") == "os7", "IMAGE_ID", osr.get("IMAGE_ID", ""))
    # FOUR FIELDS here and THREE in PRETTY_NAME below — this identifies, that
    # describes (docs/IDENTITY-PLAN.md §5.2). Checking both against the same
    # manifest is what makes the pair meaningful rather than two loose strings.
    check(osr.get("IMAGE_VERSION") == version,
          "IMAGE_VERSION is the manifest's four-field version",
          osr.get("IMAGE_VERSION", ""))
    check(osr.get("PRETTY_NAME") == product,
          "PRETTY_NAME is the friendly form", osr.get("PRETTY_NAME", ""))
    # And the invariant the two forms exist to keep: one names the other's
    # release. If this ever fails, the machine is quoting two different builds.
    check(version.startswith(os7version.friendly(version) or "")
          and os7version.friendly(version) in osr.get("PRETTY_NAME", ""),
          "the two forms name the same release",
          f'{osr.get("PRETTY_NAME", "")} / {osr.get("IMAGE_VERSION", "")}')

    # THE FIELDS THAT MUST NOT BE BRANDED. Checks that something did NOT happen.
    #
    # NAME IS ON THIS LIST SINCE 2026-08-26 AND USED TO BE ON THE OTHER ONE.
    # BUILD-NOTES #80: Microsoft's Azure Arc onboarding script reads NAME,
    # matches it against `*buntu*` and exits 133 otherwise — it never reads ID.
    # The glob is asserted rather than the literal "Ubuntu", because the glob is
    # the actual contract and a literal check would be checking the wrong thing.
    check("buntu" in osr.get("NAME", ""),
          "NAME still matches Arc's *buntu* glob (BUILD-NOTES #80)", osr.get("NAME", ""))
    check(osr.get("ID") == "ubuntu", "ID is left as ubuntu (Intune)", osr.get("ID", ""))
    check(osr.get("VERSION_ID") == "26.04", "VERSION_ID is untouched (Intune)",
          osr.get("VERSION_ID", ""))
    check(osr.get("ID_LIKE", "") != "", "ID_LIKE is untouched (Intune)", osr.get("ID_LIKE", ""))
    check("26.04" in osr.get("VERSION", ""), "VERSION is untouched", osr.get("VERSION", ""))
    check(osr.get("VERSION_CODENAME", "") == "resolute", "VERSION_CODENAME is untouched",
          osr.get("VERSION_CODENAME", ""))

    # The branded extras. SUPPORT_URL and BUG_REPORT_URL matter more than they
    # look: leaving Ubuntu's is worse than leaving them unset, because it sends
    # OS/7's bug reports to Canonical.
    for field in ("HOME_URL", "SUPPORT_URL", "BUG_REPORT_URL", "DOCUMENTATION_URL"):
        check("upinblue" in osr.get(field, ""), f"{field} points at OS/7",
              osr.get(field, "(unset)"))
    check(osr.get("LOGO", "") == "os7", "LOGO", osr.get("LOGO", ""))
    check(osr.get("PRIVACY_POLICY_URL", "") == "",
          "PRIVACY_POLICY_URL is gone — Ubuntu's does not describe this system",
          osr.get("PRIVACY_POLICY_URL", ""))

    # -- the banners (IDENTITY-PLAN §6.1, §6.2) ------------------------------
    check(img.get("product", "").strip() == product,
          "/usr/lib/os7/product carries the product line", img.get("product", "").strip())

    issue = img.get("issue", "")
    check(issue.startswith(product), "/etc/issue names the product", issue.splitlines()[:1])
    # agetty's escapes, and they must be LITERAL backslashes in the file. A
    # console that greets you with a stray "OS/7 1.0.0 (development) n l" is
    # what a printf that expanded them looks like.
    check("\\n" in issue and "\\l" in issue,
          "/etc/issue keeps agetty's \\n and \\l unexpanded", repr(issue))

    net = img.get("issue.net", "").strip()
    check(net == "OS/7",
          "/etc/issue.net names the product and NOTHING else — it is shown "
          "before authentication", net)

    # -- one way updates arrive, and fewer Ubuntu sentences (SESSION-QOL-SURVEY
    #    block A). Every one of these was RED on OS7-1.0.0.245; they hold
    #    what Q3, Q4, Q12, Q15 and Q17 changed.
    legal = img.get("qol.legal", "")
    check("OS/7 is built on Ubuntu" in legal and "Ubuntu system" not in legal,
          "/etc/legal speaks for OS/7 (Q3)",
          next((l for l in legal.splitlines() if l.strip()), "<empty>"))

    pe = img.get("qol.pwshenv", "").splitlines()
    check(pe.count("POWERSHELL_UPDATECHECK=Off") == 2
          and any(l.startswith("export ") and "POWERSHELL_UPDATECHECK" in l for l in pe),
          "PowerShell does not look for its own updates — login shells and the "
          "desktop session (Q12)", " | ".join(pe) or "<not set anywhere>")
    check(pe.count("POWERSHELL_TELEMETRY_OPTOUT=1") == 2
          and any(l.startswith("export ") and "POWERSHELL_TELEMETRY_OPTOUT" in l for l in pe),
          "PowerShell sends Microsoft no usage telemetry — login shells and the "
          "desktop session (C17)", " | ".join(pe) or "<not set anywhere>")
    # The roads those two files do not reach, measured on 1.0.0.247: a
    # service inherits from neither (six OS/7 units run pwsh), and `ssh host
    # command` and `sudo` run no login shell. Asked of systemd's OWN reader of
    # its configuration, not of the file, so a drop-in in a directory systemd
    # does not read would fail here.
    pr = img.get("qol.pwshroads", "")
    mgr = next((l for l in pr.splitlines() if l.startswith("manager ")), "")
    check("POWERSHELL_TELEMETRY_OPTOUT=1" in mgr and "POWERSHELL_UPDATECHECK=Off" in mgr,
          "and from no SERVICE: systemd's merged system.conf sets both for every "
          "unit (C17)", mgr or "<no answer>")
    pam = next((l for l in pr.splitlines() if l.startswith("pam ")), "")
    check(pam.startswith("pam 2 ") and pam.endswith(" path 1"),
          "and from no ssh command, sudo or cron job: /etc/environment carries both, "
          "beside the PATH it already had (C17)", pam or "<no answer>")

    qa = img.get("qol.apt", "")
    check('APT::Periodic::Unattended-Upgrade "0";' in qa,
          "unattended-upgrades is off — Update-OS7 is the one way in (Q15)",
          next((l for l in qa.splitlines() if "Unattended" in l), "<unset>"))
    check("esmhooks 0" in qa,
          "apt prints no Ubuntu Pro advertisement under an upgrade (Q4)",
          next((l for l in qa.splitlines() if l.startswith("esmhooks")), "<no answer>"))
    unmasked = [l.split()[0] for l in img.get("qol.masked", "").splitlines()
                if len(l.split()) == 2 and l.split()[1] != "/dev/null"]
    check(not unmasked,
          "Ubuntu's news, ESM and release-upgrade units are masked (Q4)",
          ("unmasked: " + ", ".join(unmasked)) if unmasked else "")

    sc = img.get("qol.ssscache", "")
    check("by os7-release" in sc and "rc=0 lines=0" in sc,
          "sss_cache is silent while sssd is unconfigured — useradd prints "
          "no sssd errors (Q17)", sc.replace("\n", "; "))

    # -- the MOTD (IDENTITY-PLAN §6.1, I9) -----------------------------------
    #
    # Read off the artefact because the hook cannot know what it will find:
    # which drop-ins Ubuntu ships in this image has never been measured (IL10),
    # so the hook enumerates and this checks the result.
    motd = [l.split() for l in img.get("motd.d", "").splitlines() if l.strip()]
    executable = sorted(name for name, mode in motd if "x" in mode)
    # OS/7's OWN are 00-os7-header (the identity) and 40-os7-storage (the pool,
    # VERSIONS-PLAN §5); 98-reboot-required is Ubuntu's and is deliberately kept,
    # being the one thing in that directory an operator would miss. Everything
    # else hook 0075 disables. Written as a SET rather than as two literal lists,
    # because the literal form had to be edited the first time OS/7 grew a second
    # banner and would have to be edited again for a third.
    # 41-os7-update joined them on 2026-11-09 (SESSION-QOL-SURVEY Q13) - and
    # hook 0075's own keep-list, which named two files, disabled it on the
    # first medium that carried it. This check is what said so.
    allowed = {"00-os7-header", "40-os7-storage", "41-os7-update", "98-reboot-required"}
    check(set(executable) <= allowed,
          "only OS/7's own banners and the reboot notice run at login",
          " ".join(executable) or "(none)")
    for own in ("00-os7-header", "40-os7-storage", "41-os7-update"):
        check(any(name == own and "x" in mode for name, mode in motd),
              f"{own} is executable")
    # The one that makes a network request at login.
    news = img.get("motd-news", "")
    check("ENABLED=1" not in news, "motd-news does not fetch at login",
          news.strip() or "(no /etc/default/motd-news)")

    # -- THE PIN, IN THE SHIPPED IMAGE --------------------------------------
    #
    # The one check nothing else makes. Every Ubuntu source in the image must
    # resolve to the pinned snapshot; a single line pointing at the live archive
    # means the machine's next `apt update` leaves the release behind, and
    # BUILD-NOTES #36 is about how quietly that happens.
    #
    # packages.microsoft.com is expected and excluded by name rather than by
    # "anything that is not Ubuntu" — an exclusion that broad would hide the
    # exact leak being looked for.
    sources = img.get("sources.list", "")
    ubuntu_uris = [
        tok for line in sources.splitlines()
        if line.strip() and not line.strip().startswith("#")
        for tok in line.split()
        if tok.startswith(("http://", "https://"))
    ]
    check(bool(ubuntu_uris), "the image has apt sources", f"{len(ubuntu_uris)} URIs")
    unpinned = sorted({u for u in ubuntu_uris if SNAPSHOT_HOST not in u})
    check(not unpinned, "every apt source in the image is pinned",
          "all on " + SNAPSHOT_HOST if not unpinned else f"UNPINNED: {unpinned}")
    check(snapshot in sources if snapshot else False,
          "the image's sources name the manifest's snapshot", snapshot)

    ms = img.get("sources.list.d", "")
    ms_uris = sorted({tok for line in ms.splitlines() if line.startswith("URIs:")
                      for tok in line.split()[1:]})
    for u in ms_uris:
        print(f"      note  additional source (expected, cannot be pinned by URL): {u}")

    # -- the archive exception (os7-release.conf) ----------------------------
    archive_exception_checks(img, arch, check)

    # -- what Setup itself says --------------------------------------------
    setup = img.get("setup.version", "")
    check(f"OS/7 {version}" in setup, "os7-setup --version agrees with the manifest",
          setup.splitlines()[0] if setup else "(no output)")
    check(snapshot in setup if snapshot else False,
          "os7-setup reports the archive snapshot")

    # Setup's own self-test, run INSIDE the image rather than against the build
    # container. Hook 0080 already runs it during the build; running it again
    # here proves it against the finished artefact, after live-build's binary
    # stage has had its way with the tree.
    st = img.get("setup.selftest", "")
    check("SELFTEST-DONE failures=0" in st, "os7-setup --self-test passes in the image",
          next((l for l in st.splitlines() if l.startswith("SELFTEST-DONE")), st[-120:]))

    # -- the bash the installer generates -----------------------------------
    scripts = generated_scripts(img.get("setup.dryrun", ""))
    if not scripts:
        check(False, "the installer's generated scripts could be read",
              "--dry-run produced no chroot scripts")
    else:
        bad_scripts = []
        for name, body in scripts.items():
            err = bash_syntax("#!/bin/bash\nset -euo pipefail\n" + "\n".join(body) + "\n")
            if err:
                bad_scripts.append(f"{name}: {err}")
        check(not bad_scripts,
              f"all {len(scripts)} generated chroot scripts are valid bash",
              "; ".join(bad_scripts) if bad_scripts else ", ".join(scripts))

        # -- the GUI branch of screen 8, which nothing used to reach ---------
        #
        # InstallModeStep has two branches and only the headless one was ever
        # generated here, so the branch that has to hold for "install WITH a
        # desktop" went unparsed and unchecked. It is asked of the SHIPPED
        # binary in a second --dry-run and checked for the two things it owes:
        # that it is valid bash, and that it PROVES its result instead of
        # assuming it. amd64 only - arm64 is server-only and never offers it.
        if arch == "amd64":
            gui = generated_scripts(img.get("setup.dryrun.gui", ""))
            gui_body = "\n".join(gui.get("graphical target", []))
            check(bool(gui_body), "the GUI branch of the mode step is generated",
                  ", ".join(gui) if gui else "no 'graphical target' script in the GUI dry-run")
            if gui_body:
                err = bash_syntax("#!/bin/bash\nset -euo pipefail\n" + gui_body + "\n")
                check(not err, "the GUI mode script is valid bash", err or "bash -n")
                proves = ("systemctl get-default" in gui_body
                          and "display-manager.service" in gui_body
                          and "exit 1" in gui_body)
                check(proves, "the GUI mode script proves its own result",
                      "reads back the default target and the display manager, "
                      "and fails the install on either")

        # Phase 3b. Both halves of L23's mitigation have to be in the SHIPPED
        # binary's own output: netplan is useless on this image unless something
        # also enables systemd-networkd, and the only thing that does is
        # NetworkStep.
        for want in ("netplan", "networkd"):
            check(want in scripts, f"the installer generates a '{want}' step",
                  ", ".join(scripts))

    # -- the netplan file's MODE, from the shipped binary --------------------
    #
    # L25: the file holds the Wi-Fi passphrase or the 802.1X password in
    # plaintext, because that is netplan's design. 0600 is the whole mitigation,
    # so it is asserted against what os7-setup says it would write rather than
    # against the source. A chmod that quietly stopped happening has no symptom
    # until somebody reads a passphrase off a running machine.
    dry = img.get("setup.dryrun", "")
    netplan_write = next(
        (l for l in dry.splitlines() if "etc/netplan/01-os7-network.yaml" in l), "")
    check("mode 0600" in netplan_write,
          "the netplan file would be written 0600 (L25)",
          netplan_write.split("would write ", 1)[-1] if netplan_write else "not written")

    # -- the Zfs module, asked to check itself ------------------------------
    #
    # Two questions, and only the second may fail an image. "PowerShell never
    # produced a verdict" is a property of this chroot (BUILD-NOTES #38), not of
    # the image; "the verdict was FAIL" is a property of the image. Hook 0075
    # already draws this line and #38 records what it saved.
    zt = img.get("zfs.selftest", "")
    ran = "Zfs self-test:" in zt
    exit0 = "EXIT=0" in zt
    if not ran:
        print("      note  the Zfs self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run ./installer/testing/run-zfs.py test — a "
              "booted VM is where this is authoritative.")
    else:
        summary = next((l.strip() for l in zt.splitlines()
                        if l.strip().startswith("Zfs self-test:")
                        and "passed" in l), "")
        detail = summary or next(
            (l.strip() for l in zt.splitlines() if "FAILED:" in l), "")
        check(exit0, "the Zfs module parses the ZFS output it ships with", detail)

    # -- the Net module, asked to check itself ------------------------------
    #
    # Read exactly like the Zfs one above, and for the same reason. What it adds
    # to this file is the half of P3 that lives on the IMAGE: the netplan
    # renderer that OS/7's cmdlets use is shipped inside the module, and
    # check-netplan-rule.py can only ever check the copy in the source tree.
    nt = img.get("net.selftest", "")
    nran = "Net self-test:" in nt
    # THREE OUTCOMES, NOT TWO, and the third is why this reads differently from
    # the Zfs block above. An image built before 2026-08-27 has no Net module at
    # all, and "the module is not on this image" must not be reported as "this
    # chroot could not produce a verdict" — that is a diagnostic naming the
    # wrong cause, which is the failure this repository keeps paying for.
    absent = ("no valid module file" in nt) or ("was not loaded" in nt)
    if absent:
        check(False, "the Net module is on the image",
              "not at /usr/local/share/powershell/Modules/Net — an ISO built "
              "before P2, or build.sh did not stage it")
    elif not nran:
        print("      note  the Net self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine, or "
              "./installer/testing/check-netplan-rule.py against the source tree.")
    else:
        nsummary = next((l.strip() for l in nt.splitlines()
                         if l.strip().startswith("Net self-test:")
                         and "passed" in l), "")
        ndetail = nsummary or next(
            (l.strip() for l in nt.splitlines() if "FAILED:" in l), "")
        check("EXIT=0" in nt,
              "the Net module's netplan renderer behaves as designed", ndetail)

    # -- the Time module, asked to check itself -----------------------------
    #
    # Read like the Net one above, including the three outcomes: an image built
    # before this module existed has no Time directory, and "the module is not
    # here" must not be reported as "this chroot could not answer".
    tt = img.get("time.selftest", "")
    tran = "Time self-test:" in tt
    tabsent = ("no valid module file" in tt) or ("was not loaded" in tt)
    if tabsent:
        check(False, "the Time module is on the image",
              "not at /usr/local/share/powershell/Modules/Time -- an ISO built "
              "before P2's clock layer, or build.sh did not stage it")
    elif not tran:
        print("      note  the Time self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine.")
    else:
        tsummary = next((l.strip() for l in tt.splitlines()
                         if l.strip().startswith("Time self-test:")
                         and "passed" in l), "")
        tdetail = tsummary or next(
            (l.strip() for l in tt.splitlines() if "FAILED:" in l), "")
        check("EXIT=0" in tt,
              "the Time module parses the chrony output it ships with", tdetail)

    # -- the Systemd module, asked to check itself --------------------------
    #
    # Read like the Net and Time ones, three outcomes included: an image built
    # before this module existed has no Systemd directory, and "not on the
    # image" must not be reported as "this chroot could not answer".
    st = img.get("systemd.selftest", "")
    sran = "Systemd self-test:" in st
    sabsent = ("no valid module file" in st) or ("was not loaded" in st)
    if sabsent:
        check(False, "the Systemd module is on the image",
              "not at /usr/local/share/powershell/Modules/Systemd -- an ISO built "
              "before P2's systemd layer, or build.sh did not stage it")
    elif not sran:
        print("      note  the Systemd self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine.")
    else:
        ssummary = next((l.strip() for l in st.splitlines()
                         if l.strip().startswith("Systemd self-test:")
                         and "passed" in l), "")
        sdetail = ssummary or next(
            (l.strip() for l in st.splitlines() if "FAILED:" in l), "")
        check("EXIT=0" in st,
              "the Systemd module parses the systemctl and journalctl output it ships with",
              sdetail)

    # -- the Directory module, asked to check itself ------------------------
    #
    # Read like the Net, Time and Systemd ones, three outcomes included: an
    # image built before this module existed has no Directory directory, and
    # "not on the image" must not be reported as "this chroot could not
    # answer". The distinction is worth more here than in the three above,
    # because the Directory module is the newest thing build.sh stages and a
    # staging that missed it is the likeliest of the two causes.
    dt = img.get("directory.selftest", "")
    dran = "Directory self-test:" in dt
    dabsent = ("no valid module file" in dt) or ("was not loaded" in dt)
    if dabsent:
        check(False, "the Directory module is on the image",
              "not at /usr/local/share/powershell/Modules/Directory -- an ISO "
              "built before the LDAP layer, or build.sh did not stage it")
    elif not dran:
        print("      note  the Directory self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine, or "
              "./installer/testing/check-directory-logic.py against the source tree.")
    else:
        dsummary = next((l.strip() for l in dt.splitlines()
                         if l.strip().startswith("Directory self-test:")
                         and "passed" in l), "")
        # The three blocks above fall back to a 'FAILED:' line. This module
        # does not write one -- it prints `  FAIL  <case>` per case and lists
        # them again under the summary -- so copying that marker here would
        # have produced a fallback that can never fire, which is the shape of
        # defect this file exists to catch rather than to contain.
        ddetail = dsummary or next(
            (l.strip() for l in dt.splitlines() if l.strip().startswith("FAIL  ")), "")
        check("EXIT=0" in dt,
              "the Directory module escapes, decodes and pages the LDAP it ships with",
              ddetail)
    # -- the Hardware module, asked to check itself -------------------------
    #
    # Read exactly like the Systemd one, three outcomes included: an image built
    # before this module existed has no Hardware directory, and "not on the
    # image" must not be reported as "this chroot could not answer".
    ht = img.get("hardware.selftest", "")
    hran = "Hardware self-test:" in ht
    habsent = ("no valid module file" in ht) or ("was not loaded" in ht)
    if habsent:
        check(False, "the Hardware module is on the image",
              "not at /usr/local/share/powershell/Modules/Hardware -- an ISO built "
              "before the device manager, or build.sh did not stage it")
    elif not hran:
        print("      note  the Hardware self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine.")
    else:
        hsummary = next((l.strip() for l in ht.splitlines()
                         if l.strip().startswith("Hardware self-test:")
                         and "passed" in l), "")
        hdetail = hsummary or next(
            (l.strip() for l in ht.splitlines() if "FAILED:" in l), "")
        check("EXIT=0" in ht,
              "the Hardware module parses the sysfs and dkms output it ships with",
              hdetail)

    # -- the Docker module, asked to check itself ---------------------------
    #
    # The same three outcomes as Hardware. An image built before 2026-10-29
    # has no Docker directory and fails here by name, which is how the Hardware
    # module arrived too.
    kt = img.get("docker.selftest", "")
    kran = "Docker self-test" in kt
    kabsent = ("no valid module file" in kt) or ("was not loaded" in kt)
    if kabsent:
        check(False, "the Docker module is on the image",
              "not at /usr/local/share/powershell/Modules/Docker -- an ISO built "
              "before the container layer, or build.sh did not stage it")
    elif not kran:
        print("      note  the Docker self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run it on a booted machine.")
    else:
        ksummary = next((l.strip() for l in kt.splitlines()
                         if "passed," in l and "failed" in l), "")
        check("EXIT=0" in kt,
              "the Docker module replays the engine recordings it ships with, "
              "and its API range equals them",
              ksummary)

    # -- the Apt and Tailscale modules, asked to check themselves ----------
    #
    # The same three outcomes again. Apt arrived on 2026-11-09 and was not
    # asked here until Tailscale joined it the next day; an image built
    # before either fails by name.
    for key, name, since, what in (
            ("apt.selftest", "Apt", "the vendor package sources (2026-11-09)",
             "the Apt module parses the apt, apt-cache, dpkg-query and gpg output it ships with"),
            ("tailscale.selftest", "Tailscale", "the Tailscale role (2026-11-10)",
             "the Tailscale module parses the tailscale 1.104.5 output it ships with")):
        xt = img.get(key, "")
        if ("no valid module file" in xt) or ("was not loaded" in xt):
            check(False, f"the {name} module is on the image",
                  f"not at /usr/local/share/powershell/Modules/{name} -- an ISO built "
                  f"before {since}, or build.sh did not stage it")
        elif f"{name} self-test" not in xt:
            print(f"      note  the {name} self-test produced no verdict in this chroot "
                  "(BUILD-NOTES #38). Run it on a booted machine.")
        else:
            xsummary = next((l.strip() for l in xt.splitlines()
                             if "passed," in l and "failed" in l), "")
            check("EXIT=0" in xt, what, xsummary)

    # -- the backup layer ---------------------------------------------------
    #
    # Read exactly like the Zfs one above, and for the same reason: "PowerShell
    # said nothing in this chroot" is a property of the chroot, and only "the
    # verdict was FAIL" may fail an image.
    bt = img.get("backup.selftest", "")
    bran = "OS/7 Backup self-test:" in bt
    if not bran:
        print("      note  the backup self-test produced no verdict in this chroot "
              "(BUILD-NOTES #38). Run ./installer/testing/run-backup.py test.")
    else:
        bsummary = next((l.strip() for l in bt.splitlines()
                         if l.strip().startswith("OS/7 Backup self-test:")
                         and "passed" in l), "")
        bdetail = bsummary or next(
            (l.strip() for l in bt.splitlines() if "FAILED:" in l), "")
        check("EXIT=0" in bt,
              "the backup layer's guards and renderer behave as designed", bdetail)

    # The image's own share of the backup feature, which no self-test can see:
    # what is on the medium. THE ABSENCES MATTER AS MUCH AS THE PRESENCES — a
    # sanoid.conf baked into the image would start snapshotting on the live
    # medium, against datasets only an installed machine has.
    bf = img.get("backup.files", "")
    missing = [l.split(None, 1)[1] for l in bf.splitlines() if l.startswith("MISSING ")]
    baked = [l.split(None, 1)[1] for l in bf.splitlines() if l.startswith("BAKED-IN ")]
    check(not missing, "sanoid, syncoid and the OS/7 backup units are in the image",
          "; ".join(missing))
    check(not baked, "no backup policy is baked into the image (it is written on first boot)",
          "; ".join(baked))

    # -- the setup medium's quiesce generator (BUILD-NOTES #79) -------------
    #
    # The install this exists for died because the medium was running a
    # desktop's background workload while ZFS was being handed a disk. Three
    # things have to be true of the artefact, and the third is the one that
    # cannot be read off a source tree: the gate must actually gate.
    q = img.get("quiesce", "")
    qline = dict(
        (parts[0], parts[1:])
        for parts in (l.split() for l in q.splitlines()) if parts
    )
    check("MISSING" not in q and qline.get("mode", [""])[0] == "755",
          "the quiesce generator is in the image and executable",
          f"mode {qline.get('mode', ['absent'])[0]}")
    check("parses" in q, "the quiesce generator parses as sh")
    n_units = int((qline.get("units") or ["0"])[0])
    check(n_units >= 40, "the quiesce generator names a real unit list",
          f"{n_units} units")
    check((qline.get("substituted") or ["0"])[0] == "1",
          "the copy under test is the generator plus one path (#66)")

    def gate(name: str) -> tuple[int, str]:
        v = qline.get(f"gate.{name}")
        return (int(v[0]), v[1]) if v and len(v) > 1 else (-1, "?")

    masked, target = gate("install")
    check(masked == n_units and target == "/dev/null",
          "os7.setup=1 masks the whole list, to /dev/null",
          f"{masked} of {n_units} -> {target}")
    check(gate("live")[0] == 0,
          "the LIVE entry is untouched (L14: try before you install)",
          f"{gate('live')[0]} masked")
    # `grep os7.setup=1` matches "noos7.setup=10". Taking cron and snapd away
    # from a session nobody asked to install from is the failure that would
    # never be looked for.
    check(gate("trap")[0] == 0,
          "a command line that merely CONTAINS the token masks nothing",
          f"{gate('trap')[0]} masked")

    # The two image facts the fix is built on, recorded rather than assumed.
    # Neither fails an image: they are what a later image would have to change
    # for the reasoning in #79 to stop holding.
    pk = img.get("printk.sysctl", "")
    print(f"      note  the image sets the console loglevel: "
          f"{pk.splitlines()[0] if pk else '(nothing)'} — os7-setup overrides it "
          f"while it owns the console (#79)")
    zm = img.get("zfs.modprobe", "").strip()
    if zm and zm != "(none)":
        print(f"      note  ZFS module options shipped in the image: {zm}")
    else:
        print("      note  the image ships no ZFS module options, so zfs_arc_max is "
              "the default half of memory — InstallerEnvironmentStep caps it at "
              "install time (#79)")

    # -- the desktop is OS/7's, not Ubuntu's (amd64 only) -------------------
    #
    # WHY THESE LIVE HERE and not only in a build hook. Every failure this
    # section covers was true of OS7-1.0.0.109-amd64.iso while hook 0090
    # reported the classic desktop verified — because 0090 checked that the
    # theme was installed and never asked whether anything would LOAD it. The
    # answer to that is a session name, and the session name is in the image.
    if arch == "amd64":
        dconf = img.get("desktop.dconf", "")

        def dkey(group: str, key: str) -> str:
            """Read one key out of `dconf dump /org/gnome/` output."""
            cur = None
            for line in dconf.splitlines():
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    cur = line[1:-1]
                elif cur == group and line.startswith(key + "="):
                    return line.split("=", 1)[1].strip()
            return ""

        session = dkey("desktop/session", "session-name")
        check(session == "'gnome-classic'",
              "the defaults name the GNOME Classic session",
              session or "<unset> — GDM will use Ubuntu's default")

        # A session name that names nothing is the silent half of the same bug:
        # dconf stores any string happily and GDM falls back without a word.
        sessions = img.get("desktop.sessions", "")
        check("gnome-classic.desktop" in sessions,
              "and that session is actually on the image",
              sessions.replace("\n", " ") or "<none>")

        # AND GDM IS TOLD, which the key above does not do (BUILD-NOTES #168).
        # GDM asks AccountsService, AccountsService answers a user it has no
        # record for out of these templates, and Ubuntu's leave Session= empty
        # — so the installer's account landed in the Ubuntu session on every
        # medium from 1.0.0.233 to 1.0.0.245 while both checks above passed.
        templates, cur = {}, None
        in_user = False
        for line in img.get("desktop.templates", "").splitlines():
            if line.startswith("== "):
                cur, in_user = line[3:].strip(), False
                templates[cur] = None
            elif line.strip() == "MISSING" and cur:
                templates[cur] = "<missing>"
            elif line.strip().startswith("["):
                in_user = line.strip() == "[User]"
            elif in_user and line.startswith("Session=") and cur \
                    and templates[cur] is None:
                templates[cur] = line.split("=", 1)[1].strip()
        for t in ("administrator", "standard"):
            got = templates.get(t)
            check(got == "gnome-classic",
                  f"a new {t} account's first login is GNOME Classic",
                  f"/etc/accountsservice/user-templates/{t}: Session="
                  f"{got if got is not None else '<empty>'}")

        # THE TYPEFACE: Inter since 2026-12-01 (Leonardo), from fonts-inter.
        # Asked of fontconfig in the image, because a family that resolves to
        # DejaVu Sans is a desktop that draws and says nothing. (This was
        # Tahoma's embedded-bitmap check, #171, until Tahoma left the image.)
        fam = img.get("desktop.interfont", "").strip()
        check(fam == "Inter|Inter Display|",
              "the UI typeface resolves: Inter and Inter Display (Leonardo)",
              fam or "<no answer from fc-match>")

        # Settings > About draws these two paths, hard-coded in Ubuntu's
        # gnome-control-center, and never LOGO= (BUILD-NOTES #169). The file
        # must be OS/7's AND the diversion must be the package's, or an update
        # of base-files puts the Ubuntu wordmark back. "OS/7's" is the tile,
        # byte for byte the icon LOGO=os7 names - both are build/lib/brand.py's
        # output (BRAND-PLAN BR1) - so the probe compares the two files and
        # reads no element of either.
        about = img.get("desktop.aboutlogo", "").splitlines()
        for f in ("ubuntu-logo-text.svg", "ubuntu-logo-text-dark.svg"):
            mark = next((l.split()[1] for l in about
                         if l.startswith("mark ") and l.endswith(" " + f)), "?")
            by = next((l.split()[1] if len(l.split()) == 3 else "nobody"
                       for l in about if l.startswith("by ") and l.endswith(" " + f)), "?")
            check(mark == "os7" and by == "os7-desktop-theme",
                  f"Settings > About shows the OS/7 mark ({f})",
                  f"file is {'OS/7' if mark == 'os7' else 'NOT OS/7'}'s, diverted by {by}")

        # The shortcuts a Windows administrator's hands know (SESSION-QOL-SURVEY
        # Q18), read out of the compiled database like everything above — the
        # task manager one through its relocatable schema's path.
        keys = {
            "Super+E opens Files": dkey("settings-daemon/plugins/media-keys", "home")
            == "['<Super>e']",
            "Super+R opens the run dialog": dkey("desktop/wm/keybindings", "panel-run-dialog")
            == "['<Super>r', '<Alt>F2']",
            "Super+D shows the desktop": dkey("desktop/wm/keybindings", "show-desktop")
            == "['<Super>d']",
            "Ctrl+Shift+Esc opens Resources": dkey(
                "settings-daemon/plugins/media-keys/custom-keybindings/os7-task-manager",
                "binding") == "'<Control><Shift>Escape'"
            and dkey("settings-daemon/plugins/media-keys/custom-keybindings/os7-task-manager",
                     "command") == "'resources'"
            # and gsd only reads a custom binding the list names
            and "/custom-keybindings/os7-task-manager/" in dkey(
                "settings-daemon/plugins/media-keys", "custom-keybindings"),
        }
        missing = [k for k, v in keys.items() if not v]
        check(not missing, "the Windows shortcuts are defaults (Super+E/R/D, Ctrl+Shift+Esc)",
              ("missing: " + "; ".join(missing)) if missing else "")

        # One updater, and a menu an administrator recognises (Q1, Q2).
        up = img.get("qol.updater", "")
        check("by os7-app-softwareupdate" in up and "shim 1" in up,
              "`update-manager` opens OS/7's Software Update — Settings' "
              "Software Updates row included (Q1)", up.replace("\n", "; "))
        menu = img.get("qol.menu", "").splitlines()
        stray = [l.split()[1] for l in menu if l.startswith(("SHOWN", "INSTALLED"))]
        check(not stray and len(menu) == 6,
              "no Software Updater, Language Support, TeXInfo, Vim, Sysprof or "
              "Extensions launcher in the Apps menu (Q1, Q2)",
              ("still there: " + ", ".join(stray)) if stray else "")

        # The session opens on the desktop (DECISIONS, GUI mode, 2026-10-29):
        # OS/7's own extension is on the image, declares the Shell the image
        # runs - a stale shell-version is skipped at login in silence - and is
        # in the defaults' enabled list.
        sh = img.get("qol.os7shell", "")
        shell_major = ""
        for l in sh.splitlines():
            if l.startswith("running "):
                digits = "".join(c if c.isdigit() or c == "." else " " for c in l).split()
                shell_major = digits[0].split(".")[0] if digits else ""
        enabled = "'os7-shell@os7'" in dkey("shell", "enabled-extensions")
        check("MISSING" not in sh and shell_major and f'"{shell_major}"' in sh and enabled,
              "the session opens on the desktop — os7-shell@os7 shipped, declaring "
              f"GNOME Shell {shell_major or '?'}, and enabled",
              ("" if enabled else "not in enabled-extensions; ") + sh.replace("\n", "; "))

        # The languages a desktop speaks (CURATION-AND-DELIVERY-PLAN C16).
        lacking = [l.split()[1] for l in img.get("qol.langpacks", "").splitlines()
                   if l.startswith("LACK")]
        check(not lacking and img.get("qol.langpacks", "").count("have ") == 12,
              "the desktop speaks German, English, French, Dutch, Italian and "
              "Spanish (C16)", ("lacking: " + ", ".join(lacking)) if lacking else "")

        # Set-OS7Theme can reset what the theme sets (BUILD-NOTES #172).
        tk = img.get("desktop.themekeys", "")
        tcount = next((int(l.split()[1]) for l in tk.splitlines()
                       if l.startswith("COUNT ") and l.split()[1].isdigit()), 0)
        tbad = [l[4:] for l in tk.splitlines() if l.startswith("BAD ")]
        check(tcount > 0 and not tbad,
              f"Set-OS7Theme's {tcount} keys are all keys GSettings has (#172)",
              ("gsettings has no " + "; ".join(tbad[:3])) if tbad
              else ("" if tcount else (tk.strip().splitlines() or ["<no answer>"])[-1]))

        aa = dkey("desktop/interface", "font-antialiasing")
        check(aa == "'grayscale'",
              "UI text is antialiased (1-bit text breaks GTK 4, #84)",
              aa or "<unset>")
        check(dkey("desktop/interface", "gtk-theme") == "'OS7-Classic'",
              "the GTK theme default survived into the image",
              dkey("desktop/interface", "gtk-theme") or "<unset>")
        check(dkey("desktop/interface", "font-name") == "'Inter 10.5'",
              "the system typeface is Inter at Leonardo's body size (14 px)",
              dkey("desktop/interface", "font-name") or "<unset>")

        # The onboarding, the telemetry and the browser.
        gone = [l.split()[1] for l in img.get("desktop.debrand", "").splitlines()
                if l.startswith("absent")]
        still = [l.split()[1] for l in img.get("desktop.debrand", "").splitlines()
                 if l.startswith("PRESENT")]
        check(not still, f"the Ubuntu onboarding and telemetry are gone ({len(gone)} packages)",
              ("still installed: " + ", ".join(still)) if still else "")

        missing = [l.split()[1] for l in img.get("desktop.kept", "").splitlines()
                   if l.startswith("MISSING")]
        check(not missing, "and the purge did not cascade into the desktop",
              ("missing: " + ", ".join(missing)) if missing else "")

        # THE DURABLE HALF, and the only check that speaks about the machine
        # AFTER it is installed: without the pin, the first `apt full-upgrade`
        # re-satisfies ubuntu-desktop-minimal's Recommends and the wizard is
        # back. Asked of apt in the image, not read off the file.
        pin = img.get("desktop.pin", "")
        check("Pin-Priority: -1" in pin and "gnome-initial-setup" in pin,
              "the image carries the APT pin that keeps them gone",
              f"{len(pin.splitlines())} lines" if pin else "<absent>")

        pol = img.get("desktop.pinforce", "")
        cands = [l.split(":", 1)[1].strip() for l in pol.splitlines()
                 if l.strip().startswith("Candidate:")]
        check(bool(cands) and all(c == "(none)" for c in cands),
              "and apt in the image agrees it would install none of them",
              ", ".join(cands) if cands else "<apt-cache said nothing>")

        # The boot mark. `ls -l a b c 2>&1` prints an error LINE for each file
        # it cannot stat, so presence is "a line naming it that is not an error
        # line" — not "the name appears in the output", which an error line also
        # satisfies.
        def listed(name: str) -> bool:
            for line in img.get("desktop.logo", "").splitlines():
                if name in line and not line.startswith("ls:"):
                    return True
            return False

        check(listed("os7.svg"), "the product mark exists for LOGO=os7")
        # And IS the mark. `emit` frames the file and parse_sections() strips
        # the frame, so the comparison is on stripped text; everything between
        # the first and the last byte must still agree.
        tile = brand.read_text(os.path.join(REPO, "brand", brand.TILE_NAME)).strip()
        check(img.get("desktop.iconsvg", "").strip() == tile,
              "and it is brand/os7-tile.svg, byte for byte (BRAND-PLAN BR5/BR6)",
              "" if img.get("desktop.iconsvg", "").strip() == tile
              else f"{len(img.get('desktop.iconsvg', ''))} bytes read, {len(tile)} expected")
        # `.distrib` is the name dpkg-divert --rename moved Ubuntu's file to, so
        # its existence is what proves the diversion took — the replacement file
        # being present proves only that something wrote it.
        check(listed("bgrt-fallback.png.distrib"),
              "and plymouth's Ubuntu logo is diverted out of the boot splash")

        # THE LOGIN SCREEN. Three claims, and the first is the one that has
        # actually been wrong: an OS/7 machine whose every check above was
        # green still greeted its user with the Ubuntu wordmark, because the
        # greeter reads a database nothing in this file used to look at.
        #
        # `desktop.greeter` is not a file listing. It is GSettings' own answer,
        # obtained inside the image's root, after compiling /usr/share/gdm/dconf
        # exactly the way gdm.service does — so what it reports is what the
        # login screen draws, override and all.
        greeter = {}
        for line in img.get("desktop.greeter", "").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                greeter[k.strip()] = v.strip().strip("'")

        check(greeter.get("logo") == "/usr/share/pixmaps/os7-logo-login.svg",
              "the login screen shows the OS/7 mark, not Ubuntu's",
              greeter.get("logo") or "<gsettings said nothing — is gdm3 installed?>")
        check(greeter.get("accent") == "blue",
              "and its accent is OS/7 blue, not Ubuntu orange",
              greeter.get("accent") or "<unset>")
        check(greeter.get("background") == brand.DEPTH,
              f"and its background is Leonardo's depth ({brand.DEPTH}), the desktop's ground",
              greeter.get("background") or "<unset>")

        # Yaru is not a neutral theme that happens to be installed — it IS
        # Ubuntu's brand, and yaru-theme-gnome-shell cannot be removed
        # (ubuntu-session Depends on it). Hook 0035 step 9 moves the greeter
        # off it with update-alternatives; this asks the link in the image.
        gres = [greeter.get("theme", ""), greeter.get("icons", "")]
        check(all(g and "Yaru" not in g for g in gres),
              "and the greeter's stylesheet is GNOME's, not Yaru's",
              " ".join(g or "<unresolved>" for g in gres))

        # PRECEDENCE IS SORT ORDER in that directory: 00-upstream-settings is
        # gdm3's, 90-debian-settings is the ucf conffile, and `dconf compile`
        # takes the last writer. A file that stops sorting last stops applying
        # without anything failing.
        gdir = sorted(f for f in img.get("desktop.greeterdir", "").split()
                      if f and f != "locks")
        check(bool(gdir) and gdir[-1] == "95-os7-login-screen",
              "and OS/7's greeter defaults sort last in /usr/share/gdm/dconf",
              " ".join(gdir) or "<empty>")

        def greeter_listed(name: str) -> bool:
            for line in img.get("desktop.greeterlogo", "").splitlines():
                if name in line and not line.startswith("ls:"):
                    return True
            return False

        check(greeter_listed("os7-logo-login.svg") and greeter_listed("upinblue-logo.svg"),
              "and both marks the greeter names are in the image",
              " ".join(img.get("desktop.greeterlogo", "").split())[:120])

        # AND THAT THE GREETER CAN ACTUALLY LOAD THEM. This is not the same
        # question as "is the file there", and the difference cost a machine:
        # OS7-1.0.0.153 shipped a mark that rsvg-convert rendered happily and
        # GdkPixbuf refused, because GdkPixbuf sniffs a 256-byte prefix and a
        # documentation header had pushed `<svg` to byte 2764. The greeter's
        # load_file_sync throws mid-construction, so what the user sees is a
        # background, a top bar, and nothing to log in with. BUILD-NOTES #111.
        for tag, human in (("os7-logo-login", "the greeter mark"),
                           ("upinblue-logo", "the vendor mark")):
            got = greeter.get(tag, "")
            check(got.startswith("OK"),
                  f"and GdkPixbuf — the loader gnome-shell uses — loads {human}",
                  got or "<python3-gi said nothing>")

        # AND THAT WHAT IT LOADS IS THE MARK. BRAND-PLAN BR1/BR6: the login
        # mark is what build/lib/brand.py renders over brand/os7-wordmark.svg
        # and the vendor file shipped beside it. Rendered here from the
        # IMAGE's vendor file and the REPOSITORY's master, so an image that
        # staged an old lockup, or one edited in the tree behind the
        # generator, is told apart from the real thing. Stripped text, as for
        # the icon above.
        login = img.get("desktop.loginsvg", "").strip()
        vendor = img.get("desktop.vendorsvg", "")
        wanted = None
        if vendor.strip():
            try:
                wanted = brand.render_login_lockup(
                    brand.read_text(brand.master_path()), vendor).strip()
            except ValueError as error:
                wanted = None
                print(f"      note  the lockup could not be rendered: {error}")
        check(wanted is not None and login == wanted,
              "and the login mark is what brand.py renders from the master and the shipped vendor mark",
              "" if wanted is not None and login == wanted
              else f"{len(login)} bytes read, {len(wanted) if wanted else 0} expected")
        # Comments first: the generated lockup's own prose says the previous
        # file "was <text>", and hook 0090's first version failed an ISO build
        # on exactly that sentence.
        login_code = re.sub(r"<!--.*?-->", "", login, flags=re.S)
        check(bool(login) and not re.search(r"<text\b", login_code),
              "and it sets nothing in a font - drawn geometry only (BRAND-PLAN BR2)")

        auto = {}
        for line in img.get("desktop.autostart", "").splitlines():
            parts = line.split()
            if len(parts) == 2:
                auto[parts[0]] = parts[1]
        check(auto.get("update-notifier") == "hidden" and
              auto.get("ubuntu-advantage-notification") == "hidden",
              "the update and Ubuntu Pro autostart entries are hidden",
              ", ".join(f"{k}={v}" for k, v in sorted(auto.items())) or "<nothing read>")
        check(img.get("desktop.relupg", "").strip() == "Prompt=never",
              "the release upgrader will not offer a do-release-upgrade",
              img.get("desktop.relupg", "").strip() or "<unset>")

        # -- the terminal lands in PowerShell ------------------------------
        check(img.get("desktop.termlogin", "").strip() == "true",
              "the GUI terminal starts a login shell (which is what reaches pwsh)",
              img.get("desktop.termlogin", "").strip() or "<unset>")
        check("gnome-terminal" in img.get("desktop.termalt", ""),
              "x-terminal-emulator is the terminal OS/7 configures",
              img.get("desktop.termalt", "").strip() or "<unset>")

        # -- and looks intended (SESSION-QOL-SURVEY Q11) --------------------
        # The profile is read out of the COMPILED database, like every key
        # above, and the face it names is asked of fontconfig: a profile that
        # names Cascadia on an image without it draws in the default face and
        # nothing says so.
        prof = "terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9"
        tp = {k: dkey(prof, k) for k in ("font", "use-system-font", "use-theme-colors",
                                         "background-color", "foreground-color",
                                         "default-size-columns", "default-size-rows")}
        check(tp == {"font": "'Cascadia Mono 11'", "use-system-font": "false",
                     "use-theme-colors": "false", "background-color": "'#0C0C0C'",
                     "foreground-color": "'#CCCCCC'", "default-size-columns": "120",
                     "default-size-rows": "30"},
              "the terminal profile is Cascadia Mono, Campbell, 120x30 (Q11)",
              ", ".join(f"{k}={v or '<unset>'}" for k, v in tp.items()))
        pal = dkey(prof, "palette")
        check(pal.count("#") == 16 and pal.startswith("['#0C0C0C'"),
              "the terminal palette carries sixteen colours, Campbell's black first",
              pal or "<unset>")
        tf = img.get("desktop.termfont", "").strip()
        tf_family, _, tf_file = tf.partition("|")
        check("Cascadia Mono" in tf_family.split(",") and "cascadia" in tf_file.lower(),
              "fontconfig resolves 'Cascadia Mono' to a Cascadia file",
              tf or "<no answer from fc-match>")
        pe = img.get("desktop.pwshentry", "")
        check("Name=PowerShell" in pe and "pwsh -Login" in pe and pe.strip().endswith("valid")
              and "INVALID" not in pe,
              "a 'PowerShell' menu entry starts pwsh as a login shell, and validates",
              " / ".join(pe.split("\n")) or "<nothing read>")

        # /usr/bin/pwsh must be the VERSION-FREE path. A link into a 7.6.5
        # directory would be true today and stale after the first PowerShell
        # bump, and nothing would say so.
        pwsh = img.get("desktop.pwsh", "")
        check("/opt/microsoft/powershell/7/pwsh" in pwsh,
              "/usr/bin/pwsh is the version-free path, not a pinned directory",
              pwsh.splitlines()[0] if pwsh else "<absent>")

        # THE PROOF, and the only check here that is not about a file: an
        # interactive login shell in the shipped image was asked a PowerShell
        # question and PowerShell answered. The version it reports must be the
        # one the release pin names.
        want_pwsh = ""
        for line in img.get("release.conf", "").splitlines():
            if line.startswith("OS7_PWSH_VERSION="):
                want_pwsh = line.split("=", 1)[1].strip().strip('"')
        handoff = img.get("desktop.handoff", "")
        check(bool(want_pwsh) and want_pwsh in handoff,
              f"an interactive login lands in PowerShell {want_pwsh or '?'}",
              handoff.replace("\n", " ")[-80:] if handoff else "<no reply>")

    # -- can this machine ever accept an ssh connection (BUILD-NOTES #118) ---
    check(img.get("ssh.keygen.unit") == "present",
          "the image carries OS/7's ssh host key unit",
          img.get("ssh.keygen.unit", "<no reply>"))
    check(img.get("ssh.keygen.wanted") == "enabled",
          "and ssh.service and ssh.socket both want it, so it will actually run",
          img.get("ssh.keygen.wanted", "<no reply>"))
    before = img.get("ssh.keygen.before", "")
    check("ssh.socket" not in before,
          "and it does not order itself before ssh.socket (that cycle deletes "
          "the socket, #120)", before)
    # ZERO IS THE PASS. Host keys baked into an image would be the same keys on
    # every machine installed from it -- a far worse defect than the one #118
    # is about. The unit above is what makes them per-machine, on first boot.
    check(img.get("ssh.hostkeys", "").strip() == "0",
          "and the image itself ships no host keys, so every machine gets its own",
          img.get("ssh.hostkeys", "<no reply>"))

    # -- what anyone may write to (BUILD-NOTES #117) -------------------------
    ww = [ln for ln in img.get("perms.worldwritable", "").splitlines() if ln.strip()]
    check(not ww, "nothing in the image is world-writable",
          f"{len(ww)}: " + ", ".join(ln.split()[-1] for ln in ww[:6]) if ww else "")
    if ww and len(ww) > 6:
        for ln in ww:
            print(f"              {ln}")

    want = includes_modes(arch)
    # TWO FILES ARE DELIBERATELY NOT GIT'S MODE, and naming them here is cheaper
    # than pretending they are. Hook 0075 chmods OS/7's motd banners
    # to 0755 because run-parts only runs what is executable — and it verifies
    # the chmod afterwards, refusing the build if the file is still not
    # executable. Two checks above already assert that it IS executable in the
    # shipped image, so dropping it here loses nothing.
    for banner in ("00-os7-header", "40-os7-storage"):
        want.pop(f"etc/update-motd.d/{banner}", None)
    # THREE FIELDS, AND THE KIND IS ONE WORD ON PURPOSE. The first version
    # emitted `stat -c %a:%F`, whose %F is "symbolic link" -- two words -- so
    # splitting mode from path put "link" at the front of every path and the
    # lookup matched nothing. Every file then read MISSING, which is a report
    # that the IMAGE is broken produced entirely inside this check.
    got = {}
    for ln in img.get("perms.includes", "").splitlines():
        parts = ln.split(None, 2)
        if len(parts) == 3:
            got[parts[2]] = (parts[0], parts[1])
    # A SYMLINK HAS NO MODE OF ITS OWN. GNU stat does not dereference by
    # default, so a link reads `777:symbolic link` -- and /etc/default/console-setup
    # IS one in the shipped image (a hook replaces the regular file git tracks
    # with a link to /usr/share/os7/console-setup). Reporting that as a
    # permission defect would be this check failing the thing it checks for.
    wrong = []
    for p, m in sorted(want.items()):
        mode, kind = got.get(p, ("MISSING", "file"))
        # A symlink has no mode of its own -- GNU stat does not dereference by
        # default, so it always reads 777 -- and /etc/default/console-setup IS
        # one in the shipped image, where a hook replaces the regular file git
        # tracks with a link to /usr/share/os7/console-setup.
        if kind == "symlink":
            continue
        if mode != m:
            wrong.append(f"{p} is {mode}, git says {m}")
    check(bool(want) and not wrong,
          f"the {len(want)} authored includes.chroot files carry git's modes",
          "; ".join(wrong[:4]) if wrong else "")

    # -- the medium --------------------------------------------------------
    check(img.get("volume", "") == f"OS7-{version}-{arch}",
          "the ISO volume carries the version", img.get("volume", ""))

    secureboot_checks(img, arch, check)

    print()
    if bad:
        print(f"{bad} problem(s) with the image.")
        sys.exit(1)
    print(f"The image is OS/7 {version} ({rel.get('channel')}), {arch}, "
          f"built {rel.get('built')}")
    print(f"from archive snapshot {snapshot}, and every source in it says so.")


if __name__ == "__main__":
    main()
