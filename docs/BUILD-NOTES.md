# OS/7 build notes — harvested findings

Findings carried over from an earlier OS/7 build session (**2026-06-24**) whose
repository history was deliberately replaced by the current scaffold. That
session got as far as a **structurally bootable arm64 ISO** (~2.3 GB) before the
project was re-architected (see below).

Everything here was discovered by hitting the failure, not by reading
documentation. Each item says what breaks if you undo it. Nothing here has been
re-validated against the current scaffold.

## Claiming a number

The entries below are numbered and the numbers are referenced from CLAUDE.md,
README, SETUP-PLAN, session documents, source comments and harnesses. **Two
entries with the same number stop the list from being a list**, and on
2026-08-25 that nearly happened twice in one afternoon: several Claude Code
sessions were running at once, each picked "the next free number" independently,
and two of them picked the same one.

So: **claim the number here, in this table, in a commit, before you write the
entry.** A number that is spoken for but not yet written looks free otherwise,
and the next session takes it in good faith.

**And check against `origin/main`, not against your own tree.** The rule above
failed once on 2026-08-25 anyway: a claim existed for eight minutes in a branch
that had not been pushed, and the other session read the state it had, which was
correct and out of date. `git fetch` first — a commit nobody can see is the same
as a conversation.

**#97 through #107 are TAKEN**, written and committed on branch `update-train`
in a separate worktree as of 2026-08-28, and invisible from `main` until that
branch lands — which is exactly the case the rule above was written for. They
are, in order: the gpg-agent socket on Windows bind mounts; apt's strict Depends
resolving from candidates only; an amd64 installed machine silent on serial;
the install-time PCR 7 seal against shim; a worktree gitdir unreadable to WSL
git; MSYS path mangling eating `--device /dev/kvm`; noninteractive not answering
conffile prompts; `boot-efi.mount` racing `zfs-mount.service`; `saved_entry`
written before the point of no return; `KEY="value"` files without a trailing
newline; and `Restore-OS7`'s "previous" being ancestry rather than age.

**And this table cost a message to get right.** That session spells its headings
`## #97 — <title>` while everything above spells them `## 97. <title>`, so a
grep for `^## 97\.` found nothing and read as a gap. A claim you cannot see is
the same as no claim — which is this rule's whole point, arriving from a
direction it did not anticipate. **Grep for the number, not for the format.**

**#79 was claimed and unwritten for a few hours on 2026-08-26, and the mechanism
worked.** Four
source comments cited it before the entry existed; a second session read this
table, left it alone and took #80 instead. That is the first time this rule has
been exercised on purpose rather than after a collision — worth recording,
because the rule costs a commit and its value is invisible when it works.

**#112, #113 and #114 were claimed and are now written** (branch `admin-manual`,
2026-08-29). They are, in order: `Get-OS7BackupStatus` throwing on the two
ordinary machines that have nothing to compare; `Get-OS7Service` pinning
`Type = 'service'` so the unattended update TIMER is invisible to the cmdlet
surface; and a captured terminal slice replayed at a different geometry than the
guest believed it had.

**#115 and #116 were claimed and are now written** (the scheduled-task
feature, 2026-08-29): the enable-without-start trap — `systemctl enable` on a
timer arms the NEXT boot only, leaving a timer that is enabled, inactive, and
never firing, with nothing reporting it — and the timer-listing traps: a timer
that is neither enabled nor active is invisible to BOTH `list-timers --all`
AND `list-units --all`, and `list-timers`' JSON `left`/`passed` fields are not
the durations their names promise.

Everything below is written. Numbers above 116 are free.

*(#108 was claimed TWICE on 2026-08-28, and both claimants had already been
committed — the Active Directory line took it for the installer/cmdlet
parameter disagreement, and the update train's line took it for the missing
journal, neither able to see the other. The reservation above works only
between sessions that read this table; these two never shared a branch. `main`
had it first, so the journal note is #109 here and every reference to it was
rewritten with it. The earlier collisions cost a renumbering commit each; this
one cost a merge resolution, which is the cheaper end of the same bill.)*

*(That line said 61 until 2026-08-26 and had been wrong since #62 landed. It
then said 81 until 2026-08-28 and had been wrong since #82 — twelve entries
during which the file's own index of itself was stale. Twice is a pattern: it
is the one line in this file nothing checks, and it is exactly the line a
session reads in good faith before claiming a number. Update it in the same
commit as the entry.)*

## What was kept, and what was dropped

**Kept** — carried into this repo:

| File | Why |
|---|---|
| `build/build.sh` | The two staging fixes below (3, 6) are required for any build to work on macOS. |
| `build/lib/efi-remaster.sh` | GRUB/EFI work; the only reason an OS/7 ISO boots at all. Harvested verbatim for arm64, generalised to both architectures on 2026-08-25 (#48). |
| `scripts/run-vm.sh` | QEMU + HVF runner for Apple Silicon, incl. the UEFI vars/pflash handling. Verbatim. |
| Fixes 1–8 below | Applied inline to `Dockerfile`, `Makefile`, `build/config/auto/config`. |

**Dropped** — deliberately not carried over:

- The **Subiquity autoinstall** path (`installer/autoinstall/user-data`,
  `installer/os7-install.sh`). The current README locks the installer to
  **Calamares**. Little was lost: that session's own handoff recorded the
  live→installer→ZFS-root integration as *not started*, so only a draft profile
  and one script went.
- Package lists, hooks and `includes.chroot` content. These encoded the older
  design (one image, GUI/headless as a **runtime** toggle). The current README
  makes GUI vs. headless an **installer-time** choice, so they need re-authoring
  rather than porting. Their transferable gotchas are recorded as 9–11 below.

## The fixes

### 1. Arch-matched build container — `Dockerfile`
GRUB bootloader binaries are architecture-specific and not cross-available from
one archive: amd64 has `grub-pc-bin` + `grub-efi-amd64-bin`, arm64 has
`grub-efi-arm64-bin`. Installing both in a single image **can never resolve**.
Key the install on `TARGETARCH`.

### 2. `zstd` / `xz-utils` / `lz4` — `Dockerfile`
`unmkinitramfs` needs them to decompress Ubuntu's zstd-compressed initrd during
`lb_binary_disk`. Without them the binary stage fails.

### 3. Never build on the bind mount — `build/build.sh`
**The most important one on macOS.** Docker Desktop shares the repo over
VirtioFS, and a Linux root filesystem cannot be faithfully extracted onto it —
device nodes, ownership and hardlinks don't survive. debootstrap fails with
`tar failed` / a missing `/usr/bin/env`. Stage into a container-local directory
(`/os7-build`, on the container's own overlayfs) and copy only the finished ISO
back to the mount.

### 4. `--debian-installer false`, not `none` — `auto/config`
This live-build rejects `none` with `flavour none not supported`. `false` is the
value that disables it.

### 5. `casper` + `boot=casper` — `auto/config` and the base package list
Ubuntu-mode live-build expects the casper initramfs at
`binary/casper/initrd.img`. Without the `casper` package in the base list **and**
`--bootappend-live "boot=casper ..."`, `lb_binary_disk` fails.

### 6. Assemble the standard live-build tree — `build/build.sh`
live-build reads, relative to the build root:

```
auto/config
config/package-lists/   config/hooks/   config/includes.chroot/
```

This repo authors them under `build/config/` (per README "Repository layout"),
so staging must re-map them. Get it wrong and live-build **silently ignores all
of them**: the build succeeds and hands you a bare Ubuntu image with no OS/7
content. There is no warning — check the ISO, not the exit code.

### 7. live-build emits no arm64 bootloader — `build/lib/efi-remaster.sh` (arm64-only when this was written; see #48)
`lb_binary_grub2` is gated to `amd64 i386`. On arm64 live-build produces a
complete live filesystem inside an **unbootable** ISO: no `/EFI`, empty
El-Torito catalog. The remaster script builds `BOOTAA64.EFI` via
`grub-mkstandalone`, makes a FAT ESP image, and rebuilds the ISO with an EFI
El-Torito entry plus an appended `0xef` partition for USB. amd64 needs none of
this — live-build's grub/isolinux steps already produce a bootable ISO there.

### 8. No `-it` on batch targets — `Makefile`
Breaks CI with `the input device is not a TTY`. Keep it on the `shell-*` targets
only.

## Gotchas from the dropped content (still true)

### 9. Package lists don't support trailing inline comments
Every token on a non-comment line is passed to apt as a package name. Comments
must be on their own line.

### 10. Microsoft packages must be installed from a hook, not a package list
The package-list pass runs **before** any hook, i.e. before the hook that adds
the Microsoft APT repo exists. `powershell`, `code`, `edge` etc. have to be
installed in the hook itself.

### 11. There may be no Microsoft APT repo for `resolute` yet
The prior session pointed at `ubuntu/24.04/prod noble`. Packages built for noble
may hit dependency mismatches on resolute. Re-check whether Microsoft publishes
a 26.04 path before assuming this works.

## Still-open items inherited from that session

- **amd64 has never been built end-to-end.** Only arm64 reached an ISO, and
  local amd64 on Apple Silicon is emulated and slow. Native CI is the place to
  confirm it.
- **The arm64 ISO was never actually booted** — verified structurally (EFI
  El-Torito entry, `BOOTAA64.EFI`, `0xef` partition, `grub.cfg`) but not run.
- **No build cache.** `build.sh` wipes the work directory every run, so each
  build re-bootstraps and re-downloads. Fine for CI; for local iteration,
  consider persisting live-build's bootstrap/cache in a Docker volume.
- **dash-to-panel / ArcMenu are not in the resolute archive.** GNOME Shell 50
  was too new for packaged builds of either. The README's "familiar feel" goal
  needs them vendored in-repo or pulled from extensions.gnome.org at build time.

---

# Build status — 2026-08-22

First end-to-end build attempt against this scaffold.

| Target | Result |
|---|---|
| `lb config` | **Passes.** live-build `3.0~a57-1`; `ubuntu:26.04` ships a `resolute` debootstrap script, so the newer build base works. |
| `make build-arm64` | **Produces a bootable ISO** — `out/os7-arm64.iso`, 1.4 GB. |
| arm64 ISO boots? | **Yes.** UEFI → `BOOTAA64.EFI` → GRUB 2.14 → kernel → casper → systemd → `serial-getty`. Verified in QEMU/HVF. |
| `make build-amd64` | **Blocked locally** on Apple Silicon. See below. |

This closes the prior session's open item 3 ("arm64 UEFI boot — real test pending"): the remaster script's output does boot, not merely validate structurally. The ISO carries an El Torito UEFI entry pointing at `/boot/grub/efiboot.img` plus an `0xef` MBR partition for USB.

Two incidental findings:

- **`casper` came in on its own.** Harvested fix 5 warned it must be in the base package list. With `--mode ubuntu` live-build pulls it in by default, so the missing package list was not fatal here. The `--bootappend-live "boot=casper ..."` half is still required.
- **`casper-md5check.service` fails on the arm64 ISO.** Expected: the remaster rebuilds the ISO *after* live-build generates the checksums, so they no longer match. Harmless, but it is a visible red `[FAILED]` at boot — regenerate the checksums inside the remaster step before shipping anything to users.

## What the arm64 ISO actually contains

348 packages — a bare Ubuntu 26.04 live system, exactly as the stub `auto/config`
predicts. Confirmed absent: `zfsutils-linux`, `zfs-initramfs`, `powershell`,
`dotnet-sdk`, `authd`, `authd-msentraid`, `calamares`, `gnome-shell`,
`microsoft-edge-stable`.

So the build *pipeline* works end to end; only the OS/7 *content* is missing.
That content is the next unit of work, and it needs the installer-time
GUI/headless split designed first.

## 12. amd64 cannot be built on Apple Silicon (host limitation, not a config bug)

`make build-amd64` fails at the first debootstrap extraction:

```
I: Extracting base-files...
E: Tried to extract package, but tar failed. Exit...
```

This looks like harvested fix 3 (the VirtioFS problem) but **is not**. The real
error, in a *container-local* path:

```
tar: ./etc/os-release: Cannot open: Function not implemented
tar: ./usr/share/common-licenses/GPL: Cannot create symlink to 'GPL-3': Function not implemented
```

`Function not implemented` is `ENOSYS`. Isolated with four tests:

| Test — identical command and image definition | Result |
|---|---|
| Extract in native **arm64** container | exit 0 |
| Extract in emulated **amd64** container | exit 2, `ENOSYS` |
| `mkdir -p` / `touch` / `ln -s` in emulated amd64 | all fine |
| Python `tarfile` on the same archive, emulated amd64 | fine |

The filesystem and ordinary syscalls work. **GNU tar 1.35's** extraction path
(almost certainly `openat2`) is what Docker Desktop's x86-on-ARM emulation does
not implement — GNU tar fails even on an archive it just created itself.

**Do not work around this by replacing `tar`.** A Python or busybox extractor
mishandles ownership, device nodes and xattrs, which is precisely what a root
filesystem depends on; the result is a subtly broken ISO instead of an honest
failure.

**Re-tested on Docker 29.7.2 (2026-08-23): still broken, identical error.** Do
not expect a Docker update to fix it.

### How to actually build amd64

| Host | What to do |
|---|---|
| **x86_64** — Intel/AMD Mac, x64 Windows, x86_64 Linux | `make build-amd64`. Native, fast, nothing special needed. |
| **arm64** — Apple Silicon | `make build-amd64-vm`. Full QEMU x86 VM. |

`make build-amd64` now refuses early on a non-x86_64 host rather than spending a
Docker build to reach a known failure. Override with
`OS7_FORCE_EMULATED_AMD64=1` if you want to re-test the emulation.

**Why the VM works when Docker does not:** QEMU emulates a whole x86 machine
running a real x86 kernel, so no syscall translation happens and the gap does
not exist. Proven locally — the Session 0 amd64 VM installed ZFS packages fine,
which is exactly the dpkg/tar path that fails under Docker.

The cost is speed: there is no hardware acceleration for x86 on an ARM host, so
it runs under TCG and takes **hours**. It is a correctness escape hatch, not a
development loop — iterate on arm64, which is native and fast.

`scripts/build-amd64-vm.sh` handles it: downloads and checksum-verifies the
Ubuntu 26.04 amd64 cloud image, seeds it via cloud-init with the same packages
the Dockerfile installs, copies the repo in over SSH, runs `build/build.sh
amd64`, and copies `out/os7-amd64.iso` back. `make build-amd64-vm-reset` throws
the VM away.

**Also worth trying, one minute:** Docker Desktop → Settings → General → "Use
Rosetta for x86_64/amd64 emulation on Apple Silicon". No key for it exists in
`settings-store.json`, so it is at the default; flipping it selects a different
emulator that may implement the missing syscall. If that ever works, plain
`make build-amd64` becomes viable on Apple Silicon again.

## 13. Hooks live at `config/hooks/*.chroot` — FLAT, not `config/hooks/normal/`

**A silent failure, and the most expensive kind: the build succeeds anyway.**

live-build `3.0~a57-1` globs local hooks at:

```
config/hooks/*.chroot          # lb_chroot_hooks, line ~87
```

The older Debian live-build layout — `config/hooks/normal/` — does **not**
match. When nothing matches, live-build prints `Begin executing hooks...`, runs
nothing, and exits 0. `lb_chroot_hooks` and `lb_chroot_hacks` land on the same
timestamp; that one-second gap is the only visible symptom.

Cost when this bit on 2026-08-22: a full arm64 build produced a 1.7 GB ISO that
looked fine. Package lists had worked (ZFS, `authd`, `dotnet-sdk-10.0`, `casper`
all present across 523 packages), so the image was plausible. But **every hook
had been skipped** — no PowerShell, no Microsoft repos, no Azure tooling, and no
OS7 module verification. Proven by `azcmagent` and `azure-cli` being absent from
`casper/filesystem.manifest`: those come only from hook 0040.

Note this very likely bit the June-2026 session too — that tree also used
`config/hooks/normal/`. Its handoff describes hook behaviour (repo setup, `GAP:`
logging) that probably never actually executed. Treat any claim about hook
effects from that session as unverified.

`build.sh` now hard-fails if hooks are authored but none land at
`config/hooks/*.chroot`. Do not remove that guard: live-build will not warn you.

**Verification habit this argues for:** never conclude a hook worked because the
build exited 0. Check for its *effect* — a package it installs, a file it
writes — in the produced image.

## 14. PowerShell module discovery is broken inside `chroot(2)`

**Build-time only. Not an OS/7 defect — do not "fix" it in the image.**

Under `chroot`, PowerShell mangles every `PSModulePath` entry, dropping the
character at **index 1**:

```
/root/.local/share/powershell/Modules  ->  /oot/.local/share/powershell/Modules
/usr/local/share/powershell/Modules    ->  /sr/local/share/powershell/Modules
/opt/microsoft/powershell/7/Modules    ->  /pt/microsoft/powershell/7/Modules
```

It therefore finds nothing and reports *"no valid module file was found in any
module directory"*. `$env:PSModulePath` itself reads back **correctly** — only
discovery mangles it.

Proven, not inferred: creating the mangled path
`/pt/microsoft/powershell/7/Modules` as a symlink to the real one made
`Get-Module -ListAvailable` return all 10 modules and `Write-Host` work
immediately.

The trigger is `chroot(2)` itself. Same binary, same filesystem: works
unchrooted, fails chrooted, regardless of environment or working directory.
Since live-build runs **every** hook inside a chroot, no hook can test anything
that needs module discovery.

Verified on Docker Desktop / macOS arm64. Not yet re-checked on a native Linux
builder.

**Confirmed non-chrooted, against the shipped image (2026-08-23).** Running the
ISO's *own* pwsh from the mounted squashfs, outside any chroot:

```
PSHOME        = /mnt/sq/opt/microsoft/powershell/7
ListAvailable = 10
Write-Host    : OK (Utility loaded by NAME)
Import-Module OS7 by NAME: OK
OS7 exports   = Restore-OS7, Set-OS7Mode, Update-OS7
Update-OS7 throws as designed: NotImplementedException
```

The booted ISO independently agrees: it reaches a working `PS /home/ubuntu>`
prompt with PSReadLine (itself an on-disk module) active. The image is correct;
only chroot is affected.

Note on method: driving the boot over QEMU's serial console proved unreliable -
bytes sent faster than the console consumes arrive corrupted, and PSReadLine's
rendering makes capture worse. Mounting the squashfs and running the image's own
binaries is faster and gives clean, quotable output. Prefer it.

### What this means for hooks

Test what *works* in a chroot, and say plainly what doesn't:

| Works in chroot | Does NOT work in chroot |
|---|---|
| `Import-Module <full path>` | `Import-Module <name>` |
| `Get-Command -Module X` | `Get-Module -ListAvailable` |
| Compiled-in Core cmdlets | Anything from an on-disk module (`Write-Host`, `Join-Path`, `New-Object`, …) |

Hooks 0020 and 0060 hard-fail on the left column and only *note* the right one.

### The trap that cost the most time

**`pwsh --version` is not a health check.** The version banner,
`Import-Module` by path and `Get-Command` are compiled into the binary, so they
succeed while the entire on-disk module tree is unusable. The failure surfaces
much later as a confusing `The term 'Write-Host' is not recognized`.

### The rule this argues for

**A diagnostic must not depend on the subsystem it is diagnosing.**

Three separate diagnostics here were confounded by exactly that, each sending
the investigation somewhere wrong:

1. reported through `Write-Host` — from `Microsoft.PowerShell.Utility`
2. built a path with `Join-Path` — from `Microsoft.PowerShell.Management`
3. printed file sizes with `New-Object` — `Utility` again

(2) and (3) produced a confident but **false** "the directory is empty" reading,
which sent the hunt after a filesystem/extraction bug that never existed. The
directory always had its file; the *printing* was what failed.

Filesystem facts now come from `bash` (`ls`, `find`). PowerShell facts use pure
.NET (`[Console]::WriteLine`, `[System.IO.*]`) only.

### Ruled out — don't re-test these

`dotnet-sdk-10.0`; `--privileged`; globalization / ICU invariant mode; the
module analysis cache; working directory; incomplete tar extraction (the tree is
byte-identical to a healthy install: 580 files, 10 modules).

**`/dev/urandom` is a real and separate hazard**, though it was not this bug:
without it .NET's `Guid.NewGuid()` throws `CryptographicException` and
PowerShell dies at startup. live-build's chroot has a working `/dev/urandom`,
but hook 0020 keeps a cheap guard because the failure mode is so obscure.

---

## 15. A ZFS root needs `boot=zfs`, and nothing puts it there for you

Found while writing spike S3 ([SESSION-S3-ZFS-LUKS.md](SESSION-S3-ZFS-LUKS.md)).
An installed system whose command line says only
`root=ZFS=rpool/ROOT/<be>` **will not boot** — it drops to an initramfs prompt.
Three separate pieces have to agree, and none of them supplies the missing one:

| Piece | What it does |
|---|---|
| `initramfs-tools` `/init` | Defaults to `BOOT=local`. Sets `BOOT` only from a `boot=` on the command line (plus one NFS special case). |
| `scripts/local` | Has **no ZFS handling at all** — `grep -i zfs` finds nothing. |
| `scripts/zfs` | Is the ZFS root logic. Its own header: *"Enable this by passing `boot=zfs` on the kernel command line."* |
| `grub.d/10_linux_zfs` | Emits `root=ZFS="<dataset>" ro` plus `$GRUB_CMDLINE_LINUX`. Does **not** emit `boot=zfs`. |

So it must come from `GRUB_CMDLINE_LINUX` in `/etc/default/grub`.

Two consequences worth carrying forward:

* **It also fixes the LUKS ordering** the handoff flagged as a risk.
  `/scripts/zfs`'s `pre_mountroot()` runs `/scripts/local-top` before importing
  anything, and `local-top/cryptroot` is what prompts for the passphrase — so
  the unlock always precedes the import. No sequencing work needed.
* **Do not also pin `root=ZFS=` there.** `10_linux_zfs` emits one per boot
  environment; anything appended via `GRUB_CMDLINE_LINUX` lands after it and
  wins, so every entry in the menu boots the same dataset. It boots fine, which
  is what makes it dangerous.

## 16. Driving a serial console: Enter is CR, and silence kills PowerShell

HANDOFF §5 says not to drive a boot over QEMU's serial console. That is right
about *typing*, and `installer/spikes/run-s3.py` shows what it takes to do it
anyway — reading freely, typing one character at a time, re-sending a step whose
acknowledgement never arrives.

**Enter is `\r`, not `\n`.** The console lands in PowerShell (hook 0050) and
PSReadLine reads raw *keys*: LF is not the Enter key. Commands sent with `\n`
accumulated into a single line that was never submitted — **while the echo of
them still matched what the harness was waiting for.** The run reported success
for a command that never ran. Two rules fall out:

* send `\r`; a getty in canonical mode accepts it too, so it is right everywhere;
* never expect a marker the typed command itself contains — split it
  (`echo OS7-"READY"`) so the echo cannot be mistaken for the output.

**And the same trap applies to what you do with the text afterwards**, which is
where it keeps coming back. A helper that returns everything the console showed
returns the shell's echo of the question along with the answer, so *any* test
against that text can be answered by the question:

* `command -v X || echo MISSING` → `"MISSING" in out` is **always true**;
* `modprobe … && echo LOADED` → `"LOADED" not in out` is **always false** — a
  green line that means nothing, which is the worse of the two;
* `test -e X && echo PRESENT || echo ABSENT` types **both** words;
* "the first integer in the text" finds the harness's own `OK<n>` marker. On
  2026-08-25 that reported 8, 10 and 11 for counts whose real values were 15, 2
  and 0, and called a leak in a file that had none.

Five instances in one file. The fix is the same shape as the rule above — let the
**shell** build what you match on: `printf 'N=%s\n' $(…)` types `N=%s`, which has
no digits in it, so a search for `N=` followed by digits cannot match the echo.
`installer/testing/run-phase3b-network.py`'s `ask_number()` is that.

**Unanswered terminal queries kill the session.** With nothing on the far end of
the line, PSReadLine's startup DSR/OSC probes go unanswered and pwsh exits
within a second of printing its prompt; agetty respawns a fresh `login:`.
Answering DSR, DA and OSC 10/11 keeps it alive. **This is a product finding, not
just a test-rig one** — OS/7 ships PowerShell as its interactive shell, and
`installer/SETUP-PLAN.md` §7 wants `os7-setup --serial` on `ttyAMA0`.

**Answer the size probe honestly.** A program measures the terminal by parking
the cursor at 32766;32766 and asking where it landed. Replying `ESC[24;1R` says
"one column wide" and casper's `apt` step then hangs forever. Reply
`ESC[24;80R`, and arm the responder only once the login prompt appears so a
wrong answer can never wedge the boot itself.

## 17. `chpasswd` cannot set a password inside a chroot on this image

```
chpasswd: (user os7) pam_chauthtok() failed, error:
Failed preliminary check by password service
```

`common-password` runs `pam_authd_exec.so`, and authd's helper cannot work in a
chroot. **Anything that sets a password through PAM fails there.** `passwd -d`
and writing the crypt hash directly both bypass PAM and work.

Related, and easy to miss: **the squashfs contains no users at all.** casper
creates the live `ubuntu` account at boot, in the overlay, so none of it
survives into an install. An installer that forgets to create one produces a
system that boots perfectly to a login prompt nobody can get past.

## 18. `mount --make-private --rbind` is not enough for an installer chroot

`zpool export` after an install fails with

```
cannot export 'rpool': pool is busy
```

while **nothing is mounted under the target**, no process has a cwd or root
inside it, and `zpool export -f` fails identically.

`--make-private` makes the *new* mount private **after the fact**. By then the
`--rbind` of `/dev`, `/proc` and `/sys` has already propagated to every peer of
the live system's shared root, including mount namespaces owned by systemd
services. Unmounting in your namespace leaves live copies in theirs, and those
hold the pool; `-f` cannot force what your namespace can no longer see.

Do the bind mounts and the `chroot` inside
`unshare --mount --propagation private` instead. Nothing propagates out, and
every mount vanishes when the namespace exits — no teardown to get wrong. See
`installer/spikes/s3-zfs-luks.sh` step 8.

## 19. `systemd-cryptenroll` alone does nothing at boot on this image

Found in spike S4 ([SESSION-S4-SECUREBOOT-TPM.md](SESSION-S4-SECUREBOOT-TPM.md)).
`systemd-cryptenroll --tpm2-device=auto` succeeds and writes a valid LUKS2
token — and the next boot asks for the passphrase exactly as before, with no
error to explain why. Two independent reasons, either of which is sufficient:

* the stock `cryptsetup-initramfs` hook copies `cryptsetup`, `dmsetup`,
  `askpass` and `sed`, and **no token handler** — `grep -i tpm2` over the hook
  and its boot script returns nothing at all;
* `local-top/cryptroot` feeds a passphrase to `cryptsetup open` on stdin, and
  supplying key material is what makes cryptsetup skip token activation.

Closing it takes two pieces, both in `installer/spikes/s4-tpm-enroll.sh`:
a hook that carries `libcryptsetup-token-systemd-tpm2.so`, and a `local-top`
script that runs **before** `cryptroot` and calls
`cryptsetup open --token-only`. `--token-only` never falls back to a passphrase
itself, so a machine with no TPM lands in cryptroot's normal prompt — the
recovery path is a property of the flag, not an afterthought.

The name matters: `initramfs-tools` orders `local-top` with
`get_prereq_pairs | tsort`, which for scripts with no prereqs falls back to the
directory glob. `00os7tpm2` is what puts it ahead of `cryptroot` — and the
generated `ORDER` is worth checking rather than trusting, because `tsort` is not
pure alphabetical once any prereqs exist.

## 20. `copy_exec` cannot see a dlopen — systemd's TPM stack is dlopened

The same spike, and the trap most likely to recur. `copy_exec` resolves ELF
`NEEDED`, which is not how systemd loads optional features:

```
$ objdump -p libcryptsetup-token-systemd-tpm2.so | grep NEEDED
  NEEDED   libsystemd-shared-259.so
  NEEDED   libcryptsetup.so.12
  NEEDED   libc.so.6
```

`libsystemd-shared` does not link the TPM stack either. It dlopens it, and
advertises exactly that in its own metadata:

```
[{"feature":"tpm","description":"Support for TPM","priority":"suggested",
  "soname":["libtss2-esys.so.0"]}]
```

Result: an initramfs containing the token handler and **no libtss2 at all**,
which fails at boot with nothing useful on the console. Any hook putting
systemd functionality in an initramfs has to name the dlopened libraries:
`libtss2-esys.so.0`, `libtss2-mu.so.0`, `libtss2-rc.so.0`, and
`libtss2-tcti-device.so.0` one level further down (systemd builds the string
`device:/dev/tpmrm0` and dlopens the TCTI backend itself — it never calls
`Tss2_TctiLdr_*`, so `libtss2-tctildr` is **not** on this path).

## 21. Homebrew's QEMU has no Secure-Boot firmware for aarch64

`$(brew --prefix qemu)/share/qemu/` has `edk2-i386-secure-code.fd` and
`edk2-x86_64-secure-code.fd` — and for aarch64 only `edk2-aarch64-code.fd`, with
no secure variant and no vars template at all (`scripts/run-vm.sh` and
`run-s3.py` fall back to `edk2-arm-vars.fd`).

Ubuntu's `qemu-efi-aarch64` package has what is needed:
`AAVMF_CODE.secboot.fd` plus `AAVMF_VARS.ms.fd` with the Microsoft KEK/db
pre-enrolled. `installer/spikes/run-s4.py` pulls it out of the `ubuntu:26.04`
container into `.vm/firmware/` on first use.

Two things to know before using it:

* **It is slow.** AAVMF drives a 238-column serial console, and GRUB's
  30-second `recordfail` countdown takes 10–15 minutes of wall time to render
  over it. That is per boot.
* **arm64 has no SMM**, so the Secure Boot variable store is not tamper-proof
  the way it is on x86. Signature enforcement is real; the threat model is
  weaker. A platform property, not a configuration mistake.

## 22. `LibraryImport` only marshals blittable types — `termios` needs a `fixed` buffer

Found in spike S2 ([SESSION-S2-NATIVEAOT.md](SESSION-S2-NATIVEAOT.md)), and it
lands squarely on `Native/Termios.cs` in SETUP-PLAN §6.5.

`struct termios` carries `cc_t c_cc[NCCS]`. Declared the obvious way —

```csharp
[MarshalAs(UnmanagedType.ByValArray, SizeConst = 32)]
public byte[] Cc;
```

— the build fails:

```
SYSLIB1051: The type 'Termios' is not supported by source-generated P/Invokes.
SYSLIB1062: LibraryImportAttribute requires unsafe code.
```

The `LibraryImport` source generator handles blittable types only. Use a
`fixed byte Cc[32]` inside an `unsafe struct`, and set
`<AllowUnsafeBlocks>true</AllowUnsafeBlocks>`.

The older `[DllImport]` accepts the array form — and gives up the generated,
AOT-friendly marshalling that is the entire reason to prefer `LibraryImport`.
Take the fixed buffer.

(The layout is the same on both target arches: four 4-byte flag words, `c_line`,
32 control chars, two 4-byte speeds — 60 bytes.)

## 23. amd64 .NET builds work under emulation, even though amd64 ISO builds do not

#12 says Docker's amd64 emulation on Apple Silicon cannot unpack a Debian
rootfs, so `make build-amd64` is unavailable here. It is easy to generalise that
into "nothing amd64 can be built on this machine". **That is wrong.**

Spike S2 published a working `linux-x64` NativeAOT binary in `os7-build:amd64`
on an Apple Silicon Mac, with zero warnings. The `ENOSYS` in #12 is specific to
what GNU tar does during debootstrap; ordinary compilation is unaffected.

Consequence: `os7-setup` can be built and iterated for **both** architectures
locally, long before an amd64 ISO exists. Phase 1 is not blocked by #12.

## 24. `otf2bdf` exits non-zero on Fixedsys Excelsior while producing a correct BDF

Found in spike S1 ([SESSION-S1-LOOK.md](SESSION-S1-LOOK.md)) while building the
console font (SETUP-PLAN §2.5).

```
otf2bdf -p 16 -r 72 -n -o out.bdf FSEX302.ttf   ; echo $?
8
```

The BDF is **complete and correct**: 6 192 glyphs declared, 6 192 written, the
file ends with `ENDFONT`, and the glyphs the UI draws are byte-for-byte what the
outlines say they should be. Exit 8 comes back at every point size tried — 8,
12, 15, 16, 17, 24, 32 — and the same command on Liberation fonts returns 0. Not
root-caused; the failure is specific to this font, not to the size or the flags.

`set -e` in a build script turns that into a build that stops for no reason.
Suppressing it and moving on turns it into a build that never notices a real
truncation. `build/lib/build-console-font.sh` does neither: it ignores the status
and asserts the artefact — declared `CHARS` equals the blocks actually written,
the file is terminated, and `psf.py verify` then requires every glyph the UI
draws to be present and non-blank.

The rule this is an instance of is already in this file: **a diagnostic must be
checked against the thing it claims to check.** An exit code is a diagnostic.

## 25. `setvtrgb.service` silently replaces the console palette set on the kernel command line

Found in spike S1. This is the one that would have cost a Phase 1 session.

SETUP-PLAN §2.1 sets the OS/7 palette with `vt.default_red/grn/blu` on the
Install entry — "from the first kernel frame". Ubuntu ships `setvtrgb.service`
**enabled** in `sysinit.target.wants`:

```
ExecStart=/sbin/setvtrgb /etc/vtrgb          # -> /etc/console-setup/vtrgb
```

It runs at ~11.8 s. `fbcon: Taking over console` happens at ~14.0 s. So the
command-line palette is replaced **before anything is ever displayed with it** —
there is no window in which it is visible, and no error anywhere.

What it looks like when you hit it: the screen comes up in colours that are
obviously *a* palette rather than the default VGA one, so the natural conclusion
is "the parameters are wrong" and the natural next step is to fiddle with them.
`/sys/module/vt/parameters/default_red` shows the replaced values, not the
command line's, which makes it look as though the kernel never took them.

The fix is a file, not a parameter: ship OS/7's palette as `/etc/vtrgb`. It is
also the better mechanism — one file serves Setup and the installed console
(SETUP-PLAN D6), and `setvtrgb` accepts a legible hex form:

```
#000000
#AA0000
...       16 lines of #RRGGBB
```

To see what the kernel parameters alone do, boot with
`systemd.mask=setvtrgb.service`.

**Related, same session:** `vt.color=0x4f` is accepted, reads back correctly from
`/sys/module/vt/parameters/color`, and has no observable effect on the default
attribute — four different values all produced palette index 1. Do not rely on
it; paint every cell explicitly.

**Also related:** on a truecolor framebuffer, changing the palette does **not**
retint pixels already drawn — each cell was resolved to RGB when it was written.
A palette switch is a palette switch *and* a full repaint.

## 26. `bdf2psf`'s stock equivalences collapse the double-line box onto the single-line one

Found in spike S1.

`bdf2psf` takes an equivalents file listing codepoints that may share one PSF
position. `/usr/share/bdf2psf/standard.equivalents` states its own rule: *when
the source font supports several symbols from a class, the last supported symbol
is used.* Line 217 is

```
U+2550 U+254D U+254C ... U+2501 U+2500
```

so `U+2550 ═` is given the glyph of `U+2500 ─`. Built that way,
`╔═╦═╗╠╬╣╚╩╝║` renders **byte-identical** to `┌─┬─┐├┼┤└┴┘│`.

The file exists for fonts that lack the rarer glyph and can only approximate it.
Fixedsys Excelsior has the real ones — `U+2550` is `FF 00 FF`, two rules — so
applying it is pure loss.

**No coverage check can see this.** The codepoint *is* mapped, to the wrong
picture, so every count comes back 128/128. The only guard is not creating the
problem: `build/lib/psf.py` drops any equivalence class touching a codepoint OS/7
requires, and `psf.py verify` asserts nine pairs of shapes that must stay
distinct.

## 27. Fixedsys Excelsior draws 15 pixels of ink in a 16-pixel cell

Found in spike S1. Read out of `FSEX302.ttf` in font units (`unitsPerEm` 160,
so 10 units = 1 pixel):

```
hhea      ascender 130, descender -30     ->  a 16 px line
U+2588 █  y -30 .. 120                    ->  15 px of ink
U+2580 ▀  y  40 .. 120    U+2584 ▄  y -30 .. 50
```

The em is 16 and the ink is 15, so **the top row of every cell is empty**. The
font is right about itself — Windows' Fixedsys is an 8×15 face — and wrong for a
console, where the cell *is* the character.

Left alone, every vertical box border comes out dashed with a one-pixel gap at
each cell boundary, and a progress bar never touches the top of its row. On the
pixel-doubled 16×32 it is a two-pixel gap.

`psf.py fillcell` closes it, only inside Box Drawing and Block Elements:

```
row1 == row2  ->  row0 := row1      a stroke or fill continuing upward
row1 == row3  ->  row0 := row2      a two-row shading pattern
otherwise     ->  leave it alone
```

Everything that must not grow is a no-op under that rule — `┌` and `▄` have an
empty row 1, so the first case copies empty onto empty — and letters are out of
range entirely, which matters: `Ä` has its diaeresis in row 1 and would otherwise
have gained a third row of dots.

**Also:** the font is not monospaced across its cmap. 4 230 glyphs advance 8 px,
1 575 advance more, 346 advance 0, so `otf2bdf` reports `SPACING "P"` with
`AVERAGE_WIDTH 77` and `bdf2psf` refuses the file: *"the width is not integer
number."* `psf.py fixedwidth` drops everything that is not exactly one cell wide.
That is not a workaround for the message — a 16-pixel glyph has nowhere to go in
an 8-pixel cell, and keeping it hands `bdf2psf` something to truncate.

## 28. `hdiutil makehybrid` keeps only ONE dot per filename

Found in spike S1, and it costs a boot cycle every time.

The spike harnesses build their payload volume with

```
hdiutil makehybrid -iso -joliet -default-volume-name OS7S1 -o payload.iso stage/
```

`os7-fixedsys-16x32.psf.gz` arrives in the guest as **`os7-fixedsys-16x32psf.gz`**.
The rest of the name survives; only the extra dot is dropped. `setfont` then says

```
setfont: ERROR ... Unable to find file: /mnt/fonts/os7-fixedsys-16x32.psf.gz
```

about a path that is right in every listing on the host.

Keep payload filenames to a single dot. `run-s1.py` decompresses the fonts onto
the volume for exactly this reason, and its `ready` step prints the directory
rather than only reporting "mounted" — the mangled name is visible there and
nowhere else.

## 29. .NET's `Console` input stream cannot be used for raw-mode key reading

Found in spike S1, and it lands on `Native/` in SETUP-PLAN §6.5.

With the terminal put into raw mode by `tcsetattr` and input read through

```csharp
using var stdin = Console.OpenStandardInput();
int b = stdin.ReadByte();
```

the reader returned **exactly one byte and then reported end of input**, on a tty
that was open and had keys arriving. .NET's console stream carries its own
terminal handling and applies termios settings of its own; a raw-mode reader
sitting on top of a layer that also wants to configure the terminal is not raw.

Read with `read(2)` through `LibraryImport` instead, and retry on `EINTR`.
§6.2 already puts key decoding on `DllImport("libc")` — this is the reason.

**And drain the queue before the first read.** Whatever was typed before the
screen appeared was not aimed at what is on it. S1 found a stray LF sitting in
the queue at start-up and spending itself on the first expected keypress, which
shifted every comparison after it by one. Drain with `VMIN=0`/`VTIME=0`, then set
`VMIN=1` and start.


## 30. On the Linux console, a bright foreground leaves BOLD set — and the next colour inherits it

Found in spike S1, on the one screen where it could be found: the progress bar.

`ESC[90m`–`ESC[97m` are not "colour 8-15". On the Linux console they are
**"colour n−90, AND bold"**, and the bold half is *sticky*. A later `ESC[36m`
sets colour 6, inherits the bold, and the console renders palette entry **6+8 =
14**:

```
asked for  #1289ff   palette entry 6    (up in blue)
got        #55ffff   palette entry 14   (bright cyan)
```

The renderer emitted `ESC[97m` for white body text — which is correct — and then
`ESC[36m` for the bar fill. Everything on screen looked right except the one
element that used a low-numbered colour as a **foreground**.

Emit the intensity explicitly on every colour change, never inherit it:

```
fg 8-15  ->  ESC[1;3<fg-8>m
fg 0-7   ->  ESC[22;3<fg>m
```

**Why no check caught it, and what does now.** The frame-level assertion asked
whether `#1289ff` appeared anywhere — it did, in the title stripe, on every
screen. The glyph comparison passed too, because it compares *shapes* and the
shape was a correct full block. The check that catches it looks at the bar's own
rectangle and requires every pixel in it to be the field colour or the brand
colour. Colour assertions have to be **regional**; "the right colour is present"
is not a statement about anything.

The progress bar is the only place in SETUP-PLAN §3.1 where the brand blue is a
foreground rather than a background, so this had exactly one place to show up.

## 31. fbcon DEFERS taking the console over, and completes it only when something writes

Found in Phase 1 ([SESSION-PHASE1-SETUP.md](SESSION-PHASE1-SETUP.md)), and it
cost several boots because the symptom points somewhere else entirely.

`os7-setup` starts from a systemd unit on tty1 and immediately loads its console
font. On a virtio-gpu machine:

```
[    0.000431] Console: colour dummy device 80x25
[    0.569495] fbcon: Deferring console take-over
[    0.570004] virtio-pci ... [drm] fb0: virtio_gpudrmfb frame buffer device
```

and then **nothing**. `fb0` exists, the DRM driver is loaded, and tty1 is still
the kernel's *dummy* device. On it:

```
setfont:          ERROR ... put_font_kdfontop: Unable to load such font with
                  such kernel version
showconsolefont:  ERROR ... get_font_kdfontop: ioctl(KDFONTOP): Function not
                  implemented
```

ENOSYS, because a dummy console implements no font operations. A palette applied
to it goes nowhere either.

**The takeover completes when output arrives on the console, not when time
passes.** Normally the getty's login prompt does it. A harness that waits by
probing with ioctls waits forever — the first version of the S1 `waitfb` step
polled for two minutes and the console never moved, *because polling is not
writing*.

Two fixes, and use both:

* **`fbcon=nodefer` on the kernel command line.** The framebuffer console then
  exists from the start and the race does not. This is on OS/7's Install entry
  and in the spike harnesses.
* **Notice and re-take.** A program that owns the console should re-apply its
  font and palette whenever the console is not what its font should have
  produced, with a backoff. Recovering from a race is worse than not having one,
  but it also covers a mode change and a serial client resizing.

**And `setfont` exiting 0 does not mean the font loaded.** During the same
window, `setfont -C /dev/tty1 <psf>` exited **0** and the console stayed in its
8x16 font; the identical command from a shell a minute later worked. So the
question "did the font load" is a question about the console's geometry
afterwards, never about an exit code:

```
expected grid = framebuffer / cell size      e.g. 1280x800 / 16x32 = 80x25
```

**Related, and the reason a broken screen looked half-drawn:** `setfont` CLEARS
the console. A re-take that loads the same font again therefore wipes the screen
*without changing its size*, and a renderer with row-level damage tracking then
sends nothing, because the frame it believes is on screen has not changed. Any
code path that re-applies the font must invalidate the frame AND report that
something changed. The symptom was a Welcome screen with a status bar and
nothing above it.

## 32. `read(2)` needs a deadline: SIGWINCH will not break it, and neither will ESC

Found in Phase 1, and it is two problems with one answer.

**.NET installs its POSIX signal handlers with `SA_RESTART`.** A `SIGWINCH`
therefore does not interrupt a blocking `read`, so a program that only repaints
when a key arrives will sit on a stale screen indefinitely — which is exactly
what happens when fbcon takes the console over (#31) while Setup waits for
input.

**A lone ESC is the prefix of every escape sequence**, so a reader that blocks
until the accumulated string can be decided waits forever on the Escape key.
Spike S1 recorded this as the debt Phase 1 owes.

`poll(2)` answers both: a 200 ms idle tick so the caller can look around and
repaint, and a 100 ms deadline once a sequence has started so a bare ESC decides
itself.

**Use `poll`, not `VMIN`/`VTIME`.** With a `VTIME` timer, "nothing arrived" and
"the terminal went away" are both `read` returning 0, and an installer that
cannot tell an idle user from a hangup will either spin or quit on somebody
thinking. `poll` reports `POLLHUP` separately.


## 33. `Conflicts=` is resolved when the transaction is built; `Condition…=` when the job runs

Found in Phase 1. A one-line unit file mistake that took the whole live session
with it, and produced a symptom in a different subsystem.

`os7-setup.service` is meant to run only when the boot entry asks for it:

```ini
ConditionKernelCommandLine=os7.setup=1
Conflicts=getty@tty1.service      # tty1 is Setup's for the duration
[Install]
WantedBy=multi-user.target
```

That reads as "on a live boot the condition fails, so nothing happens". It is
not what happens. **systemd resolves `Conflicts=` while building the
transaction, and evaluates `Condition…=` when the job actually runs.** An enabled
unit whose condition later fails has *already* had getty@tty1 stopped.

The result on the live entry: tty1 had no login prompt. And because nothing then
wrote to that console, fbcon's deferred takeover never completed either (#31), so
tty1 stayed the kernel's dummy device for the whole session — which is how a
missing `WantedBy` presented as "the console does not support fonts".

**The fix is not to drop `Conflicts=`.** Drop `[Install]` instead, and start the
unit from the kernel command line:

```
linux ... os7.setup=1 systemd.wants=os7-setup.service ...
```

Then the unit is not in the live boot's transaction at all and nothing about it
applies there.

**Do not "fix" it with `ExecStartPre=systemctl stop getty@tty1.service`
either** — that was tried, and it is worse. `getty@tty1` has `TTYReset=yes`, so
stopping it resets the VT, and **a VT reset restores the palette from the
kernel's module defaults** — i.e. whatever `setvtrgb.service` put there, i.e.
Ubuntu's. The screen went back to Ubuntu's colours a moment after Setup painted
it in OS/7's. `Conflicts=` happens before `ExecStart`, so there is nothing to
race.

## 34. QEMU's `send-key` holds each key for 100 ms, so keys sent faster overlap and vanish

Found in Phase 2 ([SESSION-PHASE2-STORAGE.md](SESSION-PHASE2-STORAGE.md)) while
typing a passphrase into `os7-setup` from the harness.

`send-key` presses and releases; the release is `hold-time` milliseconds later
and **the default is 100**. Two calls closer together than that overlap, and a
USB HID keyboard cannot report two independent presses at once — so all but one
are lost.

The symptom is not a dropped key, it is a nearly empty field:

```
13 characters sent at 20 ms apart  ->  1 character on screen
13 characters sent at 80 ms apart  ->  1 character on screen
```

and Setup correctly complaining that the passphrase is too short. It reads as an
input bug in the product, which is where an hour goes.

Set the hold time and then leave more than that between calls:

```python
q.cmd("send-key", keys=[{"type": "qcode", "data": ch}], **{"hold-time": 20})
time.sleep(0.12)
```

**The conclusion is the opposite of the usual one.** The product does not need
to accept 50 keystrokes a second — nobody types that fast, and a console that
kept up with it would be solving a problem OS/7 does not have. The harness is
what was wrong.

## 35. `-cdrom` makes the live medium invisible to an installer's disk list

Found in Phase 2. It matters because it makes a safety test pass for the wrong
reason.

L12 requires Setup to list its own boot medium and never let it be selected.
With the ISO attached as `-cdrom`, `lsblk` reports it as `type="rom"` — and an
installer that (correctly) only offers `type="disk"` never sees it at all. The
refusal is untestable, and a harness asserting "the medium is refused" against
that VM is asserting something that cannot fail.

Attach the ISO as a block device instead:

```
-drive if=none,id=live,file=os7-arm64.iso,format=raw,readonly=on
-device virtio-blk-pci,drive=live,serial=os7live
```

casper finds `/casper/filesystem.squashfs` by scanning block devices, so a raw
ISO on virtio-blk boots exactly as a USB stick does — **which is also the shape
a real install has.** Almost nobody installs from an optical drive any more, so
the CD was the unrealistic case as well as the untestable one.

Order the `-device` lines so the medium enumerates first, and the harness lands
on it without having to know which name it got.

## 36. Pinning live-build's archive takes ALL the mirror flags — the two that matter are `*_VOLATILE`

Found on 2026-08-24, pinning the build to `snapshot.ubuntu.com` (release plan
§3.2). It is the same shape as #25 and #13: something silently keeps its default,
and the default is the thing you were trying to replace.

`auto/config` set the five obvious flags — `--mirror-bootstrap`,
`--mirror-chroot`, `--mirror-chroot-security`, `--mirror-binary`,
`--mirror-binary-security`. Reading `config/bootstrap` back after `lb config`
showed the pin had *not* taken everywhere:

```
LB_MIRROR_CHROOT_VOLATILE="http://archive.ubuntu.com/ubuntu/"
LB_MIRROR_BINARY_VOLATILE="http://archive.ubuntu.com/ubuntu/"
```

**"Volatile" is Debian's name for what Ubuntu calls `-updates`.** So the two
flags nobody thinks to set are the ones covering the suite that *moves*. A build
like that draws its base from a fixed snapshot and its updates from whatever the
archive holds today, and is therefore not reproducible — while every flag on
screen says it is pinned. On arm64 it is also pointed at a host that does not
carry the architecture at all (`archive.ubuntu.com` vs `ports.ubuntu.com`).

Set both families, all of them:

```
--parent-mirror-{bootstrap,chroot,chroot-security,chroot-volatile,binary,binary-security,binary-volatile}
--mirror-{bootstrap,chroot,chroot-security,chroot-volatile,binary,binary-security,binary-volatile}
```

`*_BACKPORTS` may stay `"none"` — that is disabled, not defaulted.

**The check that finds this costs thirty seconds and no build.** Run `lb config`
alone and grep what it recorded:

```bash
grep -E "^LB_(PARENT_)?MIRROR" config/bootstrap | grep -v snapshot.ubuntu.com
```

Anything that prints is a leak. Do not reason about which flags live-build
derives from which — read what it wrote.

Two things measured the same day, both worth having:

* **`security.ubuntu.com` does serve arm64** for `resolute-security`
  (`binary-arm64/Packages.gz` → 200). The unpinned security mirror in the
  pre-pin ISO was a reproducibility hole, not a broken source. Checked before
  claiming it, because the `archive`/`ports` split makes the opposite obvious
  and wrong.
* **The snapshot service has no `archive`/`ports` split at all.** arm64 is under
  the same `/ubuntu/<stamp>/` path as amd64, so pinning *removes* the
  per-architecture branch `auto/config` used to carry.

## 37. `/etc/os-release` is a symlink, and `dpkg --get-selections` cannot detect drift

Two findings from writing the release identity (hook 0075).

**The file to write is `/usr/lib/os-release`.** On Ubuntu 26.04
`/etc/os-release` is a symlink to `../usr/lib/os-release`, and `base-files` owns
the target as a *conffile*. Writing through the symlink works today and breaks
silently the day the symlink is not there; and because it is a conffile, an
`apt` run that reinstalls `base-files` reverts the branding — which is why the
update sequence has to re-assert it (release plan §4.2 step 6).

Read it back by **sourcing** it, never by scraping it. os-release(5) defines the
file as shell-compatible and every real consumer reads it with `.`; a
`sed`-and-strip-quotes reader agrees right up to the first value quoted the other
way, then disagrees in silence. The first version of hook 0075's own readback
check stripped only double quotes while its writer emitted single ones.

Also: the release plan's §3.5 example shows `ID_LIKE=ubuntu`. The actual file
says `ID_LIKE=debian`. It does not matter — the field is one of the three left
untouched for Intune — but do not "fix" the real file to match the example.

**`dpkg --get-selections` is the wrong basis for drift detection.** §3.4
specifies it for `packages_manifest`, and §5 wants that manifest to catch an
admin typing `apt upgrade` behind the release train's back. It cannot: selections
record package *names* and an install state, so a system holding
`linux-image 7.0.0-28` and one holding `7.0.0-31` produce **byte-identical**
selections. The hash would match and the drift would be invisible.

Hook 0075 writes `package<TAB>version<TAB>architecture`, sorted, instead. It is
a strict superset of the selections list and it makes both of the things the
manifest exists for actually work — drift detection (§5) and comparing two
builds of one release (spike S7).

## 38. Two different chroots: bundled cmdlets resolve in one and not in the other

Measured 2026-08-24, and then **contradicted by the build the same afternoon.**
Read the correction at the bottom before relying on the measurement.

#14 says PowerShell's module discovery is broken inside `chroot(2)` — it probes
`PSModulePath` with the character at index 1 dropped — and hook 0020 adds that
`Write-Host` therefore "cannot work at build time". Hook 0075 has to read
`/usr/lib/os7/release.json` through `New-OS7BootEnvironmentName`, which calls
`Test-Path`, `Get-Content`, `ConvertFrom-Json` and `Get-Date`, all from the same
bundled `Microsoft.PowerShell.Utility`. If #14 read the way it appears to, that
check could not exist.

So it was measured rather than assumed: overlay the shipped squashfs, bind
`/dev` and `/proc`, `chroot`, and ask.

```
chroot /mnt/root /usr/bin/pwsh -NoLogo -NoProfile -Command \
  "Import-Module /usr/local/share/powershell/Modules/OS7/OS7.psd1 -Force; New-OS7BootEnvironmentName"
os7_1.0.0.32_202608241502
```

**It works.** Chrooted, importing by path, with every bundled cmdlet resolving.

The distinction #14 was always making, now visible:

| | under `chroot(2)` |
|---|---|
| `Import-Module <name>` / `Get-Module -ListAvailable` | broken — this is #14 |
| `Import-Module <absolute path>` | works, and #14 says so |
| **Bundled cmdlets from `$PSHOME/Modules`** | **work** |

And the reason the third row ever looked broken is in hook 0020's own root cause,
one paragraph further down than the part that gets quoted: with no usable
`/dev/urandom`, .NET throws `CryptographicException` while initialising a
runspace, and then *no on-disk module can load at all* — which presents as
"`Write-Host` is not recognized" and looks exactly like a discovery failure. A
live-build chroot gets only `/dev/pts`, so that was the state when the note was
written. Hook 0020 now `mknod`s the device nodes, so every hook numbered after it
runs with a working RNG.

### The correction — the same command fails in live-build's chroot

The measurement above is real and reproducible. It is also **not representative
of the chroot a hook actually runs in.** The first ISO build after it printed:

```
OS/7 hook 0075:   NOTE: the module produced no boot-environment name.
OS/7 hook 0075:   NOTE: pwsh said: … included, verify that the path is correct and try again.
```

That sentence is the tail of PowerShell's *command-not-found* message, not of an
import failure — and in the same build, twenty lines earlier:

```
OS/7 hook 0060:   manifest loads, exports: New-OS7BootEnvironmentName, New-OS7Storage, …
```

So in live-build's chroot the module **imports** by path and its functions are
**listed** — and *calling* one fails. The distinction that matters is therefore
not import-by-path versus import-by-name:

| | overlay + bind-mounted /dev | live-build's chroot |
|---|---|---|
| `Import-Module <path>` | works | **works** |
| `Get-Command -Module OS7` | works | **works** |
| **Calling a function that uses `Get-Content` / `ConvertFrom-Json`** | works | **fails** |

Hook 0060 has always been written to stay on the right side of that line, and
its comments say so without quite saying why: it uses `Get-Command` (compiled
into the engine, in `Microsoft.PowerShell.Core`) and `[Console]::WriteLine`
(pure .NET), and touches nothing that has to be **autoloaded by name** out of
`$PSHOME/Modules`. `New-OS7BootEnvironmentName` calls `Test-Path`,
`Get-Content`, `ConvertFrom-Json` and `Get-Date`, all of which do — and that
autoload is #14's mangled-path lookup.

**Why the overlay test disagreed has not been isolated.** The environment differs
(a hook inherits live-build's), and so does how `/dev` came to exist. Both are
plausible; neither is measured. Do not build on the overlay result.

**The operative rule, unchanged from #14 and now with a reason:**

> A build-time hook may `Import-Module` by path and inspect what it exports. It
> must not CALL anything that needs a bundled cmdlet. If it needs real work done,
> do it in `python3` or `bash`.

**And the design rule this cost nothing because of.** Hook 0075 treats
"PowerShell produced no answer" as a NOTE and "PowerShell produced the WRONG
version" as fatal. Had it treated both as fatal — the obvious way to write it —
this build would have failed on a perfectly good image. The load-bearing check
that the version reaches the disk is `installer/testing/run-phase2.py`, on a
booted system, where none of this applies.

## 39. `unsquashfs` exits 0 when the file you asked for is not in the image

Measured 2026-08-24, while making `build.sh` lift `/usr/lib/os7/release.json`
out of the finished squashfs.

```
unsquashfs -q -n -f -d /tmp/probe image.squashfs usr/lib/os7/release.json
echo $?        # 0
find /tmp/probe -type f | wc -l    # 0
```

It extracts nothing and reports success. So the exit code cannot answer the one
question the extraction exists to ask — *did hook 0075 actually write the
manifest into the image* — which is trap #13's shape again, one layer down: the
build "succeeds" and the artefact is not there.

**Ask for the files, then look for them.** Ignore the status, test the paths:

```bash
unsquashfs -q -n -f -d "${DIR}" "${SQ}" usr/lib/os7/release.json ... || true
for want in release.json packages.manifest; do
    [[ -s "${DIR}/usr/lib/os7/${want}" ]] || { echo "not in the image" >&2; exit 1; }
done
```

The check is worth having rather than dropping, because an ISO with no manifest
is not merely missing a file: nothing on it knows which version it is, and every
boot environment it installs would be named `0.0.0.0`.

Verified on `unsquashfs` 4.7.5 (2026/03/01), the version in the build container.

### A second hazard, from the same session

**Do not edit `build/build.sh` while a build is running.** Bash reads a script
lazily, by byte offset, so inserting lines ahead of the point the interpreter has
not reached yet misaligns everything after it — and the failure appears at the
very end of a long build, in the post-processing, looking like a bug in the code
you just wrote. Let the build finish, or kill it, before editing.

## 40. `--iso-volume` does nothing on arm64 — the remaster discards it

Found 2026-08-24 by reading the label off a finished ISO, which is the only way
it could have been found.

`auto/config` passes `--iso-volume "OS7-<version>-<arch>"`, and `lb config`
records it faithfully:

```
config/binary:LB_ISO_VOLUME="OS7-1.0.0.32-arm64"
```

The ISO said `OS7-arm64`.

`build/lib/efi-remaster.sh` does not modify live-build's ISO — it builds a
**new one** with `xorriso`, because live-build emits no arm64 bootloader at all
(harvested fix 7). So every ISO9660 property live-build was told about is
discarded at the last step, and the `-volid "OS7-arm64"` hardcoded on the xorriso
line quietly won over the flag.

**The nastiest part is that it is architecture-dependent.** amd64 keeps
live-build's ISO, so there the same flag works. One setting, two behaviours, and
the difference only shows on the artefact.

The fix takes the volume id from the output filename the caller already passes —
`OS7-<version>-<arch>.iso` → `OS7-<version>-<arch>` — rather than adding a second
variable. The label on the medium and the name of the file then cannot disagree,
and there is nothing new for a future caller to forget.

**The general form, worth carrying:** anything that re-masters an image discards
everything the tool that built it was configured with. Check the artefact, not
the configuration — `blkid -o value -s LABEL image.iso` costs nothing.
`installer/testing/check-image.py` does this and four other things the build
cannot check from inside itself.

## 41. The VM harnesses test the ISO's os7-setup, not the source tree's

Cost one VM cycle on 2026-08-24, the first time Phase 3 was run.

`run-phase3.py` failed with "the install did not finish". The serial log said:

```
os7-setup: unknown option '--password-file'
...
Phase 2: from the Confirm screen onwards this WRITES TO A DISK.
```

The harness was passing a Phase 3 option to a **Phase 2 binary**. `os7-setup` is
compiled by `build/build.sh` and baked into the squashfs; the VM boots the ISO,
so it runs whatever was current when that ISO was built. Editing
`installer/src/OS7.Setup/` changes nothing a harness can see until
`make build-arm64` runs again.

Obvious once stated, and easy to lose because the OTHER loop is so much faster:

```bash
# seconds - and tests the SOURCE
docker run --rm --platform linux/arm64 -v "$PWD":/work os7-build:arm64 bash -c \
  'cd /work/installer/src/OS7.Setup && dotnet publish -c Release -r linux-arm64 \
   -p:PublishAot=true -o /tmp/pub && /tmp/pub/os7-setup --self-test'

# ~25 minutes - and is what run-phase1/2/3 actually run
make build-arm64
```

The tell is in the usage text the failure prints: it says which phase the binary
thinks it is. `os7-setup --version` on the medium answers the same question for
the release.

`run-phase3.py` now prints the last 25 lines the guest produced on any failed
install, and names this specific cause when it sees `unknown option` or a usage
block. A harness that reports only its verdict makes you read a serial log by
hand to find a one-line answer.

## 42. `bpool` mounts INSIDE `rpool`, so it must be exported first

Found on 2026-08-24 by the first Phase 3 install, which reported success.

The teardown ran `zpool export rpool` and then `zpool export bpool`. `bpool` is
mounted at `<target>/boot` — **inside rpool's tree** — so rpool cannot export
while it is there. The result:

```
OS7-SETUP-DONE install
      FAIL  a pool is still imported after the install finished
rpool
```

All fourteen steps ran, the installer reported a finished install, and rpool was
still imported. `zpool export` had returned non-zero into a `TryExec` that
ignores failure, so nothing said so.

**Export `bpool` before `rpool`.** Spike S3's step 10 does, and everything else
in that step is there for a reason too:

```
sync
umount "$MNT/boot/efi"
umount -R "$MNT"
zfs umount -a
zpool export bpool
zpool export rpool
cryptsetup close os7_root
```

Two things worth carrying beyond the ordering:

* **It recovers, and that is not the same as being correct.** The installed
  system carries the same `/etc/hostid` the pools were created with (L13), so it
  imports them at boot regardless — the machine booted perfectly well with rpool
  left imported. An unclean export is a pool ZFS has to decide about at boot
  rather than simply open, and a check that only asked "does it boot" would never
  have found this.
* **`zpool export` failing into a `TryExec` is silent by construction.** The
  step now asks `zpool list` afterwards and logs an error if anything is left,
  which is the same shape as every other check in this repository: ask the thing
  itself, do not read the exit code of the command that was supposed to change it.

When it still will not export, S3's diagnostic is the one worth copying: print
what is still mounted below the target AND which processes have a cwd or root
inside it. "Pool is busy" names no culprit, and the two candidates need different
fixes — and `-f` does not help against a mount held in another namespace, which
is what the chroot's `unshare` exists to avoid (#18).

## 43. A git WORKTREE has no repository inside the build container — and the build blamed the wrong thing

Found on 2026-08-24, building from `.claude/worktrees/<name>` rather than from
the main checkout. `make build-arm64` produced `out/OS7-1.0.0.0-arm64.iso`:
BUILD `0`, commit `unknown`, `"reproducible": false` — from a tree whose HEAD was
`1d764e0ed080`, commit count 34, and clean.

`build/build.sh` derives the BUILD field (release plan §3.3) by asking git inside
the container, across the bind mount:

```
git -c safe.directory=/work -C /work rev-list --count HEAD
```

In a normal checkout `/work/.git` is a directory and that works. In a **git
worktree** `.git` is a FILE holding a single line:

```
gitdir: /Users/…/OS7/.git/worktrees/<name>
```

— an absolute path to the *main* repository's admin directory, which is not under
the bind mount. Measured in the build container:

```
$ ls -la /work/.git
-rw-r--r-- 1 root root 89 Aug 24 18:50 /work/.git

$ git -c safe.directory=/work -C /work rev-parse --short=12 HEAD
fatal: not a git repository: /Users/…/OS7/.git/worktrees/<name>
exit=128
```

`safe.directory` is irrelevant here; so is the mount being read-write. git
resolves the pointer, finds nothing at the far end, and stops.

Two separate failures, and only one of them is about git.

**The version was wrong.** Every ISO built from a worktree — and Claude Code
sessions run in one by default — was `1.0.0.0`, no matter what was in it. That
number is not merely uninformative: two such builds share a filename, they
overwrite each other in `out/`, and each takes over the `out/os7-<arch>.iso`
symlink that six harnesses open by name. A version that identifies nothing is
worse than no version, which is §3.1's whole argument.

**The message was wrong about why.** The build said:

```
NOTE: no git repository at /work and no OS7_VERSION_BUILD - BUILD field is 0
```

There *is* a repository at `/work`. What is missing is the admin directory it
points at, on the other side of a mount boundary. The note was true enough to be
believed and wrong enough to send you looking at `safe.directory`, at file
ownership, at the Dockerfile's git — anywhere except at the one line in `.git`.

**The fix is the one that was already there for amd64.** `build.sh` has always
accepted `OS7_VERSION_BUILD` / `OS7_GIT_COMMIT` / `OS7_GIT_DIRTY` from its
caller, because `scripts/build-amd64-vm.sh` copies the tree into a QEMU VM with
`--exclude=.git` and has to. The host can always answer — a worktree is a
first-class repository *there* — so the host answers, and hands the facts in:

```
scripts/os7-source-facts.sh     # the three questions, asked once, on the host
Makefile                        # -e OS7_VERSION_BUILD=… -e OS7_GIT_COMMIT=… …
```

The script prints facts and **never a version string**: §3 gives that job to
`build/config/os7-release.conf` plus `build/build.sh`, and a second place that
assembled `MAJOR.MINOR.PATCH.BUILD` would be a second thing to keep in step.

`build.sh` no longer falls through to `0` when `/work/.git` exists and git cannot
use it. That is a broken environment, not a legitimate state, and it now **stops
the build** with git's own error, the `gitdir:` line, and the command that fixes
it. The tarball case — no `.git` at all, which is what an export or the amd64 VM
looks like — still builds with BUILD 0 and `reproducible: false`, as designed.
Handed-in values are checked for shape first: hook 0075 tests `OS7_GIT_DIRTY`
against the literal `"true"`, so `yes` would have read as *clean* and put
`"reproducible": true` in the manifest of a dirty build.

`check-image.py` had a `version != "0.0.0.0"` guard and it did not fire: the
worktree ISOs were `1.0.0.0`, since MAJOR.MINOR.PATCH come from the pin file and
only BUILD comes from git. The guard was written against *no manifest at all*.
It now checks the BUILD field and the commit on their own, so the tool that
exists to ask the artefact what it is can no longer answer "it knows its
version" about an image that does not know what it was built from.

Two things worth carrying beyond this bug:

* **`.git` is not always a directory, and "git says no" is not "there is no
  repository."** Worktrees, submodules and `GIT_DIR` all make `.git` a pointer.
  Anything that asks git across a mount, a container or a copy has to assume the
  pointer leads out of the box, and to tell the two answers apart.
* **A diagnostic that names a cause has to have checked that cause.** This one
  reported the *branch it had taken* — "no git repository" — as if it were the
  reason, which is the same shape as every other expensive bug here: a program
  reporting confidently about something it never asked.

## 44. `lb_binary_memtest` copies `chroot/boot/.bin` — an amd64-only trap arm64 can never hit

Found on 2026-08-25, not by building, but by **asking GitHub what it remembers**.
`gh run list` returned one run this repository has no commit for: 2026-06-24,
`.github/workflows/build.yml`, head `716be695` — an object `git cat-file` cannot
find here, from the history that commit e1a63f9 harvested and replaced. GitHub
kept it: [run 28103636078](https://github.com/upinblue/OS7/actions/runs/28103636078).

It changes two sentences that had been repeated in README, Makefile and HANDOFF
since the scaffold:

* `build-arm64` on `ubuntu-24.04-arm` **succeeded** — 15m2s, ISO artifact
  uploaded. The runner label was never unverified; nobody had looked.
* `build-amd64` on a native `ubuntu-24.04` runner **got past everything Apple
  Silicon blocks**. No ENOSYS, no tar failure (#12): debootstrap, chroot and the
  package stages all completed, and it died in the *binary* stage:

```
P: Begin installing memtest...
cp: cannot stat 'chroot/boot/.bin': No such file or directory
make: *** [Makefile:38: build-amd64] Error 1
```

### The mechanism, from live-build's own source

`/usr/lib/live/build/lb_binary_memtest` in live-build `3.0~a57-1`, the version in
the OS/7 build container:

```sh
MEMTEST_BIN="${LB_MEMTEST}"                                    # line 65
...
[ -e "chroot/boot/${LB_MEMTEST}x64.bin" ] && _MEMTEST_BIN="${LB_MEMTEST}x64"
...
cp "chroot/boot/${_MEMTEST_BIN}.bin" "${DESTDIR}"/memtest      # line 118
```

Line 65 sets `MEMTEST_BIN`. Line 118 reads `_MEMTEST_BIN`, with a leading
underscore — **a different variable**, and the only thing that ever assigns it is
the `[ -e … ]` test. When `memtest86+x64.bin` is not in the chroot, `_MEMTEST_BIN`
stays empty and the copy becomes `cp chroot/boot/.bin`, which is the exact string
in the June log. The stage does not check whether the package it just tried to
install arrived; it interpolates and copies.

### Why no OS/7 build has ever seen it

Two guards upstream, and arm64 trips the second:

```sh
if [ "${LB_MEMTEST}" = "false" ] || [ "${LB_MEMTEST}" = "none" ]; then exit 0; fi
...
if [ "${LB_ARCHITECTURES}" != "amd64" ] && [ "${LB_ARCHITECTURES}" != "i386" ]; then
	Echo_warning "skipping binary_memtest, foreign architecture."
	exit 0
fi
```

memtest86+ is x86-only, so **the entire stage is skipped on arm64** — every ISO
this project has ever built. And `build/config/auto/config` sets no `--memtest`,
so the default stands. Measured on today's tree, `lb config` for amd64:

```
LB_MEMTEST="memtest86+"
```

That is the value that reaches line 118. The trap is loaded in the tree right
now and is unreachable from the only architecture that builds here — which is
the same shape as #12 and #23: **an arm64 pass is not an amd64 result, in either
direction.**

### The fix, and what is still unproven about it

`--memtest none` hits the first `exit 0` above; both `none` and `false` are
accepted by `lb config` (measured — unlike `--debian-installer`, where HARVESTED
FIX 4 found `none` rejected and `false` required). OS/7 wants nothing from this
stage: the medium carries exactly two GRUB entries by design, and on arm64 the
menu is written by `build/lib/efi-remaster.sh` regardless.

**What has NOT been measured: that an amd64 ISO now builds.** This is the next
failure removed, not the last one — nothing in either history has ever run past
`lb_binary_memtest` on amd64. The claim here is exactly: today's config would
reach a stage whose own source cannot succeed without a file the chroot does not
have, and `--memtest none` stops it from being reached.

### Worth carrying

**A history that was replaced still ran somewhere.** Four documents in this
repository asserted "never attempted" about a job that had been attempted,
because the evidence lived in GitHub Actions rather than in git, and nothing here
had thought to ask. Before writing *never* about a build, run `gh run list` —
the repository name outlives the history under it.
---

## 45. A screen that validates the whole plan makes the next screen unreachable — and every automated path hid it

Found on 2026-08-25 by walking `os7-setup` by hand. On `main` at 1d764e0 —
"Phase 3: os7-setup installs a machine, and the machine boots" — **the
interactive installer could not get past screen 6.**

Welcome → Licence → Regional → Disk → Layout → Confirm, press `F`, and what
appears is:

```
Setup cannot continue.
Setup cannot continue with the settings as they are.
  no user account was named
  the account has no password
```

Both halves came in with the same commit. `ConfirmScreen` called
`_plan.Validate(out problems)` — the WHOLE-plan check, which unconditionally
runs `Account.Validate` — and only then transitioned to `new AccountScreen`. So
the plan was checked for an account **one screen before the account is typed**.
Screen 7 was unreachable interactively; the error screen was the only thing past
screen 6.

### The comment on the line was the bug

The call was not careless. It carried this:

> The last gate before anything is written, and the first place the WHOLE plan
> is complete enough to check … after here there is no screen left to catch it
> on.

Every word of that was true when it was written, and Phase 2's session notes say
the same thing: *"The full check runs in exactly two places: `--unattend`, and
the Confirm screen the moment before anything is written."* Phase 3 then inserted
screens 7 and 8 between the confirmation and the executor, and the sentence
quietly became false while the code it justified stayed put. **A comment that
states a structural fact is a claim with a lifetime**, and nothing checks it.

The general shape: *when a screen is inserted into a flow, the screen before it
inherits a promise it can no longer keep.*

### Why nothing caught it — three paths, three different reasons

This is the part worth carrying, because the repository's whole discipline is
supposed to make this impossible and it did not:

| path | why it passed |
|---|---|
| `--unattend` | the plan file it is handed **already contains an account**, so the whole-plan check is correct there and always has been |
| `--storage-only` | skips the account check **by design** — a plan that is complete for preparing a disk should not be refused for lacking a login (`Program.cs`) |
| `run-phase2.py walk` | the one path that drives the screens by hand. It pressed `F` and then waited for a progress bar, **because at Phase 2 the executor was what came next**. Nobody told it about screens 7 and 8. |

The third is the expensive one, and its failure output is the lesson: the walk
reported

```
FAIL  the executor is running
```

which reads as an executor problem, points at the storage steps, and is not
about the executor at all. **A harness that asserts "the next thing appeared"
without naming which thing reports the wrong subsystem when the flow changes
underneath it.** The fix now reads the error screen first and prints it whole, so
a returning bug is diagnosed from the log rather than from a screendump.

### The fix: the gate moved down, it did not move up

`ConfirmScreen` now calls `ValidateThroughStorage` — the regional half and the
storage half, which is exactly what screens 3 to 5 collected. The whole-plan
check moved to `ExecuteScreen.Start`, and **`ExecuteScreen`'s constructor is now
private** so that factory is the only way to build one. Constructing that object
starts a thread that partitions a disk, so "did anybody check the plan first?"
must not be a question about the caller.

That is the same rule as #33 and #42 in a third costume: *put the check on the
thing, not on whoever happens to call it today.*

### The regression guard is in `--self-test`, so it fails the BUILD

Two `Handle` calls on screens built without a terminal:

```
SELFTEST ok   screen 6's check passes a plan that has no account yet
SELFTEST ok   and the whole-plan check still refuses the same plan — no user account was named; the account has no password
SELFTEST ok   F on screen 6 reaches screen 7 with no account in the plan — AccountScreen
SELFTEST ok   the executor's own gate refuses a plan with no account — ErrorScreen
```

Hook 0080 runs `--self-test` inside the chroot during the ISO build, so a flow
that cannot reach screen 7 now fails `make build-arm64` rather than a VM run.
The third line is the one that matters: it asks the **transition**, not the
predicate behind it. The bug was a screen calling the wrong check, so asking the
check is asking the wrong question.

What the self-test must NOT do is walk past screen 7. A complete plan through
`ExecuteScreen.Start` returns an executor, and an executor is a thread
partitioning a disk — inside a build chroot, as root. Only the refusal is safe to
ask for, and the refusal is the half that guards a person.

---

## 46. `read_text` decoded a plain hyphen as U+00AD — eight bitmaps in the console font belong to more than one codepoint

Found on 2026-08-25 by the first harness assertion that ever put a hyphen in a
needle.

`installer/testing/vmscreen.py`'s `read_text` is the repository's OCR: it cuts a
cell out of a screendump and compares it against every glyph in the PSF, and the
one that matches exactly wins. That is the right design — the screen was drawn
from this font, so an exact match is the only correct answer.

It is also ambiguous, and nothing said so. **Eight bitmaps in
`os7-fixedsys-16x32.psf` are drawn by more than one glyph:**

```
[('0xad', '\xad'), ('0x2d', '-'), ('0x2010', '‐'), ('0x2212', '−')]  -> returned 0xad
[('0x20', ' '), ('0xa0', '\xa0')]                                    -> returned 0x20
[('0x2c', ','), ('0x201a', '‚')]                                     -> returned 0x2c
[('0x2022', '•'), ('0x2219', '∙')]                                   -> returned 0x2022
[('0x25c8', '◈'), ('0x2666', '♦'), ('0xfffd', '�')]                  -> returned 0x25c8
[('0x3a9', 'Ω'), ('0x2126', 'Ω')]                                    -> returned 0x3a9
[('0x394', 'Δ'), ('0x2206', '∆')]                                    -> returned 0x394
[('0x2014', '—'), ('0x2015', '―')]                                   -> returned 0x2014
```

They are **separate glyph indices holding identical pixels** — U+002D is glyph
45 and U+00AD is glyph 16 — not one glyph with several names, so the PSF itself
makes no claim about which is meant. The decoder built its lookup with
`setdefault`, so the winner was whichever codepoint came first in the unicode
table: **glyph order, an artefact of how `build/lib/psf.py` assembles the
subset.** For the dash that is U+00AD SOFT HYPHEN.

The symptom, from a screen that was completely correct:

```
FAIL  the computer name that was typed (os7-phase3): 'os7-phase3' is not on the screen in #ffffff
ok    the account that was typed (os7admin)
```

`os7admin` has no hyphen and `os7-phase3` does. The screendump beside it reads
`Computer:     os7-phase3` in plain sight.

**The lowest codepoint wins.** It is the ASCII one wherever there is an ASCII
one — which is the character a program printing text actually used — and it is
the same answer every run, which glyph order was not. It changes only the dash
in practice; the other seven already resolved to the lower codepoint by accident.

Two things worth carrying:

* **A screen genuinely cannot distinguish them.** The pixels are the same, so
  this is a naming rule, not a recognition improvement. `verify_glyphs` is
  unaffected: it is told which character to expect and compares that glyph, which
  is never ambiguous.
* **This is #41's shape again from the other side** — a diagnostic that had never
  been checked against the thing it claims to check. `read_text` had been in use
  since spike S1 and had been right every time, because every needle anyone had
  ever written happened to avoid the eight ambiguous glyphs. The first assertion
  about a typed computer name found it in one run.

## 47. CI builds arm64, and amd64 buys exactly one stage per dispatch

2026-08-25, [run 32830869552](https://github.com/upinblue/OS7/actions/runs/32830869552)
— the first `workflow_dispatch` of `.github/workflows/build-iso.yml` in this
history, from `main` at cfdc0bf.

**arm64: SUCCESS, 15m57s, artifact uploaded.** An OS/7 ISO — `OS7-1.0.0.42-arm64.iso`
— now builds on a hosted runner and not only on this Mac. The `ubuntu-24.04-arm`
label scheduled the job, which is the second measurement of the thing #44 said
was never unverified.

**amd64: FAILURE, 23m2s — and it confirmed #44's fix before it died.** The
binary stage reads:

```
[2026-08-25 09:37:19] lb_binary_memtest
[2026-08-25 09:37:19] lb_binary_grub
```

Thirty-five milliseconds, no `P: Begin installing memtest...`, no
`cp chroot/boot/.bin`. `--memtest none` reached the early `exit 0` on a real
native x86_64 build, which is the check #44 said had not been made. The same log
carries `--memtest none` on the `lb_config` line, so the flag arrived where it
was aimed.

Then, one stage later:

```
[2026-08-25 09:37:19] lb_binary_syslinux
P: Begin installing syslinux...
Package gfxboot-theme-ubuntu is not available, but is referred to by another package.
E: Unable to locate package syslinux-themes-ubuntu-oneiric
E: Package 'gfxboot-theme-ubuntu' has no installation candidate
make: *** [Makefile:126: build-amd64] Error 100
```

### The mechanism

`lb_binary_syslinux`, Ubuntu branch:

```sh
case "${LB_SYSLINUX_THEME}" in
	live-build)   Check_package chroot/usr/bin/rsvg librsvg2-bin ;;
	*)            Check_package …/themes/${LB_SYSLINUX_THEME} syslinux-themes-${LB_SYSLINUX_THEME}
	              case "${LB_MODE}" in ubuntu) Check_package … gfxboot-theme-ubuntu ;; esac ;;
esac
```

The default theme name is **`ubuntu-oneiric`**. Oneiric Ocelot is Ubuntu 11.10.
The stage asks a 2026 archive for a package named after a release from 2011, and
`gfxboot-theme-ubuntu` is gone as well. The literal string `live-build` is the
one value that takes the other branch. Measured after the change: `lb config`
yields `LB_SYSLINUX_THEME="live-build"` on both architectures, and arm64 does not
care either way — `lb_binary_syslinux` exits at `[ "${LB_BOOTLOADER}" != "syslinux" ]`
long before the theme is read.

### The larger thing this exposed

`LB_BOOTLOADER` is **`syslinux`** on amd64 today, and syslinux is a BIOS
bootloader. OS/7 boots UEFI, with shim and a Canonical-signed GRUB (README,
locked decisions), and this live-build has **no grub-efi stage at all**:

```
lb_binary_grub  lb_binary_grub2  lb_binary_syslinux  lb_binary_yaboot  lb_binary_silo
```

— `--bootloader` accepts `grub|syslinux|yaboot`, and nothing there emits an EFI
boot path. That is the *same hole* `build/lib/efi-remaster.sh` was written
to fill on arm64, and it means **the amd64 medium needs its own remaster before
it can boot the way the product requires.** `--syslinux-theme live-build` is a
stopgap that lets the build reach a point where there is something to remaster;
it is not the amd64 boot story.

### Also measured, and cheap

`path: out/*.iso` in the upload step matches the versioned ISO **and** the
`os7-<arch>.iso` symlink beside it, and `upload-artifact` follows the symlink:
the arm64 artifact came out at **3974 MiB for one 2 GB image.** `out/OS7-*.iso`.

### The third death, in the same stage, and why the poking stopped

[Run 32833370939](https://github.com/upinblue/OS7/actions/runs/32833370939), with
`--syslinux-theme live-build` in place: the theme packages were gone, the stage
got further, and it fell over on the next line.

```
P: Begin installing syslinux...
cp: cannot stat '/root/isolinux/vesamenu.c32': No such file or directory
```

arm64 was green again in the same run — 15m21s — and the artifact came out at
**1987 MiB**, half the previous one, which is the `out/OS7-*.iso` fix measured.

At this point the interesting measurement is not the next missing file. It is
this pair:

```
amd64: LB_BOOTLOADER="syslinux"
arm64: LB_BOOTLOADER=""
```

**arm64 has been building with no bootloader stage at all since the first ISO**,
and that is precisely why `build/lib/efi-remaster.sh` exists — OS/7 already
owns its medium's boot path on one architecture. Every bootloader stage guards on
`[ "${LB_BOOTLOADER}" != "<its own name>" ]`, and `lb_binary_iso`'s
`case "${LB_BOOTLOADER}"` has no branch for an unknown value, so `none` is inert
on both. `--bootloader none` therefore does not disable something amd64 needed;
it puts amd64 in the position arm64 has been in all along.

And the thing being disabled was never shippable: syslinux is a **BIOS**
bootloader, OS/7 boots UEFI with shim and a Canonical-signed GRUB, and this
live-build has no grub-efi stage to offer instead. Three fixes into
`lb_binary_syslinux` would have produced a boot path OS/7 cannot use.

**What it costs, stated plainly:** live-build now emits an amd64 ISO with no El
Torito entry — contents without a boot path. `check-image.py` reads all of it
without booting, which is where the unanswered amd64 questions actually live
(does the rootfs carry GNOME, Edge and Intune; does `os7-setup` run on x86_64;
did the pin hold). Making that medium boot is an **amd64 EFI remaster**, the
sibling of the arm64 one, and it is not written.

### The fourth: `isohybrid`, exit 127, and the same asymmetry a third time

[Run 32835838228](https://github.com/upinblue/OS7/actions/runs/32835838228), with
`--bootloader none`: **every bootloader stage passed straight through** —
`lb_binary_memtest`, `lb_binary_grub`, `lb_binary_grub2`, `lb_binary_syslinux`,
four stage markers inside 105 ms and not one line of work between them — and the
build reached `lb_binary_iso`, wrote the medium to **99.97%**, removed its build
depends, and then died with no message at all:

```
make: *** [Makefile:126: build-amd64] Error 127
```

127 is *command not found*, and nothing in the log names the command. It is in
live-build's source: `lb_binary_iso` writes a `binary.sh`, and when
`LB_BINARY_IMAGES` is `iso-hybrid` it appends one more line to it —

```sh
isohybrid ${ISOHYBRID_OPTIONS} ${IMAGE}
```

`isohybrid` is in **syslinux-utils**. The stage installs **syslinux**. So the
script runs `genisoimage` successfully and then calls a command that was never
there; `sh binary.sh` returns 127, and `set -euo pipefail` in `build/build.sh`
carries it all the way to make. **The ISO had already been written when the build
failed.**

The defaults, measured:

```
amd64: LB_BINARY_IMAGES="iso-hybrid"
arm64: LB_BINARY_IMAGES="iso"
```

Third time in one afternoon: the amd64 default is the BIOS-flavoured one, the
arm64 default is the plain one, and OS/7 wants the arm64 shape on both.
`isohybrid` writes an MBR so a stick boots under legacy BIOS — a thing a UEFI
product does not want, on a medium that is going to be re-mastered anyway.

One more consequence to keep, because it is not free: with no `LB_BOOTLOADER`
case matching, `lb_binary_iso` never adds `-r`, and genisoimage says so —
*"creating filesystem with Joliet extensions but without Rock Ridge"*. The amd64
ISO live-build now emits has no Rock Ridge and no boot path. It is an artefact to
**read**, not to boot, until the amd64 remaster exists.

### Worth carrying

**Each dispatch buys exactly one stage — until you ask why you are in the stage
at all.** Three amd64 deaths, all in `lb_binary_*` code that has not been touched
since Ubuntu renamed what it asks for, and the third one was in a stage whose
output the product had already decided it would not use. The rootfs is not the
hard part on amd64; assembling the medium is. And the cheapest way through a
stale stage is to establish that you never wanted it — which the *other*
architecture's config had been saying the whole time, in one empty variable.

## 48. Refactoring something proven: the hash said it changed, and the hash was the wrong instrument

2026-08-25. `build/lib/arm64-efi-remaster.sh` became `build/lib/efi-remaster.sh`
and took an architecture argument, so that amd64 could be re-mastered by the same
code rather than by a copy of it. The thing being edited was the only reason any
OS/7 ISO boots, and the edit had to be proved not to change arm64.

### The obvious check gives a wrong answer

Run the old script, run the new one, compare the ISOs:

```
old      57978880  b07ff871437cf228
new      57978880  4b47b07a40b30938
```

Different. On that evidence the refactor changed the artefact — and the
conclusion would have been wrong. **The control is the whole experiment:** run
the OLD script twice, against two identical synthetic trees.

```
old1     57978880  b07ff871437cf228
old2     57978880  d5fb4ff80984ff15
```

The old script does not reproduce itself either. `xorriso` stamps a creation time
into the PVD, so two runs a second apart differ. Comparing hashes across a
refactor of this script can only ever produce "different", whatever the change
was — the instrument reads noise at full scale.

### What can be compared, and was

* **The GRUB menu** — `diff` on `binary/boot/grub/grub.cfg`: identical. This is
  the file SETUP-PLAN §7 specifies and the one a person actually sees.
* **The EFI binary** — `grub-mkstandalone` IS deterministic here: all three runs
  produced the same 6811648 bytes, same SHA-256. So the payload that boots the
  machine is provably unchanged, even though its container is not.
* **The ISO's structure** — `xorriso -indev … -report_el_torito plain -find /`,
  with dates filtered out: **no difference**. Same tree, same El Torito catalog,
  one UEFI boot image at `/boot/grub/efiboot.img`, MBR cyl-align-all.

Three instruments that can distinguish signal from noise, in place of one that
cannot.

### Worth carrying

**Before comparing two artefacts, find out whether one of them equals itself.**
The reproducibility of the output is a property of the tool, not of the change,
and it decides which comparison means anything. This repository already knew the
neighbouring version of that rule — an exit code is a diagnostic, ask the thing
itself — and this is the same mistake wearing a checksum.

### While in there: the medium is UNSIGNED, on both architectures

`grub-mkstandalone` produces an unsigned GRUB, so **the OS/7 install medium boots
only with Secure Boot OFF**. That has been true of every arm64 ISO this project
ever built, and nothing had written it down, because the arm64 harnesses do not
enable Secure Boot and spike S4 tested the INSTALLED disk — shim plus
Canonical-signed GRUB on the ESP, which is a different boot path from the one the
ISO takes.

It matters more on amd64: that firmware ships with Secure Boot enabled, so the
first person to try the medium on real hardware meets it. The pieces for the
other approach are already in the image (`shim-signed` 1.59+15.8,
`grub-efi-amd64-signed` 1.215+2.14, and their arm64 equivalents), and the cost is
that a signed GRUB has a fixed prefix and loads only signed modules, so the
embedded-config trick above cannot be used. Open item, recorded here rather than
in a fix.

## 49. The Install entry booted amd64 into GNOME, and only a boot could have said so

2026-08-25, the first boot of a re-mastered amd64 ISO — `OS7-1.0.0.47-amd64.iso`,
under `qemu-system-x86_64` with edk2, TCG, on Apple Silicon.

Everything the remaster is responsible for worked, and the serial log says so:

```
BdsDxe: starting Boot0001 "UEFI Misc Device" from PciRoot(0x0)/Pci(0x3,0x0)
GNU GRUB  version 2.14
*Install OS/7 (amd64)
```

Firmware found `/EFI/BOOT/BOOTX64.EFI`, GRUB loaded, the menu is OS/7's, the
default entry is Install. Then the ten-second timeout ran out, the entry booted —
and at 160 s the screen held **a GNOME desktop**.

Walking the VTs settles what that means, because a photograph of a desktop cannot
tell two different bugs apart:

| VT | what is on it |
|---|---|
| tty1 | blank grey — the display manager's |
| tty2 | the GNOME session |
| tty3 | `Ubuntu 26.04 LTS ubuntu tty3` / `ubuntu login:` |

**os7-setup is on none of them** — at 200 s. That sentence is as far as this
measurement reaches, and the first version of this entry went further than it
should have: it said *absent*, meaning never started. That is wrong, and the
correction is below.

### Why

Read out of the image itself, no VM involved:

```
/usr/lib/systemd/system/os7-setup.service          present
  ConditionKernelCommandLine=os7.setup=1           satisfied by the Install entry
  Conflicts=getty@tty1.service   TTYPath=/dev/tty1
/etc/systemd/system/display-manager.service -> gdm3   ENABLED
```

Both are correct in isolation. The Install entry pulls in `os7-setup.service`,
which takes tty1; `graphical.target` pulls in gdm3, which takes the screen; the
display manager wins. **arm64 is server-only and has no display manager at all,
so nothing on arm64 could ever have exposed this** — the entry has worked there
since Phase 1, and every screenshot in `.vm/phase1/shots/` was taken on a machine
with nothing to lose the race to.

### CORRECTION, measured the same afternoon: displaced, not absent

Booting the same ISO again and photographing earlier:

| t | what is on the screen |
|---|---|
| 95 s | **OS/7 Setup**, Welcome screen, painted, version 1.0.0.47 |
| 310 s | the GNOME desktop |

So `os7-setup` **starts, wins tty1, and paints** — and is then displaced by the
desktop. The VT walk above ran at 200 s, i.e. after the hand-over, and read an
absence at one moment as a cause. That is the same error as the cancelled CI
build earlier that day: a thing not being somewhere when you look is not the same
as it never having been there.

The direction of the diagnosis survives — `graphical.target` takes the screen —
but "never started" was wrong, and it mattered: it would have sent the next
person looking for a unit that failed to start, when the unit works.

### The fix, verified, and why it is a command line rather than another `Conflicts=`

`systemd.unit=multi-user.target` typed into GRUB's editor on the same ISO, on the
`linux` line, booted with ctrl-x: **at 310 s the Welcome screen is still there.**
The unmodified entry had been showing a desktop at that same point. One variable,
one run each.

Three caveats, because this is a probe and not a harness:
* one run per condition, not repeated;
* in the test the parameter sits **after `---`** (that is where End puts the
  cursor), while the shipped entry has it before. systemd reads `/proc/cmdline`
  either way, but the shipped placement is not what was tested — the CI ISO is;
* 310 s is a moment, not a proof that Setup survives indefinitely. It is past the
  point where the desktop had already taken over.

Two earlier attempts at this test proved nothing and are worth recording, because
both failed the same way — an assumption where a measurement belonged. The first
waited 95 s for the menu while GRUB's own `set timeout=10` had long fired: the
entry booted unmodified and the keystrokes went into Setup's Welcome screen. The
second synchronised on GRUB's serial banner but pressed `down` twice, and the
body of a menu entry is `setparams` / **blank** / `search` / `linux` / `initrd` —
so the parameter landed on the `search` line and the kernel never saw it.

**What caught both was photographing the edited line before booting it.** Without
that frame, the second run would have been reported as "the fix does not work".

`systemd.unit=multi-user.target` on the Install entry. The entry is a text-mode
installer and has no business reaching the graphical target; not asking for it
beats out-fighting it. The line is **inert on arm64**, which never reaches that
target anyway, so both architectures carry the same command line and it does
something on exactly one of them.

The **live** entry deliberately does not get it. On amd64 "try before you
install" (L14) means a desktop, and the live entry is what promises one.

### The copies

`run-phase1.py`, `run-phase2.py` and `run-phase3.py` each carry the Install
command line verbatim, with a comment in phase 1 that says why: *"If these ever
disagree, the harness is testing something the ISO does not do."* All three were
updated with the remaster. Four copies of one string is a standing invitation to
the bug that comment describes — the harnesses need to read the line off the ISO
rather than restate it, and that is not done here.

### Worth carrying

**A result on the architecture without the competing component is not a result.**
This is #12 and #23 in a third costume: an arm64 pass said nothing about amd64,
not because the code differs but because the *image* does. Whenever the two
package sets diverge — and they diverge by 979 packages — any claim about
behaviour has to name which image it was measured on.

## 50. The consumer of a unit is enabled and the producer is not — and the enable-list reads like proof

`systemctl is-enabled` was asked of a machine installed by os7-setup, booted from
its own disk with a NIC attached, on 2026-08-25:

```
systemctl is-enabled networkd-dispatcher     enabled
systemctl is-enabled systemd-networkd        disabled
systemctl is-active  systemd-networkd        inactive
```

`networkd-dispatcher` exists to run scripts when `systemd-networkd` changes an
interface's state. It is a **consumer**. It was in
`/etc/systemd/system/multi-user.target.wants/` and the thing it consumes was not
enabled at all.

The machine's actual state:

```
2: enp0s2: <BROADCAST,MULTICAST> mtu 1500 qdisc noop state DOWN
ip -o addr show    1: lo  inet 127.0.0.1/8     (and nothing else)
ip route show      (empty)
```

`qdisc noop` is the queueing discipline of an interface nothing has ever
configured. Not "DHCP did not answer" — that leaves a link UP and an empty
address. The link was never brought up, there was no route, and **nothing on the
machine reported a problem.**

**Why this is a trap and not just a bug.** Anyone diagnosing "why is this server
unreachable" looks at what is enabled. `networkd-dispatcher.service` is there,
its name contains `networkd`, and the natural reading is that networking is
configured and something else is wrong. The wrong conclusion is available before
the right question is asked.

It is the same family as #48 and #49 — a diagnostic that answers a neighbouring
question — but from a new direction: not a program reporting success without
changing anything, but a **status word about component A being read as a
statement about component B.** Two more instances turned up the same afternoon:
a peer session read a CI run's `completed/success` as "normal" without
subtracting the timestamps (it had taken four times as long), and an idle
notification about a *session* was nearly read as a statement about the *VM* that
session had started.

**The guard:** ask the producer, and ask it for behaviour rather than for
configuration. `is-enabled` is a statement about a symlink. `ip -o addr` and
`ip route` are statements about a computer. Where a unit's presence is the
evidence, name which unit does the work.

**How it got there:** the shipped image enables `networkd-dispatcher` because
Ubuntu's package does, and nothing enabled `systemd-networkd` because nothing had
ever needed to — `/etc/netplan/` is empty, there is no `cloud-init`, and on the
amd64 desktop `network-manager` takes every device and hides the whole question.
Fixed by SETUP-PLAN Phase 3b's `NetworkStep`, which enables it and then checks
the symlinks rather than `systemctl`'s exit code. L23.

---

## 51. `iw scan` escapes non-printable SSID bytes — the byte level is not the character level

A hidden network advertises a zero-length or zero-filled SSID. `iw dev … scan`
does not print those bytes; it prints them **escaped**, four characters per byte:

```
BSS aa:bb:cc:dd:ee:04(on wlan0)
	signal: -80.00 dBm
	SSID: \x00\x00\x00
```

A parser filtering `ssid.All(c => c == '\0')` therefore filters nothing. The
network reaches the picker as a row of literal backslash-x-zero-zero, which
nobody can select and nobody can remove.

Same shape as #46, where `read_text` decoded a plain hyphen as U+00AD because
eight bitmaps in the console font belong to more than one codepoint. Both times
the byte level and the character level were confused; both times the result
looked plausible.

**Evidence, and its limit.** Found by feeding a *recorded* `iw scan` to the
parser in `os7-setup --self-test` on 2026-08-25, not by scanning with a radio.
The Wi-Fi association test that exists (`run-phase3b-network.py wifi`, over
`mac80211_hwsim`) does a real scan but does not broadcast a hidden network, so
the escaping itself is still lab evidence rather than field evidence.

**The guard:** separate the parser from the command that produces the text, and
test it against captured output. `WifiScan.Parse` in
`installer/src/OS7.Setup/Model/NetworkLinks.cs` is a pure function for exactly
this reason — a parser whose only test is a wireless card is a parser tested on
one network, once.

---

## 52. `otf2bdf` scales uniformly, so a font whose em is not its cell can never hit an 8×16

Found while evaluating Cascadia Mono for the installed console
([SESSION-CASCADIA-CONSOLE.md](SESSION-CASCADIA-CONSOLE.md), SETUP-PLAN §2.8).

`build/lib/build-console-font.sh` gets an exact 8×16 out of Fixedsys Excelsior
because that font's em **is** the console cell: `unitsPerEm = 160`, ascender 130,
descender −30, so `-p 16 -r 72` gives ascent 13 + descent 3 = 16 and an advance
of exactly 8. Nothing about that is generic, and it is easy to read the pipeline
as if it were.

Cascadia's em is 2048 while its line box is 1200 × 2380. Sweeping the horizontal
resolution at a fixed point size:

```
otf2bdf -p 14 -rh N -rv N  CascadiaMono.ttf

  -rh 74  (ppem 14.39)   ascent 12  descent 3  cell 15   DWIDTH 8
  -rh 75  (ppem 14.58)   ascent 13  descent 3  cell 16   DWIDTH 9
```

The cell height reaches 16 in the same step the width leaves 8. **There is no
setting in between**, and `-rv` is not the escape hatch it looks like: it is
documented as "set the vertical resolution" and it does change the BDF's
`RESOLUTION_Y` field, but the outlines are scaled from `-p × -rh` alone. Sweeping
`-rv` 70…74 against a fixed `-rh 70` moved neither ascent, descent nor `DWIDTH`
by one pixel.

So the reachable cells for this font are **8×15 and 9×16**, and which one you get
is not a choice you make separately from the width. Taking 9×16 is not a free
escape either — it makes the large cell 18×32, and SETUP-PLAN §2.4's geometry
rule is anchored on 1280×800 giving exactly 80×25, which becomes 71×25.

**The fix is not a flag.** Rasterise straight to the cell with the two axes
scaled independently (`x_ppem = W·upem/advance`, `y_ppem = H·upem/lineBox`) and
write PSF2 directly. Same rasteriser underneath — FreeType is what `otf2bdf`
uses — but the cell is stated instead of inferred from metrics that were never
about a console.

**Also confirmed here: trap #24 is not Fixedsys-specific.** `otf2bdf` exits 8 on
Cascadia too, at every size tried, while writing a correct BDF. So the
assert-the-artefact handling in `build-console-font.sh` is the right shape for
any font, not a workaround for one.

## 53. Two files, one font version, different pixels — "2407.24" does not identify a rasterisation

Found in the same evaluation.

`fonts-cascadia-code` in the Ubuntu archive and the upstream GitHub release are
both Cascadia **2407.24**, and both report `Version 2407.024` internally. They do
not render the same. Over a 132-character sample, rasterised into identical
cells:

```
  8×16  hinting on    106 of 132 glyphs DIFFER
  8×16  hinting off     1 of 132 differs
 16×32  hinting on    113 of 132 glyphs DIFFER
 16×32  hinting off    10 of 132 differ
```

The archive ships the **variable** font; the release also ships static
instances, and only those were run through `ttfautohint` — visible in the name
table as `Version 2407.024; ttfautohint (v1.8.4)` versus a bare
`Version 2407.024`. Both files carry `fpgm`, `prep`, `cvt ` and `gasp`, so
"is it hinted" cannot be answered by asking which tables exist.

**What makes this a trap rather than a curiosity:** every obvious identifier
agrees. Same upstream version, same family name, same metrics, same coverage,
same licence. A future session swapping the source for a good reason — the ZIP
is 150 MB, or the package moved — would have no signal that it just re-rendered
every character on every console, and no coverage check would notice, because
coverage is unchanged.

Same shape as #26: the codepoint is mapped, the picture is different. The guard
is the same too — **pin the file, not the version**, and treat the source as
part of the pin. SETUP-PLAN §2.8 records the SHA256 of the exact TTF, not just
the package version.


## 57. A direct rasteriser answers every request — `.notdef` passed both coverage checks

Found while building the Cascadia PSFs
([SESSION-CASCADIA-CONSOLE.md](SESSION-CASCADIA-CONSOLE.md), SETUP-PLAN §2.8),
one step after #52 removed `bdf2psf` from that route.

`bdf2psf` will not emit a glyph the source font does not have; it leaves the
position out and logs it. Replacing it with a FreeType-based rasteriser removes
that behaviour without announcing it: **FreeType answers every request.** Ask it
for a codepoint the font lacks and it returns glyph 0 — and in Cascadia glyph 0
is a hollow rectangle, not an empty cell.

So the first build mapped `U+21B5` (absent from Cascadia's cmap) to a box, and
`psf.py verify` reported the font **complete**:

```
ok    Arrows (the rest): 4/4
```

Both of the guards that exist for this failed to fire, and neither was wrong to:

* the **coverage** check asks whether the codepoint is mapped — it is;
* the **blank** check asks whether the bitmap has ink — it has plenty.

The only signal was a contradiction between two measurements taken minutes
apart: reading Cascadia's `cmap` directly said `U+21B5` was missing, and reading
the built PSF said it was present. Nothing in the pipeline compared the two.

**Fix:** consult the source font's `cmap` before rasterising and skip what is not
there. `verify` then reports the absence as a note, which is the truth. The
one-line version of the rule, already in this file twice (#26, #46): *a codepoint
being mapped is not evidence that it is mapped to the right picture.*

Worth stating in general, because the next font conversion will meet it too:
**when a pipeline step is replaced, its silent guarantees go with it.** `bdf2psf`
was not only converting — it was also refusing, and the refusal was load-bearing.

## 58. The rasteriser is a container package, so rebuilding the container changes the console

Found while putting SETUP-PLAN §2.8's route into the build.

The Cascadia pipeline pins two inputs — the `.deb` from the archive snapshot and
the TTF inside it — and both hashes matched on every run. The output still moved:

```
same TTF, same cellfont.py, same 8x16 cell

  libfreetype 2.13.2 (host)          }
  libfreetype 2.14.2 (container)     }  41 of 409 glyphs DIFFER
```

It is not subtle where it lands. `U+0022 "` goes from two one-pixel strokes to a
solid four-pixel block, and most accented capitals shift a row. The affected
glyphs are the ones with fine detail — exactly where hinting decides things.

**Nothing in the pin could see this.** `libfreetype6` comes from the build
container, which is `FROM ubuntu:26.04` and not archive-pinned; the font pin
describes what goes *in*, and the rasteriser is not an input, it is the
machinery. So `docker build` on a different day is enough to change what every
console looks like while `os7-release.conf`, the `.deb` hash and the TTF hash all
stay exactly as they were.

That is the same rule spike S7 tested one layer up (two builds from one pin hold
identical package sets, SESSION-RELEASE-IDENTITY): **a version number is only
honest if what it names is fixed.** A pinned input does not fix an output when
something unpinned sits between them.

**Fix: pin the artefact.** `OS7_CASCADIA_PSF_SHA256_8x16` / `_16x32` hold the
SHA256 of the built PSFs, and `build-installed-console-font.sh` fails the build
when they do not match, naming the libfreetype version it found. Drift becomes a
build failure with a diff to look at, instead of a silent redraw.

**Measured and NOT a factor: architecture.** arm64 and amd64 containers on the
same libfreetype produce byte-identical PSFs, so one pair of hashes covers both.
Worth stating because the opposite would have needed two pins and an explanation
of which is authoritative.

Related, same session: `dpkg-deb -x` inside the **amd64** container on Apple
Silicon dies with `Cannot open: Function not implemented` on every file — trap
#12's `ENOSYS` again, since `dpkg-deb` shells out to GNU tar. So this script
cannot run for amd64 on this Mac, exactly like `debootstrap`. It fails loudly
rather than producing a short font, and CI is unaffected.

## 54. dconf does not know what a GSettings key is — a typo compiles, stores, and reads back correctly

The classic desktop's defaults — theme name, black background, window button
layout, which GNOME extensions are on — are a keyfile at
`/etc/dconf/db/os7.d/00-os7-classic`, compiled into a binary database by
`dconf update`.

**The claim this entry started as was wrong, and the measurement is what said
so.** The guess was that `dconf update` exits 0 for a keyfile it cannot parse.
It does not. Measured in a container against the pinned archive
(`20260824T000000Z`, `dconf-cli 0.49.0-4`):

```
well-formed keyfile          exit=0   database 339 B   both keys read back
duplicated group header      exit=0   database 442 B   both keys read back
line with no '='             exit=1   database ABSENT  "not a key-value pair"
unquoted string value        exit=1   database ABSENT  "invalid value: 0:expected value"
```

So syntax is checked, loudly, and a duplicated group header is not even an
error — GKeyFile merges the two. `set -e` in a postinst is enough for that
whole class.

**What is not checked is whether any of it means anything.** dconf is a
key-value store with no knowledge of GSettings schemas. Same container, one
keyfile with a misspelled key and a misspelled group, no syntax error anywhere:

```
[org/gnome/desktop/interface]
gtk-theme='OS7-Classic'
gtk-theme-name='OS7-Classic'        <- no such key

[org/gnome/desktop/interfase]       <- no such schema
font-name='Tahoma 9'
```
```
dconf update                             exit=0, database 446 bytes
dconf read …/interface/gtk-theme         ['OS7-Classic']
dconf read …/interface/gtk-theme-name    ['OS7-Classic']   <- stored happily
dconf read …/interfase/font-name         ['Tahoma 9']      <- stored happily
dconf read …/interface/font-name         []                <- where it was meant
gsettings get …interface font-name       'Adwaita Sans 11' <- what GNOME uses
```

Every layer reads as healthy. The package installed, `dpkg -V` is clean, the
keyfile is right there, `dconf update` succeeded, a database exists, and the
values read back — from the paths that are wrong. The desktop comes up stock
and nothing anywhere says why.

**The part worth remembering is what this did to the guard.** The first version
of `build/testing/verify-theme-package.sh` walked every group in the keyfile and
checked that each one reached the database. Against this failure it passes:
both sides of the comparison come from the same misspelled file, so it proves
the keyfile agrees with itself. That is exactly the rule at the top of this
repository — *a diagnostic must not depend on the subsystem it is diagnosing* —
being broken by the person who wrote the rule down that morning.

The independent authority is GSettings, because GSettings is what actually
reads these values, and it knows which schemas and keys exist:

```
gsettings list-schemas | grep -qx "$schema"      does the schema exist
gsettings list-keys "$schema" | grep -qx "$key"  does the key exist in it
```

Both `build/config/hooks-amd64/0090-desktop-theme-verify.hook.chroot` and
`verify-theme-package.sh` now run every `(schema, key)` pair from the keyfile
through that, which also catches the slow version of the same failure: a key
GNOME removes in a future generation, leaving a line in our keyfile that
compiles, stores, reads back, and does nothing.

## 55. `fonts-wine` contains no fonts

Windows 2000's UI font is Tahoma, which is not redistributable. Wine ships a
metrically compatible replacement under LGPL-2.1+, which is — so `fonts-wine`
looks like the obvious dependency for a classic theme.

It is not. Measured by unpacking both packages from the pinned snapshot:

```
fonts-wine_10.0~repack-12ubuntu1_all.deb        4418 B download, 56 KB installed
  usr/share/fonts/truetype/wine/tahoma.ttf   -> ../../../wine/fonts/tahoma.ttf
  usr/share/fonts/truetype/wine/tahomabd.ttf -> ../../../wine/fonts/tahomabd.ttf
  … 13 files, ALL symlinks, zero bytes of font data

wine-common_10.0~repack-12ubuntu1_all.deb    1866768 B download, 11 MB installed
  usr/share/wine/fonts/tahoma.ttf                145040 B   <- the actual font
  usr/share/wine/fonts/tahomabd.ttf              139144 B
```

A 4 KB package named `fonts-*` that installs 13 `.ttf` paths reads exactly like
a font package. It is a symlink farm, and its `Depends: wine-common` is the
only thing that makes the links resolve. Copy the files out of `fonts-wine`
alone — the obvious way to avoid putting `wine-common` on a managed corporate
desktop — and you ship 13 dangling symlinks. **fontconfig then substitutes the
default sans face and reports nothing**, which is the same silence as #26 and
#53: the request is satisfied by something that is not what was asked for.

Two consequences, both now in the build:

* `build/lib/build-desktop-theme.sh` extracts the two faces from `wine-common`
  and ships them in OS/7's own package with the LGPL notice beside them. Nothing
  called `wine` is installed on the running system.
* Neither the filename nor the package version is evidence of what a font is.
  `build/lib/ttf-family.py` reads the `name` table out of each extracted file
  and fails the build unless it says `family='Tahoma'`, `subfamily='Regular'`
  and `'Bold'` — because `font-name='Tahoma 9'` in the dconf database resolves
  by family name and by nothing else. Hook 0090 asks the same question of the
  installed image from the other end, with `fc-match`.
---


## 56. The interface name changes between installing and running, and netplan says nothing

The same machine, the same NIC, the same MAC — two names, measured 2026-08-25:

```
installing, setup medium attached      enp0s5
booted from the disk, medium removed   enp0s2
MAC, throughout                        52:54:00:12:34:56
```

Predictable interface names are derived from the PCI topology, and **the setup
medium is a PCI device**. Removing it renumbers the slots. So the name Setup sees
while it is installing is not the name the installed machine will use.

os7-setup wrote `/etc/netplan/01-os7-network.yaml` naming `enp0s5`. After the
reboot that interface does not exist, netplan matched nothing, and **netplan
accepts a match that matches nothing in silence.** The machine came up:

```
2: enp0s2: <BROADCAST,MULTICAST> qdisc noop state DOWN
ip -o addr show    1: lo  inet 127.0.0.1/8    (and nothing else)
ip route show      (empty)
```

— which is, line for line, the failure #50 describes. The screen built to prevent
it would have produced it.

**Every check was correct, and every check was about the wrong moment:**

| check | said | why it did not help |
|---|---|---|
| `--self-test` on the generated YAML | correct | it named a real interface — just not the one that would exist later |
| `netplan generate` in the chroot | a valid networkd unit | a unit that matches nothing is still a unit |
| reading that unit back for `Address=` | present | on an interface that would not exist |

**The only instrument that could see it was a machine booted with the medium
removed.** That split — `run-phase3.py boot` and `run-phase3b-network.py boot`
attach no ISO — came from spike S3 for a completely different reason: a VM that
still has the setup medium in it can boot *from the medium* and look exactly like
a successful install. It has now paid for itself twice, for reasons that have
nothing to do with each other.

**The guard:** match on the MAC, never on the name — `NetworkPlan.MacAddress`,
SETUP-PLAN L30. And the general form, which is the part worth carrying: **a
property read from the install environment is not automatically a property of the
installed machine.** The medium is part of the hardware while Setup runs and is
gone afterwards. Anything derived from PCI enumeration, device order or slot
numbering is suspect; anything derived from the device itself — a MAC, a serial,
a UUID, a by-id path — is not. `StoragePlan.Disk` already took this lesson (L12,
`/dev/disk/by-id/…` and never `/dev/sdb`); the network half had to learn it
again.

## 59. `setfont` refuses a font whose glyph POSITION 32 is not blank

Found by the vmscreen check on the installed console
([SESSION-CASCADIA-CONSOLE.md](SESSION-CASCADIA-CONSOLE.md)), and it is the
reason that check exists.

The installed machine came up showing the **8×16 kernel font**, not Cascadia at
16×32 — while `console-setup.service` was `enabled`, `active (exited)`,
`status=0/SUCCESS`. The service reported success and the screen said otherwise.

Asking `setfont` directly, on tty1, is what produced the answer:

```
# setfont /usr/share/consolefonts/os7-console-16x32.psf.gz < /dev/tty1 > /dev/tty1
setfont: ERROR setfont.c:142 try_loadfont: font position 32 is nonblank
setfont: ERROR setfont.c:154 try_loadfont: background will look funny
  exit 71

# the same command with the Fixedsys PSF
  exit 0        and `stty size < /dev/tty1` then reads  25 80
```

**`kbd` requires glyph position 32 to be empty**, because the console uses that
slot as its erase character — a screen clear paints position 32, so a font with
ink there fills the background with it. `cellfont.py` had packed the codepoints
in `psf.py` table order, which put `U+0040 @` at position 32, and the kernel
refused the whole font.

**Every check that existed was green, and every one of them was right.**
`psf.py verify` asks about coverage, about shapes that must differ, and about
cell tiling. This is a question about **positions**, and nothing asked it. The
build was green, the ISO carried the right bytes, the hash on the disk matched
the pin — and the console displayed a different font.

Same week, same class, three different axes:

| | every check correct, but about… |
|---|---|
| #57 `.notdef` | the wrong **glyph** — mapped, non-blank, and a hollow rectangle |
| #56 (os7-b1) | the wrong **moment** — the interface name before the medium was removed |
| this one | the wrong **property** — coverage and shape, never position |

None of them would have been caught by checking harder. Each needed an axis
nobody had thought to measure.

**Fix, structural rather than a guard.** ASCII now sits at position == codepoint,
so slot 32 is `U+0020` and blank by construction; 0–31 are left empty and the
rest follows from 127. `cellfont.py` also asserts position 32 is blank before
writing, so a future layout change cannot reintroduce it quietly — but the
assertion is the second line of defence, not the first.

### And then it failed again, differently

With position 32 blank, `setfont` got one step further and the KERNEL refused it:

```
setfont: ERROR kdfontop.c:240 put_font_kdfontop: ioctl(KDFONTOP): Invalid argument
  exit 71
```

`fbcon` accepts two glyph counts and no others:

```c
/* drivers/video/fbdev/core/fbcon.c, fbcon_set_font() */
if (charcount != 256 && charcount != 512)
        return -EINVAL;
```

The font had **441**. A perfectly valid PSF, and an unloadable console font.

**The number was in the repo the whole time and written down as the wrong kind
of fact.** `build-console-font.sh` passes `512` to `bdf2psf`; `psf.py` calls it
`PSF_MAX_GLYPHS`; SETUP-PLAN §2.5 says "PSF caps at 512 glyphs". Every one of
those reads as an upper bound, so a font with fewer looked comfortably inside
it. It is not a cap — it is one of exactly two permitted values, and Fixedsys
only ever worked because `bdf2psf` was told to emit 512 and pads to fill them.

`cellfont.py` now pads to 256 or 512. Measured after the change, on the running
machine: `setfont` returns 0 and `stty size < /dev/tty1` goes from `50 160` to
**`25 80`** — the reference geometry §2.4 anchors the layout rule on.

**Two refusals, one lesson, and it is not "check harder".** Both requirements
belong to the CONSUMER — kbd and the kernel — and neither is visible in the
artefact's own definition of correctness. A PSF can satisfy every property this
repo knows how to assert and still be rejected by the thing that loads it. The
only check that closes that gap is handing the artefact to the real consumer,
which here meant booting a machine and reading `$?`.

**Both are now asserted, for both fonts.** `psf.py verify` gained the two rules
as `PSF_GLYPH_COUNTS = (256, 512)` and `PSF_ERASE_POSITION = 32`, so the Fixedsys
pipeline is covered by them too — it happens to satisfy both already, because
`bdf2psf` is told 512 and pads, and puts `U+0020` at position 32. That is the
point: it satisfies them *by luck of a tool's defaults*, and nothing said so.

The guards were made to fire before they were trusted. A 441-glyph copy and a
copy with ink painted into slot 32:

```
FAIL  441 glyphs — fbcon accepts 256 or 512 and nothing else; setfont would
      report ioctl(KDFONTOP): Invalid argument                        exit 1
FAIL  glyph position 32 is not blank (it holds U+0020) — setfont refuses
      the font: 'font position 32 is nonblank'                        exit 1
```

`PSF_MAX_GLYPHS` survives as a derived alias so older references keep working,
with a comment saying it is not a maximum. SETUP-PLAN §2.5, L9 and L19 said
"caps at 512" and now say what the kernel actually does.

**And the lesson that generalises past fonts:** a build artefact can satisfy
every property its own verifier knows about and still be rejected by the thing
that consumes it. The only check that closes that gap is handing the artefact to
the real consumer. Here that meant booting a machine, and nothing cheaper would
have done.
---

## 60. `Write-Verbose` writes to STDOUT in PowerShell 7, and it breaks a JSON contract

`powershell/OS7/OS7.psm1` writes its progress with a hand-rolled
`[Console]::Error.WriteLine()`, and its header explains the contract it serves:
`os7-setup` runs `pwsh -NoProfile -Command …` and reads **exactly one JSON
object on stdout**, with progress on stderr, so the two can be told apart
(SETUP-PLAN §6.3).

That looks like something to modernise. `Write-Verbose` is the idiomatic way to
emit progress from a cmdlet, PowerShell has a verbose *stream*, and streams
other than Output conventionally go to stderr. Replacing the `[Console]` call
with `Write-Verbose` is a one-line cleanup that a reviewer would wave through.

**It is wrong, and the failure is silent.** Measured 2026-08-25, in the shipped
image (PowerShell 7.6.5, arm64), redirecting the two file descriptors of the
`pwsh` process separately:

```
Write-Verbose "V"   ->  STDOUT   "VERBOSE: V"
Write-Warning "W"   ->  STDOUT   "WARNING: W"
Write-Output  "O"   ->  STDOUT   "O"
Write-Error   "E"   ->  stderr
```

Only the error stream reaches stderr. Verbose and warning are rendered to the
host, and the host's output is stdout. So:

```powershell
function f { [CmdletBinding()] param() Write-Verbose "progress"; [pscustomobject]@{a=1} }
f -Verbose | ConvertTo-Json -Compress
```

puts this on stdout:

```
VERBOSE: progress
{"a":1}
```

which fails `json.load` outright — the installer would report that PowerShell
returned an unparseable result, about a module that did exactly what it was
asked.

**Why it would not be caught.** The pollution only appears when the verbose
stream is switched on, and nothing switches it on in the normal path: not
`--unattend`, not `run-phase3.py`, not a hand-run install. It appears the first
time somebody debugs a storage problem by adding `-Verbose` — which is to say,
at the worst possible moment, and it makes the diagnostic look like the fault.

**The rules that follow**, both now in `powershell/Zfs/Zfs.psm1` (Z5) and true
of `OS7.psm1` as it already stands:

* Machine-readable progress goes through an explicit stderr writer
  (`Write-ZfsStep` / `Write-OS7Step`). Always. That code is not a crutch.
* `Write-Verbose` is for humans, and never on a path whose stdout is somebody
  else's data channel.
* The IPC boundary suppresses the other streams by mechanism as well as by
  convention: `3>$null 4>$null 6>$null` before the pipe. A convention is a rule
  people follow; a redirect is a rule the runtime enforces.

**The general form**, which is the part worth carrying: *a stream is not a file
descriptor.* PowerShell's six streams are a host-level concept, and how a host
maps them onto fd 1 and fd 2 is the host's business — not something to infer
from the name. If a contract depends on which descriptor a byte lands on, write
to the descriptor.

---

## 61. A payload ISO lowercases its names, and the harness reported a tidy skip

Every VM harness here hands a script to the guest the same way: stage a
directory, `hdiutil makehybrid -iso -joliet` it into a small ISO, attach it, and
`mount -L OS7SPIKE /mnt` inside. `run-s3.py` has done it since Phase 0.

`run-zfs.py` staged a PowerShell module the same way — a directory `Zfs/`
containing `Zfs.psd1` — and the guest could not find it:

```
BOOTSTRAP-OK
ZFS-SELFTEST-SKIP (no module staged yet)
ALL-DONE
```

The module was on the medium. macOS, reading the same ISO, showed
`/Volumes/OS7ZFS/Zfs/Zfs.psd1`. Linux showed something else:

```
/p/payload.iso on /m type iso9660 (ro,relatime,nojoliet,check=s,map=n,blocksize=2048)

dr-xr-xr-x  zfs                 <- the directory is "Zfs" on the medium
-rw-r--r--  b.sh
-rwxr-xr-x  zfs-fixtures.sh
```

**`hdiutil makehybrid` writes no Rock Ridge**, and Linux mounted the result
`nojoliet` — so names come through the plain ISO 9660 directory records, which
Linux renders in lower case. `[ -f /mnt/Zfs/Zfs.psd1 ]` was false about a file
that was there.

**Why no harness had hit it in four months:** every earlier payload carried only
`b.sh`, `s3-zfs-luks.sh`, `s4-*.sh` — names that were already lower case, so the
mapping was the identity function and nobody could tell it was happening.

**Two things were wrong, and the second one cost the time.** The first is the
name mapping. The second is that the script tested `[ -f … ]` and, on false,
printed *"no module staged yet"* — a sentence describing a **different**
situation, one where the harness had deliberately not staged anything. A clean
skip is indistinguishable from success at a glance, and the run reported
`ALL-DONE` and exited. This is the standing shape again: the program reported a
normal outcome and the thing it was meant to do had not happened.

**The fix is to remove the class, not the instance.** The module now travels as
`module.tar` and is unpacked in the guest: a tar carries its own names, so
ISO 9660's rules and the mount options stop mattering. And when the module is
still not there, the script now prints `ls -la /mnt` and the unpack target
before giving up, so the next failure explains itself instead of being tidy.

**Carry this into any new payload:** anything with an upper-case letter, a name
longer than the ISO 9660 rules allow, or a nested directory should go through a
tar. `hdiutil makehybrid -iso -joliet` is only safe for a handful of lower-case
files at the top level, which is exactly the shape the existing spikes use and
exactly why they never revealed the limit.

## 62. `--mode ubuntu` makes live-build install the kernel, and it is not the one the package list names

**Found 2026-08-25** while implementing decision §4.2 of
[CURATION-AND-DELIVERY-PLAN.md](CURATION-AND-DELIVERY-PLAN.md) — swap
`linux-generic` for `linux-image-generic` and drop 90 MiB of kernel headers that
exist to build DKMS modules OS/7 does not build.

`build/config/package-lists/os7-base.list.chroot` was changed from
`linux-generic` to `linux-image-generic`. **The build succeeded.** The shipped
manifest then said:

```
linux-generic                        7.0.0-30.30
linux-headers-7.0.0-30               7.0.0-30.30
linux-headers-7.0.0-30-generic       7.0.0-30.30
linux-headers-generic                7.0.0-30.30
linux-image-7.0.0-30-generic         7.0.0-30.30
linux-image-generic                  7.0.0-30.30
```

Both metapackages, and every header package the change was made to remove.

**Live-build installs a kernel of its own, beside the package lists.**
`lb_chroot_linux-image` writes `"${LB_LINUX_PACKAGES}-${LB_LINUX_FLAVOURS}"`
into `chroot/root/packages.chroot`, and the derived value differs by mode. Read
back out of the generated `config/chroot`:

```
--mode ubuntu   LB_LINUX_PACKAGES="linux"         ->  linux-generic
--mode debian   LB_LINUX_PACKAGES="linux-image"   ->  linux-image-generic
```

OS/7 is `--mode ubuntu`. So the package list was adding `linux-image-generic`,
live-build was adding `linux-generic`, apt satisfied both, and nothing anywhere
was wrong enough to complain. **A package list cannot remove what live-build adds
beside it.**

**The fix is one flag**, in `build/config/auto/config`:

```
--linux-packages "linux-image"
```

and it is verified the way BUILD-NOTES #36 says to verify every other flag —
by running `lb config` and reading `config/chroot` back, rather than by
reasoning about what live-build derives.

**Why this is worth a number.** The change was measured on the pinned archive's
own dependency graph beforehand, correctly; the graph said exactly what would
happen *if the package list were the thing that decided*. It was not. The only
reason this was caught is that the two manifests were diffed rather than the
build being believed — which is the standing rule in this repository, and this is
the fourth time it has paid: an exit code is a diagnostic, and so is a package
list.

**Related:** #13 (hooks that do not run and exit 0), #36 (fourteen mirror flags,
not five — read `config/bootstrap` back), #39 (`unsquashfs` exits 0 for a file
that is not there).

## 63. A `zfs clone` does not carry the origin's local properties, and a boot environment IS its properties

**Found 2026-08-25** by spike S5, on the first attempt to activate a cloned boot
environment.

`New-OS7BootEnvironment` cloned `rpool/ROOT/<be>` and its children and inferred
what to set: *if the source is `canmount=on`, make the clone `noauto`; otherwise
leave it alone.* The clone came out like this:

```
rpool/ROOT/os7_1.0.1.0_202608252123            on        <- source was noauto
rpool/ROOT/os7_1.0.1.0_202608252123/var        on        <- source was off
rpool/ROOT/os7_1.0.1.0_202608252123/var/lib    on        <- source was off
rpool/ROOT/os7_1.0.1.0_202608252123/var/cache  noauto
```

**A clone is created the way `zfs create` is** — properties come from its place
in the hierarchy, not from the origin. And **`canmount` does not inherit at
all**: a dataset that is not told takes the default, which is `on`. So every
inference about "the source was X, so the clone is X" is wrong, in both
directions.

Two consequences, and the second is the one that stopped the spike:

* **`canmount=on` with `mountpoint=/`** is a dataset the next `zfs mount -a`
  would mount over the running root. The same for `/var` and `/var/lib`.
* **`mountpoint` was `none`**, inherited from `rpool/ROOT`, because the source's
  `/` was a *local* property and local properties are not copied. GRUB's
  `10_linux_zfs` finds boot environments by looking for `mountpoint=/`, so **the
  clone was not a boot environment at all.** `update-grub` listed the origin
  snapshot and never the clone:

  ```
  Found linux image: vmlinuz-7.0.0-30-generic in rpool/ROOT/os7_1.0.0.95_202608251919
  Found linux image: vmlinuz-7.0.0-30-generic in rpool/ROOT/os7_1.0.0.95_202608251919@os7_1.0.1.0_202608252123
  ```

**What saved the machine was the guard, not the code.**
`Set-OS7BootEnvironment` reads the generated menu and refuses to point the ESP at
an environment that has no entry in it. It refused. Without that step the ESP
would have been aimed at a dataset GRUB cannot boot, and the next start would
have been a GRUB prompt on a machine that had been working a minute earlier.

**The fix is to stop inferring.** Both properties are read off the source WITH
THEIR SOURCE and set explicitly on every clone: `mountpoint` where the source
holds it locally, `canmount` always — mirrored, except that `on` becomes `noauto`
because a new environment is inactive until it is activated. And the function
then asks ZFS what it actually holds, because `zfs clone` exiting 0 says nothing
about either property.

**The check that let it through was worse than the bug.** The harness asserted
"no dataset in the clone is `canmount=on`" with a regex anchored `^\S+\ton$`
under `re.MULTILINE` — against text from a **serial console, which ends every
line with CR LF**. `$` never matched, the assertion was green, and the clone had
three such datasets. `body_of()` now strips CR once for every check in the file,
and the assertion counts and prints the offending lines rather than testing for
absence. Compare #16: the same class of harness bug, from the other end.

## 64. `systemd-cryptsetup` moved to `/usr/bin`, and the TPM handler asked for the old path

**Found 2026-08-25**, the first time TPM2 enrolment was ever actually performed
(spike S5). Everything worked except the boot:

```
install log   New TPM2 token enrolled as key slot 1
              sealed to PCR 7
              ok       libtss2-esys
              ok       libtss2-rc
              ok       systemd-cryptsetup
luksDump      Tokens:  0: systemd-tpm2   tpm2-hash-pcrs: 7   tpm2-srk: true
initramfs     scripts/local-top/os7-tpm2      present
              usr/bin/systemd-cryptsetup      present
              usr/lib/.../libtss2-*.so.*      present
ORDER         cryptopensc, os7-tpm2, zfs, cryptroot     <- ours runs BEFORE cryptroot
```

and the machine asked for the passphrase anyway.

**`scripts/local-top/os7-tpm2` began with**

```sh
[ -x /usr/lib/systemd/systemd-cryptsetup ] || exit 0
```

**On resolute (systemd 258) the binary is `/usr/bin/systemd-cryptsetup`.** So the
handler exited at its second line, every boot, silently — and an early `exit 0`
in a local-top script is indistinguishable at boot from a machine that has no
TPM at all.

**Three checks were in place and none of them could see it.** The enrolment step
greps the initramfs listing for `libtss2-esys`, `libtss2-rc` and
`systemd-cryptsetup`; the third one matched `usr/bin/systemd-cryptsetup` and
reported `ok`. The question it asked was "is it in there". The question that
mattered was "is it at a path the handler looks in", and those are different
questions about the same string. The grep is now **anchored to exactly the paths
the handler tries**, the handler's presence is asserted separately, and the
handler *searches* the candidate paths rather than naming one.

**And the handler now says why it gave up.** Every `exit 0` prints a line to the
console first. The reason this cost a whole install-and-boot cycle to find is
that the failing path produced no output at all — the correct diagnosis was
indistinguishable from "this machine has no TPM", which is a supported state.

**The hypothesis that was wrong, recorded because it was expensive to hold:**
that our script ran *after* `cryptroot` and therefore found the disk already
unlocked. `initramfs-tools` builds `scripts/local-top/ORDER` at image-build time
with `get_prereq_pairs | tsort`, and reasoning about tsort's tie-breaking from a
Mac (whose `tsort` orders differently) predicted the opposite of the truth. The
ORDER file inside the shipped initramfs is the answer, and reading it took two
minutes.

## 65. `$from` IS `-From`: a PowerShell variable name collided with a parameter, and the error named neither

**Found 2026-08-25** by spike S5, twenty-five minutes into a VM run.
`New-OS7BootEnvironment` took its two snapshots and then died with:

```
New-OS7BootEnvironment: Cannot convert value "mountpoint" to type "System.Int32".
Error: "The input string 'mountpoint' was not in a correct format."
```

The code:

```powershell
param([string]$Name, [string]$From, [string]$Release)
...
    $from = $props[$d.Name]              # a hashtable of this dataset's properties
    $mp   = if ($from) { $from['mountpoint'] } else { $null }
```

**PowerShell variable names are case-insensitive, so `$from` is `$From`** — the
parameter. It is declared `[string]`, and assigning to a type-constrained
variable *coerces silently*: the hashtable became the string
`"System.Collections.Hashtable"`. The next line then indexes a **string** with
the word `mountpoint`, and a string's indexer wants an `Int32`.

So the message is about the right value at the wrong place, names no variable,
points at a line that is correct in isolation, and describes a type that appears
nowhere in the function. It also silently corrupted `$From` for everything after
it — the second half of the loop would have cloned from
`rpool/ROOT/System.Collections.Hashtable`.

**Two things to carry out of this:**

1. **Never reuse a parameter's name for a local**, in any case. `$From` /
   `$from` / `$FROM` are one variable, and a typed parameter turns the mistake
   into a coercion rather than an error.
2. **This is why `installer/testing/check-be-logic.py` exists.** The bug is
   three lines of decision logic and it cost a 25-minute install-and-boot cycle
   to reach. Running the real module against a fake `zfs` finds it in three
   seconds — and found a second one in the same run, where
   `(Get-ZfsProperty … -Property mountpoint).Value` trusted that exactly one
   object comes back.

**Related:** #60 (`Write-Verbose` goes to stdout and breaks a JSON contract) —
the same shape of PowerShell behaviour that is correct, documented, and lethal
in a place nobody looks.

### It happened again on 2026-08-26, and the second one was quieter

`Get-OS7PackageDrift` computed a hash into `$installed` while carrying an
`-Installed` parameter typed `[string[]]`. Same collision, opposite direction:
the string was coerced into a **one-element array**, and nothing threw.

What makes this one worth recording separately is that **every downstream
comparison went on being right**. `@('sha256:x') -eq 'sha256:x'` returns the
matching element, which is truthy, so `if ($computed -eq $Recorded)` still took
the Clean branch for a clean machine. The only thing that was wrong was the
value handed back to the caller — an array where a hash belonged — which is
invisible until somebody prints it or compares it with `-is [string]`.

`installer/testing/check-version-rule.py` caught it on its first run, by
comparing the reported hash against one computed independently in Python. Rule 2
above, holding for the second time: the class of bug is found in seconds by a
harness that asks an independent question, and not at all by one that asks the
module whether it agrees with itself.

## 67. `10_linux_zfs` lists ONE boot environment per machine, unless zsys is installed

**Found 2026-08-25** by spike S5, on its third run, after two other bugs had been
fixed out of the way.

`Set-OS7BootEnvironment` clones a boot environment, runs `update-grub`, and looks
for the clone's entry in the generated menu before pointing the machine at it.
`update-grub` said:

```
Found linux image: vmlinuz-7.0.0-30-generic in rpool/ROOT/os7_1.0.0.95_202608252004
Found linux image: vmlinuz-7.0.0-30-generic in rpool/ROOT/os7_1.0.0.95_202608252004@os7_1.0.1.0_202608252207
Found linux image: vmlinuz-7.0.0-30-generic in rpool/ROOT/os7_1.0.1.0_202608252207
```

— it found the clone — and the guard still refused, because **the menu contained
no entry for it.**

In `/etc/grub.d/10_linux_zfs`:

```sh
if [ "${section}" = "history" ]; then
    if [ "${iszsys}" != "yes" ] || [ "${iszsys}" = "yes" -a -z "${have_zsys}" ]; then
        continue
    fi
fi
```

`iszsys` is `zfs get com.ubuntu.zsys:bootfs` on the base dataset. **OS/7 has no
zsys and never will** — it was retired upstream, and the layout in SETUP-PLAN
§4.4 deliberately replaces its property-based scheme with structure. So the whole
`history` section is skipped, and `main` and `advanced` are emitted for exactly
one dataset per machine-id: the one that sorts first by `last_used`. The running
environment is handed `date +%s` by the same generator, so **it always sorts
first, and a second boot environment can never appear in a menu generated from
the first.**

**Everything downstream of that was correct and useless.** The ESP stub names an
environment (#M3), `saved_entry` names an entry, submenu paths are joined with
`>` — all of it works, and none of it can point GRUB at an entry that is not in
the file.

**So OS/7 generates its own entries.** `Set-OS7BootEnvironment` writes
`/etc/os7/grub-boot-environments.cfg` and a two-line `/etc/grub.d/09_os7-boot-
environments` that emits it, then runs `update-grub`. The entries are **built by
substitution into the running environment's own entry** rather than written from
scratch: both environments live in the same two pools, so the `search --fs-uuid`
line, the `insmod`s and the ordering are identical, and only the dataset name and
the kernel filenames differ. A hand-written menuentry would be a guess about a
bootloader; a substitution into a known-good one is not.

**Why this matters beyond activation:** with the stock generator the menu holds
only the active environment, so an environment that fails to boot leaves the
operator with no way to choose the other one from the console. A rollback that
requires a working system is not a rollback. OS/7's fragment lists every complete
environment, every time.

**Two smaller things the same code needed, both PowerShell rather than GRUB:**
`[regex]::Replace` anchors `^`/`$` to the whole string unless `(?m)` is given —
without it the id substitution silently replaced nothing and two entries claimed
the same id — and `$` in a .NET replacement string is a group reference, so a
literal one is `$$`.

**And one that only the SECOND activation could show.** Once an environment OS/7
created is the running one, `10_linux_zfs` has no `gnulinux-<dataset>-…` entry
for it — its only entry is OS/7's own `os7-be-…`. Every lookup over the menu
therefore has to know both shapes, and the one that had not been taught was the
*template* lookup, so a rollback refused with "the running system has no entry of
its own": true of the shape, false of the menu. The lesson is not the line; it is
that **a check which activates once passes while a rollback cannot run at all**,
which is why `installer/testing/check-be-logic.py` now performs both.

## 68. In PowerShell the comma binds tighter than `+`

```powershell
$wanted = @("gnulinux-" + $ds + "-", "os7-be-" + $leaf)
```

is **one** element, not two. The comma builds `("-", "os7-be-")`, adding an array
to a string joins it with `$OFS`, and the result is

```
gnulinux-rpool/ROOT/os7_b- os7-be-os7_b
```

— a single string with a space in the middle of it, which matches nothing and
reports no error. Parenthesise each element:

```powershell
$wanted = @(("gnulinux-" + $ds + "-"), ("os7-be-" + $leaf))
```

Found 2026-08-25 when a menu lookup that had passed its unit test the hour before
started returning nothing. It cost three minutes because
`installer/testing/check-be-logic.py` runs the real module on the host; in a VM
it would have cost a boot cycle. Same family as #65 and #60: PowerShell doing
exactly what it documents, somewhere nobody looks.

## 69. Sealing to PCR 7 from the installer seals against the INSTALLER's PCR 7

**Found 2026-08-25**, on the fourth S5 run, once the two bugs in front of it
(#64, and a busybox `sed` dialect) had been cleared and `cryptsetup` could
finally say what it thought:

```
Begin: Running /scripts/local-top ... OS/7 TPM: the TPM would not unlock os7_root
Please unlock disk os7_root: TPM policy does not match current system state.
Either system has been tempered with or policy out-of-date: Operation not permitted.
```

Everything is in place at that point: the token is enrolled in key slot 1 sealed
to PCR 7, the `libcryptsetup-token-systemd-tpm2.so` handler and the libtss2
libraries are in the initramfs, `/dev/tpmrm0` is there, the handler runs before
`cryptroot`, and it calls the invocation spike S4 proved. **The seal simply does
not match the machine that is trying to open it.**

**PCR 7 is Secure Boot policy, and the two boots do not measure the same one.**
`TpmEnrolStep` runs during the install, from a live session the harness starts
with QEMU's `-kernel`/`-initrd` — no EFI loader takes part. The installed machine
starts from its own ESP through `shim` and GRUB, and shim extends PCR 7 with its
own certificate measurements. Same TPM, same disk, different PCR 7.

**Spike S4 does not have this problem because it enrols from the INSTALLED
machine** — `s4-tpm-enroll.sh` runs on a booted system, so the PCR 7 it seals
against is the PCR 7 that will be presented at the next boot. Nothing in S4 was
wrong; the installer put the same code in a different world.

**So enrolment cannot be an install-time step.** It has to happen in a boot that
measures what the target boots measure, which means **first boot**: a one-shot
service that enrols and disables itself, with the passphrase available to it
exactly once. That is a Phase 4 mechanism — a unit, a state file, an idempotent
path, and a decision about where the passphrase lives for the length of one boot
— and not something to bolt onto the install.

**What the installer should do meanwhile** is say so rather than report a sealed
key that will not open. The step's own log now carries the enrolment and the
initramfs checks; the sentence it still owes the operator is that the seal is
made against the installer's measurements and will be re-made on first boot.

**Related:** #19 and #20 (what the initramfs needs), #64 (the handler's path),
S4 and S6 in `installer/spikes/`.

## 66. The installer's TPM step had diverged from the spike that proved it

**Found 2026-08-25.** `installer/spikes/s4-tpm-enroll.sh` is named in HANDOFF as
"the working version" of TPM2 unlock, and it is. `TpmEnrolStep` in `os7-setup`
was written from the same notes and did something else:

| | spike S4 | the installer step |
|---|---|---|
| unlocks with | `cryptsetup open --token-only` | `systemd-cryptsetup attach` |
| carries into the initramfs | `libcryptsetup-token-systemd-tpm2.so` + four named libtss2 | `systemd-cryptsetup` + a glob of libtss2 |
| checks the ORDER file | yes, reads it back | no |

**The token handler is the part that matters.** `cryptsetup` loads external LUKS2
token handlers from a compiled-in directory, `/usr/lib/<triplet>/cryptsetup`, and
the stock `cryptsetup-initramfs` hook copies none of them — so `--token-only`
inside the initramfs can only fail, and the installer's initramfs did not have it
at all. That is exactly what #19 and #20 are about; the step was written against
the right notes and then took a different route.

**Corrected**: the hook copies the handler and names `libtss2-esys`, `-mu`,
`-rc` and `-tcti-device` (the last is dlopened by `libtss2-tctildr` to reach
`/dev/tpmrm0`); the local-top script uses `cryptsetup open --token-only`; and the
enrolment step asserts the handler, the TCTI backend, the script and the ORDER —
the last by unpacking the initramfs it just built and reading the file, rather
than by trusting a name to sort.

**The rule this is an instance of:** *a spike is evidence, not a template* —
and the corollary that had not been written down until now is that **code which
replaces a spike has to be diffed against it**, not merely inspired by it. The
spike boots; the paraphrase had never been booted, and it did not.
## 70. Git for Windows checks the repo out with CRLF, and the shebang stops naming an interpreter

*Found 2026-08-25, on Windows 11 + WSL2 + Docker Desktop, first attempt at
`make build-amd64` on that host.*

```
$ make build-amd64
[+] Building 132.9s (7/7) FINISHED
 => => naming to docker.io/library/os7-build:amd64
env: $'bash\r': No such file or directory
env: use -[v]S to pass options in shebang lines
mkdir -p /mnt/c/.../out
docker run --rm --platform linux/amd64 --privileged ... /work/build/build.sh amd64
env: $'bash\r': No such file or directory
env: use -[v]S to pass options in shebang lines
make: *** [Makefile:126: build-amd64] Error 127
```

**Git for Windows ships `core.autocrlf = true` in its SYSTEM config**
(`C:/Program Files/Git/etc/gitconfig`) — the default of the "Checkout
Windows-style, commit Unix-style" option in its installer. Every text file is
therefore converted **on checkout**. 166 of this repo's files landed with CRLF.

`#!/usr/bin/env bash\r` does not ask for `bash`. It asks for a program whose
name ends in a carriage return, and `env` says so — but it says so as
`$'bash\r'`, which reads at a glance like it simply could not find bash.

**Nothing in the history is damaged, and that is what makes it invisible.**
`autocrlf=true` converts back to LF on the way *in*, so:

* `git show HEAD:build/build.sh | od -c` → `\n`. Every blob is clean.
* `git grep -I -l $'\r$' HEAD` → nothing. No commit contains a CR byte.
* `git status` → **clean**. The filter is symmetric, so the mangled working
  tree is byte-identical to HEAD *as far as git is concerned*.

There is no diff to find, no commit to blame, and no bad object to fix. The
corruption exists only in the files on disk, which is the only place the
interpreter ever looks.

**Two scripts failed, and only one of them stopped anything.** The first
`env:` line — the one printed *before* `mkdir`, above — is the Makefile's
`SOURCE_FACTS` shell-out to `scripts/os7-source-facts.sh`. It died into a
`$(shell …)` substitution, and **make does not check the exit status of
`$(shell …)`**: `SOURCE_FACTS` simply came out empty and the recipe ran on to
`docker run` regardless. Nothing in the log says a version lookup failed. The
build stopped only because `build.sh` had CRLF *too*.

*What that near-miss is actually worth was measured, not assumed.* With no facts
handed in, `build.sh` falls through to its `elif` and asks git inside the
container — and on this host it gets the right answer:

```
$ docker run --rm --platform linux/amd64 -v "$PWD":/work os7-build:amd64     bash -c 'git -c safe.directory=/work -C /work rev-parse --short=12 HEAD'
11dd6765983b          # identical to the host's answer, and rev-list --count = 95
```

So on a **plain checkout** the empty `SOURCE_FACTS` is survivable: this repo has
a real `.git` directory, the bind mount carries it, and the fallback is correct.
It is in a **git worktree** that the same silence turns into #43 — there `.git`
is a *file* pointing outside the mount, git cannot answer, and `build.sh`
refuses rather than inventing a version. Claude Code sessions run in a worktree
by default. The hole is not the fallback; it is that `$(shell …)` can fail
without a word, so which of those two paths you are on decides the outcome and
the log looks the same either way.

**The fix is `.gitattributes`, not a git config.** A `core.autocrlf=false` fixes
one machine, silently, until the next clone or the next contributor:

```
* text=auto eol=lf
```

`eol=lf` **overrides `core.autocrlf`**, so the repo now defends itself wherever
it is cloned, rather than depending on how each machine's Git was installed.
`powershell/Zfs/tests/fixtures/**` is marked `-text`: those are recorded real
ZFS output, and an end-of-line filter must never edit a measurement (and the
serial harness speaks CR on purpose — #16).

Renormalising an already-clean tree is a re-checkout, not an edit:

```
git rm --cached -r -q .   &&   git reset --hard
```

**Do not use `sed` or `file` to check for this on Windows.** Git Bash's `sed`
reads in text mode and **strips CR silently**: `sed -n '26,30p' Makefile | od -c`
showed clean `\n` for a file that had 162 CRs in it. The diagnostic agreed the
problem was fixed while the problem was still there — the standing rule (*a
diagnostic must not depend on the subsystem it is diagnosing*) applied to the
line endings themselves. `tr -dc '\r' < f | wc -c` and `od -c` are honest;
they read bytes.

**What proves it is fixed** is not that `make` got further. It is:

```
for f in $(git ls-files); do tr -dc '\r' < "$f" | wc -c; done   # every one 0
docker run --rm --platform linux/amd64 -v "$PWD":/work os7-build:amd64 \
  /work/build/build.sh                    # -> "Usage: ... <amd64|arm64|clean>"
```

The second is the real check: no argument, so `build.sh` reaches `usage()` and
stops. Reaching `usage()` means `env` resolved the shebang and bash parsed the
whole file — proven **inside the container that will run it**, and without
starting a build.

## 71. A local package repository is signed with gnupg 1.x code, and only amd64 has one

*Found 2026-08-25 on Windows 11 + WSL2 + Docker Desktop, native x86_64 — the
first amd64 build attempted anywhere since the desktop theme landed.*

Two failures, one after the other, from the same cause. The first:

```
env: 'gpg': No such file or directory
E: GPG exited with error status 127
```

and once gpg existed, the second:

```
gpg: key generation failed: Inappropriate ioctl for device
gpg: WARNING: "--secret-keyring" is an obsolete option - it has no effect
gpg: signing failed: No secret key
```

**What asks for gpg.** `lb_chroot_archives` builds a **local apt repository**
inside the chroot out of whatever is in `config/packages.chroot`, and when
`LB_APT_SECURE` is true it signs it — `Chroot chroot "gpg --batch --gen-key"`,
then `gpg ... -abs -o /root/packages/Release.gpg`.

**Why no arm64 build has ever met it.** `build.sh` stages the desktop theme
`.deb` into `config/packages.chroot` **on amd64 only** — arm64 is server-only
and leaves the directory empty, and an empty `packages.chroot` skips the entire
local-repository block. The one architecture that has ever produced an ISO
cannot reach this code.

**The first half is a missing package.** debootstrap installs `gpgv`, the
verify-only half of GnuPG, and never `gnupg`. Measured from the build log:
`Unpacking gpgv` once, `Unpacking gnupg` zero times. `gnupg` *is* in
`os7-base.list.chroot`, but package lists are installed at `lb_chroot` stage 62
and the signing runs at stage 52. Fixed with `LB_BOOTSTRAP_INCLUDE=gnupg`
(debootstrap `--include=`), which has **no `lb config` flag** — `lb_config`
reads it from the environment.

**The second half cannot be fixed, and that is the finding.** live-build's
signing code predates GnuPG 2:

* it passes `--secret-keyring` / `--keyring`, which **gnupg >= 2.1 ignores**, so
  the key it just made is not the key it then looks for;
* its `--batch --gen-key` parameter file has no `%no-protection`, so gpg 2.x
  tries to prompt for a passphrase, finds no tty, and fails with *Inappropriate
  ioctl for device*;
* `%secring` / `%pubring` in that parameter file are likewise obsolete.

Nothing in live-build's configuration reaches any of it.

**Three dead ends, each measured rather than reasoned about:**

| Way out | Why it is not one |
|---|---|
| `LB_APT_SECURE=false` | Not scoped to the local repo. `lb_bootstrap_debootstrap:112` turns it into `debootstrap --no-check-gpg`, so **the pinned snapshot stops being verified** — the opposite of why it is pinned. |
| A hook that runs earlier | None exists. `lb_chroot` order: `chroot_archives` **52**, `chroot_early_hooks` 57, `chroot_install-packages` 62, `chroot_includes` 77, `chroot_hooks` 78. Even the *early* hooks are five stages too late. |
| Patch `lb_chroot_archives` in the container | Carries an upstream patch that a live-build update can silently invalidate. OS/7's standing answer to "live-build cannot" is `efi-remaster.sh`: do it ourselves. |

**The fix removes the class.** `config/packages.chroot` is now used by neither
architecture, so the local-repository path cannot run at all:

* `build.sh` writes the theme `.deb` into
  `config/includes.chroot/usr/lib/os7/packages` — stage 77 copies it into the
  chroot as an ordinary file;
* new hook `0085-install-desktop-theme.hook.chroot` runs `apt-get install` on
  that path at stage 78. **`apt-get` and not `dpkg -i`**: it resolves the
  theme's Depends against the pinned archive. It then asks `dpkg -s` whether the
  install actually happened, and deletes the `.deb` so a build input does not
  ship inside the squashfs;
* installing and verifying stay in **separate** hooks — 0085 installs, 0090
  verifies — because a program that checks its own work is the failure this
  repo keeps re-learning;
* `build.sh` **refuses to build** if anything is ever staged into
  `packages.chroot` again, naming this note.

**How long it was latent, and why nobody tripped it.** The theme package landed
in `eb5d600`, which is a DESCENDANT of `c395e4c` - the commit carrying
SESSION-AMD64-FIRST-ISO.md. So `OS7-1.0.0.45-amd64.iso` was built when
`packages.chroot` was still empty (1528 packages, no theme), and the very change
that gave amd64 a desktop also gave it a build that could not finish. Between
those two commits no amd64 build ran anywhere: CI was not dispatched again,
Apple Silicon is blocked by #12, and Windows was blocked by #70. The trap was
armed for 50 commits with nothing to spring it.

**What it produced.** `OS7-1.0.0.95-amd64.iso`, 3.26 GB, **1539** packages -
the 1528 of the CI baseline plus the theme and its dependencies. Not the first
amd64 ISO (that is SESSION-AMD64-FIRST-ISO.md, built in GitHub Actions), but the
first built **locally** rather than in CI, the first on a **Windows** host, and
the first that contains the desktop theme at all. `check-image.py amd64` passes
every check against the **shipped** image - the pin holds on all six apt
sources, `os7-setup --self-test` passes chrooted into it, and `xorriso` reports
an El Torito **UEFI** boot image at `/boot/grub/efiboot.img`.

**NOT MEASURED: whether THIS medium boots.** SESSION-AMD64-EFI-REMASTER.md
measured an amd64 medium booting - firmware, GRUB, OS/7's menu - so the remaster
path is proven in general. It was not re-run here: this host has no QEMU and no
OVMF. The El Torito record says a firmware would find something; it does not say
what happens next for this build.

**Two smaller things worth carrying.** `MAKE_EXIT` was captured three times from
`wsl.exe -- bash -lc '… ; rc=$?'` and came back `0`, then empty, for builds that
had failed — the log said `make: *** Error 127` and `out/` was empty. Do not
trust an exit status marshalled back through `wsl.exe`; ask for the artefact.
And Git Bash's `sed` strips CR (#70), so neither is a reliable witness on this
host.

## 72. `systemctl enable gdm3` enables nothing, and the branch that said so had never been parsed

*Found 2026-08-25 while making "install WITH a desktop" mean "boots to one".*

The GUI half of `InstallModeStep` was two lines:

```bash
systemctl set-default graphical.target
systemctl enable gdm3 2>/dev/null || echo "    (no gdm3 to enable)"
```

**The second line cannot do what it looks like it does.** Measured by reading the
units out of the shipped amd64 squashfs:

* `gdm.service`'s `[Install]` section contains **only**
  `Alias=display-manager.service`. There is **no `WantedBy=`**, so enabling it
  adds nothing to any target's `.wants` — there is nothing to add.
* `/etc/systemd/system/display-manager.service` → `/lib/systemd/system/gdm3.service`
  is **already in the image**; the package's postinst wrote it at build time.
* `graphical.target` carries `Wants=display-manager.service`.
* `/usr/lib/systemd/system/default.target` → `graphical.target` is already the
  vendor default.

So the whole chain that makes a desktop appear is complete before the installer
touches anything, `enable` is at best a no-op, and at worst it **fails** on the
alias symlink that is already there — which is exactly what `2>/dev/null ||
echo` was hiding. The note it printed reads like information and is a swallowed
error. Meanwhile the branch checked **nothing**, in a file whose own
`TargetRoot.Chroot` says *"Every chroot script in this codebase ends by checking
its own work."* The headless branch does. This one did not.

**The worse half: no bash had ever parsed it.** `check-image.py` ran its
`--dry-run` with `"mode":"Headless"`, `InstallPlan.Mode` defaults to `Headless`,
and arm64 forces it. The `all N generated chroot scripts are valid bash` check —
the one thing standing between a typo and an install that dies mid-chroot — had
therefore never seen the GUI script at all. An unrun branch is not a working
branch, and this one is the entire difference between the two products amd64
ships.

**What was changed.** The GUI branch now proves its result the way the headless
one does: it reads `systemctl get-default` and resolves
`/etc/systemd/system/display-manager.service`, prints both, and **fails the
install** if the default target is not `graphical.target` or no display manager
resolves. Both are single symlinks that cannot be wrong on a correct image, and
the alternative to failing is handing back a machine that is quietly the wrong
one. `enable` is kept — it would repair an image that ever lost the alias — but
its exit status is explicitly ignored, because the check is what decides.
`check-image.py` now runs a **second** `--dry-run` with `"mode":"Gui"` and holds
that script to the same bar.

**Two things that could have overridden all of it, and do not.** The installed
system's `GRUB_CMDLINE_LINUX` is `boot=zfs` with an empty
`GRUB_CMDLINE_LINUX_DEFAULT` — no `systemd.unit=`, so nothing on the kernel
command line forces a target. And `os7-setup.service` has **no `[Install]`
section** (deliberately, see #33), so its `Conflicts=getty@tty1.service` is never
in a transaction on an installed machine and cannot take anything with it.

**The check was verified against a binary that fails it.** Run against
`OS7-1.0.0.95-amd64.iso`, which was built before this change, `check-image.py`
reports the GUI script as generated and as valid bash, and **FAILS** "the GUI
mode script proves its own result". A check that has never failed is a check
nobody has tested.

**STILL NOT MEASURED: an amd64 install of either kind.** HANDOFF §1 has said so
since the first amd64 ISO and it is still true. What changed here is that the
GUI branch is now generated, parsed and asserted from the shipped binary — not
that any machine has run it.

## 73. `sanoid` reports success it cannot have, and its monitor answers from a five-hour-old cache

**Found 2026-08-26**, by reading `/usr/sbin/sanoid` out of the `sanoid 2.3.0-1`
deb the archive pin resolves to, before writing anything that would depend on it
(docs/BACKUP-PLAN.md §13, M-B4). Not by hitting it — which is the point: this one
was cheap because it was looked for.

**Two separate ways the program says yes.**

*The exit code.* `sanoid --take-snapshots --prune-snapshots` ends in a bare
`exit 0` (`sanoid:144`). A `zfs snapshot` that fails is reported with perl's
`warn` — text on stderr containing the words `CRITICAL ERROR` — and never
touches the status. A destroy that fails is `warn "could not remove $snap"`
(`:412-414`) and the loop continues. So a run in which nothing was snapshotted
and nothing was pruned is indistinguishable, by exit code, from one that worked.

*The monitor.* `sanoid --monitor-snapshots` does not ask ZFS. It answers from
`/var/cache/sanoid/snapshots.txt`, and when **only** monitor flags are given —
no `--cron`, `--force-update`, `--take-snapshots`, `--prune-snapshots` or
`--cache-ttl` — the TTL is deliberately raised from 1200 seconds to **18000**
(`sanoid:69-85`):

```perl
# Allow a much older snapshot cache file than default if _only_ "--monitor-*"
        $cacheTTL = 18000; # 5 hours
```

That is upstream being reasonable about a monitoring plugin's cost. It is also a
diagnostic that can report OK about a state which stopped being true four hours
ago, and CRIT about one that was fixed three hours ago.

**What it means here.** This is the repo's standing rule arriving in a
dependency: *a diagnostic must not depend on the subsystem it is diagnosing*, and
*an exit code is a diagnostic, not evidence.* `Get-OS7BackupStatus` therefore
asks `Get-ZfsSnapshot` for creation times and never runs `--monitor-snapshots`,
and `Start-OS7Backup` counts the snapshots ZFS reports before and after rather
than reading sanoid's status. Same treatment for `syncoid`, whose exit code is
the worst outcome over all datasets and which several post-transfer steps —
sync-snapshot pruning, target-snapshot deletion, hold release — only `warn` about
and cannot reach.

**The one place sanoid's own answer IS used**, and it is used because it is the
only thing that can give it: `sanoid --readonly --take-snapshots` against a
scratch `--configdir` is what validates a rendered `sanoid.conf` before it is
installed. An unrecognised key anywhere in that file is a **fatal die**
(`sanoid:975`), not a warning, and no renderer can know the legal set — OS/7
reads it out of `[template_default]` in the shipped defaults for the same reason.

## 74. `/home/<user>` is not on a USERDATA dataset unless the account is called `os7`

**Found 2026-08-26** while deciding what a backup policy should cover. It is not
a backup bug; the backup feature is just the first thing that had to look.

```
New-OS7Storage ... -UserName 'os7'        # powershell/OS7/OS7.psm1, the DEFAULT
    -> rpool/USERDATA/os7_<suffix>   mountpoint=/home/os7
```

`os7-setup` builds its invocation with `-Root`, `-RootDevice`, `-BootDevice` and
`-BootEnvironment` — **and no `-UserName`** (`StorageSteps.cs`, the
`New-OS7Storage` command string). The account is created afterwards, in a
different step, by `useradd -m` with whatever name the operator typed. On the one
machine this repository has installed and booted that name is **`os7admin`**
(`installer/testing/run-phase3.py`).

So on that machine:

```
/home/os7        a mounted ZFS dataset containing nothing
/home/os7admin   an ordinary directory inside rpool/ROOT/<BE>
```

**Two consequences, and the second is the expensive one.**

`Restore-OS7` rolls the machine back to an earlier boot environment — which now
takes the user's home directory with it. That is precisely what SETUP-PLAN §4.4
puts USERDATA outside ROOT to prevent, defeated by a parameter that is never
passed. And no snapshot policy can cover that home without snapshotting the boot
environment, which is the one thing a snapshot policy must never do.

**Nothing here checks `/home`.** `grep -rIn "/home" installer/testing/*.py`
returns nothing: the install harnesses verify the pools, the datasets, the
bootloader and the account's ability to log in, and none of them looks at where
the account's files landed. That is why an installer that has been through
`run-phase3.py all` still has this.

**The fix is one parameter**, plus a migration for machines already installed —
a dataset created and the existing directory moved into it, which is not a
one-liner and is not safe to write blind. `Get-OS7BackupCoverage` reports the gap
on every machine in the meantime, and docs/BACKUP-PLAN.md B-Q1 holds it open.
Do not close it without running `run-phase3.py all`.

### What was written on 2026-08-26, and what is still owed

**The one parameter is passed.** `StorageSteps.PoolsAndDatasetsStep` now builds
`-UserName '<account>'` into the `New-OS7Storage` command. The name is available
there because the whole plan is validated at `ExecuteScreen.Start` and at
`--unattend`, which are the executor's only two doors, so
`plan.Account.Username` has already been through `AccountPlan.IsValidUsername`
by the time any storage step runs. That is not a violation of #45 — #45 is about
a SCREEN validating what it did not collect; this is the executor, whose
contract is a complete plan.

**And the default is gone.** `New-OS7Storage -UserName` no longer defaults to
`os7`; empty means **no home dataset is created at all**, and the result object
gained `userName` and `userDataset` so the install log records which home was
made. `--storage-only` — the one caller that legitimately has no account name —
therefore produces no `/home/<x>` dataset instead of one named after a default
nobody chose. A dataset for an account nobody has been asked for is what this
whole entry is about.

**The second half was not the parameter, and it is #78.** With the dataset
mounted at `/home/<user>` before the account exists, `useradd -m` takes its
"already exists" path: it warns, **exits 0**, copies no `/etc/skel` and changes
no ownership. The naive one-line fix therefore produces a machine whose home is
correctly placed, `root:root`, and empty — the account cannot write to it. It is
measured, and `AccountStep` now finishes the job and proves it did.

**Three checks now look at `/home`, where none did:**

| | |
|---|---|
| `AccountStep`, in the chroot | st_dev of the home against st_dev of `/`, then owner, mode and what is in it. Fails the install rather than producing the machine this entry describes |
| `run-phase3.py boot`, checks 9 and 10 | the same claim about a machine that has BOOTED, which is the only place `zfs mount -a` and `canmount` have had their say. `findmnt` names the dataset and `stat -c %d` is the second witness |
| `run-s5.py cycle` | a file written into the home **from the clone**, looked for after the rollback. The package must be gone and the file must not: one rollback, two opposite outcomes, which is the whole of §4.4 in one assertion |

**For machines already installed: `Get-OS7Home` and `Move-OS7Home`**
(`powershell/OS7/OS7.Home.ps1`). The design problem that makes the migration
more than a `mv` is that **OpenZFS has defaulted to `overlay=on` since 0.8**, so
`zfs create -o mountpoint=/home/<user>` mounts straight over the live directory
and hides every file in it, silently. So the dataset is created on a staging
path under `/run`, filled, verified against the original, and only then moved
into place — after the original has been renamed aside, never deleted, with the
boot environment snapshotted first. `installer/testing/check-home-logic.py` runs
all of that against a fake `zfs` whose datasets are real tmpfs mounts, in
seconds: 45 checks, green.

**WHAT IS STILL OWED, and it is the whole of the reason this entry is not
closed:** `./installer/testing/run-phase3.py all` has not been run. It is
`qemu-system-aarch64 -machine virt,accel=hvf` and needs the Apple Silicon host;
the work above was done on Windows. The installer is the only code path in this
repository proven to produce a machine that boots, and it has been changed. The
migration has additionally never touched real ZFS — BACKUP-PLAN B-6.

## 75. A package can enable a timer whose services are gated on a file it does not ship

**Found 2026-08-26**, reading the `sanoid` package's own postinst and units.

```
sanoid.service        ConditionFileNotEmpty=/etc/sanoid/sanoid.conf
sanoid-prune.service  ConditionFileNotEmpty=/etc/sanoid/sanoid.conf
sanoid.timer          OnCalendar=*:0/15  Persistent=true   [Install] timers.target
postinst              deb-systemd-helper enable 'sanoid.timer'      (unconditional)
                      deb-systemd-invoke start 'sanoid.service' 'sanoid.timer'
```

and the package's only `/etc` content is a `cron.d` entry that disables itself
under systemd. **There is no `/etc/sanoid/sanoid.conf` and no `/etc/sanoid`.**

So on a freshly installed machine the timer is `enabled` and `active`, fires
every fifteen minutes, and both services skip — successfully, because a failed
condition is not a failure. `systemctl is-enabled sanoid.timer` says `enabled`,
`systemctl is-active sanoid.timer` says `active`, `systemctl is-failed` says
`inactive`, and nothing on the machine has ever been snapshotted.

**Related to #33 and not the same thing.** #33 is `Conflicts=` being resolved
when systemd BUILDS the transaction while `Condition...=` is evaluated when the
job RUNS — an enabled unit with a failing condition has already conflicted its
target away. Here nothing conflicts; what is new is that the *packaging* arms a
schedule whose work is gated on configuration the package leaves to somebody
else. The shared lesson is the one that matters: **`enabled` is a statement about
a symlink, never about work being done.**

OS/7 depends on this behaviour rather than fighting it — writing
`/etc/sanoid/sanoid.conf` is what starts the schedule, and removing it is what
`Disable-OS7Backup` does. Two things follow. Hook 0090 fails the build if a
`sanoid.conf` is ever baked into the **image**, because that would start
snapshotting on the live medium against datasets only an installed machine has.
And `Get-OS7BackupStatus` reports whether ZFS holds a recent snapshot, never
whether a timer is enabled.

## 76. `.GetNewClosure()` captures a value, so `$n++` inside the closure increments a copy

**Found 2026-08-26**, by a self-test failing the first time it was run — which is
the right way round, and is the whole argument for tier 1 existing.

The Zfs self-test installs a scriptblock into the seam so a cmdlet can be run
without ZFS. `.GetNewClosure()` is mandatory there and the module already says
why: without it the block resolves its captured variables when it RUNS, by which
time the defining scope is gone, and under `Set-StrictMode` that is an error
rather than a silent `$null`.

What is easy to miss is the other half. A closure captures **the value**, so a
counter written this way never advances:

```powershell
$n = 0
$script:ZfsCommandOverride = {
    param($cmd, $a)
    $n++                                   # increments a COPY
    [pscustomobject]@{ ExitCode = ($n -eq 1 ? 0 : 1) }
}.GetNewClosure()
```

Every call sees `$n -eq 1`. The test that found it was checking
`Clear-ZpoolLabel`'s verification — which asks `zpool labelclear` a SECOND time,
because that command exits non-zero when there is nothing to clear, so a second
success means the label survived the first. With a frozen counter the fake said
"cleared" twice and the cmdlet correctly threw, which read as a broken cmdlet
rather than as a broken fake.

**Use a reference type instead.** The list the calls are already being recorded
in is one:

```powershell
$calls = [System.Collections.Generic.List[string]]::new()
$script:ZfsCommandOverride = {
    param($cmd, $a)
    $calls.Add("$cmd $($a -join ' ')")
    [pscustomobject]@{ ExitCode = ($calls.Count -eq 1 ? 0 : 1) }
}.GetNewClosure()
```

The object reference is captured; the object it points at is shared. Same family
as #60, #65 and #68 — PowerShell doing exactly what it documents, somewhere
nobody looks.

## 77. Screen 3 arrived on a row where its own `ENTER=Continue` opened a picker, and every harness walked past it with three literal DOWNs

**Found 2026-08-26**, from a report of the first amd64 ISO being driven by hand
in a Hyper-V VM: *"it sticks on the regional settings and I can't proceed."*
Nothing about amd64 or Hyper-V is involved. Screen 3 was a dead end on every
architecture from the day it was written, and three green harnesses said it was
fine.

`RegionalScreen` came up with the selection on **Language**:

```csharp
private Setting _row = Setting.Language;      // screen 3
private Setting _row = Setting.Accept;        // screen 5, the SAME box
```

The screen tells the operator two things, and both were false where the cursor
actually was:

```
 ENTER=Continue   ↑↓=Select   F3=Quit          <- the status bar
     If all the settings are correct, press ENTER.   <- the body, row 13
```

ENTER on the Language row opens the language picker — 490 entries out of
`/usr/share/i18n/SUPPORTED`. ESC closes it and returns to **the same row**, so
ENTER opens it again. And ESC on the summary is `Transition.Back`, which lands
on the licence, where ESC means *I do not agree* and quits Setup. So the two
keys the screen names are a loop and an exit, and the way forward is three DOWNs
that nothing on the screen asks for.

**Why nothing was red.** All three VM harnesses encode the workaround as a
literal:

```python
run-phase1.py   assert_region(..., (6, 6, 74, 7), ...)  # "the Language row is the selection"
run-phase2.py   for _ in range(3): q.send_key("down")
run-phase3.py   for _ in range(3): press("down")
```

`run-phase1.py` did not merely tolerate the wrong row — it **asserted** it, and
`expect_text("Language:", fg=(0,0,0))` asserted its colour too. A harness that
replays a key sequence tests the sequence, not the screen: it cannot notice that
the sequence is one no operator would find. Same family as **#45** (a screen
unreachable for a whole commit while `--unattend`, `--storage-only` and the
walker each missed it for a different reason) and the note in `DiskScreen.Layout`
about a rebuilt list that "looked like a keyboard that was not working rather
than like a bug".

**The fix is the sibling screen.** `LayoutScreen` draws the same box, ends it
with the same `The settings are correct.` row and prints the same sentence
underneath, and it already started on `Accept` — which is also what MS-DOS 6.22
Setup did, and the only arrangement in which `ENTER=Continue` is true. Screen 3
now does the same, and the three harnesses lost their DOWNs.

**And it is checked without a VM.** `--self-test` renders screen 3 and screen 5
into an off-screen frame and asserts that the row carrying
`The settings are correct.` is the one drawn black on grey. Hook 0080 runs
`--self-test` inside the chroot, so the ISO build fails if this regresses.
Verified by putting the bug back: `RegionalScreen` goes red, `LayoutScreen`
stays green, `failures=11 image-files-absent=10` — so the count no longer
matches the "every failure is an image file" note either.

**What is still owed:** no ISO has been rebuilt with this, and nobody has driven
the fixed screen 3 on a machine. The evidence here is the source, the three
harnesses, and `--self-test` on the host.

## 78. `useradd -m` does nothing at all when the home directory already exists

**Measured 2026-08-26**, on Ubuntu 26.04's own `passwd 1:4.17.4-2ubuntu3`, while
fixing #74. Three runs of the identical command, differing only in what was at
`/home/<user>` beforehand:

```
home does not exist          exit 0   home is  fresh:fresh 750   [.bash_logout .bashrc .profile]
home exists as a directory   exit 0   home is  root:root   755   []
home exists as a MOUNT       exit 0   home is  root:root  1777   []
```

and in the second and third cases, on stderr:

```
useradd: warning: the home directory /home/<user> already exists.
useradd: Not copying any file from skel directory into it.
```

**A warning, and exit 0.** That is shadow-utils behaving exactly as documented —
`create_home()` does nothing if the directory is there, and the `copy_tree` of
`/etc/skel` is inside the branch that created it, as is the `chown`. Nothing is
wrong with `useradd`. What is wrong is expecting `-m` to mean "make sure the
home is usable" when it means "make the directory if there is none".

**Why it matters to OS/7 specifically, and why it is the OPPOSITE of a corner
case here.** The fix for #74 is that `New-OS7Storage` creates the USERDATA
dataset for `/home/<user>` in Phase 2 and ZFS mounts it. So on an OS/7 install
the home directory ALWAYS exists before `useradd` runs, and this path is the
only one ever taken. The naive one-parameter fix would therefore have produced:

```
/home/os7admin   rpool/USERDATA/os7admin_<suffix>, correctly placed,
                 owned by root:root, mode 0755, and empty
```

— a home its owner cannot write to and that has no `.profile`, on a machine
where every automated check passes. That is a worse machine than the one #74
describes, arrived at by fixing #74.

**So the step that creates an account owns the home, not `useradd`.**
`AccountStep` copies `/etc/skel` when the directory is empty (and deliberately
not when it is not — `R=Repair` installs beside an existing USERDATA), chowns,
chmods to the `HOME_MODE` it READS out of `/etc/login.defs` — 0750 on this
image, not the 0755 that gets assumed — and then asks the filesystem what it
actually did: owner, mode, and how many entries are in there.

**The check for skel was wrong the first time, and running it is what said so.**
It asserted `.bashrc` unconditionally, which fails the repair case where not
copying skel is the correct behaviour. Both the correct case and the two failure
cases were exercised by extracting the generated script out of `os7-setup
--dry-run`'s log and running it against a real `useradd` in a container — the
same argument as #16 and #64: the shell an installer GENERATES is a program, and
nobody had ever run it.

Same family as #72 and #75, and the family is the largest in this file: **a
command reported success and the thing it was meant to change did not change.**

---

## 79. The setup medium boots a desktop's background workload while it installs, and the kernel writes its complaints across Setup's screen

**Reported from a Hyper-V VM on 2026-08-26**, and it is the first install this
repository has ever heard about on **amd64** — HANDOFF's table says "nothing
past the menu is measured" and this is what was past the menu. A generation 2
VM, 6 GB of RAM, a 64 GB virtual disk, booting `OS7-1.0.0.95-amd64.iso` from
the Install entry. Setup reached **"Creating the ZFS pools and datasets", 25%**,
and then, at 258 seconds of kernel time:

```
Out of memory: Killed process 1099 (networkd-dispat) total-vm:46488kB, anon-rss:4kB, …
Out of memory: Killed process 1283 (unattended-upgr) total-vm:124832kB, anon-rss:4kB, …
```

and at 492 seconds, still on the same step and the same 25%:

```
INFO: task systemd:1 blocked for more than 122 seconds.
INFO: task cron:1180 blocked for more than 122 seconds.
INFO: task DefaultAggregat:2093 blocked for more than 122 seconds.
```

**The two names in the OOM lines are the whole finding.** Nothing in `os7-setup`
starts `networkd-dispatcher` or `unattended-upgrades`. They are the shipped
image's own enabled units, running while Setup installs — and by the time the
kernel was choosing between them, they were among the largest things it was
allowed to kill.

### What the image says, asked rather than assumed

The squashfs was taken off the ISO in a container and read directly — no VM, no
boot, about four minutes:

```bash
bsdtar -xOf out/OS7-1.0.0.95-amd64.iso casper/filesystem.squashfs > fs.squashfs
unsquashfs -d x fs.squashfs /etc/systemd/system /usr/lib/sysctl.d \
                            /etc/modprobe.d /var/lib/dpkg/status
```

Three facts came back, and each is one third of the failure.

**One — the Install entry starts a full Ubuntu desktop's background workload.**
`/etc/systemd/system/multi-user.target.wants/` holds **39** units and
`timers.target.wants/` holds **15**. Among them: `unattended-upgrades.service`,
**six** `snapd` units, `packagekit`, `cups` and `cups-browsed`, `avahi-daemon`,
`sssd`, `openvpn`, `rsyslog`, `sysstat`, `apport`/`whoopsie`,
`ubuntu-advantage` — and `apt-daily.timer` with
`APT::Periodic::Update-Package-Lists "1"` in `/etc/apt/apt.conf.d/10periodic`,
which is an `apt update` downloading into a filesystem that is RAM.

`systemd.unit=multi-user.target` on the Install entry was put there to keep
gdm3 off tty1 (#49). It does that. It does **not** make the medium an
installer: everything above is in multi-user.target, which is exactly where the
command line sends it.

**Two — there is nowhere for any of it to go.** casper's writable root is a
tmpfs on the overlay, so an apt download is resident memory that cannot be
evicted, and a live medium has **no swap at all**.

**Three — the ZFS ARC had no ceiling.** `/etc/modprobe.d` and
`/usr/lib/modprobe.d` in the shipped image contain **no `zfs` options
whatsoever**, so `zfs_arc_max` is the OpenZFS default of half of physical
memory — about 2.9 GB of this machine — and Setup was about to hand ZFS a disk.

### And a fourth thing, which is why any of it was visible

The Install entry carries `quiet loglevel=0`, and the comment beside it in
`build/lib/efi-remaster.sh` said that was the kernel dealt with. **It is not**,
and the image says so in one line:

```
/usr/lib/sysctl.d/55-console-messages.conf:  kernel.printk = 4 4 1 7
```

`systemd-sysctl` applies that during boot, long before Setup paints anything, so
`console_loglevel` is back to 4 by the first frame and everything at KERN_ERR or
above lands on top of the installer. That is why an out-of-memory cascade was
legible only as a photograph of a corrupted screen: the kernel had taken the
screen, and Setup's own log — which would have carried it properly — said
nothing about memory at all, because nothing had ever asked.

This is the same shape as #25 and #62 and #67, for the third and fourth time:
**a kernel command-line parameter is a request, and the image gets the last
word.** Set it, then read back what the running system actually has.

### What was changed

Four things, in three places, and none of them touches the live entries — "try
before you install" (L14) still boots a desktop with its snapd and its cron.

* **`/usr/lib/systemd/system-generators/os7-setup-quiesce`** — a systemd
  generator, so it runs *before* systemd builds its first transaction and the
  units are never queued rather than started and stopped. It masks 62 units
  (symlink to `/dev/null` in the early generator directory) **only** when
  `os7.setup=1` is on the kernel command line. Deliberately not masked:
  `casper-md5check` (it is the check that catches a bad USB stick, and it is
  I/O rather than memory), `cloud-init` (not implicated, and casper's
  relationship with it has not been measured here), `NetworkManager` and
  `wpa_supplicant` (screen 9 needs them), `thermald`, `ufw`, `systemd-oomd`.
* **`InstallerEnvironmentStep`** — the new first step of every install, before
  `HostIdStep`, at the head of `StorageSteps.For` so that `--storage-only` gets
  it too. It writes `min(MemTotal/8, 1 GiB)` (floor 128 MiB) to
  `/sys/module/zfs/parameters/zfs_arc_max` and then **reads the file back**,
  because a `write(2)` that returned is not a ceiling that moved. On the machine
  in this note that is **742.6 MiB instead of ~2.9 GB**. It also logs
  MemTotal/MemAvailable/Shmem/SwapTotal, and warns below 4 GiB.
* **`Terminal.QuietTheKernel`** — Setup takes `console_loglevel` to 1 for as
  long as it owns the console and puts the original back on the way out, on the
  same ProcessExit/SIGINT/SIGTERM/SIGHUP guarantee as raw mode and the palette.
  Nothing is lost: the ring buffer is untouched, and `Diagnostics.KernelLog`
  copies the kernel's error-and-worse lines into Setup's own log when an install
  fails — which is where they were needed in the first place.
* **The executor logs the machine**: `MemTotal/MemAvailable/Shmem/SwapTotal`
  before the first step, every step's real duration and the MemAvailable either
  side of it, and the whole lot again at a failure. "Was it memory?" is now a
  question `/var/log/os7-setup/install.log` answers.

### What was measured about the fix, and what was not

The generator's gate was run rather than read, against four command lines:

| `/proc/cmdline` | units masked |
|---|---|
| `… boot=casper os7.setup=1 quiet` | **62**, each a symlink to `/dev/null` |
| `… boot=casper quiet splash` (the live entry) | **0** |
| `… noos7.setup=10 quiet` (the substring trap) | **0** |
| `os7.setup=1x quiet` | **0** |

The third row is the one that matters: `grep os7.setup=1` matches it, and taking
cron and snapd away from a session nobody asked to install from is a failure
that would never be looked for. Hook `0070-installer-quiesce.hook.chroot` runs
all of it again inside the chroot at build time, plus the mode, the CR check
(#70) and a count of how many of the 62 names resolve to a real unit — a list of
typos passes every other check there is.

**NOT MEASURED: no ISO has been rebuilt and no install has been run.** Every
claim above about the fix is a claim about code and about a squashfs; the claim
about the *failure* is a claim about a computer. What settles it is a fresh
amd64 build and an install in the same VM — and the first thing to look at
afterwards is `/var/log/os7-setup/install.log`, which now carries the numbers
this note had to go and find by hand.

**And one thing this note cannot answer**: whether that VM really had 6 GB.
Hyper-V's Dynamic Memory gives a guest its startup allocation and grows it only
if the guest onlines what the balloon hot-adds, so "configured with 6 GB" and
"MemTotal says 6 GB" are different sentences. `Get-VM` needs Hyper-V
Administrator rights, which the session that found this did not have. It is
why `InstallerEnvironmentStep` logs `MemTotal` rather than trusting anybody's
recollection of a dialog box.

## 80. Microsoft's own tools disagree about which `/etc/os-release` field names the distribution — and OS/7 branded the one Arc reads

**Measured 2026-08-26**, by downloading Microsoft's code rather than by hitting
the failure, because [../CLAUDE.md](../CLAUDE.md) requires anything touching OS
identity to be checked against Microsoft's live material first. It belongs in
this file anyway: the ISO in `out/` ships the broken value today, and the only
reason nobody has hit it is that nothing in this repository has ever enrolled a
device.

D8 decided the product identity may brand `NAME` and `PRETTY_NAME` while `ID`,
`ID_LIKE` and `VERSION_ID` stay Ubuntu's, on the grounds that Intune's "Allowed
distributions" rule matches on `ID`. Hook 0075 asserts exactly that, in both
directions, and passes.

**`ID` is not the field the Azure Arc onboarding script reads.**
`https://aka.ms/azcmagent`, 1014 lines,
`sha256 4a8ecb57997d12ed9f2c5fb9c0370e60c92e8a980e6092b47d562b073643682b`:

```sh
372   distro=$(grep ^NAME /etc/os-release | awk -F"=" '{ print $2 }' | tr -d '"')
597   *buntu*)
749   exit_failure 133 "$0: unsupported Linux distribution: ${distro}:..."
```

`NAME="OS/7"` matches no arm of that `case`, so the script exits 133 having
never looked at `ID=ubuntu`.

And the Intune agent reads a third set. Strings in
`intune-portal_1.2607.4-resolute_amd64.deb` —
`sha256 5978332c7eee9af07be686f34c6616f84677784d73c5d20934534a71a358d38b`, the
version the amd64 image already ships:

| Binary | reads |
|---|---|
| `intune-agent`, `intune-portal` | `/etc/os-release`, `/usr/lib/os-release`, and `ID`, `VERSION`, `VERSION_ID` — plus `PRETTY_NAME`, through a function called `tryReadPrettyName` |
| `intune-daemon`, `pam_intune.so` | none of it |

Three consumers, three different field sets, and **the field D8 chose to protect
is not the one either script keys on first**. There is no hardcoded distribution
allowlist anywhere in the agent — the only `ubuntu` literals in 11 MB of binary
are `/run/mnt/ubuntu-seed` and `/run/mnt/ubuntu-boot`, inside the *encryption*
check. It reports `OSDistribution` and `OSVersion` to the service and the
service decides, so the value that actually matters is one the machine cannot
observe.

**The reusable part is the general shape:** `/etc/os-release` looks like a schema
and behaves like a folk convention. `os-release(5)` says what each field *means*;
it does not say which one a given program will use, and three programs from one
vendor picked three answers. A design that protects "the field Intune matches
on" is protecting a guess.

So the fix is not to protect a different field. It is to stop the product
identity depending on any single one — [IDENTITY-PLAN.md](IDENTITY-PLAN.md) I1:
every user-facing surface reads `/usr/lib/os7/release.json`, which no Microsoft
component reads, and `os-release` carries only what has to be there.

Two things that keep this from being bigger than it is, and both have to be
said, because either one alone misleads:

* **OS/7 does not run that script.** Hook 0040 caches the `azcmagent` `.deb` and
  Phase 3 installs it. What breaks is the path Microsoft's own documentation
  tells an administrator to take.
* **The script rejects 26.04 anyway**, at `-eq 24`, for reasons that have
  nothing to do with branding. A green Arc install today would therefore prove
  nothing, and a green one after Microsoft adds 26.04 would expose this
  immediately. Do not read the first as evidence about the second.

Same family as #38: a check produced a confident answer to a question it was not
actually asking.

---

## 81. Handing a shell program to `sh` from Windows Python: three ways, three wrong error messages

**Measured 2026-08-26**, writing the shell arm of
`installer/testing/check-version-rule.py` — a harness that sources
`build/lib/version-rule.sh` and asks it to render eight version strings. The
library was correct the whole time. Getting it *into* a shell took three
attempts, and **not one of the three errors named the actual problem**:

| How | What it said | What it was |
|---|---|---|
| `sh -c <program> sh <lib> <args…>` | `os7_short: command not found` | Python quotes the program for the Windows command line and the MSYS shell re-parses it with different backslash rules. The `\t` in `printf`'s format shifted the quoting far enough that **`$1` arrived empty**, so `. "$1"` sourced nothing. Reads like a broken library; was a broken argument. |
| a temp script file | `…/drive-version-rule.sh: No such file or directory` | `tempfile.mkdtemp()` returned `C:/Users/BASTIA~1/…` and the shell cannot open an **8.3 short name**. |
| `sh -s` with the path as `$1` | `…/version-rule.sh: No such file or directory` about a file `ls` finds | depends on **which** shell got picked. `/usr/bin/sh.exe` opens `C:/…` happily; the `bin\bash.exe` wrapper that a PowerShell `PATH` finds instead does not — and `shutil.which("sh")` returns different answers depending on whether Python was started from Git Bash or from PowerShell. |

And a fourth, hit on the way: `subprocess.run(input=…, text=True)` wraps the
pipe in a `TextIOWrapper` with `newline=None`, which **translates `\n` to
`os.linesep` on write**. On Windows the shell therefore received the program
with CRLF, `. "$1"` became `. "$1"\r`, and the path it could not open was the
right path with a carriage return glued to the end. Same family as **#70**,
where a CRLF checkout stopped a shebang from naming an interpreter: the
carriage return is invisible in every error message it causes.

**What works:** put both the library and the driver on **stdin** (`sh -s`),
encode the bytes yourself, and let nothing but plain arguments cross the
boundary — no program text, no paths.

```python
p = subprocess.run([sh, "-s", *args], input=program.encode("utf-8"),
                   capture_output=True)          # bytes, NOT text=True
```

**The general rule, and it is not a Windows rule:** *the Windows/POSIX boundary
reports every one of its own failures as a failure of the thing on the other
side.* A harness that cannot run where the code is edited eventually reports NOT
CHECKED forever, so it is worth crossing properly — but budget for the fact that
the first three error messages will send you after the wrong file.

## 82. The OS7 module's IMPORT crossed the line #38 draws for hooks, and no ISO could be built for a day

**Found on 2026-08-26** by the first ISO build since the backup feature landed.
Hook 0060 failed:

```
OS/7 hook 0060:   OS7: FAILED: The term 'Join-Path' is not recognized as a name
of a cmdlet, function, script file, or executable program.
```

Every build after `3a25763` (2026-08-26 00:17) would have failed the same way.
Nobody saw it because **nobody built one in between** — the last amd64 ISO is
`11dd6765`, 2026-08-25 19:35, and the Mac that builds arm64 was not in the room.

#38's rule is written about hooks:

> A build-time hook may `Import-Module` by path and inspect what it exports. It
> must not CALL anything that needs a bundled cmdlet.

Hook 0060 has always obeyed it and its comments say so: `Get-Command`, which is
compiled into the engine, and `[Console]::WriteLine`, which is .NET. It touches
nothing that has to be autoloaded by name out of `$PSHOME/Modules` — the lookup
#14 mangles inside `chroot(2)`.

**The module moved the work across the line on the hook's behalf.** The backup
feature added a loop at MODULE SCOPE that dot-sources the five parts:

```powershell
foreach ($part in @('OS7.Backup.ps1', …)) {
	$file = Join-Path $PSScriptRoot $part          # ← runs during Import-Module
	if (-not (Test-Path -LiteralPath $file)) { … }
	. $file
}
```

`Join-Path` and `Test-Path` are both `Microsoft.PowerShell.Management`, both
autoloaded by name. So `Import-Module` itself became the forbidden call, and it
did so **without anybody editing a hook**. The note considers a hook calling a
function; it did not consider the module doing the calling before the hook has
run a statement of its own.

The fix is that a module staged into an image must have an import path that
needs nothing looked up by name:

```powershell
$file = [System.IO.Path]::Combine($PSScriptRoot, $part)
if (-not [System.IO.File]::Exists($file)) { … }
```

`[System.IO.Path]` and `[System.IO.File]` are .NET types. They are always
present and are never resolved through `PSModulePath`.

Every other statement at module scope in the six files was audited at the same
time: they are string and array assignments, plus `Set-StrictMode`, which is
`Microsoft.PowerShell.Core` and compiled in. `Test-OS7Backup` is 63 passed,
0 failed with the change, and the ISO that follows this note builds.

**The general shape, and it is the one worth carrying:** #38's rule bounds what
a HOOK may do, and a hook's `Import-Module` is only as safe as the module's own
top level. A rule about a caller is not a rule about everything the caller
reaches. When the rule is "do not need an autoloaded cmdlet", the import path of
every module in the image is inside the rule.

### It happened again on 2026-08-28, and this time it became a check

The merge that brought Active Directory and the update train onto one `main`
produced a tree whose ISO build died in the same place, with the same sentence
and a different cmdlet:

```
OS/7 hook 0060:   OS7: FAILED: The term 'Sort-Object' is not recognized as a name
of a cmdlet, function, script file, or executable program.
```

`OS7.DirectoryObject.ps1` builds the attribute set a group membership is read
with as the union of three lists, and did it with `| Sort-Object -Unique` in a
statement at module scope. `Sort-Object` is `Microsoft.PowerShell.Utility`,
autoloaded by name, and this note is about exactly that.

**It was not the merge's doing.** The line is byte-identical on
`pre-consolidation-main`, so `main` had been unable to build an ISO since the
Active Directory commit — and nobody knew, because no ISO was built in
between. That is this note's own first paragraph happening a second time, to a
reader who had the note.

### The reproduction, which is where the check came from

The chroot condition is one variable:

```powershell
$PSModuleAutoLoadingPreference = 'None'
Import-Module ./powershell/OS7/OS7.psd1 -Force -ErrorAction Stop
```

On the broken tree that returns the build's error **word for word**, in under a
second, with no container and no ISO. On the fixed tree all six modules import.

### The fix, and the guard

The union is built with a `HashSet[string]` and a `List[string].Sort(comparer)`
instead — .NET types are always present and are never looked up by name, which
is the same move #82 already made for `[System.IO.Path]`. The value is unchanged
and was diffed against the old one: 29 attributes, same order.

`check-ps-traps.py` now holds this as its **third** trap, at baseline 0. It asks
the parser for every `CommandAst` outside every `FunctionDefinitionAst`, then
asks `Get-Command` which module the name belongs to and passes anything from
`Microsoft.PowerShell.Core`. Two things are deliberately not lists in the file:
the safe modules (asked of `Get-Command`) and the names the tree itself defines
(collected by the parser in a pre-pass). A hand-written list of either would
agree with the code instead of checking it.

It was run against `pre-consolidation-main` before being trusted, and goes red:

```
  #82 - a cmdlet called at IMPORT scope, which the build chroot cannot autoload
      OS7.DirectoryObject.ps1:70  Sort-Object  (Microsoft.PowerShell.Utility)
      #82: WORSE — 1, baseline 0
```

**Three ISO builds have now been lost to this one rule.** The lesson the first
two did not produce is that a rule which only lives in a note gets re-broken by
somebody who has read the note; the scan costs a second and the note costs a
build.

## 83. `ldconfig -p | grep -q` under `pipefail` is a race, and it failed a build over a library that was there

**Measured on 2026-08-26.** Hook 0080 stopped an amd64 build with

```
OS/7 hook 0080: no libicu in the image - os7-setup cannot start.
```

and the same build's log says, four hundred lines earlier,
`Setting up libicu78:amd64 (78.2-2ubuntu1)`, and in hook 0020,
`libicu78 is already the newest version`. The library was installed. The check
was wrong. The line was:

```sh
set -euo pipefail
…
if ! ldconfig -p | grep -q 'libicuuc\.so'; then
```

`grep -q` exits at its first match and closes the pipe. Read out of the
**previous shipped image**, `ldconfig -p` there is:

| | |
|---|---|
| entries | 893 |
| bytes | **75 100** |
| pipe buffer | 65 536 |
| `libicuuc` at | entry 437, **34 915 bytes in** |

So `grep` leaves with roughly ten kilobytes still unwritten, `ldconfig` takes
SIGPIPE for them, and `pipefail` makes the pipeline's status **141**. The `!`
reads 141 as "no libicu". Whether it happens at all depends on scheduling —
which is why the line stood for months and then failed, on an image that had got
*smaller*.

The mechanism was confirmed on its own (`yes | grep -q y` → 141 under
`pipefail`) and the sizes above are why it applies here and to nothing else in
the build: every other `| grep -q` pipes `ldd` on one binary, `head -c 2`,
`systemctl show -p` or `gsettings list-keys`, all far below the buffer.

**Two of this repository's standing rules were broken by one line**, and they
are the two BUILD-NOTES keeps restating:

* *A cache is a diagnostic.* `/etc/ld.so.cache` is a cache; the library file is
  the thing itself.
* *An exit status is a diagnostic.* This one was reporting on a signal, not on
  the question that was asked.

The check now globs the library directories, which cannot be poisoned by
`pipefail` and is what `dlopen` does anyway — those are default search paths. It
was checked both ways in a `resolute` container: MISSING before `libicu78` is
installed, PRESENT after, and 0 under `set -euo pipefail`.

**And the check was never the proof.** Twenty lines below it, hook 0080 runs
`os7-setup --self-test` — a .NET binary built `InvariantGlobalization=false`,
which aborts before `Main` without ICU. The `ldconfig` line exists so that the
failure reads as a missing package instead of as a crashing installer, which is
exactly the job it had stopped doing.

---

## 84. GNOME 50 will not draw 1-bit text, and the setting that asked it to was a theme default

**Measured on 2026-08-26**, from screenshots of a booted amd64 machine plus
renderings taken outside the desktop.

`os7-desktop-theme` shipped, in `/etc/dconf/db/os7.d/00-os7-classic`:

```ini
font-antialiasing='none'
font-hinting='full'
font-name='Tahoma 9'
```

with the stated reason that 1-bit text is what makes a small UI font look like
1999 rather than like a blurry modern one. On screen, body text in
`gnome-initial-setup` came out with whole vertical stems missing — `Upgrade`
read as `Uograde`, `Ubuntu` as `Jountu`, `Free` as `-ree`. Headings, buttons and
the window title were fine.

**The first thing that was measured is where the fault is NOT.** The shipped
`tahoma.ttf` was pulled out of the image and re-rendered outside the desktop
entirely:

| renderer | sizes | modes | result |
|---|---|---|---|
| FreeType via Pillow | 12 px | mono, grayscale | legible, both |
| Pango/Cairo | 12 px | `antialias=NONE` × `hint_metrics` on **and off** | legible, all three |
| Pango/Cairo | 8, 9, 10, 11, 12, 13 px | mono and grayscale | legible at every size |

Twelve renderings, none of which reproduces the damage. So nothing in the font,
in fontconfig, in FreeType or in Pango is broken, and "the Wine Tahoma clone is
badly hinted" — the obvious first answer, and the one this note exists to
close — is wrong.

**What separates the broken text from the intact text is the toolkit.** On the
same screen, at the same size, with the same font:

| surface | toolkit | result |
|---|---|---|
| `gnome-initial-setup` body text | GTK 4 / libadwaita | stems missing |
| `intune-portal` window | GTK 3 | crisp, correct |
| Shell panel labels | Clutter | thin, washed out |

GNOME 50 draws text through a GPU glyph atlas. A grayscale glyph carries partial
coverage, so a stem that lands between two pixels survives as two grey pixels. A
1-bit glyph has no partial coverage to spend: the same stem is either one hard
pixel or nothing, and every stage downstream — the atlas, a fractional glyph
origin, a scaled VM console — is one more chance for it to round to nothing.
GTK 3's cairo path positions glyphs on integer pixels and never gives it that
chance, which is why the one non-GTK-4 window on the screen looked right.

**The rule this breaks.** `font-antialiasing='none'` is not a rendering hint
that GNOME may honour approximately; it is an instruction to throw away the only
information later stages can use to be approximately right. The classic look
does not depend on it: the palette, the bevels, the square corners and the
metrics all survive `grayscale` untouched.

**Fixed** by `font-antialiasing='grayscale'` in the same keyfile, with
`font-hinting='full'` unchanged. Verified by hook 0090 reading the key back out
of the compiled dconf database, and by `check-image.py` reading it out of the
shipped ISO.

**NOT verified on a machine at the time of writing.** The one-line check that
settles it, on the booted VM, is:

```bash
gsettings set org.gnome.desktop.interface font-antialiasing grayscale
```

which takes effect immediately and needs no rebuild.

---

## 85. A theme can be installed, verified, and never loaded — because the session mode ships its own stylesheet

**Measured on 2026-08-26** out of the shipped `OS7-1.0.0.109-amd64.iso`.

Hook 0090 reported the classic desktop verified: `os7-desktop-theme` installed,
`/usr/share/themes/OS7-Classic/gnome-shell/gnome-shell.css` present, all four
GNOME Classic extensions present and declaring the right shell generation,
`/etc/dconf/db/os7` compiled, every key reading back the value it was given.
Every one of those statements was true. The desktop on screen had a **black
Ubuntu panel**, an Ubuntu `ding` desktop-icon layer, and none of the theme's
colours.

The image says why:

```
/usr/share/gnome-shell/modes/ubuntu.json
  "stylesheetName":    "Yaru/gnome-shell.css"
  "themeResourceName": "theme/Yaru/gnome-shell-theme.gresource"
  "enabledExtensions": [ ubuntu-dock, ubuntu-appindicators, ding,
                         tiling-assistant, snapd-prompting,
                         snapd-search-provider, web-search-provider ]

/usr/share/glib-2.0/schemas/10_ubuntu-settings.gschema.override
  [org.gnome.desktop.session]
  session-name = "ubuntu"
```

GDM reads `org.gnome.desktop.session session-name` to choose the session for a
user who has not chosen one. `00-os7-classic` set sixty-odd keys and **did not
set that one**, so every first login landed in the Ubuntu session — and a
session mode's `stylesheetName` is not a default that a user theme can be relied
on to beat. The theme was on disk, selected, and never asked for.

**The shape of the mistake is the interesting part**, and it is one this
repository has hit before in other clothes (#62: the package list did not decide
which kernel was installed). *Every declaration was satisfiable on paper and
satisfied — and the thing they were declared about was decided somewhere else.*
Hook 0090 could check that the theme was installed. It could not check that
anything would load it, because nothing it looked at knew.

**Fixed** by `[org/gnome/desktop/session] session-name='gnome-classic'` in the
same keyfile. `modes/classic.json` sets no stylesheet and no theme resource,
forces the light colour scheme, and enables exactly the four extensions the file
already asked for.

**And a second check was added, because the first one is not enough.** A session
name that names nothing is the silent half of the same bug: dconf stores any
string, GDM falls back without a word. Hook 0090 now also asserts that
`/usr/share/wayland-sessions/gnome-classic.desktop` and
`/usr/share/gnome-shell/modes/classic.json` exist, and `check-image.py` asserts
both against the shipped ISO.

**What is deliberately NOT fixed.** `ubuntu-session`, `ubuntu-settings` and
`gnome-shell-ubuntu-extensions` stay on the image. `gdm3` **Depends** on
`ubuntu-session`, so the Ubuntu session and its Yaru stylesheet cannot be
removed while GDM is the greeter. They are inert once the default names a
different session, and inert-and-present is a state a support case can inspect;
a curated desktop package set with something missing is not.

---

## 86. `/etc/profile.d` is read by login shells, and a terminal window is not one

**Measured on 2026-08-26** out of the shipped `OS7-1.0.0.109-amd64.iso`.

OS/7 hands interactive human sessions to PowerShell from
`/etc/profile.d/95-os7-powershell.sh`, written by hook 0050. That is a
deliberate design and it is a good one: `bash` stays the login shell in
`/etc/passwd`, so cron, systemd units, dpkg maintainer scripts and Intune's
bash-based compliance scripts all keep working, and only real interactive
humans get `exec /usr/bin/pwsh`. On the console and over ssh it works — the
repository has watched it work.

On the desktop it never ran. Three facts, each ordinary:

| | |
|---|---|
| `/etc/profile.d/*.sh` is sourced by | `/etc/profile`, which **only a login shell reads** |
| a terminal emulator starts bash as | an interactive **non-login** shell |
| a non-login interactive bash reads | `/etc/bash.bashrc` |

and the fourth, which is the one that closes it: **`/etc/bash.bashrc` on this
image sources nothing at all.** 79 lines, no `.d` loop, no `source`, no `.` —
Debian ships no drop-in directory for it. So the hand-off had no path into a
GUI terminal, and nothing anywhere reported a problem, because from every
component's point of view nothing had gone wrong.

**And there were two terminals.** OS/7's amd64 package list names
`gnome-terminal`; `ubuntu-desktop-minimal` **Recommends** `ptyxis`, which
Ubuntu 26.04 ships as its terminal. Both register `x-terminal-emulator` at
**priority 40**, so the winner was decided by sort order rather than by anyone,
and on the shipped image it was:

```
/etc/alternatives/x-terminal-emulator -> /usr/bin/ptyxis
```

while OS/7's `favorite-apps` named `org.gnome.Terminal.desktop`. Three places
naming a terminal and two answers between them.

### The fix, and why it is one boolean

```ini
[org/gnome/terminal/legacy/profiles:/:b1dcc9dd-5262-4d8d-a863-c897e6d979b9]
login-shell=true
```

`login-shell=true` makes the terminal start bash the way a console login does,
so the **same** drop-in runs, with the same five guards and the same
`OS7_NO_PWSH` opt-out. The obvious alternative — `use-custom-command=true`,
`custom-command=/usr/bin/pwsh` — was rejected: it skips `/etc/profile`
altogether, so `PATH`, the locale and the .NET environment would all be missing
inside the window, and the opt-out would not exist.

`ptyxis` is purged and pinned, and `x-terminal-emulator` is `--set` to
`gnome-terminal.wrapper` — which is not belt-and-braces for the purge: `--set`
moves the link to **manual** mode, so a future package registering at priority
41 cannot quietly take the terminal back.

**The UUID is read, not copied.** `b1dcc9dd-5262-4d8d-a863-c897e6d979b9` is
gnome-terminal's built-in default profile, and the image was asked:

```
gsettings get org.gnome.Terminal.ProfilesList default
  -> 'b1dcc9dd-5262-4d8d-a863-c897e6d979b9'
```

Hook 0090 asks the same question at build time, because if a future
gnome-terminal changes it, `login-shell=true` lands in a profile nobody opens —
stored, readable, and inert.

### Two checks that had to be repaired to make this checkable

**A relocatable schema is not a path with dots in it.** Hook 0090 verifies every
key in the dconf keyfile against `gsettings`, by turning the group into a schema
name with `s|/|.|g`. For a per-profile terminal setting that produces
`org.gnome.terminal.legacy.profiles:.:<uuid>`, which is not a schema — the check
would have reported "no such schema" about a group that is perfectly correct.
A check that fails on right answers gets deleted, and then it stops catching the
wrong ones. It now carries a small explicit table mapping a group prefix to the
schema it instantiates, and asks `gsettings list-keys SCHEMA:PATH`.

**And then it failed on a right answer anyway**, one build later, for a second
reason inside the same repair — worth recording because the two look identical
from the log. The new branch confirmed the schema existed by looking for it in
`gsettings list-schemas`, and it is not there:

```
gsettings list-schemas             | grep -cx org.gnome.Terminal.Legacy.Profile  -> 0
gsettings list-relocatable-schemas | grep -cx org.gnome.Terminal.Legacy.Profile  -> 1
```

The two lists are **disjoint**: `list-schemas` reports only schemas with a fixed
path. Build `1.0.0.114` died on `no such relocatable schema:
org.gnome.Terminal.Legacy.Profile` about a schema that was installed, listed and
answering `list-keys` correctly in the same hook eight lines further down.
Measured against the shipped image before the next build rather than after it.

**The hand-off itself had never been proven anywhere.** Hook 0050 wrote a file
and stopped; the evidence that it worked was a human looking at a console once.
It now runs the mechanism:

```sh
printf '$PSVersionTable.PSVersion.ToString()\nexit\n' | bash --login -i
```

If the hand-off fires, what reads those lines is PowerShell and it answers with
its own version, which must equal `OS7_PWSH_VERSION` from the release pin. If it
does not, bash reads them and fails. The opt-out is checked the same way:
`OS7_NO_PWSH=1` must still answer with `$BASH_VERSION`.

This runs under `chroot(2)`, where PowerShell's module **discovery** is broken
(hook 0020 documents that at length). `$PSVersionTable` is an automatic variable
compiled into the binary rather than a cmdlet from the module tree, which is why
it is the expression used here — confirmed against the shipped image before the
check was written, not after it failed.

### The surface this does not reach

VS Code's integrated terminal runs `$SHELL` — `/bin/bash` from `/etc/passwd` —
as a non-login shell, and VS Code has no system-wide settings file. Making
*that* PowerShell means either `terminal.integrated.defaultProfile.linux` in a
per-user `settings.json`, which never reaches the home directories `authd`
creates for Entra ID accounts, or overwriting `base-files`' `/etc/bash.bashrc`
conffile, which would then fight every `base-files` upgrade. Neither was done.
It is named here so that it is a known gap rather than a surprise.

---

## 87. `whoopsie-preferences` is a hard dependency of GNOME Settings, and purging it took the whole desktop

**Measured on 2026-08-26**, by a hook that failed a build on purpose.

Hook 0035 removes the Ubuntu onboarding, telemetry and crash reporting from the
amd64 desktop. Its header records a measurement for every name in its list:
each is a **Recommends** of `ubuntu-desktop-minimal` and nothing Depends on it.
That measurement was correct for every name in it. The build still ended with:

```
OS/7 hook 0035: FAIL: ubuntu-desktop-minimal was removed as collateral
OS/7 hook 0035: FAIL: gnome-shell was removed as collateral
OS/7 hook 0035: FAIL: gdm3 was removed as collateral
```

because the list contained one name that had **not** been measured:
`whoopsie-preferences`, added beside `whoopsie` because it is obviously the same
feature. It is not the same package.

```
gnome-control-center     Depends: whoopsie-preferences
gnome-shell              Depends: gnome-control-center
ubuntu-desktop-minimal   Depends: gnome-control-center
gdm3                     Depends: ubuntu-session -> gnome-shell
```

Simulated afterwards, one name at a time, against the shipped image:

| purged alone | packages removed |
|---|---|
| `gnome-initial-setup` | 1 |
| `whoopsie` | 1 |
| `apport` | 3 |
| `ubuntu-docs` | 2 |
| **`whoopsie-preferences`** | **18, including gnome-shell, gdm3 and gnome-control-center** |

`whoopsie-preferences` is the D-Bus service that stores the "send error reports"
preference, which the Settings Privacy panel talks to. With `whoopsie` itself
purged there is nothing for it to enable, so it stays, inert, and the desktop
stands up.

### The mistake is not the package, it is where the list stopped

Reverse dependencies were measured for the packages that were in the list at the
time. Then one more was added from the same family, and the measurement was not
re-run. Everything the header said stayed true, and the header stopped
describing the code.

### And the check that caught it was the weaker of the two possible checks

The hook had a survivor list — `ubuntu-desktop-minimal`, `gnome-shell`, `gdm3`,
`nautilus`, … — checked **after** the purge. It worked here only because
somebody had thought to name gnome-shell. A cascade into something nobody
listed would have shipped.

So the hook now asks apt what it would do **before it does it**:

```sh
SIM="$(apt-get -s purge "${PRESENT[@]}")"
# the set apt would remove must be EXACTLY the set asked for
# and apt must need to install NOTHING
```

Both halves matter. The second is not redundant: the failing transaction wanted
to **install** `notification-daemon` and `policykit-1-gnome`, because
`gnome-shell` *Provides* those and was about to be taken away. An `Inst` line in
a purge simulation is a cascade wearing a different hat, and it is visible
before anything is removed.

The corrected list was then simulated in full: exactly the thirteen named
packages removed, nothing installed, `ubuntu-desktop-minimal`, `gnome-shell`,
`gdm3`, `gnome-control-center`, `ubuntu-session`, `gnome-classic` and
`gnome-terminal` all kept.

### What went right

The build **stopped**. `E: config/hooks/0035-debrand-desktop.hook.chroot failed
(exit non-zero)`, no later hook ran, and no ISO was written — the previous
image in `out/` was untouched. A hook that checks its own work and exits
non-zero is the difference between a bad build and a bad ISO that boots to no
desktop, and #13 is the reminder that live-build will happily do the second.

## 88. `apt-ftparchive`'s `ValidUntil` is accepted, ignored, and silent — the repository then never expires

**Measured on 2026-08-26**, on `apt-ftparchive` from resolute
(`apt-utils 3.1.7`), while building OS/7's own package repository (C7).

`Release` files carry `Valid-Until`, and apt enforces it on the client. That
field is not decoration: CURATION-AND-DELIVERY-PLAN §6.3 names the attack it
exists for.

> A signed package set with an unsigned index of *which* set is current lets an
> attacker serve an older, still-validly-signed release.

Authenticity and freshness are different properties, and `Valid-Until` is the
one that covers freshness. So `build-os7-repo.sh` asked for it the obvious way:

```
apt-ftparchive -o APT::FTPArchive::Release::ValidUntil="Fri, 25 Sep 2026 …" \
               release dists/os7-1.0
```

The result, with an empty `Packages` beside it so nothing else could interfere:

| option passed | `Valid-Until` in the output |
|---|---|
| `APT::FTPArchive::Release::ValidUntil=<RFC 1123 date>` | **absent** |
| `APT::FTPArchive::Release::Valid-Until=<RFC 1123 date>` | **absent** |
| `APT::FTPArchive::Release::ValidTime=2592000` | `Valid-Until: Fri, 25 Sep 2026 19:00:21 +0000` |

Exit code 0 in all three. No warning, on stdout or stderr. An unknown key under
`APT::FTPArchive::Release::` is simply a configuration item nobody reads, and
apt's configuration space has no schema to be wrong against.

**The failure is invisible from both ends.** The build succeeds. The repository
signs and verifies. `apt update` against it succeeds, because a Release with no
`Valid-Until` is perfectly valid — it just never goes stale. Nothing anywhere
reports a problem, and the property the field was added for is simply absent.

Correct: **`ValidTime`, in seconds.**

```
VALID_SECONDS=$(( OS7_REPO_VALID_DAYS * 86400 ))
apt-ftparchive -o "APT::FTPArchive::Release::ValidTime=${VALID_SECONDS}" …
```

### What caught it

Not the option, and not a document — the readback:

```bash
grep -q '^Valid-Until:' "${DISTS}/Release" || exit 1
```

It was written because this repository's rule is that a program which writes a
file re-reads it, and it earned its place on the first run. The same shape as
#25, #36, #62 and #72: a setting was accepted by the thing that was supposed to
act on it, and the thing did not act on it. **A configuration key is not an
interface. Read back what it was supposed to change.**

## 89. `Sort-Object Name -Descending` picked the OLDER kernel, and only an update could reveal it

**Measured on 2026-08-27**, while writing `Update-OS7`.

`Get-OS7BootEnvironmentKernel` chose which kernel a boot environment's menu
entry would name:

```powershell
$k = Get-ChildItem -Path $dir -Filter 'vmlinuz-*' |
     Sort-Object Name -Descending | Select-Object -First 1
```

That is a **string** sort. Asked directly:

```
'vmlinuz-7.0.0-9-generic','vmlinuz-7.0.0-31-generic' | Sort-Object -Descending
  -> vmlinuz-7.0.0-9-generic
```

because `'9'` is greater than `'3'` at the fourth character of the ABI number.
The menu would have named `7.0.0-9` while `/boot` held `7.0.0-31`.

### Why it had never mattered, and what changes that

Every boot environment this repository has ever produced held **exactly one**
kernel. An installer unpacks one; nothing afterwards added a second. With one
candidate the sort cannot be wrong.

**An update is precisely the operation that leaves two.** `apt full-upgrade`
inside a cloned environment installs the new kernel and leaves the old one until
an autoremove takes it — so the first release ever applied to a machine would
have produced an environment whose menu entry named the kernel it was replacing.

The symptom would have been a machine booting the **older kernel against the
newer root**: §4.3's half-activated pair, reached by a different road. Nothing
would have reported it. `update-grub` is not involved — OS/7 writes its own menu
entries (#67) — and the entry it wrote would have been internally consistent and
pointing at the wrong file.

### The fix, and the shape to remember

Sort on the numbers, in order, with the flavour as the tie-break:

```powershell
$n = @([regex]::Matches($release, '\d+') | ForEach-Object { [int]$_.Value })
```

`Get-OS7NewestKernel` in `OS7.Update.ps1` does the same thing for the same
reason, and `Test-OS7Update` checks both against a `/boot` holding `7.0.0-9`,
`7.0.0-30` and `7.0.0-31`.

**The general shape: a sort that has only ever seen one element has not been
tested.** The same applies to the migration ordering in step 6′, which is why
that is a numeric prefix and not a lexical one.

---

## 90. A freshness check that cannot read the date is a freshness check that is not running

**Measured on 2026-08-27** by `installer/testing/check-update-logic.py`, on its
first run.

`Get-OS7ReleaseIndex` refuses a release index whose `valid_until` has passed —
CURATION-AND-DELIVERY-PLAN §6.3's defence against a withdrawn release being
served forever, because *"authenticity and freshness are different properties"*.

It parsed the field with

```powershell
[datetime]::TryParse($validUntil, [cultureinfo]::InvariantCulture, …, [ref]$when)
```

and, when that returned false, **warned and carried on**.

Three spellings of the same instant are in circulation in this repository:

| written by | spelling | `TryParse` |
|---|---|---|
| `apt-ftparchive` into the `Release` file | `Fri, 25 Sep 2026 19:00:55 +0000` | **yes** |
| `.ToString('r')` in the self-test | `Fri, 25 Sep 2026 19:00:55 GMT` | **yes** |
| `date -u +'%a, %d %b %Y %H:%M:%S UTC'` | `Fri, 25 Sep 2026 19:00:55 UTC` | **no** |

RFC 1123 spells the zone `GMT`, and that is what .NET accepts. `UTC` is not a
zone designator it knows. So an index carrying the third spelling — the one
`build-os7-repo.sh` composed before it started reading the `Release` file back —
parsed as nothing, produced a warning, and was **accepted while expired**.

### Two fixes, and the second is the one that matters

`" UTC"` is normalised to `" GMT"` before parsing. That is the small half.

The large half is that the `else` branch now **throws**. A check that cannot run
must never read as a check that passed, which is the same rule that keeps
`Get-OS7Version`'s `Drift` empty rather than `$false` until it is asked for
(IDENTITY-PLAN I7), and the same rule as #72 and #85. An index with no
`valid_until` at all is refused for the same reason.

**The warning was written by someone who knew the parse could fail** — that is
what the branch was for — and who then made not-parsing the harmless case. It is
the harmful one: it is the only case in which the field is doing nothing.

---

## 91. `@('a', $b, $c + $d)` is FOUR elements, and it reads as three

**Measured on 2026-08-27**, five times in one file, the first three by a
`mount` that refused its own arguments.

```powershell
Invoke-OS7Native -Command 'mount' -Arguments @('--bind', $mp, $Root + $mp)
```

produces

```
mount --bind /srv /run/os7-update /srv
```

Four arguments, not three. The array literal binds first and the `+` then
**appends to it**: the expression is `('--bind', $mp, $Root) + $mp`. PowerShell's
own parser says so exactly —

```
$ast.FindAll({ $args[0] -is [BinaryExpressionAst] }, $true)
op=Plus  Left=ArrayLiteralAst ['--bind', $mp, $Root]  Right=$mp
```

— and parenthesising the concatenation gives the three elements that were meant.

### Why this one got through five times

It reads correctly. `$Root + $mp` beside two other arguments looks like a path
being built, and in every other position in the language it would be. Nothing
warns: the array is valid, the call is valid, and the command it produces is a
command.

**Three of the five failed loudly and two would not have.** `mount --bind /srv
/run/os7-update /srv` is rejected by mount. But

```powershell
Invoke-OS7InRoot -Root $Root -Command @('sh', '-c', "…" + "…" + "…")
```

hands `sh -c` the first fragment and the rest as `$0 $1 $2` — a valid
invocation, silently running a third of the intended script.

### The mechanism

`installer/testing/check-ps-traps.py` keys on that AST signature, which is
unambiguous: a `BinaryExpressionAst` with operator `Plus` whose left side is an
`ArrayLiteralAst`. A deliberate append is written `$list + $x`, with the list in
a variable — a `VariableExpressionAst`, not a literal — so the rule cannot fire
on correct code. It found the fifth instance thirty seconds after it was
written, in code that had just been reviewed by its author.

The same file carries #65's rule, for the same reason: **both are defects that
read correctly, parse correctly, and mean something else.** A note is not a
defence against that; a parser is.

---

## 92. A one-element result is not a list, and `[0]` on it indexes into a STRING

**Measured on 2026-08-27**, twice in one file, while writing
`Get-NetplanConfiguration`.

```powershell
function Get-NetplanValue { … ; return @($r.StdOut -split "`n" | … ) }

$renderer = ConvertFrom-NetplanScalar (Get-NetplanValue -Key 'network.renderer')[0]
```

`netplan get network.renderer` answers one line, `networkd`. The `@(…)` inside
the function is real and does nothing that survives: **PowerShell unrolls a
single-element array on return**, so the caller gets a `[string]`, and `[0]` on
a string is its first **character**.

```
Renderer = [n]
```

The second instance was worse, because it produced a plausible wrong answer
instead of an obviously broken one. `netplan get …dhcp4` answers `false`, `[0]`
made that `f`, and

```powershell
Dhcp4 = [bool]'f'      # $true
```

A statically configured machine reported DHCP. Nothing threw, nothing logged,
and the value is of the right type.

The third instance had no `[0]` at all: a helper returning `@()` for "no
addresses" returns **`$null`**, and `$null.Count` under `Set-StrictMode` is a
terminating error — which is how the other two were finally found.

### Two more instances, and the distinction that separates them

**Measured 2026-08-27**, both while fixing the first two.

`@($null)` has **Count 1**. `@(<an empty foreach>)` has **Count 0**. Those look
like the same expression and are not:

```powershell
$a = foreach ($x in @()) { 1 }   # AutomationNull, not $null
$null -eq $a                      # True  — it compares equal
@($a).Count                       # 0     — and collapses to nothing
@($null).Count                    # 1     — a real $null does not
```

So a field that a parser omits — `ip -j` drops `addr_info` for a link with no
address, which is every unplugged port on a machine — comes back as a **real**
`$null`, and `@(…)` around it produces a one-element array whose element is
nothing. `foreach` then runs once with nothing in hand. The `rfkill` version of
the same mistake would have counted a missing `rfkilldevices` key as **one
blocked radio**, which grounds a working adapter.

And a function **cannot hand back an empty array**: `return @()` unwraps to
AutomationNull too, so a helper written to remove this trap reintroduces it at
its own return. `powershell/Net` has `Get-NetJsonArray` for the missing-field
case and **its callers still wrap it in `@(…)`**, because no helper can fix the
return.

That is the rule, and it is the same one as above: **the array is forced at the
boundary, not inside the function.**

### Why there is no rule for this in check-ps-traps.py

Unlike #65 and #91, the AST signature is not unambiguous. Indexing a command
result is only dangerous when the result can be a **string**: PowerShell 3+
gives every scalar an indexer, and `$object[0]` returns the object itself. The
repository has five `(Command …)[0]` sites and **four of them are correct**,
because they index collections of objects — `(Get-ZpoolStatus)[0]` is fine and
always was. A rule keying on the syntax would report four false positives out of
five, and a check that cries wolf is a check people delete.

### The defence, in the absence of a parser

**Force the array at the boundary, not inside the function.** `@(…)` on the
*return* is a decoration; `@(…)` at the *call site* is the guarantee. In
`powershell/Net` every list result is wrapped by its caller and one helper —
`Get-NetplanScalarValue` — owns the "first line of a possibly-scalar answer"
question so nothing else has to index.

### What actually found it

Not review. The self-test's **section guard**: `Test-NetModule` wraps each
section in a `catch` that records a FAILURE, because the first run of that
section threw on `Get-ChildItem`'s `UnixMode` and the module reported
`36 passed, 0 failed, PASS` — a section that contributed no checks at all read
as a clean run. The guard turned "this silently did not happen" into a failing
check, and the two indexing defects surfaced on the next run.

That is the generalisable half of this note: **a count is not a result unless
something guarantees the count was reached.** Same shape as #13's hooks that
never ran and #62's package list that removed nothing.

---

## 93. A container image made from an ISO is not the ISO, and it took a near-miss to notice

**Measured on 2026-08-27**, one command before a false product defect was
written into this file.

`os7img:116` is an OS/7 image as a docker image — a convenience this repository
now leans on heavily, because it answers questions in seconds that would
otherwise need a VM. Asked what its PAM stack looked like, it said:

```
     1	auth sufficient pam_unix.so
     2	#
     3	# /etc/pam.d/common-auth - authentication settings common to all services
```

**Line 1 sits above the file's own header comment**, which `pam-auth-update`
writes first — so something prepended it. Its effect is not subtle: PAM
evaluates top-down, `sufficient` plus success means STOP, and therefore for any
account with a local password neither `pam_authd_exec.so` (Entra) nor
`pam_intune.so` runs at all. On a product whose headline is Entra sign-in and
Intune management, that is a serious defect.

It is not a defect. It is not in the product.

### What caught it

Two files generated by the same tool in the same run, with different
timestamps:

```
2026-08-26 15:04:46   /etc/pam.d/common-auth
2026-08-26 11:23:09   /etc/pam.d/common-account
```

`pam-auth-update` writes both. A three-hour-forty gap between them is not
something one run produces. The rest followed:

```
OS7-1.0.0.116-amd64.iso   written 13:27:46
common-auth               modified 15:04:46
os7img:116                created  15:21:04     (1 layer, no build commands)
```

The modification is **between the ISO and the container image**, so it belongs
to whoever prepared the container. Asked directly — squashfs mounted out of the
ISO — the shipped file starts at its header comment and both PAM files carry
the same `11:23:09` build stamp.

### The rule

**An artefact derived from the product is not the product, and a convenience
that answers in seconds is exactly the one nobody re-checks.** `check-image.py`
already exists for this and mounts the ISO's squashfs; that is the authority.
A container image is a fast approximation of it and may carry anything anybody
did to it afterwards.

Everything else this session measured against `os7img:116` was re-checked
against `OS7-1.0.0.116-amd64.iso` and all of it held: `sshd_config` offering
only `sftp` with zero drop-ins, `chrony` present and `systemd-timesyncd`
absent, `/etc/localtime` a symlink with no `/etc/timezone` and no
`/etc/adjtime`, `/etc/profile.d/95-os7-powershell.sh` present at 924 bytes,
`/etc/netplan` empty, PowerShell 7 present. One measurement in seven was
contaminated, and it was the one that mattered most.

### And one real finding, from the same look

**`/etc/authd/brokers.d` is EMPTY in the shipped ISO.** authd is installed, PAM
is wired to it, and there is no broker for it to talk to — so Entra sign-in
cannot work on an OS/7 image as built today. That is C8a
([CURATION-AND-DELIVERY-PLAN.md](CURATION-AND-DELIVERY-PLAN.md)) as an open
question already says, but it had been reasoned about rather than measured on
the artefact. It is measured now.

---

## 94. `TryParseExact` handed a PowerShell array joins it into ONE format string, and every timestamp comes back `$null`

**Measured 2026-08-27**, by `Test-DirectoryModule` on its first run, while
teaching the AD layer to read an LDAP generalized time (`20260827190803.0Z`).

```powershell
$formats = @('yyyyMMddHHmmss.fZ', 'yyyyMMddHHmmssZ', …)
[datetime]::TryParseExact($text, $formats, …, [ref]$parsed)     # False

[string[]]$formats = @('yyyyMMddHHmmss.fZ', 'yyyyMMddHHmmssZ', …)
[datetime]::TryParseExact($text, $formats, …, [ref]$parsed)     # True
```

Same input, same overload set, one cast between them.

`TryParseExact` is overloaded on `(string, string, …)` and
`(string, string[], …)`. A plain PowerShell `@(...)` is an **`object[]`**, which
is not a `string[]`, so the array overload is not the exact match — but
`object[]` *does* convert to `string`, by joining its elements with `$OFS`, a
space. The binder therefore picks the SINGLE-format overload and the format
becomes the literal

```
yyyyMMddHHmmss.fZ yyyyMMddHHmmss.ffZ yyyyMMddHHmmss.fffZ yyyyMMddHHmmssZ yyyyMMddHHmmss.f\Z
```

which nothing on earth matches. There is no type error, no exception and no
warning: `TryParseExact` returns `False` exactly as it would for a malformed
date, the converter returns `$null`, and that reads as *this DC does not send
`whenCreated`*.

### Why the self-test nearly agreed with it

The converter has two cases, and a permanently-failing parser **passes one of
them**:

```
generalized time: rubbish is $null                        ← passes while broken
generalized time: 20260827190803.0Z parses to 2026-08-27  ← the only one that fails
```

A negative case cannot fail when the answer is always `$null`. Write the
positive case, or the suite agrees with the bug and reports a pass count. Same
lesson as #92's section guard: **a count of passes is not a result unless
something makes the passes mean something.**

### What it would have cost, which is not a `$null` in a listing

`Test-OS7Directory` measures the Kerberos skew against the domain controller's
own `currentTime` out of the rootDSE — deliberately, because asking chrony would
be asking the subsystem under suspicion whether it is well. It is written to
skip what it could not ask:

```powershell
if ($rootDse -and $rootDse.CurrentTime) { $skewSeconds = … ; $clockOk = … }
…
$ready = ($reachable -eq $true) -and ($clockOk -ne $false) -and ($trusted -ne $false)
```

With `CurrentTime` permanently `$null` the block never runs, `$clockOk` stays
`$null`, and `$null -ne $false` is **true** — so the only check that exists for
the five-minute Kerberos limit is silently skipped and the machine reports
`Ready`. The symptom of the skew it did not measure is a sign-in that says the
password is wrong.

### The guard

`[string[]]` on the declaration, with the measurement in a comment beside it, in
`powershell/Directory/Directory.psm1`. The cast belongs on the **variable**, not
at the call site: the next caller of `$formats` gets the same guarantee, and a
cast written inline is a cast the next line does not have.

Family: #25 and #62. `setvtrgb.service` chose the palette, `--mode ubuntu` chose
the kernel, the overload binder chose the signature — and in all three the code
that was written is still there, still valid, and no longer the thing that
decides. **Where a resolution would otherwise pick for you, write the type
down.**

---

## 95. `catch [LdapException]` matches the inner exception, and `$_.Exception` inside the handler is still the wrapper

**Measured 2026-08-27** against a real Samba AD DC, by the one check that types a
deliberately wrong password. The handler written to explain the failure threw
its own:

```
The property 'ErrorCode' cannot be found on this object.
```

When a .NET method call throws, PowerShell wraps the exception in a
`MethodInvocationException` whose `InnerException` is the real one. `catch [T]`
looks **through** the wrapper to decide whether to match — so the block is
entered, which is the entire reason this is a trap and not a compile error. What
it does not do is unwrap `$_.Exception`. Under `Set-StrictMode` a property that
is not there is a terminating error rather than `$null`, so the first line of the
handler dies.

### Why this one is worse than an ordinary bug

It is in the error path, and the error path only runs when something else is
already wrong. AD returns LDAP result **49 for nine different conditions**, and
the only thing separating "wrong password" from "locked out" is a
three-hex-digit sub-code buried in the server's message:

```
80090308: LdapErr=DSID-0C0903A9, comment: AcceptSecurityContext error, data 775, v4563
```

`775` is locked out. So the code that exists specifically so an administrator
does not reset a password that was never wrong is exactly the code that cannot
run, and what the administrator gets instead is a PowerShell property error that
names neither the account nor the cause.

### How it was found, and how it nearly was not

`installer/testing/check-ad.py`, in
`'a wrong password is reported as a WRONG PASSWORD'` — which asserts on the
**message**, not on the fact that something was thrown:

```powershell
if ($_.Exception.Message -notlike '*password is wrong*') {
    throw "the refusal did not name the cause: …"
}
```

A test that only required a refusal would have passed. Both a correct bind
refusal and a crashed handler throw, and from outside they are the same shape.

### The guard

`Get-DirectoryLdapException` walks `InnerException` up to eight levels and hands
back the `LdapException` or the original object, and **every** catch in the AD
surface goes through it. It is exported from the generic module for the same
reason the escaping helpers are: the OS/7 layer above catches the same
exceptions and must not write a second unwrapper (#66 is one rule written twice
taking two routes). It also asks
`$current.PSObject.Properties['InnerException']` rather than reading the
property, because under `Set-StrictMode` the absence of it is the error it is
trying to survive.

Family: the diagnostic that lies — #73's sanoid reporting a success it cannot
have, #90's freshness check that could not read the date, #64's initramfs script
that gave up without saying so. This is the sharpest version of it, because the
subsystem the diagnostic depends on is **itself**: the only thing that can
report a broken error handler is the error handler.

---

## 96. `.GetNewClosure()` BREAKS a test seam that has to reach module state, and this file already told you to use it

**Measured 2026-08-27**, both ways in one run, after eleven cases of a brand-new
check failed identically with:

```
You cannot call a method on a null-valued expression.
```

```
with    .GetNewClosure()  ->  the fake's $script:__sent is $null
without .GetNewClosure()  ->  the fake records, and the module sees it
```

The advice that produced the bug is in this file, is correct, and was followed
on purpose. #76 and `powershell/Zfs` both say `.GetNewClosure()` is not
optional: without it the scriptblock resolves its captured variables when it
RUNS, by which time the defining scope is gone, and under `Set-StrictMode` that
is an error rather than a silent `$null`. Four other checks in
`installer/testing/` use it and are right to.

### The two seams are not the same seam

`check-network-logic.py`, `check-service-logic.py` and the `Time` and `Systemd`
self-tests replace a **command runner**, and their fakes must carry LOCAL values
— a fixture table written in the driver — into a block that runs later. Carrying
values in is precisely what `GetNewClosure` is for.

The Directory fake cannot do that. `SearchResultEntry`,
`SearchResultEntryCollection` and `SearchResponse` have **zero public
constructors**, so the seam sits above the .NET boundary rather than below it,
and the requests the fake records have to live somewhere the fake and the module
can both see — `$script:__sent`, in the Directory module's own session state,
installed with `& (Get-Module Directory) { … }`. `.GetNewClosure()` rebinds the
block to a fresh closure scope, `$script:` stops resolving to the module's
session state, and every recorded call lands somewhere nobody reads. The fake
then holds `$null`, and `.Add()` on it is the message above.

**Carry values IN: closure. Reach state OUT: no closure.** That is the whole
discriminator, and neither half is a property of the API.

### Why the guard is a paragraph and not a check

There is nothing here a parser can key on. #65 and #91 are in
`check-ps-traps.py` because their AST signatures are unambiguous; this one is
the same call with opposite verdicts, and which verdict applies depends on what
the block must reach — which the syntax does not say. A rule for "always" and a
rule for "never" would both be wrong, and a check that cries wolf is a check
people delete (#92).

What *is* checkable is the consequence, and it was: the fake records into a
`[List[object]]` and the cases assert on **what was sent**, not only on what
came back. A seam wired to nothing therefore fails every case loudly instead of
quietly agreeing. It failed eleven at once, which is what made it look like a
seam and not eleven bugs.

Family: right advice, wrong context — the first entry of it here. #76 is its
sibling and its opposite: same method, same file of advice, and the reason to
call it in one place is the reason not to call it in the other. **When a rule in
this file was learned in one seam, check which seam you are in before applying
it.**

---


---

## #97 — gpg cannot put its agent socket on a Windows bind mount, and the failure was invisible

**2026-08-28.** The first ISO build that had to generate the signing key inside
the container died at `make build-amd64` with no line naming gpg at all: the
keygen sat inside `>/dev/null 2>&1`, and `set -e` took the build down on its
exit code alone.

The cause is the same one that moved the harness's QMP endpoint to TCP:
**a unix socket cannot be created on Docker Desktop's Windows file sharing.**
`GNUPGHOME` was a bind mount of `out/os7-gnupg` (it has to be — the ISO and
the repository must share one key, so the key lives outside both containers),
and gpg-agent's first act is to bind `S.gpg-agent` inside it. On a 9p/drvfs
mount, bind(2) is refused and every gpg operation dies before it starts.

GnuPG's own answer is the socket directory under `/run/user/<uid>`, which it
uses automatically **when it exists** — and a build container has no logind to
create it. `build/lib/os7-signing-key.sh` creates it and runs
`gpgconf --create-socketdir` before touching the keyring, and the keygen's
output is no longer discarded, because a silenced failure cost the whole build
to learn one line.

### The rule

A directory that must be SHARED across containers cannot also be where a
program wants a SOCKET. Give the program its socket on a container-local
filesystem and keep only the STATE on the mount — the same split
`vmhost-entry.sh` makes for swtpm.

## #98 — apt satisfies a strict `Depends (= old)` from CANDIDATE versions only

**2026-08-28, measured by check-os7-repo.py.** With three releases of the OS/7
suite in one pool, `apt-get install os7-server=1.0.0.130` fails:

    os7-server:amd64=1.0.0.130 Depends os7-base (= 1.0.0.130)
      but none of the choices are installable:
      - os7-base:amd64=1.0.0.130 is not selected for install

The version is IN the index — `apt-cache policy` lists it — but apt's resolver
only considers each package's **candidate** (the newest, unless pinned) when
satisfying dependencies. An exact-version metapackage whose members' candidates
have moved on is therefore uninstallable by name alone, however complete the
repository.

The fix is a `preferences.d` pin (`Package: os7-* / Pin: version <v> /
Pin-Priority: 1001`) for the duration of the operation — which is exactly the
pin `Update-OS7` already writes for its own run, found independently by its
review (SESSION-UPDATE-TRAIN §2a, "full-upgrade undid the pinned version").
One apt fact, paid for twice, now written down once.

## #99 — an installed amd64 machine says NOTHING on the serial line

**2026-08-28.** The first amd64 `run-s5.py boot` hung for fifteen minutes on a
machine that was booting perfectly: OVMF found shim, GRUB drew its menu into
the serial console (via the firmware's ConOut), and then — silence. The kernel
had put its console on tty0, and the passphrase prompt, the boot messages and
the login all went to a display nothing was attached to.

On arm64 nobody ever had to think about this: QEMU's `virt` machine hands the
kernel a device tree whose `chosen` node names ttyAMA0, and Linux takes it as
the console. **x86 has no such mechanism** — no `console=` on the command line
means tty0, and the installed machine's command line is written by os7-setup,
which (correctly) says nothing about serial consoles.

The harness now gives the machine `console=ttyS0,115200` through its own
`update-grub` after the install (`run-s5.py serialize`), inside
`unshare --mount --propagation private` — the first attempt did the mounts in
the shared namespace and re-measured #18: `zpool export` said "pool is busy"
with nothing visibly mounted. Whether the PRODUCT should ship a serial console
on the server image is a real question (§6 wants every cmdlet usable over
serial) and is left open rather than decided by a test harness.

## #100 — the install-time TPM seal did not open through shim, because the SEALING session had not booted through shim either (#69, measured twice)

**2026-08-28, the first amd64 boot of a machine this repository installed.**
The enrolment was perfect — token in slot 1, sealed to PCR 7, handler and
libtss2 in the initramfs, ordered before cryptroot — and the machine asked for
the passphrase anyway. `TpmEnrolStep` seals from the LIVE session, which QEMU
boots via `-kernel`; the installed machine boots through `shimx64.efi`, which
extends PCR 7. Same TPM, different measurement: exactly the road #69 named
when it moved enrolment "to first boot", predicted and never before seen on a
machine.

arm64 never hit it because its live and installed boot paths measure alike on
QEMU — which is why `run-s5.py boot` passed there with install-time sealing
and would have kept passing forever.

Two consequences, both built the same day: the harness performs S6's recovery
(one `systemd-cryptenroll` on the booted machine; the NEXT boot must unlock
with nothing typed, and did), and the UL1 firstboot migration
(`50-tpm2-reseal`, shipped by os7-release, run by `os7-migrations-firstboot`)
is the product's own version of the same move — it asks whether the seal opens
against THIS boot and re-enrols when it does not. Unattended re-enrolment
still needs a secret nobody escrows: U8 is open and the migration says so out
loud instead of failing the boot.

**2026-09-08 — AND THE CAUSE WAS THE VEHICLE, MEASURED.** `run-secureboot.py`
boots the medium the way a person does: `-cdrom`, no `-kernel`, the firmware
finding shim on the medium itself. Install from THAT live session, under
Microsoft-keyed OVMF, and the installed machine's **first** boot unlocks from
the TPM with nothing typed — the install-time seal opens.

Which is what the physics says once both ends are looked at. PCR 7 measures
the Secure Boot policy AND the certificate shim used to validate what it
loaded; the live session's shim validates `gcdx64.efi` and the installed
machine's shim validates `grubx64.efi`, both against the same Canonical
certificate, so PCR 7 agrees. The BINARIES differ and land in PCR 4, which
`--tpm2-pcrs=7` does not seal to. Under `-kernel` shim never runs at all,
which is the different measurement #100 saw.

So the sentence "the install-time seal does not open through shim" is too
strong: it does not open when the SEALING session did not itself boot through
shim. **UL1 keeps its job** — a shim or dbx update after the install moves
PCR 7 for real, which is S6's finding and U8's question, and
`run-secureboot.py policy` now measures that from the machine's own mouth:

    OS/7 TPM: the TPM would not unlock os7_root - the passphrase still works
    Please unlock disk os7_root: TPM policy does not match current system
    state. Either system has been tempered with or policy out-of-date

What changes is the ROUTINE case. A machine installed from a Secure-Boot-on
medium onto Secure-Boot-on firmware needs no re-enrolment at all, and the
harnesses that said otherwise were reporting their own `-kernel` boot.

## #101 — a worktree made by Windows git is unreadable to WSL git

**2026-08-28.** `make` on this box lives in WSL, and `make build-amd64` from a
worktree died in `scripts/os7-source-facts.sh`: the worktree's `.git` is a
FILE holding `gitdir: C:/Users/…/OS7/.git/worktrees/<name>` — an absolute
WINDOWS path, which WSL's git resolves relative to the worktree and reports
"not a git repository". #43's family, one layer up: not the container this
time, but the OTHER operating system on the same machine.

git accepts a RELATIVE gitdir pointer, and `gitdir: ../OS7/.git/worktrees/…`
resolves under both roots. One line, and both worlds read the same repository.
(The back-pointer in `.git/worktrees/<name>/gitdir` stays absolute and only
matters to `git worktree` management commands run from the main checkout.)

## #102 — Git Bash rewrites `--device /dev/kvm` into `--device C:/…`

**2026-08-28.** `docker run --device /dev/kvm` from Git Bash (MSYS) fails with
`error gathering device information while adding custom device "C"`: MSYS
path conversion sees a leading `/` and helpfully turns `/dev/kvm` into a
Windows path before docker ever sees it. The same command from PowerShell, or
from Python's `subprocess` (no shell), passes the literal string and works —
which is why the harness never hits this and an interactive probe does.
`MSYS_NO_PATHCONV=1` or a doubled slash (`//dev/kvm`) are the escapes.

## #103 — DEBIAN_FRONTEND=noninteractive does not answer dpkg's conffile prompt

**2026-08-28, one check-os7-repo iteration.** The harness writes its own
`/etc/apt/sources.list.d/os7.sources` before installing os7-release — which
ships the same path as a CONFFILE since the same day — and the install died
with

    *** os7.sources (Y/I/N/O/D/Z) [default=N] ? dpkg: error processing
    package os7-release (--configure):
     end of file on stdin at conffile prompt

`DEBIAN_FRONTEND=noninteractive` silences DEBCONF; dpkg's conffile prompt is
dpkg's own, and with stdin at EOF it is an ERROR, not a default. The nine
failures it produced downstream all described a machine that was never
branded — none of them named the prompt. The answer is
`Dpkg::Options { "--force-confdef"; "--force-confold"; }` (apt.conf, or
`-o Dpkg::Options::=` per call), which is exactly what `Update-OS7`'s own apt
runs have carried since their review — the production path never had the bug,
only the harness that judges it did.

## #104 — an activation that fails halfway keeps half its work, and the next boot is the half-activated pair

**2026-08-28, the first end-to-end `Update-OS7` run.** The update built the
new environment, upgraded it, and threw at activation step 6: "no ESP stub
was rewritten — /boot/efi is not mounted". The catch said, as designed,
*"os7_1.0.0.134… is built, INACTIVE and left in place; this machine still
boots what it booted."* Both halves of that sentence were false.

`Set-OS7BootEnvironment` had already run step 3 — canmount flipped across
every environment, the target's datasets to `on` — before it threw. Nothing
took the flips back. The environment was therefore not inactive but ARMED:
on the next boot, `zfs mount -a` mounted the target's `bpool/BOOT` dataset
**over the running system's /boot**, burying the ESP's vfat mount under it —
`findmnt /boot/efi` still showed vfat (the shadowed mount entry survives in
mountinfo) while the PATH resolved to an empty directory on the target's
dataset. Measured directly:

    556 … /efi /run/os7-update/boot/efi … zfs bpool/BOOT/os7_1.0.0.134_…

— a `mount --bind /boot/efi` that carried the CLONE's empty efi directory,
because /boot/efi no longer meant the ESP. That is §4.3's half-activated
pair, reached by an activation that failed halfway and kept half its work,
and it is the road "nothing checks" that the plan warned about.

Three changes, one per layer:

* **The flips are transactional now.** Every canmount change records the
  value it replaced, and any throw between the flips and the end of
  activation restores them before rethrowing — "left in place, INACTIVE" is
  a promise the catch can keep.
* **Every plain bind the update assembler makes is `--make-slave`d** the
  moment it exists: on a systemd system every mount is shared, so a bind
  JOINS ITS SOURCE'S PEER GROUP, and a scaffold must receive events, not
  send them — the reasoning the rbinds carried all along.
* **`Assert-OS7EspMounted`** runs before anything globs the ESP: an
  unmounted /boot/efi reads as "grub-install never wrote one", and a
  precondition that can be stated should not be inferred from an empty glob.
  It asks systemd (`boot-efi.mount`, through the Systemd layer — P2-systemd's
  baseline may not rise) to mount it where possible.

WHAT WAS NOT PROVEN AT FIRST WRITING — why /boot/efi was unavailable at
step 6 *within the failing run itself* — WAS MEASURED A DAY LATER, and it
was never an in-session loss at all. **The machine had booted broken.**

/boot is a ZFS mount (bpool/BOOT/&lt;be&gt;, mounted by zfs-mount.service), and
systemd has no unit for it — this image ships no /etc/zfs/zfs-list.cache,
so zfs-mount-generator emits nothing and the fstab-generated boot-efi.mount
has NOTHING to order against. Every boot is a race. When the ESP mounts
first, the /boot dataset lands ON TOP of it: mountinfo showed
/boot/efi with a LOWER mount id than /boot — mounted earlier, buried under
the later ZFS mount. The vfat stays in the mount table, so every
diagnostic that reads the TABLE lies: `findmnt /boot/efi` lists it,
`boot-efi.mount` reads active, `systemctl start` is a no-op that exits 0 —
while every diagnostic that resolves the PATH tells the truth: `ls
/boot/efi/EFI` finds nothing, and activation's glob finds no stubs. The
"mechanism that moved between runs" was this race lost at boot and then
misread as an in-session event — four probe runs "proved" the ESP survived
assembly and disassembly by asking findmnt, the table, and never once the
path. A diagnostic must be checked against the thing it claims to check;
these four were checked against the mount table.

The fix is ordering, in three places:

* **Setup writes the ordering into fstab** for new machines:
  `x-systemd.requires=zfs-mount.service` on the /boot/efi line —
  systemd.mount(5) makes that Requires= and After=, so the ESP mounts onto
  the ZFS /boot, never under it.
* **Migration 60-fstab-esp-ordering** appends the same option on machines
  installed before the fix, at their first boot after an update.
* **`Assert-OS7EspMounted` heals a lost race at runtime**: EFI directory
  missing while /boot is ZFS-served means the orphan shape — it takes the
  whole /boot stack down (the orphaned vfat goes with it), remounts the
  running environment's boot dataset, and then asks systemd, which has just
  watched the umounts and now agrees the unit is dead and actually mounts
  the ESP again.

## #105 — the revert was transactional, and a file the catch never knew about voted anyway

The end-to-end gate on the first fully packaged ISO (2026-08-28,
[SESSION-UPDATE-DELIVERY.md](SESSION-UPDATE-DELIVERY.md)). Activation of a
cloned boot environment threw at step 6 — the ESP was unmounted again, #104's
still-open mechanism — and the #104 fix WORKED: all eight canmount flips were
restored, the cmdlet said so, and nothing about the datasets had changed. The
machine then rebooted into the half-activated pair anyway.

The voter was `saved_entry`. Step 5 wrote it into the RUNNING system's
grubenv — before step 6, on the argument that a machine that "never gets as
far as step 6" should still boot what was asked for. That argument is
backwards, and the gate measured why: the running grubenv takes effect THE
MOMENT it is written, because until step 6 the ESP stub still points at the
running environment's menu. So the failed activation left `GRUB_DEFAULT=saved`
pointing at a clone whose canmount the catch had just carefully taken back,
and the next boot assembled §4.3's pair from the menu side: / from the clone,
/boot and /var/lib/dpkg from the origin. `run-s5.py` then reported "THE
MACHINE BOOTED THE CLONE — ok", because the harness's own checks accepted a
grubenv line as proof of a stub rewrite that had never happened.

Three corrections:

* **The running system's grubenv is written AFTER the stub rewrite.** The
  stub rewrite is the point of no return; everything that takes effect
  immediately now sits behind it. The target's own grubenv (step 5) stays
  where it was — it is inert until the stub makes it the file GRUB loads.
* **A failure after the point of no return leaves the activation STANDING.**
  Reverting the flips once the ESP names the target would manufacture the
  half-activated pair; the catch now says the activation stands and rethrows.
  `Update-OS7`'s catch asks `Get-OS7BootEnvironment` whether the stub was
  rewritten before claiming "this machine still boots what it booted".
* **The harness now requires the activation's own success line** ("ESP
  stub(s) now point at") and matches the stub's `/BOOT/<name>@` prefix line,
  not any occurrence of the name — a grubenv entry is not a stub.

A second, smaller defect fell out of the same boot: on the half-activated
machine, /boot is ALREADY served by the rollback target's boot dataset, and
step 4's `Copy-Item` of /boot/grub/grub.cfg into that same dataset refuses
("cannot overwrite the item with itself") — so the one activation that would
REPAIR the state was the one that could not run. The copy is now skipped,
with a step line, when findmnt says /boot's source IS the target's dataset.

The general rule, one more time and from a new side: a transaction is only as
transactional as the LIST of things it undoes. The flips were recorded and
restored; the grubenv write was in the same try block and in nobody's ledger.
When a catch promises "nothing changed", every write above it must be in the
ledger, or the promise is a claim about the ledger, not the machine.

## #106 — a KEY="value" file written without a trailing newline corrupts on the first append

`Set-OS7UpdateChannel` wrote `/etc/os7/update.conf` without a final newline.
The unattended-check harness then did what any operator will do:
`printf 'OS7_UPDATE_UNATTENDED_ALLOW_DEVELOPMENT="yes"\n' >> update.conf`.
The append glued onto the last line, and the file's channel became

    OS7_UPDATE_CHANNEL="development"OS7_UPDATE_UNATTENDED_ALLOW_DEVELOPMENT="yes"

The module's conf parser stripped the OUTERMOST quote pair and returned
`development"OS7_UPDATE_UNATTENDED_ALLOW_DEVELOPMENT="yes` as the channel
name; the unattended check went looking for an index file by that name, found
nothing, and exited 1 — a corrupted CHANNEL out of an append that meant to
set a FLAG, with both settings lost.

Fixed at both layers, because each would have contained the other: the writer
ends the file with a newline (a KEY=value file that invites `echo >>` must),
and the parser treats a quoted value as ending at the NEXT matching quote —
trailing garbage after the closing quote is now a loud `FormatException`
naming the file and line, not a silently wrong value. The harness append
starts with `\n` regardless, for images whose module predates the fix.

The rule: a file format is defined by what will be APPENDED to it, not just
by what is written into it. If the convention is "operators add KEY=value
lines", the writer's last byte is load-bearing.

## #107 — "previous" is ancestry, not age: Restore-OS7 rolled back to the experiment

The second full gate run (2026-08-28): install, boot, cycle and timer all
PASS, and update failed its LAST check — the machine rolled back from
1.0.0.136 and came up in `os7_1.0.1.0_…`, the cycle phase's leftover clone,
not in the 1.0.0.135 the update had been applied to. `Restore-OS7` without
an argument picked "the newest boot environment older than the running one",
which was the documented rule — and with a third environment on the machine
the rule picked the experiment, because the experiment was newer than the
environment the update actually came from. The one-word panic path landed a
machine that meant "undo the update" on a clone with somebody's test package
in it.

The first fix read the ZFS `origin` — the snapshot the running environment
was cloned from, a record rather than a heuristic — **and the THIRD gate run
measured why that record is not enough**: UL9's retention step `zfs
promote`s every environment an update activates (nothing could ever be
pruned otherwise), and promote ROTATES the ancestry. Measured on the
machine afterwards:

    os7_1.0.0.137  origin: -                                    (the update, promoted)
    os7_1.0.0.136  origin: os7_1.0.0.137@os7_1.0.0.137_…        (the PREDECESSOR, pointing FORWARD)
    os7_1.0.1.0    origin: os7_1.0.0.137@os7_1.0.1.0_…          (a SIBLING clone, moved too)

The origin of the updated environment is `-`, its predecessor's origin
points AT it, and even an unrelated sibling's origin was re-parented to the
promoted dataset. After one promote, `origin` no longer answers "what did
this come from" for anything on the machine.

So "previous" is now TWO records, in order: **`org.os7:previous`**, a user
property Update-OS7 writes on the environment it activates, before the
promote — a fact promote cannot rotate; then the ZFS origin **guarded by
age** (a genuine predecessor is older than the running environment; a
promote-rotated origin points at something newer, and without the guard a
machine rolled back once would "roll back" FORWARD), for environments
cloned by hand. Newest-older stays as the last resort only.

The harness half, same shape as #105's: the check had matched `old_be`
ANYWHERE in Restore-OS7's output — and the name appeared in the menu-fragment
listing even when the cmdlet chose the clone, so "Restore-OS7 chose
1.0.0.135" printed ok one boot before 8/8 measured the truth. It now
requires the cmdlet's own step lines: "rolling back to the previous boot
environment: <old>" and "ESP stub(s) now point at <old>".

The rule is #16's, met a fourth way: never accept a marker the output would
carry anyway. A name in a listing is not a decision; the line where the
program SAYS what it decided is.

---

## 108. The installer and the cmdlet it calls disagreed about the spelling of a parameter, and six green checks had nothing to say about it

**Measured 2026-08-28**, by a review of an uncommitted change, on the branch it
was about to be pushed from.

`os7-setup` shells out to PowerShell for the work the modules own. That is
deliberate and it is #66's remedy: `New-OS7Storage` and `Join-OS7Domain` are
written once, and the installer and the operator take the same road rather than
two roads built from the same notes. `Steps/StorageSteps.cs` has done it since
Phase 2 and `run-phase3.py` has passed over it many times.

What nobody had ever checked is that the two halves agree on the **spelling**.

`Steps/DomainSteps.cs` built:

```
Join-OS7Domain -Root '<target>' ... -PasswordFile '/run/os7-setup-domain.key'
```

and `powershell/OS7/OS7.Domain.ps1` declares `-TargetRoot` and
`-Password [securestring]`. There is no `-Root`. There is no `-PasswordFile`.
Neither is a prefix of anything. PowerShell fails **parameter binding**, before
the cmdlet body runs and long before `adcli` is started:

```
A parameter cannot be found that matches parameter name 'Root'.
```

The step catches a non-zero exit as best-effort, by design, so that a bad
password or an unreachable domain controller cannot destroy an install that is
otherwise complete. The consequence is that **every domain join from the
installer would have failed, on every machine, and left one line in a log.**

### What was green while this was true

* `dotnet publish` — clean. The command line is a string; C# has no opinion
  about it.
* `os7-setup --self-test` — clean, all ten known failures, which are absent
  image files.
* Five module self-tests — `Test-DirectoryModule` 42/42 among them.
* `check-directory-logic.py` — 15/15 against a fake connection.
* `check-ad.py` — **every case green against a real Samba domain controller**,
  including a join.
* `check-layering.py`, `check-ps-traps.py` — held.

Every one of them exercises one side of the seam. None of them looks at the
other side, and no check in this repository had ever read the installer's
generated command lines at all. This is the family of #62 and #85: every
declaration satisfied, and the thing they were about decided somewhere none of
them looks.

### The guard

`installer/testing/check-installer-cmdlets.py`. It reads the C# for what will be
typed and asks PowerShell what will bind, and requires them to agree — two
independent sources of truth, compared, which is the shape `check-netplan-rule.py`
already uses for the two netplan renderers. Seconds, no VM.

### And the guard needed a guard

**Its own first version reported the broken call as `ok`.** It took the string
literal the cmdlet name appears in — and `DomainSteps.cs` builds the command by
concatenating **one literal per parameter**:

```csharp
"Join-OS7Domain " +
$"-Root '{_t.Root}' " +
$"-Domain '{d.Realm}' " + ...
```

so the cmdlet's own literal contained no parameters at all. It printed
`Join-OS7Domain (0 parameter(s))  ok`, three times, and would have gone on
printing it for ever. The window had to become the C# *statement*, and then had
to be narrowed again to the *PowerShell command*, because `try { Join-OS7Domain
... } finally { Remove-Item -LiteralPath ... }` is one C# expression and the
first correction attributed `Remove-Item`'s parameter to the join.

It was only ever known to work because it was run against the known defect
**before** the defect was fixed:

```
FAIL  DomainSteps.cs:349 calls Join-OS7Domain with -Root   [-Root -> -TargetRoot]
```

A diagnostic must be checked against the thing it claims to check, and the
cheapest moment to do that is while the bug is still there. Write the check
first, watch it go red, then fix.

---

## #109 — the machine with no journal: the flush beats zfs-mount, and the real /var/log buries what it wrote

**2026-08-28, diagnosed on a machine installed for the purpose from
OS7-1.0.0.134-amd64.iso** ([SESSION-MISSING-JOURNAL.md](SESSION-MISSING-JOURNAL.md)).
The installed machine had NO systemd journal at all — `journalctl` said "No
journal files were found" while journald read active, machine-id was
populated, and BOTH journal roots existed, empty. It cost the #104 diagnosis
its forensics: no journal on any boot to ask.

The mechanism is #104's root cause producing its third symptom. `/var/log` is
`rpool/DATA/log` (outside the boot environment, §4.4), the image ships no
`/etc/zfs/zfs-list.cache`, so zfs-mount-generator emits nothing and NOTHING
in systemd's graph knows /var/log is a filesystem —
`systemd-journal-flush.service`'s own `RequiresMountsFor=/var/log/journal`,
upstream's guard against exactly this, orders against nothing. Measured on
boot 1 of the fresh machine, from systemd's own monotonic clock: flush
finished at 8.24 s, zfs-mount ran at 9.35 s. In between, journald flushed the
runtime journal into `/var/log/journal/<machine-id>` ON THE BOOT
ENVIRONMENT'S ROOT DATASET — creating the whole chain itself, Storage=auto
notwithstanding — and deleted `/run/log/journal/<machine-id>`. Then
`zfs mount -a` put the real /var/log on top (`overlay=on` is the OpenZFS
default, so mounting over the now-non-empty directory is silent). journald's
fd 23 pointed at the shadowed file — 8 MiB and growing under a bind mount of
/, invisible at every path journalctl checks. Every boot, deterministically:
the flush takes ~0.2 s, the ZFS import chain ~1.2 s.

Nothing errors, because nothing is wrong at the layer each tool checks:
journald's writes succeed, the mount table is consistent, journalctl
truthfully reports the visible roots empty, `systemctl is-active
systemd-journald` truthfully says active. The one line the machine ever
prints is journald's "Failed to open user journal file, falling back to
system journal: No such file or directory" — in dmesg, the log that still
works precisely because it is not journald's.

The control that closed the diagnosis: `systemctl restart systemd-journald`
on the running machine (mount now present, flushed flag standing) made the
journal appear on the DATASET and `journalctl` return entries for the first
time in the machine's life. Ordering is the whole defect.

The fix is one drop-in, shipped by os7-release
(`/usr/lib/systemd/system/systemd-journal-flush.service.d/os7.conf`):
`After=zfs-mount.service`. Ordering only, no Wants=; no new critical-path
work, since zfs-mount is already Before=local-fs.target and tmpfiles-setup —
which the flush precedes — is already After=local-fs.target. The runtime
journal holds every early message until the real /var/log is there, which is
what it is for. Verified on the machine: with the drop-in, the next boot's
journal is on rpool/DATA/log and journalctl answers. `check-image.py` now
requires the drop-in in the shipped squashfs.

Two rules this paid for again: a subsystem that reports success is not a
subsystem that worked (#73's shape — journald, the flush unit and zfs-mount
all exited 0 on every affected boot); and the structural fix — shipping
zfs-list.cache so EVERY dataset gets a real mount unit and RequiresMountsFor
works as upstream designed — stays open beside this, as it did beside #104's
fstab option.

## #110 — GNOME's documented way to brand the login screen does nothing on Ubuntu, and does it silently

**2026-08-29, measured out of the shipped `OS7-1.0.0.150-amd64.iso`**
([SESSION-LOGIN-SCREEN.md](SESSION-LOGIN-SCREEN.md)). An OS/7 desktop that
passed every check in hook 0090 and every desktop check in `check-image.py`
greeted its user with the Ubuntu wordmark, an orange highlight ring and a
Yaru-dark background. This is #85 in a second place: everything declared was
true, and the thing it was about was decided somewhere nothing looked.

**The greeter reads a different database, through a different profile, as a
different user.** GNOME's System Administration Guide gives one instruction —
put a keyfile in `/etc/dconf/db/gdm.d/` and run `dconf update` — and on Ubuntu
26.04 that directory is read by nobody:

```
/etc/dconf/db/gdm.d/           does not exist
/etc/dconf/profile/gdm         does not exist
/usr/share/dconf/profile/gdm   user-db:user
                               file-db:/var/lib/gdm3/greeter-dconf-defaults
```

There is no `system-db:gdm` in that profile, so there is nothing for a
`gdm.d` tree to be compiled into. `dconf update` reads it, writes
`/etc/dconf/db/gdm`, exits 0, and the greeter never opens the file. The
extension point that DOES work is Debian's, and it is written down in the first
six lines of `/usr/share/gdm/dconf/00-upstream-settings`: *"create your own file
next to it with a higher numbered prefix"*. `gdm.service` has
`ExecStartPre=/usr/share/gdm/generate-config`, which runs
`dconf compile /var/lib/gdm3/greeter-dconf-defaults /usr/share/gdm/dconf` on
**every start**. Sort order is precedence: `00-upstream-settings` (gdm3's),
`90-debian-settings` (a symlink to the ucf conffile
`/etc/gdm3/greeter.dconf-defaults`), then anything later.

**And the Ubuntu logo is not a default nobody set — it is set, by name, in a
package that cannot be removed.**

```
/usr/share/glib-2.0/schemas/10_ubuntu-settings.gschema.override
    [org.gnome.login-screen]       logo='/usr/share/pixmaps/ubuntu-logo-text-dark.svg'
    [org.gnome.desktop.interface]  accent-color = 'orange'
```

`ubuntu-settings` owns that file and `ubuntu-desktop-minimal` **Depends** on it,
so hook 0035's purge cannot reach it and its APT pin must not. A gschema
override sets the schema DEFAULT; a dconf database sets a VALUE; values win.
So the fix does not remove Ubuntu's line, it out-ranks it — one keyfile,
`/usr/share/gdm/dconf/95-os7-login-screen`, shipped by `os7-desktop-theme`.

**The orange is a SETTING, not the theme.** Both shell themes on the image
honour `org.gnome.desktop.interface accent-color` — 807 references to
`-st-accent-color` inside gnome-shell's own `gnome-shell-theme.gresource`, 903
inside Yaru's — so the ring around the highlighted user came from
`accent-color='orange'` in the same override, applying to the whole system.
The OS/7 desktop session had been drawing it too, under a theme whose entire
point is that it does not look like Ubuntu.

**Which stylesheet the greeter uses is an `update-alternatives` decision Ubuntu
wins by priority**, and that one can be answered with dpkg's own mechanism
rather than by replacing a file:

```
/var/lib/dpkg/alternatives/gdm-theme.gresource
  link  /usr/share/gnome-shell/gdm-theme.gresource                       (auto)
  10    /usr/share/gnome-shell/gnome-shell-theme.gresource               gnome-shell
  15    /usr/share/gnome-shell/theme/Yaru/gnome-shell-theme.gresource    yaru-theme-gnome-shell
```

`update-alternatives --set` selects gnome-shell's own and puts the link in
manual mode, so an upgrade of either package cannot take it back — the same
mechanism, and the same reasoning, as `x-terminal-emulator` in hook 0035 step
5a. Ubuntu's greeter refinements go with Yaru; what is kept is a stylesheet
that gnome-shell upgrades in lockstep with itself and that recolours from a
setting.

**The check that matters is a CONTROL, not a presence test.** Reading our own
keyfile back proves nothing — both sides come from this repository — and the
question is not "is the value there" but "does it beat the override". So hook
0090, the package's postinst and `check-image.py` all compile
`/usr/share/gdm/dconf` the way `generate-config` does, point a profile at the
result and ask **GSettings**, which is the only thing that resolves an override
against a dconf database. Then they compile the same directory with
`95-os7-login-screen` removed and require the answer to come back as Ubuntu's.
Measured, on the image, before any of this shipped:

```
with 95-os7-login-screen   logo = '/usr/share/pixmaps/os7-logo-login.svg'   accent = 'blue'
without it                 logo = '/usr/share/pixmaps/ubuntu-logo-text-dark.svg'   accent = 'orange'
```

A test whose control also passes is a test that measures nothing — #16's rule
about markers the command itself could have produced, applied to a setting.

**Ubuntu's own greeter-background schema is a real lever and a distribution-
specific one.** `com.ubuntu.login-screen` (`background-picture-uri`,
`background-color`, `background-repeat`, `background-size`) is consumed by
`/usr/lib/gnome-shell/libshell-18.so` and by nothing else on the image — it is
a Canonical patch, not GNOME. It is the only way to set the greeter background
without replacing a gresource, and if Ubuntu ever drops it the schema goes with
it, hook 0090's schema check turns red at build time, and a shipped machine
falls back to the stylesheet's dark grey. That is the correct failure mode for
a cosmetic; the wrong one would have been a stale CSS file nobody notices.

**What is still Ubuntu on that screen, stated so it is not rediscovered as a
bug:** the session chooser lists "Ubuntu" and "Ubuntu on Xorg" because
`ubuntu-session` ships those `.desktop` files and `gdm3` depends on it. The
default is `gnome-classic` (the dconf key #85 added), but the names in the
menu are Ubuntu's.

## #111 — the login screen came up EMPTY, because the check rendered the logo with a tool the greeter does not use

**2026-08-29, found by booting `OS7-1.0.0.153-amd64.iso` on a real machine**
([SESSION-LOGIN-SCREEN.md](SESSION-LOGIN-SCREEN.md) §11). The first machine
installed from the ISO that #110 fixed came up with the OS/7 blue background,
a working top bar, and **no login dialog at all**. Nothing to type a password
into. Every build check had been green, twice.

**The mechanism.** `gnome-shell` loads `org.gnome.login-screen logo` through
`St.TextureCache.load_file_sync`, which goes through **GdkPixbuf** — glycin on
Ubuntu 26.04 — and GdkPixbuf decides whether a file is an image by **sniffing a
fixed prefix**, not by parsing it. Measured on the shipped image by binary
search against a known-good SVG with a padded comment:

```
'<svg' beginning at byte 256   ->  loads
'<svg' beginning at byte 257   ->  "Couldn't recognize the image file format"
```

This repository writes long documentation headers. `os7-logo-login.svg` had a
35-line one, which put `<svg` at **byte 2764**.

**And the symptom is not a missing logo.** `load_file_sync` THROWS, inside
`LoginDialog._updateLogoTexture`, *while the dialog is being constructed*. The
background is painted by Ubuntu's `com.ubuntu.login-screen` patch elsewhere and
the panel is a separate actor, so both survive — and what is left is a screen a
user cannot log in from. A logo is cosmetic; the code path that loads it is not.

**Why every check passed.** Hook 0035 already had `librsvg2-bin` installed for
the plymouth mark, so it rasterised the greeter mark with `rsvg-convert` and
reported it green. `rsvg-convert` parses the XML properly and does not sniff
anything, so it renders the file perfectly. **It is simply not the loader the
greeter uses.** This repository's own rule — *a diagnostic must be checked
against the thing it claims to check* — broken by the person who had just
written three negative controls for the same feature.

The fix has three parts and the middle one is the durable one:

1. Both SVGs put their documentation **inside** the `<svg>` element, so `<svg`
   is at byte 39 whatever gets written about them later.
2. The check moved to hook 0090 and asks **GdkPixbuf**, through `python3-gi`
   (`Priority: important` on the image, with the GdkPixbuf typelib beside it) —
   the same call the greeter makes, at natural size and at scale 2. The
   rsvg-convert check in 0035 is **deleted**, not kept beside it: a check that
   can go green while the machine is broken is worse than no check.
3. `check-image.py` asks the same question of the finished ISO.

**A second, independent trap on the way to the fix, worth its own paragraph
because it produced a DIFFERENT error message.** Moving the comment inside the
element is not enough if the comment contains `--`: two consecutive hyphens are
**illegal inside an XML comment**, and a dashed rule (`-----`) used as a heading
underline is exactly that. That file passes the byte-offset test and then fails
to *parse*:

```
byte offset wrong  ->  "Couldn't recognize the image file format"   (sniffing)
'--' in a comment  ->  "Failed to load image ... org.gnome.glycin.Error"  (parsing)
```

Both produce the same empty login screen. The check asks both questions for
that reason.

**The controls.** The new check was run against three files: the fixed marks
(green), the file **exactly as 1.0.0.153 shipped it** (red, naming byte 2764),
and a file with an illegal `--` (red, naming the parse error). A check that
cannot fail on the artefact that caused the incident is not a fix.

**And one more time, the general shape**, which is #62's and #85's and #73's:
every declaration was satisfied, every check reported success, and the thing
they were about was decided by a component nobody had asked. Here the component
was the image loader, and the question that would have found it in one second is
"which program actually opens this file?"

## #112 — `Get-OS7BackupStatus` throws on the two machines that have nothing to compare

**Found by writing a manual.** Chapter 12 needed a picture of the backup status,
so the command was typed on a real installed machine. It did not print a status:

```
Get-OS7BackupStatus: The property 'NewestReplicated' cannot be found on this
object. Verify that the property exists.
```

The machine was healthy. `Get-OS7BackupPolicy` on the same console, one command
earlier, reported `Configured: True`, `Enabled: True`, two sources, eight and
four snapshots taken minutes before — and `TargetCount: 0`, because no
replication target had been created. That is an ordinary machine: snapshots are
on by default and replication is opt-in (BACKUP-PLAN B4), so **every machine
that has not opted in is this machine.**

The cause is two lines in `Get-OS7BackupStatus`
(`powershell/OS7/OS7.Backup.ps1`):

```powershell
$newestLocal  = ($policy.Sources | Where-Object Newest | Sort-Object Newest |
    Select-Object -Last 1).Newest
$newestRemote = ($targets | Where-Object { $_.NewestReplicated } |
    Sort-Object NewestReplicated | Select-Object -Last 1).NewestReplicated
```

`Select-Object -Last 1` over an empty pipeline yields **`$null`**, and
`OS7.psm1` line 53 sets `Set-StrictMode -Version Latest`, under which reading a
property off `$null` is a terminating error rather than `$null`. `$targets` is
`@()` whenever there is no target — and unconditionally so under `-SkipTargets`,
which is the parameter offered for exactly the case of not having one.

**Both lines have it, and the second one is the worse of the two.** `$newestLocal`
survived here only because this machine had already taken snapshots. On a
machine that has just been configured and whose first snapshot has not run,
`$policy.Sources | Where-Object Newest` is empty as well, and the same command
fails one line earlier — so the first status a new installation is asked for is
the one that cannot be given.

**The file already knew.** Sixty lines above, the same source carries a comment
saying that under `Set-StrictMode` a missing property is an error and not
`$null`, and that reading one unguarded throws *naming the property and not the
cause* — which is precisely the message above. The knowledge was written down
and the code below it did the other thing. Same shape as the P2-time paragraph
in CLAUDE.md, and the same argument: a paragraph has nothing checking it.

The fix is to take the value in two steps rather than as a property of a
pipeline that may be empty, and `Test-OS7Backup` should gain the two states —
no target, and no snapshot yet — because both are ordinary and neither was
covered by 63 green assertions.

**FIXED 2026-08-30, and the delay is the note's real lesson.** The paragraph
above says "the fix is" and it was written on 2026-08-29; nothing was changed,
and the defect was still in the product a day later, when
`installer/testing/run-surface.py` typed `Get-OS7BackupStatus -SkipTargets` at
a booted machine and got the identical message back. **A recommended fix in a
note is not a fix**, and nothing in this repository was watching the
difference — `Test-OS7Backup` stayed at 63 green, `check-image.py` stayed
green, and the only reason this surfaced again is that a new tool asked the
machine instead of asking the source.

What was actually changed, in `powershell/OS7/OS7.Backup.ps1`: both lines take
the selection into a variable first and read the property only if there is
one. The same was done at `OS7.Backup.ps1:331` (`.Creation`, which is the site
the manual's own picture caught) and `OS7.BackupRestore.ps1:409`, and the
nine-fold ZFS-property form of the same idiom is now one private helper —
see **#119**, which is that idiom rather than this instance.

Proof, on the machine and not in a self-test: the cmdlet returns a status
object and `exit 0`, with `NewestReplication` empty — the `$null` the code
always meant — where it previously threw.

## #113 — the cmdlet surface cannot see a timer, and the unattended update check is one

`Get-OS7Service` is the only view of systemd units the OS/7 layer offers. It
opens with:

```powershell
$splat = @{ Type = 'service' }
```

— pinned, with no parameter to widen it (`powershell/OS7/OS7.Service.ps1`). The
generic layer underneath accepts any type: `Get-SystemdUnit -Type` passes
`--type=` to `systemctl list-units`, and omitting it lists everything.

So `Get-OS7Service -Name os7-update-check.timer` returns nothing at all, on a
machine where that timer is installed. It is not a stale name:
`build/packages/os7-release/tree/usr/lib/systemd/system/` holds
`os7-update-check.timer` beside `os7-update-check.service`, and the timer is the
half that does the work — `OnCalendar=daily`, `RandomizedDelaySec=3600`,
`Persistent=true`, written against RELEASE-AND-UPDATE-PLAN §6, *"on a managed
fleet nobody types `Update-OS7`."*

**The failure mode is quiet and it is the wrong kind of quiet.** The `.service`
half IS a service and appears normally, so an operator asking about the
unattended check sees a unit that is `inactive/dead` — which is correct and
completely uninformative, because a template service pulled by a timer is
supposed to look like that. Whether the mechanism is *armed* is a property of
the timer, and the surface has no way to ask. §6's whole promise is a check that
happens without anyone typing anything; there is currently no cmdlet that can
confirm it will.

`Set-OS7Service -StartupType` has the same shape from the other side: it reaches
`Set-SystemdUnitStartup`, which is type-agnostic, so **enabling the timer works
and looking at it does not.** A surface where the write succeeds and the read
returns nothing is worse than one where both fail.

~~Until it is widened, the timer is inspected through the generic layer, and the
manual says so rather than pretending otherwise:~~

```powershell
Get-SystemdUnit -Name os7-update-check.timer -Detailed
```

**Fixed 2026-08-29, as a NOUN rather than a widening** — the open decision this
entry left ("either `Get-OS7Service -Type`, or a separate noun for timers")
resolved to the separate noun, recorded as POWERSHELL-SURFACE-PLAN P9. Windows
itself keeps services.msc and taskschd.msc apart, and `Get-Service` does not
list scheduled tasks either: `Get-OS7Service` stays deliberately
services-only, and `Get-OS7ScheduledTask` (with `Enable-/Disable-/Start-/
Register-/Unregister-`) is where timers live, over the Systemd layer's new
`Get-/New-/Remove-SystemdTimer`. The workaround paragraph above is superseded:
`Get-OS7ScheduledTask os7-update-check.timer` answers, and its `Healthy` names
the armed question this entry said no cmdlet could ask (including the
enable-without-start state, #115). Verified by `check-scheduledtask-logic.py`
(64 checks, recorded fixtures), `Test-SystemdModule` (76, recorded real
output), the same cmdlets run against real systemd 259 in an os7img container
(register → run → trap → refusal → unregister — and a mask refused with the
mask intact, a `%` surviving to the filesystem literally — all asked back),
and typed at an installed machine for the manual. The manual's chapter-6
workaround text was rewritten with it.

## #114 — a captured terminal slice must be replayed at the geometry the guest believed it had

The manual's console pictures are made by capturing the bytes one command
produced and replaying them into a terminal emulator, then painting the result
with the PSF the image ships. Three runs of `shoot-manual.py` produced garbage
before the pictures were right, and all three failures were the same mistake
seen from different sides.

**The mistake:** the emulator's size, and the slice's starting point, have to
match what the guest thought was true when it emitted the bytes. PowerShell
positions with ABSOLUTE cursor moves — `ESC[24;80H` before every repaint —
because PSReadLine redraws the line being edited on each keystroke. Those
coordinates are meaningful only against the screen the guest had.

| what was wrong | what the picture showed |
|---|---|
| harness set the guest to 100x30 with `stty`; PowerShell's formatter took the 100 and PSReadLine kept positioning in 80x24 | the command at the bottom right of an otherwise empty screen |
| slice started at the prompt AFTER `Clear-Host`, leaving the clear sequence outside it, so the replaying terminal never cleared | every absolute move landed on a screen that was not the one the machine had |
| slice included the keystroke-by-keystroke echo of a wrapped command | a staircase of half-typed commands, scrolling the real output away |

**What fixed it:** leave the console at its own 80x24 — which is also
SETUP-PLAN §2.4's reference geometry, so the emulator, the guest and the font
cell all agree; start the slice BEFORE the `Clear-Host` so the clear is inside
it and erases its own echo; and drop the input echo entirely, cutting at the end
of the last complete rendering of the command.

**`Remove-Module PSReadLine` does not help** and the log says why: the module
comes back for the next prompt. It was tried, the repaints continued, and the
byte stream is the evidence.

**And one that was not about rendering at all.** An earlier version ran `sudo
stty`, which needs no privilege. sudo printed a password prompt, the harness was
not waiting for one, and the NEXT COMMAND was typed into it — `sudo pwsh
-NoLogo` is seventeen characters and the log shows seventeen asterisks and
*"Authentication failed"* three times. Nothing reported that a command had been
eaten; the run simply never reached a prompt. That is #16 again, in its third
costume: **never send a second thing before the first one's acknowledgement has
actually arrived.**

## #115 — `systemctl enable` on a timer arms the NEXT boot only, and nothing says so

Measured on systemd 259 (259.5-0ubuntu3.4), in a container with systemd as
PID 1, while building the scheduled-task surface. A freshly written timer unit,
`daemon-reload`ed and then **enabled but not started**:

```
UnitFileState=enabled     ActiveState=inactive
NextElapseUSecRealtime=   (empty)
list-timers --all → "next": null
```

`enable` creates the `timers.target.wants` symlink, which is a statement about
the **next boot**. Until then the timer is enabled, inactive, and **never
fires** — and no tool on the machine reports a problem, because every
individual answer is correct: the unit file IS enabled, the unit IS inactive,
and an inactive timer having no next elapse is normal. The trap is the
combination, and the combination is exactly what an administrator produces by
running the one command whose name says "turn this on".

One `systemctl start` later the same timer is `active/waiting` with a real
`next`. So:

* `Enable-OS7ScheduledTask` enables **and starts**, deliberately both — a verb
  that did only what systemd's `enable` does would hand the operator this trap
  with an OS/7 name on it.
* `Get-OS7ScheduledTask`'s `Healthy` is `$false` for `enabled` + not `active`,
  because that state means "armed for a boot that has not happened, firing
  never until it does".
* The generic layer deliberately does NOT fold the two: `New-SystemdTimer`
  writes and verifies, and enabling/starting stay separate verbs there, so the
  distinction remains visible to anything built on it.

`Test-SystemdModule` replays the recorded state
(`systemctl-show-timer-enabled-inactive.txt`, captured from exactly this trap);
`check-scheduledtask-logic.py` holds the `Healthy` conclusion; and the
container run confirmed the whole road: disable, raw `systemctl enable`, ask —
`Healthy=$false`, `NextRun` unset, on real systemd.

## #116 — a disabled timer is invisible to `list-timers --all` AND `list-units --all`, and `left`/`passed` in the JSON are not durations

Two listing facts from the same measured session, both of which a
Windows-shaped "list the scheduled tasks" surface trips over:

**1. systemd does not load units nothing references.** A valid timer+service
pair, present in `/etc/systemd/system` and `daemon-reload`ed but neither
enabled nor active, appears in **neither** `systemctl list-timers --all` nor
`systemctl list-units --all --type=timer`:

```
list-timers --all --output=json "os7-task-idle.timer"  →  []
list-units  --all --type=timer  "os7-task-idle.timer"  →  []
list-unit-files --type=timer    "os7-task-idle.timer"  →  [{"unit_file":"os7-task-idle.timer","state":"disabled",…}]
systemctl show os7-task-idle.timer -p LoadState        →  LoadState=loaded   (on-demand)
```

`--all` reads as "everything" and means "everything loaded". A task registered
`-Disabled` — or disabled by an operator who intends to re-enable it — would
simply vanish from a listing built on either command, which is #113's shape
arriving a second time. `Get-SystemdTimer` is therefore a **union** of
`list-timers` (elapses) and `list-unit-files` (existence), with a point query
falling through to `systemctl show`, whose on-demand loader answers for
anything.

**2. `list-timers --output=json` names two fields for durations and fills them
with something else.** `next` and `last` are microseconds since the epoch and
are real (`last` is `0`, not null, for never-fired). `left` came back **equal
to `next`, byte for byte** — an absolute timestamp under a name that promises
a countdown — and `passed` was equally unrelated to any elapsed time on the
clock. Nothing in this repository reads either field; anything that starts to
should measure first.

Unlike journalctl's JSON (#113's session, point 2 of the Systemd module
header), list-timers' numbers ARE numbers — so the two JSON emitters in one
tool family disagree about whether a timestamp is a string, which is its own
small argument for recorded fixtures over remembered shapes.

---

## #117 — the BUILD HOST's filesystem decided the shipped permissions, and on Windows it lies: 27 world-writable paths in the ISO, two of them systemd unit directories

Found 2026-08-30 on the x64 Windows host, within an hour of the workbench
(`installer/testing/os7lab.py`) being able to ask an installed machine a
question. `ls -la /etc/ssh` on a booted OS/7 machine showed `drwxrwxrwx`, and
the trail led back past the installer, past the ISO, to `cp -a`.

**The chain, every link measured.**

1. `build/build.sh` stages the authored tree with `cp -a
   "${SRC_CONFIG}/includes.chroot" "${WORK}/config/includes.chroot"`, and
   `cp -a` preserves modes.
2. On this host the repository is a **Docker Desktop bind mount**, and it
   presents every path as `0777`. Asked inside the build container itself:

   ```
   stat -c "%a %n" /work/build/config/includes.chroot/etc  →  777 …/etc
   ```

3. live-build copies `config/includes.chroot/` into the image verbatim.
4. So the shipped squashfs of **OS7-1.0.0.159-amd64.iso** carried **27**
   world-writable files and directories — `find /mnt/sq -xdev \( -type f -o
   -type d \) -perm -0002 ! -perm -1000` — and they are *exactly* the paths the
   authored tree touches. `/opt`, `/var`, `/boot`, `/srv`, which it does not
   touch, are a correct `755`.

**What is in the 27.** `/`, `/etc`, `/usr`, `/etc/ssh`,
`/etc/ssh/sshd_config.d` and the config file in it, `/etc/xdg/autostart` and
two `.desktop` files in it — and

```
drwxrwxrwx  /usr/lib/systemd/system
drwxrwxrwx  /usr/lib/systemd/system-generators
```

Any local user can write a unit or a generator into those, and systemd runs
both **as root** on the next boot. That is a local privilege escalation in the
shipped product, not a hygiene complaint.

**Why nobody saw it.** A native mount carries real modes, so the Mac never
produced this image, and amd64 ISOs have only been built on Windows since
2026-08-28 (SESSION-AMD64-ON-WINDOWS.md). Seven checks were green on the
affected ISOs because not one of them asked about a mode. `check-image.py` read
the *content* of files out of the squashfs and never their permissions.

**The rule, and it is the general one.** A build must not depend on what the
host filesystem is willing to say about itself. `build.sh` now DECLARES the
modes after staging — `find -type d -exec chmod 0755`, `find -type f -exec
chmod 0644`, then the executables by name — and verifies its own work with
`find -perm -0002`, refusing the build if anything is left. Two hosts must
produce the same image, and that is only possible if neither of them is asked.

**And the check that makes it stay fixed** is not the build's own. `git` is the
one authority that reports the same mode on both hosts — it stores `100644` or
`100755` and nothing else — so `check-image.py` asks git what each authored
file should be and asks the SHIPPED squashfs what it is, plus a blanket "is
anything world-writable". Both went red against 1.0.0.159 before the fix
existed, which is the only reason to believe they check anything (the rule
about a diagnostic being checked against the thing it claims to check).

One deliberate exception is named there: hook 0075 chmods
`/etc/update-motd.d/00-os7-header` to 0755 because `run-parts` only runs what
is executable, and it verifies that itself.

---

## #118 — no installed OS/7 machine has SSH host keys, so sshd dies on every connection, and `ConditionFirstBoot` is why

Measured 2026-08-30 on a machine installed by `run-s5.py install` from
OS7-1.0.0.159-amd64.iso. `openssh-server` is in `os7-base.list.chroot` and
installed (`1:10.2p1-2ubuntu3.5`); `ssh.socket` is enabled, `ssh.service` is
socket-activated. The first connection attempt ever made to one of these
machines produced:

```
sshd[2090]: sshd: no hostkeys available -- exiting.
systemd[1]: ssh.service: Failed with result 'exit-code'.
systemd[1]: ssh.service: Start request repeated too quickly.
```

`/etc/ssh/ssh_host_*` does not exist. **Remote access to an installed OS/7
machine is impossible**, permanently, and nothing on the machine says so until
something tries to connect.

**The generator exists and never ran.** Ubuntu ships
`sshd-keygen.service` — `ExecStart=ssh-keygen -A` — and it is `enabled`. Its
status:

```
Active: inactive (dead)
Condition: start condition unmet
           └─ ConditionFirstBoot=yes was not met
```

This is **#33 in its quietest form**: an enabled unit whose condition fails has
not failed, it is `inactive (dead)`, and nothing anywhere reports a problem.

**And os7-setup is not the culprit — it does its half right.**
`installer/src/OS7.Setup/Steps/SystemSteps.cs:327` writes an EMPTY
`/etc/machine-id` into the target, with the correct reason recorded above it
(a machine-id copied from the live medium would make every machine the same
one), and the shipped squashfs carries an empty machine-id too (0 bytes,
measured).

**MEASURED ON A FIRST BOOT, 2026-08-30**, on a machine `os7lab.py install` had
produced twenty minutes earlier — `journalctl -b` on the only boot it has had:

```
systemd[1]: Initializing machine ID from random generator.
first-boot-complete.target … skipped, unmet condition ConditionFirstBoot=yes
sshd-keygen.service        … skipped, unmet condition ConditionFirstBoot=yes
/run/systemd/first-boot: No such file or directory
```

So systemd finds the machine ID uninitialised, initialises it — the first-boot
path, in so many words — and does **not** raise the first-boot flag, in the
same boot. The two are decided separately and they disagree.

**The consequence is wider than sshd.** Nothing gated on `ConditionFirstBoot`
runs on this product: `first-boot-complete.target` is skipped as well, and
anything that later hangs itself off that target would be skipped with it.
Why systemd does not raise the flag while taking the path that raises it is
**still open**, and it is now cheap to investigate: the bench installs a
machine and snapshots it before boot one.

**FIXED 2026-08-30 without answering that question**, because the answer is not
needed to stop relying on the flag. `os7-sshd-keygen.service` (in the
`os7-release` package, shipped enabled by symlink) runs `ssh-keygen -A` under
`ConditionPathExists=!/etc/ssh/ssh_host_ed25519_key` — the condition OS/7's own
first-boot units already use, and one this product controls rather than one
systemd computes. `check-image.py` asserts three things about it: the unit is
present, something wants it, and **the image ships no host keys of its own**,
because baked-in keys would give every machine in the world the same identity —
a far worse defect than the one being fixed.

**What was green while this was true.** `check-ssh-login.py` passes, and it is
not wrong: it runs a real sshd against an `os7img:*` **container** built from
the ISO. #93 said a container made from an ISO is not the ISO; this extends it
one step further — it is not the INSTALLATION either. What a container inherits
from the image build, an installed machine gets from its own first boot, and
those are different events.

---

## #119 — `(collection | Select-Object -Last 1).Property` is `$null.Property` when the collection is empty, and under `Set-StrictMode` that throws — the empty machine is the normal one

`powershell/OS7/OS7.psm1:53` sets `Set-StrictMode -Version Latest`, which is
right, and which turns reading a property off `$null` from a silent `$null`
into a terminating error. The idiom that meets it is everywhere:

```powershell
$newestRemote = ($targets | Where-Object { $_.NewestReplicated } |
    Sort-Object NewestReplicated | Select-Object -Last 1).NewestReplicated
```

When `$targets` is `@()` the pipeline produces nothing, `Select-Object -Last 1`
produces `$null`, and the trailing `.NewestReplicated` throws:

```
Get-OS7BackupStatus: The property 'NewestReplicated' cannot be found on this
object. Verify that the property exists.
```

**And the empty case is not the exotic one — it is a fresh install.** No
replication targets, no snapshots, no backup history: that is every machine on
its first day, and it is the machine an administrator is most likely to be
looking at.

**This is #112's idiom, and #112 had not been fixed at all.** That note —
written the day before — diagnoses the same two lines correctly, ends with
"the fix is to take the value in two steps", and no code was changed. So the
first thing this note records is not a subtle recurrence but a plain one: a
defect stayed shipped for a day with its own diagnosis sitting in the repository
beside it, and what found it again was a tool that asked a MACHINE rather than
a person re-reading the note.

The second thing is the part #112 did not see. The two lines it names are not
two mistakes, they are one idiom, and it appears eleven more times: `.Creation`
at `OS7.Backup.ps1:331` — the site the administrator manual's own picture
caught — `.Created` at `OS7.BackupRestore.ps1:409`, and **nine** occurrences of

```powershell
(Get-ZfsProperty -Name $d -Property canmount |
    Where-Object Name -eq 'canmount' | Select-Object -First 1).Value
```

across `OS7.psm1`, `OS7.Update.ps1` and `OS7.BackupTarget.ps1`. Two of those
nine already wrap themselves in `try { } catch { $null }` and one tests
`if ($theirGuid)` on the very next line — the callers were all written
expecting `$null`, and StrictMode was giving them a terminating error instead.
Fixing an idiom at the site where it was caught leaves the idiom.

**FIXED 2026-08-30 — the idiom, not the sites.** Thirteen occurrences, all
gone:

* `OS7.Backup.ps1:331, 965, 967` and `OS7.BackupRestore.ps1:409` name the
  selection in a variable and read the property only if there is one. These
  are the four over a genuinely optional collection.
* The nine `Get-ZfsProperty … | Where-Object Name -eq X | Select -First 1).Value`
  sites are now one private helper, `Get-OS7ZfsPropertyValue` in `OS7.psm1`.
  Private — it is not in `OS7.psd1`'s `FunctionsToExport`, so the surface is
  still 194 functions and P1/P4 are untouched: nobody types this. Z1 is
  untouched too, because the ZFS call is still `Get-ZfsProperty`.

Proof is on a machine, not in a self-test: the fixed module was pushed to a
running bench with `os7lab.py push` and `Get-OS7BackupStatus -SkipTargets`
returned a status object and `exit 0`, `NewestReplication` empty. **The
self-test could not have shown this** — `Test-OS7Backup` was 63 green
throughout, before and after, because it never calls the cmdlet on a machine
with nothing in it.

**How it was found, and why that matters.** Not by a check — by
`installer/testing/run-surface.py`, which types every Get- and Test- cmdlet at
a booted machine and records what came back. Seventy-seven functions, one
pass, and `Get-OS7BackupStatus -SkipTargets` came back `error` with the message
above. The module's own `Test-OS7Backup` is green (63 checks) and
`check-image.py` is green, because neither of them calls the cmdlet on a
machine with nothing in it.

**It is already visible in a shipped document.** `docs/manual/transcripts/92-backup-status.txt`
— the administrator manual's own picture of `Get-OS7BackupStatus -SkipTargets`,
taken from a machine by `shoot-manual.py` on 2026-08-29 — is not output. It is
this exception, at line 944. The manual ships a screenshot of the defect, which
is what happens when pictures are taken from a machine and nothing reads them
back.

---

## #120 — `Before=` on a socket that is `Before=sockets.target` builds an ordering cycle, and systemd breaks it by DELETING THE SOCKET

Introduced and found on 2026-08-30, both within an hour, and the note is kept
because the mistake is easy to make again and invisible from every angle except
one.

**The symptom.** After a boot, an installed machine listens on nothing:

```
ss -tlnp | grep :22                        ->  (no rows)
systemctl is-active ssh.socket ssh.service ->  inactive / inactive
systemctl is-enabled ssh.socket            ->  enabled
journalctl -b -u ssh.socket                ->  -- No entries --
```

Enabled, wanted by an active `sockets.target`, its symlink in place since long
before the boot — and **not one journal line about it**. It was never even
skipped; no job for it was ever scheduled.

**The cause, in systemd's own words**, found only by grepping the whole boot
journal rather than the unit's:

```
sockets.target: Found ordering cycle: ssh.socket/start after
  os7-sshd-keygen.service/start after basic.target/start after
  sockets.target/start - after ssh.socket
sockets.target: Job ssh.socket/start deleted to break ordering cycle
```

`os7-sshd-keygen.service` (#118's fix, written an hour earlier) said
`Before=ssh.service ssh.socket`. A `.service` gets `After=basic.target` from
DefaultDependencies; `basic.target` is after `sockets.target`; and `ssh.socket`
itself declares `Before=sockets.target`. Naming the SOCKET in `Before=` closes
the loop, and systemd's way out of a cycle is to delete one job from it — here,
the socket's.

**So the fix for #118 caused a worse version of #118.** Before it, sshd died
per connection and `ssh-keygen -A` repaired the machine. After it, the socket
never started at all, and no amount of key generation would help. The window
where it looked fine is the nastiest part: whether the machine is reachable
depends on which job systemd chooses to delete, so it worked on some boots.

**The fix is Ubuntu's own ordering, which had it right.**
`/usr/lib/systemd/system/sshd-keygen.service` says

```
Before=ssh.service sshd.service sshd@.service
WantedBy=ssh.service sshd.service sshd@.service ssh.socket
```

— `Before=` names only the SERVICES, and the direction is `WantedBy`, not
`Wants`. The socket may start whenever it likes; what must be true is that the
keys exist before sshd RUNS, and sshd runs when the socket triggers it. Reading
the unit that already solves the problem is cheaper than reasoning about which
orderings are safe.

**Measured after the change**, same machine, next boot: `ssh.socket` active,
zero "ordering cycle" lines in the journal, ssh answering from outside with no
intervention.

**Two rules out of this.**

1. **Never order a `.service` `Before=` a socket unit that is itself
   `Before=sockets.target`.** Order before the service the socket triggers.
2. **`journalctl -u <unit>` is not how you find out why a unit did not run.**
   The decision to delete its job is logged against `sockets.target`, not
   against the unit, so the unit's own journal is empty and reads as "nothing
   happened". `journalctl -b | grep <unit>` is what finds it.

`check-image.py` now asserts that this unit's `Before=` does not name
`ssh.socket`, and that both `ssh.service.wants` and `ssh.socket.wants` carry
its symlink.

**Confirmed in a shipped image**, OS7-1.0.0.163-amd64.iso, built after the
change — the whole `check-image.py` run is green and the three ssh assertions
read:

```
ok  the image carries OS/7's ssh host key unit — present
ok  and ssh.service and ssh.socket both want it, so it will actually run — enabled
ok  and it does not order itself before ssh.socket (that cycle deletes the
    socket, #120) — Before=ssh.service sshd.service sshd@.service
```

Two measurements, deliberately both: the machine one says the socket listens
after a boot, and this one says the ISO carries the ordering that makes it so.
The first without the second would have proved a hand-edited unit; the second
without the first would have proved a file.

## #121 — `$LASTEXITCODE` is rewritten only when a native command COMPLETES, so a bare read is either a StrictMode error or an EARLIER command's code

Found on 2026-09-01 by running `check-be-logic.py` on the x64 Windows host,
where its fake `zfs` — an extensionless script — is a file PowerShell finds but
cannot start. The error was:

```
Invoke-ZfsNative: The variable '$LASTEXITCODE' cannot be retrieved because it has not been set.
```

— a message about a variable, from the one function whose job is to report what
a command did.

**Both failure shapes were then measured in one pwsh 7.6.5 session** rather
than reasoned about:

1. A command that does not exist **throws** `CommandNotFoundException` — that
   path is fine and was never the problem.
2. A command that is **found but cannot be started** (the extensionless file on
   PATH) does **not throw**: the pipeline continues with empty output and
   `$LASTEXITCODE` is left exactly as it was. In a fresh session that is
   *unset*, and the next read is a terminating StrictMode error. After any
   earlier native call it is that call's code — so `& zfs list` returned
   `ExitCode = 0` with empty output, which every caller reads as **"the command
   succeeded and there are no datasets"**. A verification step that never ran,
   reporting success, is the exact bug shape this repository keeps paying for.

**The repo half-knew.** `Get-OS7PackageDrift` and `Get-OS7OsReleaseField` have
carried the guarded read since 2026-08-26, with a comment measuring the same
engine behaviour against a `.cmd` shim — but the six command RUNNERS
(`Invoke-ZfsNative`, `Invoke-OS7Native`, `Invoke-TimeCommand`,
`Invoke-NetCommand`, `Invoke-SystemdCommand`, `Invoke-DirectoryCommand`), whose
entire output is an exit code, all read it bare, and so did `Move-OS7Home`'s
copy-verification `diff` — the worst possible site for shape 2.

**The idiom, now everywhere a native exit code is read:**

```powershell
$global:LASTEXITCODE = $null          # reset: a stale code cannot be read as this command's
$out = & $exe @argv 2> $errFile
$code = if (Test-Path Variable:LASTEXITCODE) { $LASTEXITCODE } else { $null }
```

`$null` then means **"never completed through the pipeline"** and is its own
outcome: the throwing runners raise `"<line>` never completed: `<exe>` was
found but could not be started" (with stderr attached), the non-judging runners
return `ExitCode = $null` — which compares unequal to 0, so every existing
caller already treats it as a failure rather than a success.

**The mechanism is `check-ps-traps.py` class five**, because #112 already
proved a note is not a fix: any `$LASTEXITCODE` read outside the guard, in any
module file, fails the check. Baseline 0. On the day it was added it confirmed
all eight sites fixed and found no ninth.

## #122 — a path Docker has bind-mounted comes back as "exists" to `mkdir` and "absent" to `stat`, and `exist_ok=True` does not save you

Found on 2026-09-02 on the **x64 Windows host** (WSL2 + Docker Desktop) while
cutting the 1.0.0.174 preview. It cost four attempts across three different
tools before the pattern was visible, and the first diagnosis was wrong.

The failure, three times, at three paths:

```
make repo-amd64
  mkdir -p …/out/os7-repo …/out/os7-gnupg
  mkdir: Already exists
  make: *** [Makefile:212: repo-amd64] Error 1

run-s5.py install
  os.makedirs(self.dir, exist_ok=True)
  FileExistsError: [Errno 17] File exists: '…/.vm/s5'

run-s5.py install, next path
  FileExistsError: [Errno 17] File exists: '…/.vm/s5/tpm'
```

Measured on `…/.vm/s5`, and this is the whole of it:

```
mkdir -p  …/.vm/s5            EEXIST
stat      …/.vm/s5            ENOENT   (os error 2)
Windows   Test-Path .vm\s5    False
mkdir -p  …/.vm/zzz-probe     rc=0     (same parent, never bind-mounted)
grep s5 /proc/mounts          nothing
```

**The path exists to the syscall that creates and does not exist to the syscall
that looks**, Windows agrees it is not there, and it is not a mount entry. A
sibling in the same directory that Docker has never touched works normally.

**What the three affected paths have in common is that this repository
bind-mounts them into containers** — `out/os7-repo` is `-v …/out/os7-repo:/out`
in the Makefile's `BUILD_REPO`, and `.vm/s5` and `.vm/s5/tpm` are the bench and
its swtpm state, mounted into `os7-vm:amd64`. That is the pattern; the mechanism
below it is NOT established here and is not claimed.

**`exist_ok=True` is no defence, and the reason is worth knowing.**
`os.makedirs` swallows `FileExistsError` only if a following `path.isdir()`
agrees the directory is there. Here `isdir()` says no, so the exception is
re-raised — the flag is defeated by exactly the contradiction it looks like it
should absorb. Every Python harness in `installer/testing/` uses that idiom.

**The workaround is cheap: create the directory from WINDOWS.** PowerShell's
`New-Item -ItemType Directory` succeeds, and WSL then sees it immediately and
`mkdir -p` returns 0. `wsl --shutdown` would presumably drop whatever is cached,
but it also stops Docker Desktop's distro and was not tried.

**The first diagnosis was wrong and is recorded because it was plausible.**
Ubuntu 26.04 ships **uutils** coreutils rather than GNU's, and `mkdir: Already
exists` is uutils' wording — so the first conclusion was that uutils' `mkdir -p`
is not idempotent over several operands on drvfs, and the Makefile was patched
to split the call. The rerun refuted it: it failed again, and `gnumkdir` — GNU's,
in the same image — fails at the same path. The patch was reverted. What made
the wrong answer attractive is that the message names **no path at all**, so
there was nothing in it to point at the one operand that was special.

Two things follow for anything that builds here:

* **`mkdir -p` is not reliably idempotent on `/mnt/c` for a path Docker has
  mounted**, so a build step that assumes it can lose an hour to a message that
  says a directory both exists and does not.
* **"Already exists" for something that does not exist is the least helpful
  message in this file**, and it is worth recognising on sight: check the
  Windows side before believing either half of it.

---

## #123 — `[System.IO.Directory]` has no `SetUnixFileMode`, and the spelling that reads more correct is the one that throws

Found on 2026-09-07 while implementing `OS7.RemoteDesktop.ps1`, by
`installer/testing/check-remotedesktop-logic.py` running the certificate
generation on a real Linux filesystem. It had been written correctly, then
"corrected" into the defect during review, which is the part worth keeping.

The code creates `/etc/os7/remote-desktop`, sets its mode, and then generates a
private key inside it. The first version used `[System.IO.File]::SetUnixFileMode`
on the directory. That looks wrong — a directory is not a file — so it was
changed to `[System.IO.Directory]::SetUnixFileMode`, which reads better and does
not exist:

```
Method invocation failed because [System.IO.Directory] does not contain
a method named 'SetUnixFileMode'.
```

Asked of .NET in `os7img:175` rather than of intuition:

```
Directory has SetUnixFileMode:   False
File::SetUnixFileMode on a DIRECTORY:
    ok -> OtherExecute, OtherRead, GroupExecute, GroupRead, UserExecute, UserWrite, UserRead
Directory.CreateDirectory(path, mode) overload:   True
```

`File.SetUnixFileMode` **is** `chmod(2)` and takes any path, directory included.
`Directory` has only the `CreateDirectory(path, unixCreateMode)` overload, for
the create-with-mode case. So the pair is asymmetric, and the symmetric-looking
spelling is a `MethodInvocationException` at run time — not at parse time, which
is why `check-ps-traps.py` cannot see it and only running the code can.

**What made it cheap:** the failure was inside a `try`/`catch` that tolerated a
`chown` failing in a container, so it produced no key and no error — the check
reported "a key was generated to inspect: FAIL" and nothing else. Recording the
swallowed exception in the result (`$r.key_generation_error`) turned one
useless assertion into the message above. A `catch` that discards is a
diagnostic that has been switched off.

**The rule:** a .NET method that PowerShell resolves at run time is not checked
by anything until it runs. Where one is used for a filesystem or platform
operation, the check that covers it has to execute it on the platform, and the
catch around it has to keep the exception.

---

## #124 — a systemd unit that has never been started is in NO list, so "is it running" comes back EMPTY rather than "no"

Found on 2026-09-07 on a booted OS/7 machine, by reading
`Get-OS7RemoteDesktop` on an installation where Remote Desktop had never been
turned on. `Running` printed as blank where `False` was the truth.

```
Running is null:            True
RunningReason:              (empty)
Get-SystemdUnit returned:   0        # for gnome-remote-desktop.service
```

The unit file is on disk the whole time. systemd lists **loaded** units, and a
unit that is disabled and has never been started is not loaded — so it is in
neither `list-units` nor the default `Get-SystemdUnit` answer, and the cmdlet
above it, written as `if ($unit) { $running = … }`, left its variable at the
`$null` it was initialised to.

**This is BUILD-NOTES #116 arriving in a third place.** The timer surface
already had to merge `list-unit-files` with `list-timers` because a timer that
is neither enabled nor active is invisible to both; the same fact about systemd
reaches any cmdlet that asks "is this unit running" about a unit nobody has
started yet, which for an opt-in feature is *every machine that has not opted
in*.

It matters because of the convention it breaks. `$null` means "could not be
asked" everywhere in this surface (P6), and a machine reporting "cannot tell"
about a daemon that is certainly not running sends an operator to look for a
broken systemd. The three cases are now kept apart in `Get-OS7RemoteDesktop`:

| what happened | answer |
|---|---|
| systemd threw | `$null` — it could not be asked |
| no rows, and the unit file is on disk | `$false`, with the reason saying the unit has never been loaded |
| no rows, and no unit file | `$null` — the question is about a machine this cmdlet does not understand |

**The rule:** "systemd did not list it" is not "it is not there". Before writing
`$null` for a unit, ask whether the unit file exists — the answer that is
missing from the list is usually the answer the operator wants.

---

## #125 — `pam_faillock authfail` PREPENDED to a service breaks every login on it, and a prepend cannot wrap an `@include`

Found on 2026-09-07 on a booted machine, by doing it: the allow-list and the
lockout were written into `gdm-authd` as one block at the top of the auth
stack, and afterwards the LOCAL console login — which had succeeded minutes
before with the same password — failed three times in a row.

What was written:

```
auth     required        pam_faillock.so preauth
auth     required        pam_access.so   nodefgroup accessfile=…
auth     [default=die]   pam_faillock.so authfail
#%PAM-1.0                                              <- the service's own stack
auth     [success=ok …]  pam_succeed_if.so user != root quiet_success
auth     [success=1 …]   pam_authd.so
```

**`authfail` is meant to run AFTER the authentication modules** and record the
failure they produced. Placed before them it runs before any password has been
checked, and with `[default=die]` it ends the stack. `pam_access` was innocent:
removing the two `pam_faillock` lines and changing nothing else made the same
console login succeed and reach the desktop.

The documented placement wraps the authentication modules:

```
auth  required           pam_faillock.so preauth
@include common-auth                                   <- the modules
auth  [default=die]      pam_faillock.so authfail
auth  sufficient         pam_faillock.so authsucc
```

**and a block that is PREPENDED cannot wrap anything.** The service file ends in
an `@include`; there is no position a prepending writer can reach that is after
it. Ubuntu's answer is `pam-auth-update`, which edits `common-auth` itself — and
that is every service on the machine, ssh and the text console included, which
is a different and much larger decision.

So v1 of the Remote Desktop feature ships the allow-list and **no lockout**, and
says so in `Get-OS7RemoteDesktop` (`LockoutEnforced` is `$false`) and in
`Test-OS7RemoteDesktop` rather than leaving a gap to be discovered.

**The rule:** a PAM module whose documentation shows it wrapping other modules
cannot be installed by a writer that only prepends. Check the shape of the
insertion against the shape the module needs before writing the code, and test
a login on the machine — a stack that parses is not a stack that authenticates.

---

## #126 — PAM has no trailing comments: a marker after a module's arguments IS an argument

Found in the same session, in the same block, and it survived a working test
because the module it was passed to ignored what it did not recognise.

To make its own lines findable and removable, the code appended a marker:

```
auth  required  pam_access.so nodefgroup accessfile=/etc/security/os7-…  # os7-remote-desktop
```

`/etc/pam.d` is not a shell and not an ini file. A line is
`type control module-path module-arguments`, and **everything after the module
path is an argument** — so `pam_access` was handed `#` and `os7-remote-desktop`
as two options. It happened to tolerate them; `pam_faillock` or a module with
strict option parsing would not, and the failure would arrive as a login that
does not work with nothing in the file that looks wrong.

The fix is that a marker only ever occupies **its own comment line**, and OS/7's
own module line is recognised by the file it names:

```powershell
$_ -notlike "*pam_access.so*$($script:OS7RdpAccessFile)*"
```

`check-remotedesktop-logic.py` asserts it directly — no module line the policy
generates may contain a `#` at all — because this is invisible in a file that
looks perfectly ordinary.

**The rule:** every configuration format has its own idea of a comment, and
three of them in this repository do not have one where it was assumed
(`/etc/pam.d` here, `grd.conf`'s GKeyFile, and a PAM `access.conf` origin list).
Put the marker on a line of its own, or identify the line by its content.

---

## #127 — a parameter the callee does not have, in the one call nobody had run

Found 2026-09-07 by executing `Join-OS7Domain` for the first time. It called

```powershell
Set-SystemdUnitStartup -Name 'sssd' -Enabled -Confirm:$false
```

and that cmdlet takes `-Startup` with a `ValidateSet` of
`Enabled`/`Disabled`/`Masked`. There is no `-Enabled`. PowerShell reports it at
INVOCATION, not at parse time, so the file imports, the module loads, every
other function works, and the defect exists only on the line nobody has
executed.

**What made it survive was the handling around it.** The call sits inside a
`try` whose `catch` writes one line:

```
OS7-STEP sssd could not be started here: A parameter cannot be found that matches parameter name 'Enabled'.
```

That is one line among five in a successful join, it does not change the exit
status, and the returned object still says `Joined = True`. And the machine
looked right anyway, because this image ships `sssd` enabled already — so the
step that did nothing was indistinguishable from the step that worked. On an
image where sssd is not pre-enabled, the join would have left it un-enabled and
the machine would have dropped out of the domain at the next boot, weeks later,
with nothing to connect it to the join.

Every other caller of that cmdlet in the repository was correct:
`OS7.ScheduledTask.ps1` three times, `OS7.Service.ps1` once, all `-Startup`.
The wrong one was in the only function that had never been executed.

**Why no existing check caught it.** `check-installer-cmdlets.py` exists for
exactly this class — it reads the C# for what `os7-setup` will type and asks
PowerShell what will bind, and it found `-Root`/`-PasswordFile` against a
cmdlet with `-TargetRoot`/`-Password` (#108). But its scope is the installer's
calls into PowerShell. Nothing looked at PowerShell calling PowerShell, which
is 194 functions calling each other.

**The rule, now mechanised:** `check-ps-traps.py`'s sixth scan. For every call
to a function the tree itself DEFINES, every `-Parameter` named in the call must
resolve to a parameter that function declares — allowing PowerShell's own
unambiguous-prefix rule (`-Start` for `-Startup`) and the common parameters. A
call that splats is skipped, because its keys are not knowable from the source,
and so is a callee with a `dynamicparam` block. Baseline 0.

The scan was verified against the defect rather than trusted: the `-Enabled`
call was re-introduced into a throwaway copy of the tree and the rule found it,
naming file, line, callee and the parameter that does not exist.

---

## #128 — a password typed through a remote-desktop client is typed on the SERVER's keyboard layout, and a wrong one looks exactly like a rejected one

Found on 2026-09-07, after it had already been written into a plan as a product
defect and pushed to a public repository. That is the part worth keeping: the
measurement was real, the reasoning was careful, and the conclusion was wrong.

**The claim that was published.** A local account could sign in at the physical
console GDM greeter and was rejected at the same greeter delivered over RDP.
Both were measured going through the same PAM service (`gdm-authd`), the greeter
logged `authd: Broker selected local` and `Sorry, that didn't work`, and
`pam_unix(gdm-authd:auth): authentication failure` named the right user with the
client's IP. The password field was photographed showing **exactly fifteen dots
for a fifteen-character password**, which was taken as proof that the password
had arrived intact. A defect was written up: "the authd local broker rejects a
password the same account and the same PAM service accept at the console".

**What was actually happening.** The password was `os7-s5-password`. The machine
is installed with `XKBLAYOUT="de"` and the greeter has no GSettings input source,
so it uses that. The test client was FreeRDP driven by `xdotool` into an Xvfb
whose X keymap is US. **RDP carries SCANCODES, not characters**: the hyphen key
of a US layout is `ß` on a German one. Fifteen keystrokes went in and fifteen
dots appeared, and two of the characters underneath were not the ones typed.

The whole thing collapsed in one test: the same account, the same client, the
same everything, with the password changed to `alfabravo7` — letters and a digit
only, no punctuation, no `y` or `z` (which German and US also swap). The login
completed and the desktop came up over RDP, and `loginctl` showed

```
session 12: Name=os7admin Remote=yes RemoteHost=172.17.0.3
            Service=gdm-authd Type=wayland Class=user State=active
```

**Why the dot count was not the check it looked like.** A password field shows
one dot per keystroke and says nothing about which character each produced. It
answers "did the keystrokes arrive", which was never in doubt, and reads as
though it answers "did the password arrive", which was the question.

**The rules this leaves.**

1. **A credential used in an automated test across a keyboard boundary must be
   layout-invariant** — ASCII letters excluding `y` and `z`, and digits. Where a
   test must use a realistic password, the layouts on both sides have to be
   pinned and asserted, not assumed.
2. **Before writing up a rejected authentication as a defect of the
   authenticator, prove the credential arrived.** Type it into a field that
   echoes, or authenticate the same string through a path that shares nothing
   with the one under test.
3. **A product defect published is worse than a defect not found**, because it
   is repeated. This one reached `docs/REMOTE-DESKTOP-PLAN.md` as RL14, HANDOFF
   and a commit message before it was disproved, and the correction had to be
   pushed to the same places.

### The three log lines that were not evidence

Read afterwards out of authd's own source and issue tracker (sourced, not
measured here) — and this is the transferable half, because each of these read
like a clue and none of them is one:

* **`authd: Broker selected local` is the CORRECT outcome, not a symptom.** In
  authd the "local" broker is a *sentinel, not an authenticator*: the manager
  creates it first with an empty config and no D-Bus connection, and it exists
  so authd can say "this user is not mine". It never verifies a password. With
  `/etc/authd/brokers.d` empty — which OS/7 knows it is, C8a — every user
  resolves to it. Reading this line as "authd tried and failed" is backwards.
* **`Sorry, that didn't work. Please try again.` is GNOME Shell's own generic
  message**, from the GDM JavaScript, logged by Ubuntu's shell/authd
  integration. It names no module and carries no information about which one
  failed. It appears in upstream reports whose actual cause was `pam_unix`
  rejecting.
* **`gkr-pam: stashed password to try later in open session` is emitted for a
  correct and an incorrect password alike.** It records that an authtok
  existed, not that it was right.

And the line that WAS evidence, pointing the opposite way from how it was read:
`pam_unix(gdm-authd:auth): authentication failure`. `pam_authd` returns
`PAM_IGNORE` when only the local broker is available, and the control in
`/etc/pam.d/gdm-authd` maps `ignore` to "carry on" — so that line proves the
fall-through **worked** and authd was already out of the transaction. The module
that rejected the password was `pam_unix`, the same module and the same
`/etc/shadow` row that accept it at the console. That alone should have moved
the search to the input path.

One fact about the shipped image, worth knowing and NOT the cause here: OS/7
carries authd **0.6.1** while upstream is at 0.6.4, and the gap contains
`#1696`, which short-circuits the local-broker-only case to `PAM_IGNORE`
earlier, and `#1713`, a mutex for the GDM conversation that is not
goroutine-safe. Neither was implicated by any measurement above.

---

## #129 — `$x = if (…) { @() }` assigns NOTHING, so the empty branch is `$null` and `.Count` throws

Found on 2026-09-07 on a booted machine, in a cmdlet that had just done its job
correctly: `Unlock-OS7Account` cleared the account's tally, verified it, and then
threw *"The property 'Count' cannot be found on this object"* on the way out.

The code read:

```powershell
$still = if ($null -eq $after) { @() }
         else { @($after | Where-Object { … }) }
if ($still.Count) { throw … }
```

**An `if` used as an expression yields its branch through the PIPELINE, and a
pipeline drops an empty collection.** `@()` written to the pipeline is nothing at
all, so `$still` is `$null`, and `$null.Count` under
`Set-StrictMode -Version Latest` is a terminating error. The same statement with
a NON-empty branch works perfectly, which is why it survives every test where
something is found.

This is **BUILD-NOTES #92's mechanism in a third syntactic form**. #92 is the
one about `return @($value)` unrolling on the way out of a function; #112/#119
is the property read off a pipeline that may be empty. This is neither spelling
and `check-ps-traps.py` sees none of them here, because the offending token is
`if`.

The same file carried it a second time, and there it was **silent**: 

```powershell
$lockedNames = if ($null -eq $locked) { $null }
               else { @($locked | Where-Object { $_.Locked } | … ) }
```

On a machine where nobody is locked out the `else` branch yields an empty array,
the assignment produces `$null`, and the cmdlet reports `LockedAccounts` as
`$null` — which this surface reserves for *"could not be asked"*. A healthy
machine would have read as an unanswerable one, with nothing throwing to say so.

**The rule:** never let an empty collection travel through a pipeline to reach a
variable. Assign the empty case directly and mutate:

```powershell
$still = @()
if ($null -ne $after) { $still = @($after | Where-Object { … }) }
```

and read the count as `@($still).Count` if there is any doubt left. The three
faces of this now cost this repository four separate debugging sessions.

---

## #130 — `return ,$collection` and `return $collection` are each wrong for one caller, and a CMDLET has a third option

Found on 2026-09-07 in this module's own self-test, which reported the
contradiction in one line:

```
FAIL  a session that vanished between list and show is SKIPPED   [ids=[10,c1] count=1]
```

Two sessions in the collection, and `.Count` of one. `Get-SystemdSession` ended
with `return ,$out` — the comma that AD-PLAN **AL9** recommends for protecting an
empty result from being unrolled into nothing. It does protect it, and it makes a
NON-empty result a nested collection: the caller's `@(Get-SystemdSession)` sees
one object (the list), while `Get-SystemdSession | ForEach-Object` still
enumerates two. A cmdlet whose `.Count` and whose pipeline disagree is worse than
either failure alone, because every quick check of it passes.

The two spellings, and what each breaks:

| | empty result | two results |
|---|---|---|
| `return $collection` | unrolls to **nothing**; `$x` is `$null` and `$x.Count` throws | two objects, correct |
| `return ,$collection` | one empty collection, correct | **one** object that is a collection |

AL9 records this as a dilemma with no safe spelling, and for a private helper
that is true. **For a cmdlet it is not**, because a cmdlet has a caller contract
the helper does not: emit the objects and let the caller write `@(...)`.

```powershell
return $out          # emits 0, 1 or many objects
```

`@(Get-SystemdSession)` is then an empty array for none and a two-element array
for two, which is what every other `Get-` in these modules already does and what
a PowerShell user expects. The rule is not "always use the comma" or "never" — it
is that a function returning a collection must decide which contract it offers,
and a cmdlet's is the pipeline's.

This is the fourth face of the empty-collection family in this repository (#92
the unroll on return, #112/#119 the property read off an empty pipeline, #129 the
`if` used as an expression, and this). They share a cause: PowerShell has no way
to say "a collection of zero things" through a pipeline.

---

## #131 — a git worktree made by Windows git cannot be built from WSL

Found 2026-09-07, needing a reproducible build while another session edited the
working tree. A `git worktree` at HEAD is the right answer to that, and #43
already says how to build in one:

> Build through the **Makefile**, which asks git on the host
> (`scripts/os7-source-facts.sh`) and hands the three facts in.

**On this host "the host" is two things.** Windows git created the worktree and
wrote a Windows path into its `.git` file:

```
gitdir: C:/Users/BastianWirth/source/repos/OS7/.git/worktrees/os7-phase3-build
```

WSL git cannot follow `C:/…`. So `make build-amd64`, run through WSL's make,
got nothing out of `os7-source-facts.sh`, handed no facts to the container, and
`build.sh` refused:

```
!!! that path is outside this container. Build through the Makefile,
!!! refusing to build an ISO whose version identifies nothing.
```

That refusal is #43's own guard and it worked exactly as intended — the
alternative is the `1.0.0.0` ISO that made #43 necessary. The fix is one line:
rewrite the pointer to the WSL form.

```sh
printf 'gitdir: /mnt/c/Users/…/OS7/.git/worktrees/<name>\n' > <worktree>/.git
```

**AND THE FIX HAS A REVERSE SIDE THAT BREAKS A CHECK.** With the WSL path in
place, **Windows** git can no longer read the worktree, and anything run from
PowerShell that asks git about it gets nothing. `check-image.py` reported

```
FAIL  the 0 authored includes.chroot files carry git's modes
```

Zero expected files — and the check is right to fail on that rather than pass,
because `bool(want) and not wrong` refuses an empty expectation. Restoring the
Windows pointer gave 12 files and a green run. So the pointer is a mode switch:
the WSL form to build, the Windows form for everything driven from PowerShell.
A worktree used from both sides needs it changed twice, which is worth knowing
before an afternoon is spent on it.

**The rule:** on a host where two gits disagree about what a path is, a
worktree's `.git` file is a per-tool setting rather than a fact. Prefer the main
checkout where possible, and when a worktree is genuinely needed — a build that
must be reproducible while somebody edits the tree — set the pointer for the
tool that is about to run and set it back afterwards.

---

## #132 — an installed amd64 machine has no serial console, so `run-phase3.py boot` cannot see it

Found 2026-09-07, the first time `run-phase3.py` ran on the x64 Windows host.
`install` passed and `walk` passed; `boot` timed out after 600 s with **398
bytes** of serial output, ending at

```
BdsDxe: starting Boot0002 "OS/7" from HD(1,GPT,…)/\EFI\OS7\shimx64.efi
```

**The machine was fine.** Opened as an `os7lab` bench and photographed, it
showed GRUB's branded menu, kernel messages, `Please unlock disk os7_root:`,
and after the passphrase a login prompt, the right boot environment in the
MOTD, and a PowerShell prompt. `/proc/cmdline` says why none of it was on the
wire:

```
BOOT_IMAGE=/BOOT/os7_…@/vmlinuz-7.0.0-30-generic root=ZFS=rpool/ROOT/os7_… ro
boot=zfs crashkernel=2G-4G:320M,…
```

**No `console=` at all.** The live medium gets `console=ttyS0` because the
harness puts it on the direct-boot command line; the installed system inherits
nothing, so it speaks to tty0 only. On arm64 the serial port is the primary
console, the same harness sees everything, and this stayed invisible until the
vmarch.py port was actually exercised on amd64.

It is not a regression: `install`, which uses the same Setup, passed in the
same run.

**The trap is the shape, not the parameter.** A harness that observes a machine
through one channel is asserting something about that channel as much as about
the machine, and "nothing arrived" is indistinguishable from "nothing happened".
600 seconds of silence read exactly like a machine that does not boot, and the
only thing that separated them was looking at the screen.

Two fixes, deliberately not chosen here: Setup could write a console onto every
installed command line — defensible for a server product, and a D-level
decision because it changes what the console IS on every machine — or the boot
phase could observe the screen on amd64 as `walk` already does, which also
needs a command channel for its ten assertions and would make the phase a
different shape per architecture. docs/SESSION-PHASE3-ON-AMD64.md carries the
measurements.

## #133 — `readlink -f` on a built image's symlink answers about the READING system, exits 0, and can be right for the wrong file

Found 2026-09-07 while making the install medium Secure-Boot-bootable. The
loader has to come out of the squashfs the build just wrote, and the file to
copy is

```
/usr/lib/shim/shimx64.efi.signed -> /etc/alternatives/shimx64.efi.signed
                                 -> /usr/lib/shim/shimx64.efi.signed.latest
```

an **absolute** two-hop symlink through the alternatives system. Extracted to
`/tmp/sb` and asked from the build container:

```
$ readlink    /tmp/sb/usr/lib/shim/shimx64.efi.signed
/etc/alternatives/shimx64.efi.signed
$ readlink -f /tmp/sb/usr/lib/shim/shimx64.efi.signed
/etc/alternatives/shimx64.efi.signed          <- exit 0
$ [ -e /etc/alternatives/shimx64.efi.signed ] ; echo $?
1                                              <- and it is not there
```

**Exit 0, and a path that looks exactly like the answer.** It is the image's
own namespace, so it reads as correct to anybody checking the output rather
than the file; `[ -n "$x" ]` passes. Only opening it fails, and that is one
`cp` later, in a build whose earlier lines all succeeded.

**The worse case is the one that does not fail at all.** The build container is
one `apt-get install shim-signed` away from having
`/etc/alternatives/shimx64.efi.signed` itself — and then `readlink -f` returns
a real, readable, correctly Microsoft-signed file: **the container's shim, not
the product's.** Every check that asks "is this shim signed by Microsoft" says
yes. The medium would ship a loader from a different snapshot than the machine
it installs, and nothing in the build would have a word to say about it.

So `build/lib/efi-remaster.sh` walks the chain itself, inside the extraction
root, and never calls `readlink -f`:

```sh
while [ -L "${root}${p}" ]; do
    t="$(readlink "${root}${p}")"
    case "${t}" in /*) p="${t}" ;; *) p="$(dirname "${p}")/${t}" ;; esac
done
```

which is the same resolution `grub-install` performs inside the installed
system — so the medium's shim and the disk's shim are the same bytes, and
`installer/testing/check-image.py` requires that rather than hoping for it.

**The general rule: a path read out of one root must be resolved in that root.**
It is why check-image.py chroots to run `os7-setup --version` instead of `cd`-ing
into the squashfs (see its header), and it will bite anything that reads a built
image from outside — `readlink -f`, `realpath`, `cp -L`, `install`, Python's
`os.path.realpath`, all of them silently.

## #134 — no harness could boot the install medium through its own bootloader, which is why an unsigned one lived on it for months

Not a bug in any file — a hole in the observation, and the reason
BUILD-NOTES has a #133 at all.

Every VM harness in `installer/testing/` boots the live medium by handing QEMU
`-kernel` and `-initrd` lifted out of the ISO (`vmscreen.py`, and `os7lab.py`
whenever `--iso` is given, which sets a command line unconditionally). Three
older scripts do `-cdrom … -boot d` (`run-zfs.py`, `run-backup.py`,
`run-s3.py`) — and `vmarch.py` deliberately hands them the **non**-Secure-Boot
OVMF, with a comment saying why: the medium's GRUB was unsigned, so the
MS-keyed firmware would refuse it.

The result: **the ISO's bootloader had never run in this repository**, on
either host. `run-phase3.py boot` proves an installed disk boots; nothing
proved the medium did, and the medium was the artefact being shipped. Under
Secure Boot — the amd64 factory setting — a Microsoft-keyed firmware answered:

```
BdsDxe: failed to load Boot0002 "UEFI QEMU DVD-ROM QM00005 " …
        : Access Denied -- rejected probably by Secure Boot
>>Start PXE over IPv4.
```

measured 2026-09-07 on `OS7-1.0.0.175-amd64.iso`, and the fixed medium
(1.0.0.192) reaches Setup's welcome screen under the same firmware.

**Two things worth carrying.** First, the same shape as #132: a harness that
observes through one channel asserts something about the channel too, and here
the channel skipped the component under test entirely. Second, the medium is
cheaper to observe than anybody assumed — **OVMF and GRUB both write to the
serial line on amd64**, so the whole boot menu is legible as text without a
single screendump:

```
BdsDxe: starting Boot0002 "UEFI QEMU DVD-ROM QM00005 "
GNU GRUB  version 2.14
*Install OS/7 (amd64)
 OS/7 (amd64) — live session, without installing
 The highlighted entry will be executed automatically in 10s.
```

Anything asserting on the medium's boot can therefore assert on strings, which
is what a harness should do; the screendump is only needed once the kernel has
taken the console, because the installed system carries no `console=` (#132).

## #135 — `expect` matches the ACCUMULATED buffer, so waiting twice for the same pattern returns instantly

**2026-09-08, the first run of `run-secureboot.py policy`.** The phase waits
for the passphrase prompt, types the passphrase, and waits again — for a login
prompt, or for the passphrase prompt a second time, which would mean the
keyslot did not open:

```python
i = c.expect([r"unlock disk", …], 900, "the passphrase prompt")   # matched
c.send(PASSPHRASE)
i = c.expect([r"\blogin:", r"unlock disk"], 600, "a login")       # matched at once
```

The second call returned **immediately with index 1**, out of the text the
FIRST one had already matched, and the harness reported that the passphrase
had been rejected on a machine that was about to accept it. There is no
"still waiting" line in the log, which is the tell: the failure took no time
at all.

`Console.buf` accumulates until something calls `drop()`, and `ask()` drops
before every command — which is why nothing else in the repository had hit
this. A bare `expect` after another `expect` is the one place it bites.

**The rule: `drop()` before waiting for something you have just waited for.**
And it is worth waiting for the negative case explicitly rather than letting a
timeout stand in for it — a rejected passphrase and a hung boot are different
findings, and a 600-second silence does not distinguish them. This is #16's
family: there the marker was one the typed command carried, here it is one the
previous wait had already consumed.

## #136 — booting through the firmware makes its NVRAM state, and `-boot d` does not overrule OVMF's BootOrder

**2026-09-08, the first two `run-secureboot.py all` runs.** The phase that
boots the install medium sat at

```
OS/7 TPM: no /dev/tpmrm0 - falling back to the passphrase
Please unlock disk os7_root:
```

for a machine it was not about — and the run after that reached

```
BdsDxe: failed to load Boot0008 "OS/7" from HD(1,GPT,…)/\EFI\OS7\shimx64.efi: Not Found
>>Start PXE over IPv4.
```

without ever trying the CD-ROM. Both are the same cause: `grub-install` writes
an NVRAM boot entry during the install, that entry lives in the **firmware
variable store**, and OVMF honours its own `BootOrder`. `-boot d` is a hint to
QEMU's own boot logic, not an instruction to a UEFI firmware.

So a variable store is not a scratch file. It carries the machine's boot
options, which means:

* a medium phase run after an install boots the **disk**;
* the same phase run after the disk was wiped boots **nothing** and goes to
  the network, because the entry survives the filesystem it names.

`run-secureboot.py` therefore keeps THREE stores, and the reason each exists is
in the code: one made fresh for the medium (which also attaches no disk), one
made fresh at the start of an install and then carried into the disk phase
BECAUSE the install's own NVRAM entry is what a real machine boots from, and a
non-enforcing one for the policy control.

**Every other harness here is immune, and that is the tell.** They hand QEMU
`-kernel`, so the firmware is never asked what to boot and its NVRAM never
matters — the same blind spot as #134, one layer further in. Anything that
starts booting through the firmware inherits this.

## #137 — a `str.replace()` that matches nothing changes nothing and says so cheerfully

**2026-09-08.** A one-line fix to `run-secureboot.py` was applied with a Python
script piped into `python -`, and the anchor it searched for contained an
em-dash. It matched nothing, `replace()` returned the string unchanged, the
script wrote the file and exited 0 — and the harness ran a 20-minute VM cycle
with the fix absent. The grep that would have caught it was run and read too
quickly: the call site simply was not in the output.

The cause is narrow and worth knowing on this host: **Python reading a script
from stdin does not necessarily decode it as UTF-8 on Windows**, so a non-ASCII
character in the source of the search string is not the byte sequence the file
holds. The fix in the file was UTF-8; the needle was not.

Two rules, and the second is the general one:

* **Anchor on ASCII** when scripting an edit, or read and write with an
  explicit encoding on both ends.
* **Assert the replacement happened.** `assert old in s` before replacing, or
  compare lengths after. This is #13's shape and #66's — a tool that reports
  success for having done nothing — arriving through the editor rather than
  through live-build or unsquashfs.

## #138 — a wall of "Couldn't download package" is an upstream 503, not your change

**2026-09-08.** `make build-amd64` died with one warning per package —

```
W: Couldn't download package zlib1g (ver 1:1.3.dfsg+really1.3.1-1ubuntu3 arch amd64)
   at https://snapshot.ubuntu.com/ubuntu/20260824T000000Z/pool/main/z/zlib/…
E: Couldn't download packages: networkd-dispatcher libtext-wrapi18n-perl …
P: Begin unmounting filesystems...
chroot: failed to run command '/usr/bin/env': No such file or directory
```

— which reads as a broken chroot, and the last line reads as a broken image.
Both are consequences. The `chroot: /usr/bin/env` line is the CLEANUP running
in a chroot that was never populated, and every warning above it is the same
fact repeated 300 times.

The one measurement that separates "my change broke the build" from "the
archive is away" is a single request:

```bash
curl -s -o /dev/null -w '%{http_code}\n' \
  https://snapshot.ubuntu.com/ubuntu/20260824T000000Z/dists/resolute/Release
```

It answered **503** while `archive.ubuntu.com` answered 200, and **200 on the
first retry twenty seconds later**. snapshot.ubuntu.com rate-limits or blips;
the pin points every source at it (that is the point of the pin), so a blip is
a total build failure and looks like nothing else.

Debootstrap having succeeded is not evidence against this: the Release file and
the early stages come from a different path than the pool, and the log's own
shape says so — `Valid Release signature` appears *above* the 300 warnings.

**Retry once before debugging anything.** And when a build fails, read the
FIRST error rather than the last: here the last line is about `/usr/bin/env`
and has nothing to do with the cause.

**AND IT IS NOT A ONE-OFF — it was measured.** The retry brought the build to
the Cascadia font fetch and died there the same way:

```
fetching https://snapshot.ubuntu.com/…/fonts-cascadia-code_2407.24-3_all.deb
curl: (22) The requested URL returned error: 503
curl: (22) The requested URL returned error: 503
curl: (22) The requested URL returned error: 503
curl: (22) The requested URL returned error: 503
```

Twelve requests to that exact URL answered **9 × 200 and 3 × failure (000,
500, 502)** — roughly a quarter, spread out rather than bursty. A build makes
hundreds of requests, so at that rate SOME fetch fails on nearly every build,
and a fetch with four attempts is not enough.

`build-os7-packages.sh` already knew this and the other three fetches did not:

```
curl -fsSL --retry 5 --retry-delay 3 --retry-connrefused --retry-all-errors    # it
curl -fsSL --retry 3                                                          # them
```

So `build-console-font.sh`, `build-installed-console-font.sh` and
`build-desktop-theme.sh` were brought up to the repository's own best-known
form (`--retry 6 --retry-delay 4 --retry-connrefused --retry-all-errors`).
Plain `--retry` does cover 5xx; what it does not cover is a refused
connection or a reset, and three attempts against a one-in-four failure rate
is a coin toss. **The general shape: one hardened call site and three
unhardened ones is the same defect as one specification written twice** — the
knowledge was in the repository and not where it was needed.

## #139 — `send_script` corrupts any file whose lines start with a TAB, because readline reads TAB as completion

**2026-09-08.** `run-s5.py`'s `send_script()` writes a file into a guest by
typing one line at a time:

```python
c.send(f"printf '%s\n' '{safe}' >> /tmp/{name}")
```

which is deliberate and documented — a heredoc would need `expect` to match a
terminator the typed text itself contains, which is #16. It has worked for
every script this repository pushes, and every one of those is a SHELL script
indented with spaces.

The first attempt to push a **PowerShell** file — `OS7.SecureBoot.ps1`, and the
repository's PowerShell style indents with tabs — produced this on the serial
line:

```
bash-5.3# printf '%s\n' '.$supported = $false' >> /tmp/OS7.SecureBoot.ps1
./             .azure/        .bashrc        .gnupg/        .profile
../            .bash_history  .cache/        .local/        .ssh/
```

**The guest's bash is interactive, so readline owns the TAB key.** A leading
tab inside the single-quoted argument is typed at a readline that treats it as
filename completion: the directory gets listed into the middle of the file, the
line is mangled, and `wc -l` afterwards still reports a plausible number. The
file that arrives is not the file that was sent, and nothing says so.

`printf %s` is innocent here; the corruption happens before bash ever parses
the line.

**Base64 is the transport that has none of these properties** — no tabs, no
quotes, no shell metacharacters, no line structure at all:

```python
for i in range(0, len(b64), 512):
    c.send(f"printf %s {b64[i:i + 512]} >> /tmp/x.b64")
ask(c, "base64 -d /tmp/x.b64 > /tmp/x.ps1")
```

and the arrival is then checked the only way that means anything: `sha256sum`
on the machine against the hash of the bytes in the repository. A length check
would have passed on the corrupted file, because the directory listing that
replaced the indentation was about as long as the indentation.

Anything pushing a non-shell file into a guest over a console should use that
shape. `send_script` is fine for what it was written for and should say so.

## #140 — arm64 ISOs CAN be built on the x64 host under emulation: #12/#23 has no mirror image

**2026-09-09.** #12/#23 says amd64 ISOs cannot be built on Apple Silicon:
debootstrap's tar hits ENOSYS under Docker's emulation and the build dies.
The obvious inference is that the reverse fails too, and CLAUDE.md's host
table has read that way since it was written — arm64 builds on the Mac, amd64
on the Windows box, and neither crosses.

**The reverse works.** `docker run --privileged --rm tonistiigi/binfmt
--install arm64` registers the handler Docker Desktop was missing (before it,
`docker run --platform linux/arm64` answers `exec format error`), and then

    make build-arm64

completes on the x64 Windows host and produces a working artefact:

```
>>> arm64 EFI: shim=shimaa64.efi.signed.latest (987440 B), grub=gcdaa64 (2533256 B)
>>> Done: /work/out/OS7-1.0.0.194-arm64.iso
```

`check-image.py arm64` then passes on it — every check, including the Secure
Boot chain with the `aa64` names, `mmaa64.efi`, the `$cmdpath` stub and the
Canonical-signed kernel. That check needs the emulated container too and also
runs here now.

**Slow, not broken.** The build's own recorded timestamp to the finished ISO
is about an hour and a half, against roughly five minutes native. Every
package unpacks through qemu-user, and the six PowerShell module self-tests in
`check-image.py` run interpreted twice over.

This is an OBSERVATION, not an explanation: nothing here says why aarch64-on-
x86_64 emulation survives what x86_64-on-aarch64 does not, and the syscall
#12/#23 names may simply be one qemu-user target's gap. Do not turn it into a
rule in the other direction without measuring.

**What it changes.** The arm64 MEDIUM no longer needs a Mac — it can be built
and read here, so it stops drifting behind amd64 the way it had (its ISO was
1.0.0.175 while amd64 was at .193). What still needs the Mac is every arm64
BOOT: HVF, and therefore `run-secureboot.py`, `run-phase3.py` and the spikes.

**AND THE REGISTRATION DOES NOT SURVIVE A DOCKER DESKTOP RESTART** — measured
2026-09-09, a few hours after the first paragraph was written. `binfmt_misc`
handlers live in the Docker VM's kernel, and the VM is recreated when Docker
Desktop restarts, so the arm64 capability quietly goes away. What it looks like
is not a missing handler:

```
### the image, asked what it is (arm64)
    reading OS7-1.0.0.194-arm64.iso
could not read the image:
exec /usr/bin/bash: exec format error
```

**In ZERO seconds** — which is the tell. A check that fails instantly failed
before it did any work, and `exec format error` about `/usr/bin/bash` is the
kernel refusing to run an aarch64 binary, not anything about the ISO. Re-run
the `tonistiigi/binfmt --install arm64` line and the same check passes.

So it is a per-session prerequisite on this host, not a setting. Anything
scripted that depends on it should either register the handler itself or say
what is missing — `docker run --platform linux/arm64 <img> uname -m` answers
in a second and either prints `aarch64` or fails the same way.

## #141 — a check that INHERITS a value from the pin goes red when the product changes, for a reason unrelated to what it checks

**2026-09-09**, running every check on this host after Docker Desktop came
back. `check-os7-repo.py` reported

```
  one tree, two architectures (§7.3)
      ok    the Release names BOTH architectures — Architectures: amd64 arm64
      ok    two descriptors at one version, each under its own architecture
      FAIL  the index holds one entry per (version, architecture) — arm64
      ok    and each entry names its own architecture's descriptor
```

which reads as a repository that lost an index entry. It had not. Asked of the
built tree:

```
index/preview.json      1.0.0.196 amd64
index/development.json  1.0.0.196 arm64
```

**The two architectures of one version were in two different CHANNELS.** The
check's first build passed no `OS7_CHANNEL` and inherited the pin's; the
second-architecture merge run hard-codes `development`; and the §7.3
assertions read `development.json`. Those three agreed while the pin said
`development` — it did at `f2a8217`, where the assertions were written and the
commit message records them green — and stopped agreeing at `934eba0`,
*"1.0.0 becomes a preview"*, which changed a value in
`build/config/os7-release.conf` and nothing else.

`git log -S 'OS7_CHANNEL='` does **not** find that commit, which is worth
knowing on its own: `-S` counts occurrences of a string, and changing a
value between the quotes leaves the count alone. `git show <rev>:<path>` is
what answers "what was this set to then".

**The rule: a check owns every value its assertions depend on.** The channel
names are now a constant in the file and are passed to every build it makes,
so the check is independent of the pin's maturity — which is correct, because
what it checks is the repository's mechanics and not what the product calls
itself this month.

**And the cost was invisible for eleven days**, because nothing runs this check
automatically and no session had a reason to. That is the second half of the
lesson: a gate nobody runs is a gate that is red on average. Two of the
twenty-two `check-*.py` in this repository were red when they were all run
together for the first time in a while — this one, and `check-image.py arm64`,
which was #140's binfmt registration going away with a Docker restart.

### It happened again the same day, in the harness nobody had re-run

**2026-09-09, cutting the 1.0.0.202 preview.** `run-s5.py`'s update phase built
its test repository with no `OS7_CHANNEL` — so it took the pin's, `preview` —
while pointing the machine at `-Channel development` on a hard-coded line three
hundred lines away. The index landed in `index/preview.json`; the machine asked
for `index/development.json`; `Update-OS7` refused with a message that was
exactly right and was about the harness:

```
no release index for channel 'development' at http://10.0.2.2:8907. Either the
channel is wrong or this machine is pointed at something that is not an OS/7
repository — see Set-OS7UpdateChannel.
```

Then the `timer` phase failed the same way, reporting exit 1 where it asserts 2.
**Four red checks, one stale word**, on a medium whose `install`, `boot` and
`cycle` phases had all just passed — and the phase had not run since 2026-08-28,
four days before the pin changed.

The fix is the same shape: `UPDATE_CHANNEL` at the top of the file, read by the
repository build and by both places that point the machine. Two harnesses in
this repository build the real repository and **both** now name the channel they
write; `check-update-logic.py` authors its own index in-process and controls it
already. That closes the class rather than the instance.

The cost is worth writing down, because it is the argument for running a gate
before you need it: this was found by the release process, after the media had
been built, so the fix moved `BUILD` and both architectures were rebuilt.

---

## #142 — `Restart-Computer` POWERS A LINUX MACHINE OFF and reports success, and the manual told operators to type it

**Measured 2026-09-09**, on the x64 Windows host, against `OS7-1.0.0.193-amd64.iso`
and an installed machine on the `gui` bench. It began as a user report of the
opposite shape — "cmdlets from the Management module autocomplete and then say
they do not exist" — and the autocomplete half turned out to be about a
different set of names entirely.

### The two findings, which are not the same finding

**One: 15 of the 62 cmdlets the 7.6 `Microsoft.PowerShell.Management` reference
documents are absent on Linux.** The whole service family (nine names),
`Set-TimeZone`, `Get-ComputerInfo`, `Rename-Computer`, `Get-HotFix`,
`Clear-RecycleBin`, `Restore-Computer`. Invoking one gives a plain
`CommandNotFoundException`. Tab completion does **not** offer them — asked of
`[CommandCompletion]::CompleteInput`, which is the code path Tab uses — because
the Unix module manifest's `CmdletsToExport` does not list them. So "it
completes and then fails" is not this, and chasing it as though it were would
have found nothing.

**Two, and much worse: `Restart-Computer` and `Stop-Computer` ARE present, and
`Restart-Computer` does the wrong thing.** Both run

```
/usr/sbin/shutdown          (with NO arguments at all)
```

recorded by putting a recorder in place of every binary they might plausibly
reach for — `/sbin/shutdown`, `/usr/sbin/shutdown`, `systemctl`, `reboot`,
`poweroff`, `halt` — inside a throwaway overlay on the shipped ISO's own root.
Both cmdlets produced the same single line, with an empty argument vector.

On Ubuntu `/usr/sbin/shutdown` is a symlink to `systemctl`, and its
compatibility interface says of itself:

```
  -H --halt      Halt the machine
  -P --poweroff  Power-off the machine
  -r --reboot    Reboot the machine
```

— one of which is to be GIVEN. Without a flag the action is poweroff. So
`Restart-Computer` on an OS/7 machine schedules a **power off**, exits 0, and
the machine's own console then says:

```
[  OK  ] Reached target poweroff.target - System Power Off.
[  479.165454] reboot: Power down
```

That is the repo's signature failure shape with a twist: not "reported success
and changed nothing" but **reported success and did something else**. A remote
administrator who types it loses the machine.

It is upstream, it is old, and it is not going to be fixed for us:
[PowerShell/PowerShell#14684](https://github.com/PowerShell/PowerShell/issues/14684),
"Restart-Computer performs shutdown on Ubuntu 18.04", reported January 2021 and
still true in 7.6.5.

### What made it expensive rather than merely wrong

**The product's own documentation told operators to type it.** `docs/manual`
§06, in both languages, ends its maintenance-window example with
`Restart-Computer`; §09.6 listed it as an example of something PowerShell
already does well enough that OS/7 deliberately did not rebuild it; and
`POWERSHELL-SURFACE-PLAN.md` §1.1 had it in the **present** column, which was
true and therefore never questioned. Four places agreed, and the agreement was
about the wrong property: they all recorded that the *name resolves*.

### The rules

**A cmdlet that exists is not a cmdlet that works, and "present" is not a
measurement.** §1.1's table asked `Get-Command` and wrote down the answer. The
question worth asking of anything that acts on the machine is not whether the
name binds but **what it runs** — which is answerable in seconds by standing a
recorder where the real program should be, and which nobody had done in the
eleven days that table had existed.

**When a program shells out, the argument vector IS the behaviour.** An exit
code cannot tell `shutdown -r` from `shutdown`. Neither can a log line, and
neither can the cmdlet's own name.

**And a compatibility name that defaults its action is a bug waiting for a
symlink.** `shutdown` is a compatibility interface whose meaning depends on
argv[0] and on a default; `systemctl reboot` cannot be re-interpreted by
either. `Invoke-SystemdShutdown` therefore takes a mandatory `-Action` and
never uses the flagless form — the defaulting is the defect, so the parameter
is not defaulted.

### What it changed

`powershell/Systemd/` gained `Invoke-SystemdShutdown`, and
`powershell/OS7/OS7.Compat.Windows.ps1` supplies twelve absent names plus
`Restart-Computer` and `Stop-Computer` — the only two names in this product
that deliberately shadow a working cmdlet's name, and neither of them works
(P1a in [POWERSHELL-SURFACE-PLAN.md](POWERSHELL-SURFACE-PLAN.md)).
`installer/testing/check-compat-windows.py` is the regression test and it is
proven to fire: plant `Action = 'PowerOff'` in `Restart-Computer` on a copy of
`powershell/` via `OS7_MODULE_ROOT` and it goes RED with
*"Restart-Computer asks for `systemctl reboot`"*.

Verified on the machine the same afternoon: `Restart-Computer` on the `gui`
bench, and the console said `reboot: Restarting system` with the VM still
running a fresh kernel.

## #143 — I inferred from the URI SCHEME what was true of one SERVER, and the refusal fired on the harness

**Measured 2026-09-09, by `run-s5.py all` on the 1.0.0.201 medium**, in the
update phase, after install, boot and cycle had all passed:

```
!!! os7-release: OS7_REPO_URI is http://10.0.2.2:8907, which needs a
!!! credential (RELEASE-PROCESS §4.1a: that server answers an
!!! anonymous request with 401), and this build was handed none.
…
the 1.0.0.202 repository did not build
```

The refusal is right to exist. RELEASE-PROCESS §4.2 requires that a build whose
repository needs authentication cannot silently produce a medium without the
credential, because such a medium installs machines that cannot reach the
repository and say nothing about why. What was wrong is the **question it
asked**: it keyed on the URI being `http(s)`, and treated that as meaning "this
server requires authentication".

**It does not. That is a fact about the Storage Box, not about the scheme.**
§6.4 of CURATION-AND-DELIVERY-PLAN says the repository is a static tree
"deliberately: it can be served from anything, mirrored into an air-gapped site
by copying a directory" — so a plain HTTP mirror with no authentication is a
supported deployment, and `run-s5.py` serves exactly one at
`http://10.0.2.2:8907` in order to test the update train. The one measurement
that had been taken — an anonymous `GET /` to `u661569-sub2.your-storagebox.de`
answered 401 — was generalised into a property of every `http(s)` URI, which is
the shape BUILD-NOTES #80 already records for `/etc/os-release`: never protect
"the field they match on"; state the fact you actually measured.

**The fix is to write the fact down where the URI is chosen.** The pin gains
`OS7_REPO_AUTH`, a declaration by whoever picked the server, and the refusal
keys on that. It also keys on the URI being **the pin's own**: a caller that
replaced `OS7_REPO_URI` in the environment — which `run-s5.py` and
`check-os7-repo.py` both do, and which the top of `build-os7-packages.sh`
already handles as a first-class case — has replaced the server the pin's
declaration was about, so the declaration does not travel with the override.

`check-image.py`'s artefact-side check had the same defect and gets the same
fix, answerable from the medium alone: the credential is required when the
shipped `os7.sources` URI is the shipped `release.conf`'s `OS7_REPO_URI` **and**
that file declares `OS7_REPO_AUTH=yes`.

**Why nothing caught it before the gate did:** the three checks written for
§4.2 the same morning covered the cmdlet (`check-update-logic.py`), the artefact
(`check-image.py`) and the two-places-one-host consistency
(`check-storagebox.py`). None covered the BUILDER's refusal — the one piece of
new logic whose whole job is to fail — and `check-os7-repo.py`, which does
exercise the builder, passes an overridden URI and so walked through the
not-firing branch without ever visiting the other one. A refusal that has never
been seen to fire is a refusal nobody has checked, and this one fired on the
wrong input the first time it mattered. It is now checked in both directions.

## #144 — two amd64 builds from one pin do NOT hold the same package set, and the number says they do

**Measured 2026-09-09, by accident, cutting the 1.0.0.203 preview.** The 203
medium came out **7 110 656 bytes smaller** than the 202 medium built one hour
earlier from the same pin. The two package manifests differ in exactly ten
lines: the nine OS/7 packages' own version numbers, and

```
- code   1.136.2-1788561671   amd64
+ code   1.137.0-1788902055   amd64
```

1510 packages both times, and Visual Studio Code moved upstream in the hour
between the builds.

**The cause is stated in the pin and its consequence was not.**
`packages.microsoft.com` has no snapshot service, so
build/config/os7-release.conf pins what it can by version AND hash — and it does
that for **pwsh alone**. `microsoft-edge-stable`, `intune-portal`,
`microsoft-identity-broker` and `code` are installed by
`config/hooks-amd64/0030-microsoft-gui-stack.hook.chroot` with a plain
`apt-get install` against the live repository. Four packages, unpinned, on every
amd64 medium.

**So the rule the pin's own header states is broken on amd64:** "a version
number is only honest if the archive is pinned. `apt full-upgrade` against a
live archive gives a different system depending on the day it ran, and two
machines would then report the same number and hold different bits. That is
worse than having no number, because a number gets trusted." Two media, one
pin, one hour, different bits — and both would call themselves 1.0.0.x with the
same authority.

**Why S7 said otherwise, and why that was not wrong.** Spike S7 measured "two
builds from one pin hold identical package sets, 549 packages, same manifest
hash" (SESSION-RELEASE-IDENTITY.md). That was **arm64**, which is server-only
and carries none of these four packages. The claim was true of what it measured
and was then read as true of the product.

**What IS honest today, and it is not nothing:** hook 0075 writes the MEASURED
package manifest into the image and beside the ISO, so the artefact records
exactly which Edge and which `code` it contains, and `check-image.py` reads that
back. A support case can always establish what a given medium holds. What cannot
be established is the reverse direction — a version number does not identify the
contents on amd64.

**Not fixed here.** The options are a local mirror-snapshot of
packages.microsoft.com (the only one that makes the whole medium reproducible),
pinning each of the four by version+hash the way pwsh is (honest, and turns
every upstream Edge release into a release event — §3.4 says that is the
intended shape), or stating the limit and living with it. Choosing costs a
decision about how often OS/7 wants to cut a release, which is RP4 and unmade.
Recorded here so the next person reads the number correctly.

## #145 — `OS7_CHANNEL` is the fourth value the pin silently overwrites, and only three were on the list

**Measured 2026-09-09**, in the `run-s5.py` update phase after #141's fix, from
two lines of its own output one after the other:

```
>>> OS/7 repository os7-1.0 — 1.0.0.204 (development) / amd64
>>> OS/7 packages 1.0.0.204 (preview) for amd64
```

One `docker run`, one `-e OS7_CHANNEL=development`, two different answers.
`build-os7-repo.sh` honours the environment for the INDEX it writes;
`build-os7-packages.sh` does not, for the packages' own `release.json`.

**The cause is documented in the very file that has the defect.** Its header
says, in capitals, "SOURCING THE PIN OVERWRITES THE ENVIRONMENT, SILENTLY", and
explains that `docker run -e OS7_REPO_URI=…` followed by
`source os7-release.conf` leaves the pin's value in place because a plain
assignment in a sourced file wins over an exported variable. It then captures
and restores exactly three values — `OS7_REPO_URI`, `OS7_REPO_ENABLED`,
`OS7_SUITE` — and calls them "the three repository-facing values a caller
legitimately overrides". `OS7_CHANNEL` is a fourth, it is now overridden by two
harnesses, and it was not on the list.

**What it does and does not break.** Nothing on a released medium: a release
build passes no `OS7_CHANNEL`, so the pin's value reaches both the index and the
packages and they agree. What it produces in a harness is a package whose
declared maturity is `preview` listed in an index called `development` — which
RELEASE-PROCESS §1.2 explicitly permits ("`OS7_CHANNEL` is the maturity of this
build, a fact about the artefact; the index channel is which listing a machine
reads, an intention about an audience") and just as explicitly says "must be a
deliberate, stated act — never a default". Here it was a default, and nothing
said so.

`check-os7-repo.py` gets the same split for the same reason and passes for the
same reason: its assertions are about the index.

**The fix is one line and it is not made here** — the media of 1.0.0.203 were
already built when this was found, and a commit moves BUILD. Add `OS7_CHANNEL`
to the captured set, and have `build-os7-repo.sh` print the two channels
together so a disagreement is visible rather than inferable from two lines
forty apart.

## #146 — a harness died on an ARROW, because a redirected stdout on Windows is cp1252

**Measured 2026-09-09.** `run-phase3.py walk` reached its last assertion and then
crashed:

```
UnicodeEncodeError: 'charmap' codec can't encode character '→'
  File "…/run-phase3.py", line 900, in phase_walk
    print(f"      ok    the copy bar advanced while copying "
          f"({copy_percents[0]}% → {copy_percents[-1]}%, …")
```

The install it was checking had **succeeded**; the walk had got as far as
watching the copy bar advance. What failed was printing the `→` in the success
message, because the harness's stdout was redirected to a file and Python then
picks the locale encoding — cp1252 on this host — instead of UTF-8. Run with the
output on a terminal, or through PowerShell's `Tee-Object`, the same run is fine,
which is why this had never appeared: every earlier invocation of these
harnesses on this host was interactive.

**It is worth a number because of what it looks like.** A `Traceback` in the
last line of a two-phase VM harness reads as "the walk failed", and the walk had
not failed — it had passed and could not say so. Two of this session's other
findings were also defects in measuring instruments (#143, #141), and the cost
of misreading this one would have been a third rebuild for nothing.

`PYTHONUTF8=1` (or `PYTHONIOENCODING=utf-8`) in the invocation is the fix, and
it belongs in the invocation rather than in the harnesses: the arrow is correct
output and Windows' default codepage is the thing that is wrong about it. Every
`installer/testing/*.py` run with redirected output on this host needs it.

## #147 — a check reported the REPOSITORY broken because Python translated its script's newlines

**Measured 2026-09-09**, publishing 1.0.0.203. `check-storagebox.py` — the
outside verification RELEASE-PROCESS §3 step 10 requires — went red on the two
checks that matter:

```
  4. apt, in a clean container, with the right credential
      FAIL  URI /: not fetched — apt printed neither Get: nor Err: for the source
  5. THE CONTROL — a wrong credential must be REFUSED, not merely fail
      FAIL  the control cannot run — no URI fetched above
```

**The repository was fine.** Run by hand, apt in a clean `ubuntu:26.04` fetched
`InRelease`, verified its signature, fetched `Packages` and reported
`Candidate: 1.0.0.203`. What was broken was the check.

`subprocess.run(cmd, input=script, text=True)` writes stdin through a
`TextIOWrapper` whose newline translation follows the HOST. Measured on this
box: every `\n` in the script reaches the container's bash as `\r\n`. bash then
reads `umask 077\r` as "octal number out of range", `>/dev/null 2>&1\r` as
"ambiguous redirect", and the heredocs as garbage — so **apt never ran**, the
output contained no `Get:` line, and the function's verdict for "apt printed
nothing" is `unfetched`. Which it renders as a failure about the server.

**This is the third newline or encoding fault in one session** (#146 was the
same family, and the release pin itself was silently converted to CRLF by a
`pathlib.write_text` earlier the same day), and it is the worst of the three,
because the other two crashed while this one produced a confident, wrong,
product-shaped answer: "the published repository cannot be fetched".

The fix is to hand the shell bytes — `input=script.encode("utf-8")`, decoding
the output explicitly — so the container sees exactly what the file contains.
After it: **6 ok, 0 failed**, including the control, which is what makes step 4
mean anything.

**And the standing lesson has a corollary.** "A diagnostic must not depend on
the subsystem it is diagnosing" is in this file twice. Add: a diagnostic must
not depend on the HOST's text conventions either, and on Windows that is not a
theoretical concern — `git`, Python's text mode, PowerShell's redirection and
the console codepage each have an opinion about bytes this repository ships to
Linux.

## #148 — `Update-OS7` needs root, says so in a .NET sentence about a lock file, and `sudo Update-OS7` cannot work at all

**Reported by the operator on a 1.0.0.203 machine, 2026-09-11, and reproduced on
the bench the same hour.** Typed at the prompt a login lands on:

```
PS /home/basti> Update-OS7
OperationStopped: …/OS7/OS7.Update.ps1:1935
     | cannot take the update lock at /run/os7-update.lock: Exception calling
     | "Open" with "4" argument(s): "Access to the path '/run/os7-update.lock'
     | is denied."

PS /home/basti> sudo Update-OS7
sudo: 'Update-OS7': command not found
```

Both halves are defects, and the second one closes the door the first one leaves
open.

**The first:** the lock is `[System.IO.File]::Open(… FileShare::None)` on
`/run/os7-update.lock`, and the code around it is careful — it catches
`IOException` separately so a sharing violation is reported as "another update
holds it", and its comment even says "a read-only /run, a full tmpfs or a
permission problem are all IOException's neighbours". **Permission denied is
`UnauthorizedAccessException`, which does not derive from `IOException`**, so it
falls into the generic catch and is re-wrapped verbatim. The operator is handed a
.NET method signature and a path, and nothing that says the word root.

**The second:** `Update-OS7` is a PowerShell *function*, so `sudo` cannot find
it — sudo resolves executables. Every cmdlet in this product has that property
and nothing in the product mentions it.

**Measured on the bench, which is what makes it a privilege bug and not
something else:** as the ordinary account the call dies at line 1935; as root
(`sudo -S -p '' pwsh …`) the same call passes the lock, reads the pin, resolves
`/boot` and `/boot/efi`, and fails only on the absent test repository that bench
still points at. So the lock is the whole of the wall.

**THERE IS NO ROOT CHECK ANYWHERE IN THE OS7 MODULE.** `grep -rn "id -u\|IsRoot\|
whoami\|EUID\|geteuid\|must run as root\|requires root" powershell/OS7/` returns
nothing. So this is not one cmdlet's oversight: every verb that writes to `/etc`,
`/run` or a pool fails as a normal user with whatever the underlying call
happened to say. `Set-OS7UpdateChannel` writes `/etc/apt/sources.list.d/` and has
the same shape.

**And the product hands out the failing command itself.** `/usr/libexec/os7-update-check`
runs as root from the timer and writes, on finding a development release:
*"Apply it by hand with `Update-OS7 -AllowDevelopment`"*, and the 1.0.0.203
release notes repeated it.

**The manual was NOT as wrong as this note first said, and the correction
matters.** An earlier version of this paragraph reported that "the word `sudo`
appears twice in the whole English manual, neither time about updates" — both
clauses true, and the impression false. Chapter 1 carries an *Elevation*
paragraph in both languages which says that nearly every changing cmdlet needs
administrative rights, gives `sudo pwsh`, and states that every example in the
manual assumes such a session. The manual's actual gap was exactly one fact:
that `sudo <cmdlet>` **cannot** work, which is the move an operator makes the
moment the first message tells them they need root. That sentence is now in
chapter 1 in both languages, with the `sudo pwsh -NoProfile -c '…'` form and
why `-Confirm:$false` belongs in it, and §6.4 points at it from where the
operator actually landed.

**What works today**, and it is worth writing down before the fix exists:

```powershell
sudo pwsh -NoProfile -c 'Update-OS7 -Confirm:$false'
```

`-Confirm:$false` because `Update-OS7` declares `ConfirmImpact = 'High'`, and
`Import-Module OS7` is unnecessary — the module auto-loads by command name for
root as well, which the bench confirmed. The other supported route already
exists and is root-correct by construction:
`sudo systemctl start os7-update-check.service`, which stages the release and
reports 2.

### Fixed 2026-09-11, and the class is held rather than the instance

`Assert-OS7Elevated` is in `OS7.psm1` and **asks the kernel**:
/proc/self/status's `Uid:` line carries real, EFFECTIVE, saved-set and
filesystem uid, and the effective one is what decides whether a write
succeeds — no subprocess, no PATH, and it cannot be fooled by an account named
root. An unreadable /proc is NOT a refusal: this function exists to replace a
bad message with a good one and must not invent a failure of its own.

It is called by `Update-OS7` **before the lock** — the lock is the first thing
that touches the filesystem, which is why it was the whole of the operator's
experience — by `Set-OS7UpdateChannel`, the verb they reach for first, and by
`Restore-OS7`. Measured in a container as root and as uid 1000, with the lock
made deliberately unreachable so the old error would have shown if the guard
sat after it:

```
Update-OS7 must run as root: it clones a boot environment, mounts it, runs apt
inside it and rewrites the bootloader. This process is uid 1000.

  sudo Update-OS7  DOES NOT WORK: every OS/7 cmdlet is a PowerShell
  function and sudo resolves executables. Elevate the shell instead:

      sudo pwsh -NoProfile -c 'Update-OS7 <parameters> -Confirm:$false'
```

**`installer/testing/check-privilege.py` stops the class recurring**, and its
design is the part worth keeping. The rule is NOT keyed on the verb: 88 of the
module's exported functions carry a mutating verb and about twenty need no
privilege at all — the whole AD surface writes to a domain controller over
LDAPS with the operator's own credential, which is AD-PLAN's stage 1, and a
rule that flagged those twenty is a rule somebody switches off. It reads each
function's BODY through the AST instead: a system path (including through a
`$script:` variable, which is how this module spells most of them — a
literals-only scan would have missed `Set-OS7UpdateChannel`, half of this very
note), a privileged program named as a string because that is how
`Invoke-OS7Native` takes them, or a write verb of one of the generic layers. A
path counts only alongside a write, so `New-OS7BootEnvironmentName` reading the
release manifest is not flagged.

**Baseline 42 unguarded, and that number is debt rather than a target.** Every
one of the 42 is printed on every run; it may fall and may not rise. Two flaws
in the rule's first draft are recorded because both made it *quieter* than the
truth: anchoring the layer pattern with `$` matched only bare nouns like
`New-Zpool` and silently dropped `New-ZfsDataset` and the whole Compat.Windows
service family, and counting the Directory layer as privileged flagged eighteen
AD cmdlets that were right as they stood.

**And the check has a blind spot it met on its first day:** `Restore-OS7`
delegates all of its privileged work to `Set-OS7BootEnvironment`, so nothing
flagged it — and it is the verb an operator types straight after a failed
update. It is guarded by hand and the scan still does not ask for it.

**What is still not fixed:** the manual, which documents the bare form on four
pages per language, and the 1.0.0.203 media, which carry the module without the
guard. A machine already installed gets the good message only with the release
after it; until then the working form is
`sudo pwsh -NoProfile -c 'Update-OS7 -AllowDevelopment -Confirm:$false'`.

## #149 — the SAME privilege defect is in every generic layer, and the fix cannot be the same one

**Measured 2026-09-11, immediately after #148 was fixed**, because the obvious
next question is whether the operator surface was the only place. It was not.

`Set-NetplanDocument` in `powershell/Net`, called as uid 1000 in a container:

```
Exception calling "WriteAllText" with "2" argument(s):
  "Access to the path '/etc/netplan/99-probe.yaml' is denied."
```

That is #148's shape letter for letter — a .NET method signature and a path,
and no mention of root. The scan `check-privilege.py` now runs across all seven
modules puts a number on it: **41 mutating cmdlets in the generic layers reach
something only root can**, beside OS7's 42. Zfs alone accounts for 17.

**What was NOT measured, and is worth saying:** this container has no ZFS kernel
module, so `New-ZfsDataset` answered "The ZFS modules cannot be auto-loaded. Try
running 'modprobe zfs' as root" — a message about module loading, not about
privilege, so the Zfs layer's real answer to a non-root user is still unknown.
On a machine `zfs create` says "permission denied" itself, which would make the
Zfs layer the *least* bad of them; that is a reasonable guess and it is not a
measurement. `Start-SystemdUnit` could not be measured either: a plain
container is "not booted with systemd as init system (PID 1)".

**THE FIX CANNOT BE Assert-OS7Elevated, AND THAT IS THE WHOLE PROBLEM.** That
function lives in `OS7.psm1`, and `powershell/Zfs`, `Net`, `Time`, `Systemd`,
`Directory` and `Hardware` sit BELOW the product layer. A layer calling up into
OS7 inverts P2's direction — the rule `check-layering.py` exists to hold — and
would make the generic modules undeployable on their own, which is the property
that makes them generic ("all five would run on any Ubuntu host", CLAUDE.md).

So there are three ways out and none is free:

1. **A copy per module.** Six copies of twenty lines. This repository has
   BUILD-NOTES #66 about exactly that shape ("code that replaces a spike must be
   DIFFED against it") and P3 is an open plan to delete ONE of the two netplan
   renderers for the same reason. Six copies of a privilege check that must
   agree about what `sudo pwsh -c` looks like is the same trap, six-fold.
2. **A seventh module below all of them** — `powershell/Base`, holding the uid
   read and nothing else. Honest, and it adds a module to the layering diagram,
   to hook 0060's verification list, to the .deb, to POWERSHELL-REFERENCE.md and
   to `check-module-parts.py`'s four-place rule. Not a small change.
3. **Leave the layers unguarded, deliberately**, on the argument that a library
   reports what the subsystem said and the product owns the operator
   conversation. Defensible — every OS7 verb guards now, and OS7 is what the
   manual documents — but `POWERSHELL-REFERENCE.md` documents all 266 exported
   functions without saying which are not meant to be typed, so today an
   operator has no way to know they are below the line.

**Not decided here, and the number is what stops it drifting while it is
open.** `check-privilege.py` holds the generic layers at a baseline of 41 that
may not grow, reports every site with the module that owns it, and prints the
measured Net message so the next reader sees the defect rather than a count.

## #150 — a READ command from the manual's first five minutes failed for the account Setup creates, on a bare `Test-Path`

**Found 2026-09-11 by `run-firstrun.py` on its first run**, which is the whole
reason that harness exists. As `os7admin` on a 1.0.0.203 machine:

```
Get-OS7BootEnvironment
  Test-Path: Access to the path '/boot/efi/EFI/BOOT/grub.cfg' is denied.
```

Chapter 2 of the manual puts that command in an operator's first five minutes,
beside `Get-OS7Version`. It did not work for them.

**The cause is one missing word.** `Get-OS7BootLoaderChoice` walks
`$script:OS7EspStubs` with

```powershell
if (-not (Test-Path $stub)) { continue }
```

and `Test-Path` on a path inside a directory the account cannot traverse does
not return `$false` — it writes an error, which under a caller's
`$ErrorActionPreference = 'Stop'` takes the whole cmdlet down. Two hundred
lines above, `Get-OS7Manifest` does the careful thing for the same class and
says why: "a missing file and a malformed one both come back as `$null`, and
that is deliberate: the callers all have to handle 'cannot say' anyway". The
ESP read had never been given the same treatment.

**"NOT THERE" AND "NOT ALLOWED TO LOOK" ARE DIFFERENT ANSWERS, and the fix
keeps them apart.** Returning `$null` for both would have made the cmdlet work
and quietly drop a field — the shape this repository keeps paying for. So an
unreadable stub is caught, **warned about by name**, and skipped:

```
WARNING: cannot read /boot/efi/EFI/BOOT/grub.cfg as this account, so the boot
environment the bootloader would start cannot be named. Run as root to see it:
sudo pwsh -NoProfile -c 'Get-OS7BootEnvironment'
```

and the operator gets the table — both environments, `Active` and `Running`
from ZFS — with the one fact that needs the ESP named as missing rather than
absent. Measured on the machine, as `os7admin`, after the fix.

**What it says about the other reads.** `Get-OS7Version`, `Test-OS7Network` and
`Get-OS7ManagementStatus` were fine, so this is not a general property of the
read surface — it is one path, in one helper, that nobody had ever exercised
without root. Which is precisely what #148 said about the write surface, and
why the harness that found both is the one that runs as a person.

---

## #151 — .NET's `$` matches before a trailing newline, so a version could carry one into a systemd unit name

**Found 2026-09-14 by `os7-software-update --self-test` on its first run**,
against code written twenty minutes earlier in the same session. The rule under
test was "only a version may become part of a unit name", and the case that
failed was `"1.0.0.204\n"`:

```
      FAIL  '1.0.0.204\n' is refused, not escaped
```

The guard was the obvious one:

```csharp
new Regex(@"^[0-9]{1,6}(\.[0-9]{1,6}){0,3}$")
```

**`$` in .NET is not "end of string".** It matches at the end of the input *and*
immediately before a newline at the end of the input — `RegexOptions.Multiline`
makes it match before *every* newline, but the trailing-newline behaviour is
there by default, with no option to switch it off. `\z` is end-of-input and
nothing else. (`\Z` is the same as the default `$`, which makes the pair easy to
reach for wrongly.)

So the anchored, all-digits-and-dots pattern accepted a string ending in a
newline, and that string was on its way to `os7-update@%i.service`.

**Why it matters more than it looks.** A newline in a systemd instance name is
not merely untidy: the value reaches a unit file's `%i`, and unit files are a
line-oriented format. The blast radius was small here — the version is also
re-validated inside the unit, by `[ValidatePattern]` in
`/usr/libexec/os7-update-run.ps1`, which was written from the same wrong idea
and had the same `$` — so both guards had the same hole, for the same reason.
Two independent-looking checks written by one author on one afternoon are one
check.

**The same engine is under PowerShell**, so `-match`, `-replace` and
`[ValidatePattern]` treat `$` identically. What that does and does not mean here
was checked rather than assumed, because "the same trap is live in our
PowerShell" was the first thing written on this line and it was too strong:

- **`[ValidatePattern]` appears nowhere in `powershell/`** — the one in
  `os7-update-run.ps1` is the first in the repository. The *validation* form of
  this trap has no other instance to find.
- The anchored `'^…$'` patterns that do exist (Net, Hardware, Directory, and
  others) are **parsing lines already split out of a command's output**, where a
  trailing newline is neither present nor harmful. Same engine, different
  exposure.

So the rule to carry is narrow and worth stating exactly: **`\z`, not `$`,
whenever a pattern decides that an untrusted value is safe to become a name, a
path, or part of a command.** For parsing a line that has already been split,
`$` is fine and reads better.

**The fix is one character**, `\z` for `$`, in both places. What is worth
keeping is not the fix but how it was found: the self-test asked for the refusal
of six malformed versions rather than the acceptance of one good one, and five
of the six were refused correctly. A check that only asserts the happy path
would have been green.

---

## #152 — a hand-written `InitializeComponent` compiles, loads the XAML, and leaves every named control null

**Found 2026-09-14 on a machine**, because nothing else could see it. The
Software Update menu entry was clicked on a booted OS/7 GUI machine; the menu
closed and the desktop stayed empty. No dialog, no error, no window. The journal
had it:

```
os7-software-update.desktop[4679]: Unhandled exception. System.NullReferenceException
   at OS7.App.SoftwareUpdate.Views.MainWindow..ctor()
   at OS7.App.SoftwareUpdate.App.OnFrameworkInitializationCompleted()
```

The code-behind was the obvious thing to write:

```csharp
public MainWindow()
{
    InitializeComponent();
    CloseButton.Click += OnNotNow;      // ← null
    InstallButton.Click += OnInstall;   // ← null
}

private void InitializeComponent() => AvaloniaXamlLoader.Load(this);
```

**Avalonia GENERATES `InitializeComponent()` for a partial class with a matching
`.axaml`, and the generated one does two things: it loads the XAML AND assigns
every `x:Name`'d control to its generated field.** A hand-written one does the
first half. It compiles without a warning — the fields exist, because the
generator made them — so the window is built, the XAML is loaded, and every
field is still null.

**Why it survived every check.** The build was green. `--self-test` was 46 of 46,
because it exercises view models and never constructs a window. `check-gui-logic.py`
was green, because it reads the source for a layer violation and this is not
one. Three instruments, all correct about what they measure, and none of them
measures "does the window come up".

**What it looked like to a person is the part to remember.** Not a crash dialog,
not a stack trace on screen: a menu entry that does nothing at all. An operator
would click it twice, shrug, and conclude the product is broken in a way they
cannot describe.

**Fixed by deleting the method.** And then held: `check-gui-logic.py` §2
requires that no `.axaml.cs` define its own `InitializeComponent`, and its
`--self-test` plants exactly this defect and requires the rule to go red. A
machine run found it; a grep prevents the next one.

**The general form**, which is worth more than the Avalonia specifics: *a
generated member that you can legally redefine is a trap, because redefining it
silently drops the half of its work you did not know about.* The compiler has no
opinion, and neither does anything downstream until a person clicks something.

---

## #153 — a global `TextBlock` foreground disabled every disabled state in the product

**Found 2026-09-14 by looking at a 4× crop of two screenshots side by side**,
which is the only way it could have been found: a button that was correctly
disabled, correctly refused its click, and was drawn in exactly the same black
as an enabled one.

The design system had this, and it looks obviously right:

```xml
<Style Selector="TextBlock">
  <Setter Property="Foreground" Value="{DynamicResource os7_text_brush}" />
  ...
</Style>
```

and the Button control theme had this, which is also obviously right:

```xml
<Style Selector="^:disabled">
  <Setter Property="Foreground" Value="{StaticResource os7_graytext_brush}" />
</Style>
```

**A STYLE SETTER BEATS AN INHERITED VALUE.** The button's disabled `Foreground`
was set correctly and inherited down towards the text — and the global
`TextBlock` style then overrode it on the way, because an inherited value loses
to any style that targets the element directly. Every `TextBlock` in the
product, including the one inside a disabled button's `ContentPresenter`, was
pinned to `os7_text`.

**Two applications shipped it.** Software Update's *Install* button is disabled
whenever nothing is installable, which on a development-signed channel is
always, and it looked pressable throughout the machine run that measured
everything else about it. Nobody noticed, because "disabled" is a thing you
check by clicking, and clicking it correctly did nothing.

**The fix is to stop setting it there**: `Foreground` moves to the `Window`
style and is inherited, which leaves room for a control with its own opinion —
a disabled button, a selected row — to win. Every `ContentPresenter` in a
control template also gained `Foreground="{TemplateBinding Foreground}"`, so the
control's own value reaches its text rather than relying on inheritance alone.

**The rule to carry:** *in a styling system with inheritance, a global setter on
a leaf element is not a default — it is an override of everything above it.*
Defaults belong on the container. And a state that is only visible as a colour
is a state no test asserts: none of the four checks in this repository could
have caught this, and the one instrument that did was a person looking at two
pictures.

---

## #154 — a transient systemd timer does not survive a reboot, and NOTHING anywhere says it went

**Measured 2026-09-14**, on an installed 1.0.0.175 amd64 machine
(`os7lab.py` bench `manual`), because `docs/AUTOMATION-PLAN.md` AU12 was written
on the expectation and an expectation is not a measurement. It is the expected
answer. The entry is here for the *second* half, which is not.

Registered before the reboot, side by side:

```
# systemd-run --on-calendar='2026-10-01 06:00' --unit=mau4-probe \
      /bin/bash -c 'echo MAU4-FIRED >> /var/log/mau4.log'
Running timer as unit: mau4-probe.timer
     Loaded: loaded (/run/systemd/transient/mau4-probe.timer; transient)
  Transient: yes
    Trigger: Thu 2026-10-01 06:00:00 CEST; 2 weeks 2 days left
```

and an ordinary `.timer` in `/etc/systemd/system`, enabled, for the same
instant. `list-timers` showed both.

After `systemctl reboot` (a genuinely different boot — `boot_id`
`16daea21…` → `f93b0f07…`):

```
# systemctl list-timers --all | grep -i mau4
Thu 2026-10-01 06:00:00 CEST  …  mau4-persistent.timer   mau4-persistent.service

# systemctl show -p LoadState --value mau4-probe.timer
not-found
# ls /run/systemd/transient/
session-1.scope  session-5.scope
```

**And then the part that matters:**

```
# journalctl -b   | grep -i mau4   →  one line, about the PERSISTENT timer
# journalctl -b -1 | grep -iE 'mau4.*(stop|remov|lost|gone)'  →  nothing
```

Neither the boot that lost it nor the boot before it says one word about it.
There is no failure, no warning and no unit to ask: `/run` is a tmpfs, the
transient unit was a file in it, and the file is simply not there any more.

**Why this is worth a numbered entry rather than a shrug.** An implementation
that registers a future action as
`systemd-run --on-calendar '2026-10-01 06:00'` — an employee's department change
on the first of the month, a certificate renewal, a deferred retry — works
perfectly in every test anybody runs in one sitting, and loses the work at the
next reboot **with a green machine and a silent journal**. That is the same
failure shape as #113, and #113 cost this repository a whole scheduled-task
surface.

The consequences are recorded rather than left to be rediscovered:

* **AU12** — a product above holds due work in its own store and wakes on ONE
  heartbeat. `Register-OS7ScheduledTask` writes a real unit file and is where a
  schedule lives.
* **AU4 / `os7-job@.service`** — the job fence is a PACKAGED template unit, not
  a `systemd-run` invocation. A drop-in under `/run` parameterises one run, and
  a run does not survive a reboot either, so the lifetimes agree instead of
  disagreeing quietly. `check-layering.py`'s **P2-automation** keeps
  `systemd-run` out of `powershell/OS7` entirely.

---

## #155 — `RuntimeMaxSec=` is IGNORED for `Type=oneshot`, so every job ran with no timeout while the unit looked complete

**Found by a machine on 2026-09-14**, in the hour after
`check-automation-logic.py` went green at 46 checks, `check-layering.py` held
seven rules and `check-privilege.py` held both baselines. The unit file
contained the directive. The check asserted the directive was there. systemd
loaded the unit, started it, ran the job — and printed this into the journal:

```
os7-job@probe-22edae9c.service: RuntimeMaxSec= has no effect in combination
with Type=oneshot. Ignoring.
```

The proof is one question to systemd, and it is the question nobody had asked:

```
# systemctl show -p RuntimeMaxSec --value os7-job@probe-22edae9c.service
                                          ← empty
```

A `Type=oneshot` unit is `activating` for its entire life; it never reaches
`active`, so the directive that bounds *running* has nothing to bound. The one
that applies is `TimeoutStartSec=`. After the change, on the same machine, with
a job that sleeps for 300 seconds and a `-TimeoutSec 8`:

```
TimeoutStartUSec   8s
RuntimeMaxUSec     infinity
…
os7-job@tmo-2dcae3f3.service: start operation timed out. Terminating.
os7-job@tmo-2dcae3f3.service: Main process exited, code=killed, status=15/TERM
os7-job@tmo-2dcae3f3.service: Failed with result 'timeout'.
```

`DurationSec : 8.268`.

**Three things this is an instance of, and the third is the uncomfortable one.**

1. **#62 and #85's shape**: every declaration satisfied, and the thing they were
   about decided elsewhere. The package list did not decide the kernel; the
   theme keyfile did not decide the session; the timeout directive did not
   decide the timeout.

2. **A check that asserts a directive is PRESENT cannot see a directive being
   IGNORED.** The fix is a negative rule beside the positive one —
   `check-automation-logic.py` now requires that `RuntimeMaxSec=` and
   `Type=oneshot` never appear in the same unit, and a planted defect proves it
   fires. The general form is worth stating: *for any directive whose effect
   depends on another directive, the check has to name the combination, not the
   directive.*

3. **#66, at miniature scale, in the one file that should have been immune.**
   `os7-update@.service` — the templated unit that has RUN ON A MACHINE
   (`f9ca2b5`, GUI-APPS-PLAN O-G6) — has carried `TimeoutStartSec=3600` since
   the day it was written. `os7-job@.service` was written from the same notes,
   by a file whose own header says in capitals that it WIDENS that proven
   pattern rather than restating it, and it reached for a different directive.
   The spike boots; the paraphrase never had. *Diff the new one against the one
   that ran* is the rule, and "I am deliberately copying it" is not a substitute
   for doing so.

---

## #156 — a package can be built, staged, and still "not installable", because hook 0022 hands apt FILES

**2026-09-14**, twenty minutes into an ISO build, with every check in
`installer/testing/` green:

```
The following packages have unmet dependencies:
 os7-desktop : Depends: os7-automation (= 1.0.0.220) but it is not installable
E: Unable to satisfy dependencies. Reached two conflicting assignments:
   1. os7-desktop:amd64=1.0.0.220 is selected for install
   2. os7-desktop:amd64 Depends os7-automation (= 1.0.0.220)
      but none of the choices are installable:
      [no choices]
```

The package existed. `build-os7-packages.sh` had built it
(`os7-automation_1.0.0.220_all.deb (22584 bytes, 5 required paths present)`),
and the file was **in the chroot**, at
`/usr/lib/os7/packages/os7-automation_1.0.0.220_all.deb`, listed in the build's
own output. apt still said "no choices".

**`config/hooks/0022-install-os7-packages.hook.chroot` installs .deb FILES on a
command line, not a repository.** apt resolves a dependency from what it is
handed plus the archive — and nothing indexes `/usr/lib/os7/packages`. A package
that is built, staged, and simply not NAMED in that hook's `SET` is invisible to
the solver with the file sitting beside it.

So **a new OS/7 package has FIVE places to be named**, not the four a new module
FILE has:

1. `build/packages/<name>/control.in`
2. `build-os7-packages.sh` — a `build_<name>()` and an entry in `ALL=`
3. the metapackage's `Depends:` (`os7-server`, `os7-desktop`, or both)
4. **hook 0022's `SET`** — this one
5. `check-image.py`, if the artefact is to be asked about it

`os7-backup` had been in that `SET` since the day it was written, for exactly
this reason, and nothing anywhere said so. `installer/testing/check-module-parts.py`
now holds it: every `os7-*` a metapackage depends on must be named in hook 0022,
every name there must have a `control.in`, and each must be built — by `ALL=` or
by a named script (`os7-desktop-theme` has its own builder and always has).
Proven to fire by removing the entry again.

Two things the rule had to learn from the build rather than from the file:
`os7-release` is installed **separately, before the set**, because its postinst
brands the identity and the hook verifies that before installing anything else;
and `os7-desktop-theme` is built by `build/lib/build-desktop-theme.sh`, not by
`ALL=`. A first version of the rule cried wolf about both.

---

## #157 — a literal `\n` where a line continuation belongs, and a check scoped to where the bug was found

**Two builds, 2026-09-14.** An edit to the module file lists wrote a literal
two-character `\n` — backslash, letter `n` — instead of a real newline:

```
		./usr/local/share/powershell/Modules/OS7/OS7.Storage.ps1 \n		./usr/local/share/powershell/Modules/OS7/OS7.Update.ps1 \
```

Bash reads `\n` outside quotes as the single character `n`. So the list gained an
argument called `n`, and the two consumers said:

```
build-os7-packages.sh   !!! os7-module: built package is missing n
hook 0060               /usr/local/share/powershell/Modules/OS7/n is missing or empty
```

Neither message names anything an operator can find. `bash -n` accepts the file:
it is valid shell, it just says something else.

**AND `check-module-parts.py` WAS GREEN THROUGH BOTH.** That check exists to hold
four lists of module files against each other, and it did — because it reads them
with a **regex over paths**, and a regex does not care what bash makes of the
line. *The lists agreed and the files were unreadable.* A parser that extracts
what it is looking for cannot see a file that has stopped meaning what it says.

**The second build is the more useful half.** A rule was added for it — and
scoped to `pkg_finish` blocks in `build-os7-packages.sh`, which is where the bug
had been found. It went green, the build was started, and twenty minutes later
hook 0060 died of the identical defect three files away, from the same edit.

> A rule scoped to where the bug was found catches that bug exactly once.

The rule now reads **every shell file this repository owns**, every line, and is
about SHAPE rather than about a list: a backslash before a letter, anywhere
outside a quoted stretch, is an escape bash will act on, and none of these files
has a reason to contain one. Quoted stretches are blanked first, because a
`printf '\n'` is legitimate — the same reason `check-gui-tokens.py` blanks
comments before it scans.

**A postscript on where it came from, and the rule that now holds it.** These
files were also rewritten with CRLF line endings in the same edit — 18 tracked
files gained CR bytes that `HEAD` does not have. `.gitattributes` declares
`eol=lf` and BUILD-NOTES #70 explains why, but that defends the **checkout**;
nothing in the repository defended against a writer that emits CRLF, and
`git status` shows none of it. On a shell script the symptom is
`/bin/bash^M: bad interpreter`, which is #70's own sentence arriving from the
other direction.

They were normalised, and **the same eighteen came back within the afternoon** —
`OS7.psm1`, `OS7.psd1` and `POWERSHELL-REFERENCE.md` among them, after having
been fixed once already. A worktree that repairs itself and is re-damaged by the
next write is not repaired.

So `check-module-parts.py` holds it, and the interesting part is **who it asks**:

    git ls-files --eol

which reports, per file, the index ending, the WORKING TREE ending, and the
attributes that decide both. The exemptions are therefore `.gitattributes`' own
and cannot drift out of step with it — and that matters more here than
anywhere, because **the exempt files are evidence**: 47 of them are the manual's
serial-console transcripts, whose CRs are the measurement (#16). A rule carrying
its own hardcoded skip list would eventually edit one.

Two things it took a wrong turn on first, both recorded because a check's own
false positives are how it gets switched off:

* **`w/-text` is git saying "I detected binary content", not "CRLF".** The first
  version treated it as a violation and went red on the manual's two PDFs, which
  are not in `.gitattributes`' binary block and so ride on `text=auto`.
* **Comparing against `HEAD` is the wrong question.** An earlier hand scan asked
  "does HEAD have CRs here too?" and skipped the file if so — which silently
  blesses anything committed wrong. Git's own answer does not have that hole.

Baseline 0, 467 text files, and proven to fire: a planted CRLF file is named
with its path and its `w/crlf`. The control runs on every green pass — 47 files
carry CRLF at this moment and the rule stays green, because git is told to leave
them alone.

---

## #158 — `check-image.py` had stopped running on Windows, twice, for two different reasons in one call

**2026-09-14.** Trying to ask a freshly built medium what it is:

```
FileNotFoundError: [WinError 206] The filename or extension is too long
```

The traceback names `subprocess`, `CreateProcess` and a file length, which reads
as a missing docker or a bad path and is neither. **Windows refuses an argument
list past about 32 KB**, and `read_image()` passes the whole probe — several
hundred lines of shell — as one `bash -c` argument. It had grown past the limit
at some point and nobody had run it here since; the version in `HEAD` fails
identically, so this was not a regression from the work that found it. macOS has
no such limit, which is why the shape survived from the day it was written.

CLAUDE.md lists this check as running on both hosts. It did not.

**The fix moved the probe to stdin — and the second failure was hiding behind
the first:**

```
bash: line 1: $'\r': command not found
bash: line 474: syntax error: unexpected end of file
```

`subprocess.run(..., input=probe, text=True)` opens the child's stdin in TEXT
mode, and **on Windows text mode translates every `\n` into `\r\n` on the way
out.** The probe arrived in the container with a CR on every line. Read the
first message alone and the natural conclusion is that the ISO is corrupt: the
mounts fail, the squashfs will not open, and the output is a page of
`mount: ... does not exist`.

`input=probe.encode("utf-8")` with no `text=True`, decoding stdout and stderr
afterwards, keeps the bytes the bytes.

**Both halves are BUILD-NOTES #70 arriving through a third door.** That entry is
about line endings in FILES, and `.gitattributes` defends those on checkout.
This is a string that was never a file — so nothing defended it, and the
symptom was a diagnosis about the artefact rather than about the pipe.

*The general form, and it is the reason this is numbered:* **a long script handed
to a container is an argument until it is too long to be one, and a pipe is a
text stream until the platform decides what a newline is.** Neither is visible
in the code.

---

## #159 — a name made from the clock is unique only if the thing is made more slowly than the clock ticks

`Restore-OS7File` gained a safety snapshot before it overwrites anything
(VERSIONS-PLAN V8), named `os7-before-restore-<yyyyMMdd-HHmmss>` so a person can
read it. That name is unique per **second**, and the cmdlet has a `process{}`
block — so it is made once per **pipeline item**:

```powershell
Get-ChildItem ~/Angebote | Restore-OS7File -AsOf $yesterday -Force
```

Twenty files, one second, twenty requests for the same snapshot name. `zfs
snapshot` refuses a name that already exists, so **the second file's restore
dies of the mechanism that exists to protect it** — and it dies after the first
file has already been overwritten, which is the worst place in the sequence to
stop.

Two fixes, and only one of them is interesting.

The dull one is a uniqueness suffix (`…-2`, `…-3`), which is what now guarantees
correctness across two SEPARATE invocations in one second — a script's
`foreach`, which nothing inside a single call can see.

The one worth the entry is that **the right answer was not to make more
snapshots but fewer**: one per dataset per invocation, remembered in `begin{}`
and reused for every item after. The first snapshot already holds the state
before *all* of the writes, so nineteen of the twenty were redundant even when
they worked — and twenty rows named "before a restore" in a window built to make
a file's history readable is a second defect hiding behind the first.

*The general form:* **a `process{}` block runs once per item and every constant
inside it is a per-item constant.** A clock read to the second is a constant for
a whole pipeline; so is a temporary name, a lock file, a log file, a transient
unit name. Whether that is a collision, a leak or a flood depends on what the
name is for — but "it will not happen twice in the same second" is a statement
about a HUMAN's pace, and a pipeline is not a human.

Caught by `check-storage-logic.py` §7 before it reached a machine, and by
accident: two cases of the check ran in the same second, and case G reported
the wrong failure — a snapshot it expected to be missing was found, because it
was the previous case's.

---

## #160 — PowerShell writes its own source into the journal, and the two settings you would reach for first are no-ops

Building the storage-relief timer meant running `pwsh` from a systemd unit four
times an hour. One run wrote **1.95 MB to the journal**. Almost none of it was
output: it was the OS/7 module's source code, logged line by line as
`ScriptBlock_Compile_Detail`, because **PowerShell on Linux logs every script
block it compiles to syslog**.

Then the bench was asked what the existing timers had already done:

```
journalctl -u os7-backup-replicate.service | wc -c   →  93,768,858
```

**93.7 MB**, hourly, accumulated on one bench — by a unit that has been shipping
for weeks, on a product whose current feature exists to stop a disk filling up.

Three things about the fix, and each of them cost a measurement.

**`LogLevel: "Warning"` does nothing, and neither does `LogChannels:
"Operational"`.** The tag on those messages reads
`[ScriptBlock_Compile_Detail:ExecuteCommand.Create.Warning]` — they are emitted
at **Warning** level on the **Operational** channel, so both of the settings one
would naturally reach for keep them. `"LogLevel": "Error"` is the first value
that silences them: 1.95 MB → **704 bytes** per run, measured, and what is left
is the unit's own lines plus the script's output.

**`/etc/powershell/powershell.config.json` is read by nobody.** It is not a
PowerShell configuration location. The file has to be at `$PSHOME`, which on this
product is `/opt/microsoft/powershell/7` — and that is a directory `os7-powershell`
owns outright, because it unpacks the tarball there.

**And a malformed one is far worse than a missing one.** pwsh then refuses to
start at all:

```
PowerShell has stopped working because of a security issue:
Cannot read the configuration file: /opt/microsoft/powershell/7/powershell.config.json
```

On a machine whose login shell is PowerShell, that is **no shell at all**. It was
hit twice while measuring — both times by a `printf` whose escapes were mangled
on the way through ssh — and recovering needed a channel that is not PowerShell
(`os7lab.py exec --shell`). So the file is now shipped as a package file rather
than generated, hook 0050 parses it before anything else runs, and the hand-off
proof already there starts a real pwsh through it. A file that parses is not yet
a file PowerShell accepts.

*Two general forms, and the second is the reusable one:*

**A log setting can be a storage bug.** Nothing about "the journal is verbose"
suggests "the disk fills", until something runs on a timer.

**When a knob does not work, ask what LEVEL the thing you want to silence is
at, rather than turning the knob further.** Warning was not too permissive by
accident — it was the exact level of the message, and every minute spent moving
between `Warning`, `Operational` and per-unit rate limiting was spent because
that had not been read off the tag that was on the screen the whole time.
(`LogRateLimitBurst=` was tried too, and cannot help: these are a dozen enormous
messages, and systemd rate-limits by count.)

---

## #161 — a check that reads a property off a collection cannot see that it IS a collection

`Select-OS7DistinctVersion` ended with `,@($kept)` — the comma operator, which
returns the whole list **as one object**. `check-storage-logic.py` §6 had eight
cases over it and every one was green, because they all asked the same shape of
question:

```powershell
@(Select-OS7DistinctVersion -Version $v | ForEach-Object { $_.SnapshotName })
```

**PowerShell's MEMBER ENUMERATION answers that correctly on an array.** `$_` is
the whole list, `.SnapshotName` on a list yields the list of names, and the check
got exactly the names it expected. The names were right and the shape was wrong,
and nothing in eight cases could tell the difference.

What found it was a consumer that cannot member-enumerate: the Versions window
runs the cmdlet and deserialises its JSON.

```
the version list could not be read: The JSON value could not be converted
to System.DateTimeOffset. Path: $[0].Created
```

because `… | Select-Object Path, Created, Length` on one array gives ONE row with
every property null and `Length = 4` — the array's length. It cost an ISO build
and a 25-minute install to see.

*The general form:* **member enumeration is a convenience that hides arity.** Any
assertion of the form "the values that come back are right" is blind to whether
they came back as N objects or as one object with N members. To see arity you
have to ask something that does not enumerate members for you — `Measure-Object`,
`.Count` on the pipeline's output, or `Select-Object -First 1` and then a
property, which returns the LIST when the shape is wrong.

The same comma had already been paid for once, in
`Get-OS7ProtectedBootEnvironment`: its caller's `-notcontains` compared a List to
a string, never matched, and reported the RUNNING boot environment as prunable.
Twice is a pattern; §6 now counts what the pipeline delivers.

---

## #162 — a desktop extension that fails to import is indistinguishable from one that was never installed

`os7-versions.py` is a GNOME Files extension and opened with the line every
nautilus-python example opens with:

```python
gi.require_version("Nautilus", "4.0")
```

On GNOME 50 that throws. Two things are wrong with it and only one is the
version: the image carries `Nautilus-4.1.typelib` and no 4.0 at all, **and
nautilus-python has already required the namespace before it imports any
extension**, so the call cannot succeed and cannot be needed. Pinning it to "4.1"
would fix the message and break on the next GNOME; the line is deleted.

**The failure is silent in the way that matters.** Nautilus writes the traceback
to the session journal and carries on, drawing a context menu with no entry —
which looks exactly like a machine where the package was never installed. The
package build already asserted that the file PARSES, and that is precisely the
gap: **a file that parses is not yet a file the host can load.**

This is #85 and #111's family — declared, installed, verified, and never loaded
— arriving through a fourth door. The pattern each time: the thing that checks is
not the thing that loads. `rsvg-convert` parses an SVG that GdkPixbuf sniffs and
rejects (#111); `python3 -c ast.parse` accepts a module that `gi` refuses (#162).

What is now held without a machine (`check-gui-logic.py`): the extension calls no
`require_version`, is a `MenuProvider`, and starts the window with an argument
LIST. What still needs a desktop is whether GNOME actually loads it, and the
honest answer is that nothing short of clicking finds that.

---

## #163 — a switch that guarantees a non-empty answer makes the "it was empty" branch unreachable

`Get-OS7FileVersion` has a sentence for a path with no history, and
VERSIONS-PLAN V6 is the argument for it: *an empty list means "nothing changed"
and this means "nothing is being kept"*. The Versions window has the matching
branch, with a comment saying what it is for.

Neither ever ran. The window asks

```powershell
Get-OS7FileVersion -Path $p -DistinctOnly -IncludeCurrent -IncludeAbsent
```

and **`-IncludeCurrent` puts the live file in the list**. A file somebody
right-clicked exists, so the count is one, never zero, and the window took its
ordinary listing path and drew

```
notes.txt
1 versions, back to 2026-09-15
```

about a file on a dataset that keeps nothing at all. Not silence — a **claim
about the past**, on `/var/lib/os7/domain-homes`, which is where every domain
user's home is.

The cmdlet's side had the same hole from the other end: its three refusals were
all guarded by `if ($out.Count -eq 0 -and $snaps.Count -gt 0)`, so a dataset
with **no snapshots** — every ZFS dataset outside the backup policy, which is
`/var/log`, `/var/tmp` and the domain homes — fell out of every branch and
returned an empty list.

*The general form:* **a parameter that guarantees at least one result deletes
the empty case from every caller downstream of it.** `-IncludeCurrent`,
`-IncludeAbsent`, a `-Default`, a `SELECT ... UNION SELECT 'none'` — each turns
"there is nothing" into "there is one thing", and any code that distinguished
those two by counting stops being able to. The test is not whether the branch is
written; it is whether an input exists that can still reach it.

It is BUILD-NOTES #148's family and VERSIONS-PLAN §7b's shape for the second
time in two days: a refusal that is written, correct, well-phrased, and
**unreachable**. §7b's was `Get-OS7PathDataset` resolving `/proc/cpuinfo` to the
boot environment. Both were invisible from the code and obvious in one
screenshot.

The fix is to refuse BEFORE anything is counted — the dataset having no
snapshots is a fact about the dataset, not about the result set — and
`check-storage-logic.py` §11 asks it with the window's exact call, so a switch
that hides the case again goes red. With the guard removed on a copy, nine
assertions fail and `windowCount` comes back as **1**: the number off the
screen.

---

## #164 — `sudo -S -p '' <script>` over ssh elevates the FIRST command and reports the rest as root

`os7lab.py exec --sudo --shell` built its remote command as

```
sudo -S -p '' id -u; zfs destroy rpool/DATA/lib/os7-domain-homes@probe-2
```

which the guest's bash parses as **two commands**: `sudo id -u`, and `zfs
destroy` as the login account. The output was

```
0
cannot destroy snapshots: permission denied
```

and it was believed, twice, as a fact about ZFS refusing to destroy an
automounted snapshot even for root. It is a fact about quoting. Half an hour
went into the wrong subsystem.

**What makes it expensive is that the first line is true.** `id -u` really did
print 0, under sudo, on that machine — so the evidence that the elevation worked
is produced by the one command that was elevated. A check of the form "am I
root?" placed at the start of an elevated chain is exactly the check this
defeats.

Fixed by sending the whole script through base64 into
`sudo -S -p '' bash -c "$(echo <b64> | base64 -d)"` — base64 because it contains
nothing a shell reacts to, which is the same argument `-EncodedCommand` already
made on the pwsh side of the same function, three lines above. The pwsh path was
never affected: the entire script is one `-EncodedCommand` argument, so `sudo
pwsh …` is one process.

*The general form:* **`sudo` takes a COMMAND, and a shell takes a script.**
Anything that prepends a privilege word to a string it did not parse is
elevating the first word of it. The same shape reaches `nice`, `timeout`,
`nohup`, `env VAR=x`, `strace` and `time`, and each of them is wrong in the same
quiet way — the first thing works, so the wrapper looks fine.

## #165 — `git status` called a tree dirty in which nothing differed, and the release process reads that field

**Measured 2026-09-21**, preparing the third preview. `git status --porcelain`
listed six files as modified:

```
 M powershell/Zfs/Zfs.psd1
 M powershell/Zfs/Zfs.psm1
 M src/OS7.App.SoftwareUpdate/OS7.App.SoftwareUpdate.csproj
 M src/OS7.App.Versions/OS7.App.Versions.csproj
 M src/OS7.Ui/Theme/Controls.axaml
 M src/OS7.Ui/Theme/Tokens.axaml
```

**Every one of them was byte-identical to HEAD**, proved three ways on the same
tree rather than inferred:

```
git hash-object <file>   == git ls-files -s <file> (the index blob)
                         == git rev-parse HEAD:<file>
git diff                 -> prints nothing, exit 0
git update-index --really-refresh  ->  "<file>: needs update", and it stays
```

So `git diff` and `git status` disagreed about one tree, and `--refresh` could
not settle it. `git status` decides from the stat recorded in the index;
`git diff` reads the bytes. The stat was one git would not reconcile and would
not re-record, and `git checkout --` on identical bytes is what cleared it.

**Why this is not a curiosity.** `scripts/os7-source-facts.sh` asked
`git status --porcelain` for `OS7_GIT_DIRTY`, `build.sh` turns that field into
`"reproducible": false` in the manifest and says so on stdout, and
RELEASE-PROCESS.md §1.3 says a dirty tree is not a release. A release would
therefore have been refused — or, worse, cut while disclaiming its own
provenance — over a tree in which nothing differed. The field claims something
about CONTENT and was answered by a stat comparison.

**Fixed by asking the question the manifest is making a claim about**, in two
parts because tracked content is not the whole of it:

```sh
git diff --quiet HEAD                        # the bytes of every tracked file
git ls-files --others --exclude-standard     # and anything untracked
```

The second condition is not decoration. An untracked file under
`build/config/hooks` or `config/includes.chroot` is copied into the image by
live-build, so it changes the product while `git diff` says nothing at all —
which is #13's neighbourhood, reached from the other side.

**Proved in a scratch clone, five cases, before and after:** a clean tree is
`false`; a file whose mtime moved and whose bytes did not is `false`; a tracked
file one byte longer is `true`; an uncommitted hook under
`build/config/hooks` is `true`; and removing it returns `false`.

**What is NOT established is the mechanism.** The touch case above does not
reproduce the original: in a fresh clone git resolves a bare `touch` by content
on its own and `git status` stays empty. What could not be manufactured is the
index state in which git keeps its opinion. That is worth saying rather than
papering over — the fix does not depend on knowing why, because it stops asking
the question that had the wrong answer.

*The general form:* **a field that claims "these bytes are the source of this
artefact" must be answered by reading bytes.** `git status` is a report about a
working tree's convenience, not an assertion about content, and this repository
had a release gate resting on it.

## #166 — a fixture's package list was written out by hand, and a Depends added three weeks later walked past it

**Measured 2026-09-21.** `check-os7-repo.py` failed four assertions in its
hotfix phase with apt's resolver dump:

```
os7-server:amd64=1.0.0.243 Depends os7-automation (= 1.0.0.243)
but none of the choices are installable: [no choices]
```

The package was in the tree. The DEV-channel half of the very same run had
built `os7-automation_1.0.0.242_all.deb` and installed `os7-server` from it
successfully, twenty lines earlier.

**The cause is a list.** The stable/hotfix repositories are built from a SUBSET
(`OS7_REPO_PACKAGES`), because the full set costs the NativeAOT compile that is
the expensive half of this harness — and the subset was eight names typed into
the source on 2026-08-28. On 2026-09-14 `os7-automation` became a `Depends` of
`os7-server`. The list did not move. From that day the check was red, and it
was red for a week because nobody ran it: it is a four-minute check, not one of
the seconds-long ones.

**The assertion half had the same defect, and it is the more interesting one.**
The report's list of packages required to be installed was also typed out, and
also lacked `os7-automation`. So the one package whose absence broke the hotfix
phase was also the one package that, in the phase where it WORKED, nothing
claimed had arrived. Two hand-written lists, one omission, and the check could
neither prove the good case nor explain the bad one.

**Fixed by deriving both from the control files.** `metapackage_closure()`
reads `os7-server`'s `Depends` out of `build/packages/*/control.in` and closes
over it; the fixture builds that set and the report asserts that set. The next
dependency added to a `control.in` is in both the moment it is written.
`os7-desktop` left the fixture in the same change: nothing installs it there,
its own members are the compiles the subset exists to avoid, and keeping it
made it an uninstallable metapackage in a repository — which proves nothing and
is what made the failure read as a repository defect rather than a harness one.

*The general form:* it is #66 again, and #141's shape — **a list that restates
what another file already declares will drift, and the drift shows up as the
declaring file's fault.** The tell is that the check's message blamed
`os7-server`, which was correct about itself.

## #167 — netplan stopped exiting 0 for a failure, and the reader that trusted the exit code stopped being able to say "nothing is configured"

**Found 2026-09-21 by the release gate**, as the single failure of
`check-image.py amd64` on `OS7-1.0.0.244-amd64.iso` — the first medium this
product built against the `20260921T000000Z` archive snapshot:

```
FAIL  the Net module's netplan renderer behaves as designed
      Net self-test: 82 passed, 1 failed
FAILED: the configured side ran to the end
      netplan get --root-dir /tmp/os7-netplan-bare-16 network.renderer
      exited 1: Command failed: Unexpected YAML structure found
```

**The measurement, taken one container per snapshot and with the two streams
kept apart:**

```
netplan get --root-dir <a root with no netplan document> network.renderer

                 rc   stdout   stderr
1.2-1ubuntu5      0   empty    Command failed: Unexpected YAML structure found
1.2-1ubuntu5.1    1   empty    the same 48 bytes
(a real document: rc=0, stdout `networkd`, on both)
```

So **netplan 1.2-1ubuntu5 printed a failure and exited 0** — the shape this
repository has a standing rule about — and 1ubuntu5.1 corrected it. `netplan.io`
was one of the fifty packages the snapshot bump moved, and one of the four the
pin's own table singles out as things this repository has checks about.

**What broke is not what it looked like.** `Get-NetplanValue` throws on any
non-zero exit, so `Get-NetplanConfiguration` stopped answering at all for a root
with no netplan document — and that is a legitimate state, not an error: L23's
"no network" and "nobody has configured one" are different answers and the whole
`RendererIsDefault` field exists to keep them apart. On a machine with a real
document nothing changed, which is why only the self-test's empty case saw it.

**Three things went wrong in the FIXING, and each is the more useful lesson.**

**One — I claimed a defect that does not exist.** The first version of the fix's
comment said that on 1ubuntu5 the error MESSAGE came back as the value, so every
1.0.0.203 machine had reported a `Renderer` of "Command failed: …". That was
inferred from a measurement taken with `2>&1`, which collapses the streams. The
message is on **stderr** and stdout is empty on both versions, so
`Get-NetplanScalarValue`'s `$lines.Count -eq 0` path already answered `$null` —
correctly, and entirely because of which stream netplan chose. Read off the
shipped product rather than argued about: `git archive v1.0.0.203-preview` into
a container with 1ubuntu5 answers `Renderer = []`, `RendererIsDefault = True`,
`Interfaces = 0`.

**Two — a harness reported success for a downgrade that never happened.** The
first attempt to check the fix against both versions ran `apt-get install
--allow-downgrades netplan.io=<old>` and then PRINTED the version. apt declined
the downgrade, both runs were 1ubuntu5.1, and the run came back green for a fix
that covered one of the two cases. The harness now REQUIRES `dpkg-query` to
report the version it asked for and dies otherwise — and the two versions are
measured in two containers, because apt would not perform that downgrade in a
tree that already held the newer `libnetplan1`.

**Three — the principled placement was the wrong one, and a harness said so.**
The guard was first written in front of `Invoke-NetCommand`: one rule, no
dependence on an exit code. It is unnecessary there, because the rc=0 path was
already right; and it reads the FILESYSTEM before netplan is asked, which
bypasses this module's own test double. `check-network-logic.py` fakes
`Invoke-NetCommand` and answers `netplan get` out of a case table with no files
anywhere, so the front-placed version short-circuited every case to `null` and
took **seven** of its decisions down with it. A rule that cannot be exercised by
the harness that checks the layer is not a better rule.

**The fix as it stands:** in the failure branch, ask the FILESYSTEM whether any
document exists under that root — never match netplan's wording, which is a
third version of this bug waiting for the next release to reword it — and if
none does, return netplan's own absent-key answer. `Get-NetplanDocumentPath` is
one definition of "the documents netplan would merge", shared with
`Get-NetplanConfiguration`, because two lists of three directories is #66 in
miniature. Verified at **86 checks, 0 failed** against each version installed
fresh in its own container, with dpkg required to agree about which one.

*The general form:* **a subsystem fixing its own exit code is a breaking change
for anything that read it.** The reader here was not even wrong to read it — it
was wrong to have no other way of telling "there is nothing to read" from "I
could not read it", which is the same three-outcome shape
`Get-OS7TimeSynchronization` and `Get-OS7SecureBoot` were already built around.

---

## #168 — the session default was written into a key GDM never reads, and the fresh install's desktop was Ubuntu's

**Found 2026-10-29** by logging in to a machine installed from
`OS7-1.0.0.245-amd64.iso` with `os7lab.py install --mode Gui`, through GDM,
the way a person does:

```
pgrep -a gnome-shell                                    /usr/bin/gnome-shell --mode=ubuntu
/var/lib/AccountsService/users/os7admin                 Session=ubuntu
gsettings get org.gnome.desktop.session session-name    'gnome-classic'
```

A black Yaru panel, Ubuntu's `ding` desktop icon and none of OS/7 Classic —
#85's picture, on a medium where #85's fix and both of its checks were green.
The `v20` bench's own screenshot from 1.0.0.233 (2026-09-15) shows the same
desktop; nobody read it as a defect because the bench was there to photograph
something else.

**#85's mechanism was never true of GDM 50.** GDM takes a user's session from
AccountsService. For a user AccountsService has no record of, it builds one from
`/etc/accountsservice/user-templates/{administrator,standard}`, falling back to
the copies in `/usr/share/`, which Ubuntu ships with `Session=` EMPTY — and an
empty answer sends GDM to its compiled-in default, `ubuntu`. After the login GDM
saves that as the user's choice. `gdm3` has no `DefaultSession=` key either
(`strings /usr/sbin/gdm3` lists `XorgEnable`, `InitialSetupEnable`,
`AutomaticLogin*`, `TimedLogin*`, `RemoteLoginEnable` and nothing else under
`daemon/`). The dconf key is read by `gnome-session` only when it is started
without `--session`, and every `.desktop` in `wayland-sessions/` passes one.

**Measured both ways on the same machine.** With `Session=gnome-classic` in
`/etc/accountsservice/user-templates/`, a new account read `Session =
'gnome-classic'` over D-Bus before it had ever logged in, and its first login
was `gnome-shell --mode=classic`. With the template's header comments in place
too, a second new account read the same — GKeyFile skips them.

**Fixed** in `os7-desktop-theme` (the two templates, required by
`build-desktop-theme.sh`), held by hook 0090 and by `check-image.py`, whose two
new assertions FAIL against `OS7-1.0.0.245-amd64.iso` and nothing else does
(`2 problem(s) with the image`). An account that already has a record keeps it,
so firstboot migration `72-classic-session-default` moves the records GDM's
fallback wrote (`Session=ubuntu` or empty) once per machine and restarts
`accounts-daemon` so its in-memory copy cannot write the old value back. It
carries a marker, against the migration contract's advice, because a record
GDM wrote and a record a person chose at the login screen's gear are the same
line; without one every release's first boot would undo a deliberate choice.
Run by hand on the bench: `os7admin: Session -> gnome-classic`, a second run
`already ran`, and the next GDM login `--mode=classic`. **Not yet run by
`os7-migrate-firstboot` after an `Update-OS7`.**

*The general form is #85's own, one level further down:* the fix checked that
the key it set was set, and that the session the key named existed. Neither
asked the program that chooses the session what it would choose. Only a login
does.

---

## #169 — Settings > About drew the Ubuntu logo from a path gnome-control-center hard-codes

**Found 2026-10-29** on the same machine: *Settings → System → About* showed a
large Ubuntu wordmark above `Operating System: OS/7 1.0.0 (preview)`, while
`/etc/os-release` says `LOGO="os7"` and `os7.svg` is in the icon theme.

```
strings /usr/bin/gnome-control-center | grep logo-text
  /usr/share/pixmaps/ubuntu-logo-text-dark.svg
  /usr/share/pixmaps/ubuntu-logo-text.svg
dpkg -S  ->  base-files: both
```

Ubuntu's build never reads `LOGO=` for that page. No setting points it
elsewhere, so the file has to change. **Fixed** by a diversion owned by
`os7-desktop-theme` (preinst adds, postrm removes), not a `--local` one in a
build hook as plymouth's `bgrt-fallback.png` has: a package runs on every machine
that installs or UPGRADES it, so `Update-OS7` carries this to machines installed
before it. The file at the name is the product mark, `<svg>` before the comment
because GdkPixbuf sniffs 256 bytes (#111). Held by hook 0090 (the diversion is
the package's, the original is kept as `.distrib`, GdkPixbuf loads ours) and by
`check-image.py`.

**`--no-rename` and a copy, because base-files is Essential.** The first version
used `--rename`, and dpkg warned on the first install that renaming a file away
from an Essential package is dangerous — for the moment between the rename and
the unpack the file is gone. Harmless for a logo, and a warning in the output of
every install and every `Update-OS7`. Measured on the bench with the package
built at the bench's own version, which is exactly the update path: from no
diversion, install → two diversions owned by `os7-desktop-theme`, Ubuntu's files
at `.distrib` (6018 and 6102 bytes), no warning; `dpkg -r` → no diversion,
Ubuntu's files back at their names; install again → the same as the first time.
`os7-desktop` stayed `install ok installed` throughout. The About page then drew
the OS/7 mark.

---

## #170 — the installer named a locale and never generated it, for every language

**Found 2026-10-29** on the same machine, installed with `de_DE.UTF-8`:

```
locale                         locale: Cannot set LC_CTYPE to default locale: No such file or directory
locale -a                      C  C.utf8  POSIX
/proc/<gnome-shell>/environ    LANG=C.UTF-8
```

`TargetIdentityStep` wrote `LANG=` into `/etc/default/locale` and stopped, under
a docstring that said `locale-gen` in the chroot was most of the step's work.
The image's `/usr/lib/locale` holds `C.utf8` only: the live medium generates its
locale at boot into the RAM overlay, which `unsquashfs` never copies. So no
installed machine has had the locale it names, English included — and GDM,
finding it missing, started every desktop under `C.UTF-8`.

**The fix was measured on the machine before it was written:** enable the line
`/usr/share/i18n/SUPPORTED` carries (the list screen 3 reads) in
`/etc/locale.gen`, run `locale-gen`, and ask `locale -a`. After it, `locale`
printed no error, `date` answered `Do 29. Okt …`, and the greeter's clock turned
German. It is enabled in `locale.gen` rather than made with `localedef` alone
because the `locales` postinst reruns `locale-gen` on every upgrade and
regenerates the archive from that file.

**What this does NOT do: translate the desktop.** `/usr/share/locale/de` holds
26 catalogues and none is GNOME's; Ubuntu ships those in
`language-pack-gnome-de`, which no OS/7 image carries. After this fix a German
machine has German dates, sorting and number formats under an English UI.
Which language packs a medium carries is a product decision, recorded in
`docs/SESSION-QOL-SURVEY.md`. Machines already installed get the locale from
firstboot migration `73-generate-named-locale`, which asks glibc's list rather
than keeping a marker; run by hand on the bench, **not yet by
`os7-migrate-firstboot` after an `Update-OS7`.**

---

## #171 — #84 was not fixed: GTK 4 drops glyphs from Wine's Tahoma, and the cause is its embedded bitmaps

**Measured 2026-10-29** on an install from `OS7-1.0.0.245-amd64.iso`. *Settings*
renders `Mult tasking`, `Not fications`, `Onl ne Accounts`, `Wel being` and
`Aɒɒearance` — letters missing or replaced, with `font-antialiasing='grayscale'`
in force. The 1.0.0.116 manual's Files screenshot shows the same (`Stared`,
`Netwo k`). One variable at a time, each with a freshly started
`gnome-control-center`:

| renderer | font | hinting | text |
|---|---|---|---|
| default | Tahoma 9 | full | broken |
| default | Tahoma 9 | slight | broken |
| `GSK_RENDERER=ngl` | Tahoma 9 | full | broken |
| `GSK_RENDERER=cairo` | Tahoma 9 | full | **correct** |
| default | Adwaita Sans 9 | full | **correct** |

So it is not the antialiasing or the hinting setting, not the font on its own
(cairo draws it correctly), and not GTK 4's GPU path on its own (it draws
Adwaita Sans correctly). It is the pair — and opening the file says which part
of the font. Wine's `tahoma.ttf` carries **no hinting instructions at all**
(stripping them changed nothing: zero glyphs had any) and **embedded bitmap
strikes at 8, 9, 10, 11, 12, 13, 15 and 16 ppem** (`EBDT`/`EBLC`, read with
fontTools). Tahoma 9 at 96 dpi is 12 px, one of the strikes. FreeType hands the
bitmap out in place of the outline, cairo draws it correctly, and GTK 4's GPU
glyph path does not.

| further, same machine | text |
|---|---|
| the same font with `EBDT`/`EBLC` removed, default renderer | **correct** (the process mapped that file) |
| the UNCHANGED `tahoma.ttf`, fontconfig `embeddedbitmap=false` for Tahoma | **correct** |

#84's account — a GPU atlas losing 1-bit coverage — was the right
neighbourhood and the wrong variable: the 1-bit glyphs were the font's own
bitmaps, which no antialiasing setting reaches, so grayscale repaired nothing.

**Fixed** by `/etc/fonts/conf.d/64-os7-tahoma-outlines.conf` in
`os7-desktop-theme`: for the family Tahoma alone, `embeddedbitmap` is false.
The font file stays as the archive ships it. The cost is that fontconfig cannot
tell toolkits apart, so GTK 3 and the Shell draw Tahoma from outlines too —
softer than the pixel strikes, and readable everywhere. Held by hook 0090 and
`check-image.py`, both of which ask fontconfig's resolved pattern at 12 px:
`Tahoma True` on 1.0.0.245 (red), `Tahoma False` with the rule. Measured on
virtio-gpu; a real GPU is unmeasured, and the rule is right on either.

---

## #172 — `Set-OS7Theme` threw on every machine: its parser turned a relocatable schema's path into a schema that does not exist

**Found 2026-10-29** while adding a keyboard shortcut, which needs a
relocatable schema, and asking first how the one already there was handled:

```
Set-OS7Theme -Name Classic          (os7admin, on an install from 1.0.0.247)
  OS7-STEP run: gsettings reset org.gnome.terminal.legacy.profiles:.:b1dcc9dd-… login-shell
  ParentContainsErrorRecordException: … No such schema "org.gnome.terminal.legacy.profiles"
```

`Set-OS7Theme` is the documented way to turn the Classic desktop off and on
(manual, chapter 13) — "a look that cannot be turned off is indistinguishable
from a bug when somebody opens a support case", says its own header. It reads
the theme's keyfile through `Get-OS7ThemeKeys`, which turned every dconf group
into a schema id by replacing slashes. #86 (2026-08-26) added gnome-terminal's
profile, a relocatable schema whose group is
`/org/gnome/terminal/legacy/profiles:/:<uuid>/`, and from that day the cmdlet
threw at that key in both directions, after resetting about forty keys and
before the rest.

**Hook 0090 knew.** Its section 3b had been taught the relocatable case after
the same group failed a build (1.0.0.114), with a table mapping the prefix to
`org.gnome.Terminal.Legacy.Profile` — and the module, which reads the same
file with its own parser, was never told. Two readers of one file, one
corrected: #66's shape inside a single feature.

**Fixed** with the same table in the module (`$script:OS7RelocatableSchemas`),
returning `SCHEMA:/path/` — the form gsettings takes for a relocatable schema —
and a separate `Path` for `dconf read`. And the two tables are no longer free to
disagree: `check-image.py` runs `Get-OS7ThemeKeys` inside the shipped image and
asks `gsettings list-keys` about every pair it returns — red on 1.0.0.245 with
exactly this key. Measured on the bench: Stock and Classic both exit 0 over all
61 keys.

**The check was put in hook 0090 first, and two builds failed on it** — the
first because `Import-Module OS7` by name finds nothing in live-build's chroot,
the second because, imported by path, the module's own `Test-Path` did not
resolve. Both are #14/#38, which hook 0060 and hook 0075 already explain at
length: a hook may import a module and list its exports, never call a function
that needs a bundled cmdlet. The check belongs where the artefact is read, and
it is there now.

---

## #173 — a dconf group named after a schema's ID, not its PATH: stored, read back by dconf, and read by nobody

**Found 2026-10-29**, by #172's fix: with `Set-OS7Theme` working, `Get-OS7Theme`
reported one default as overridden on a machine nobody had touched —

```
dconf read /org/gnome/desktop/default-applications/terminal/exec   'gnome-terminal'
gsettings get org.gnome.desktop.default-applications.terminal exec  'xdg-terminal-exec'
gsettings list-schemas --print-paths | grep default-applications.terminal
  org.gnome.desktop.default-applications.terminal /org/gnome/desktop/applications/terminal/
```

The schema's id says `default-applications`; its PATH says `applications`.
`00-os7-classic` had the group under the id's spelling since #86, so the key
compiled, stored, read back perfectly with dconf — and GSettings, which reads the
path, answered its own default. Hook 0090's 3b passed it because it turned the
group into an id and asked whether that id existed, and it does. **A check that
derives the name it asks about from the thing under test is not independent of
it** — #54 was meant to close exactly this, and closed it only for paths that
spell their ids. 47 of the 160 fixed-path schemas on this image do not
(counted on 1.0.0.247; `com.ubuntu.update-manager` lives at
`/apps/update-manager/`).

**Fixed** in three places. The group is `[org/gnome/desktop/applications/
terminal]`. Hook 0090's 3b now resolves every group through `gsettings
list-schemas --print-paths` — the table GSettings itself uses — and requires
the key in a schema AT that path. And `Get-OS7ThemeKeys` resolves the same way,
which found the second half at once: **a path can hold more than one schema**.
`org.gnome.mutter` and `org.gnome.mutter.devkit` both live at
`/org/gnome/mutter/` (the only shared path on this image); the first version
picked one per path, picked devkit, and the same question asked on the bench
reported four keys GSettings did not have before anything was built. A key
now goes to the schema at its path that has it. On the bench afterwards:
`gsettings get … terminal exec` is `'gnome-terminal'`, `Set-OS7Theme` is clean
both ways, and `Get-OS7Theme` reports nothing overridden.

---

## #174 — GNOME 50 enables extensions AFTER start-up: the known "no overview at start-up" trick is ACTIVE, error-free, and does nothing

**Found 2026-10-29** writing `os7-shell@os7` (DECISIONS, GUI mode: the session
opens on the desktop). The first version did what extensions for earlier GNOME
generations do — while `Main.layoutManager._startingUp`, tell the session mode
it has no overview, and restore it at `startup-complete`. On a GNOME 50.1 bench:

```
gnome-extensions info os7-shell@os7    Enabled: Yes   State: ACTIVE
journal                                no error, no warning
the first screen after login           the Activities overview, as before
```

A diagnostic version logged its own `enable()`:

```
OS7DIAG enable startingUp=false overviewVisible=true animating=false hasOverview=true mode=classic
```

**User extensions are enabled once the start-up is over and the overview is
already on screen**, so the guard returned at its first line, every time. The
extension was loaded, enabled, reported healthy by every tool that can be asked,
and had nothing left to intervene in. #162's shape from the other side: there
the extension failed and looked absent; here it worked and looked effective.

**Fixed** by doing what the measurement says is possible: on the FIRST
`enable()` of a Shell process, if the overview is visible, hide it. A
module-scope flag makes that once per session — the Shell disables extensions
at the lock screen and enables them again on unlock, and a person who left the
overview open before locking expects it back. Measured on the same bench after
the change: the first screen after login is the desktop, the panel reads
`Anwendungen` / `Orte`, Super still opens the overview.

*The general form:* the only evidence that a behavioural change worked is the
behaviour. `State: ACTIVE` says the code ran without throwing; it says nothing
about whether what it was written to change was there to change.

---

## #175 — #83's exemption was wrong: `| grep -q` under pipefail races at ANY output size, if the writer writes more than once

**Found 2026-10-29**, when a build stopped at hook 0090 with

```
OS/7 hook 0090: FAIL: no schema at /org/gnome/desktop/interface/ (org.gnome.desktop.interface) has a key 'accent-color'
```

while the same hook, forty lines later, read `greeter org.gnome.desktop.interface
accent-color = blue`, and three earlier builds of the same check had passed.
The line was `if gsettings list-keys "${s}" | grep -qx "${key}"` under
`set -o pipefail`.

#83 explained the mechanism for `ldconfig -p` and then exempted every other
`| grep -q` in the build because their producers' output was "far below the
buffer" — `gsettings list-keys` by name. **Measured on a 1.0.0.247 bench, 2000
runs each:**

```
gsettings list-keys org.gnome.desktop.interface | grep -qx accent-color    4 false negatives
keys="$(gsettings list-keys …)"; grep -qx accent-color <<<"$keys"          0
accent-color is line 1 of 45; the whole output is 762 bytes
```

The buffer was never the variable. A writer that issues more than one
`write()` — gsettings prints its keys one at a time — takes SIGPIPE on the
first write after `grep -q` has found its line and gone, however small the
output. The earlier the match, the more writes are left, which is why the first
key of the schema is the one that failed, and why it is rare enough to pass
three builds.

**Fixed** in hook 0090's three sites by reading the answer whole and matching
it afterwards, so nothing is left writing when grep leaves. The other
`| grep -q` sites in the hooks were looked at and left: `dpkg -S` and
`dpkg-divert --list` for one file and `systemctl show -p` print a single line,
`head -c 2` writes once, and hook 0080's `ldd | grep -qi dotnet` can only err
toward passing a binary that is fine. **The rule is the one to carry, not the
list:** never `| grep -q` behind a producer whose exit status matters, unless
it is known to write exactly once.

## #176 — the language packs translated the words two programs were reading: apt's `Get:` and login's `Password:`

**Found 2026-10-29**, on the first machine installed from a medium carrying
C16's language packs (1.0.0.247). `os7lab.py login` waited ninety seconds for
`Password:` and the serial console answered

```
Passwort: login: Zeit überschritten nach 60 Sekunden
```

**Ubuntu strips the translations out of every package in main** and ships them
in `language-pack-*-base`. So until C16 an OS/7 machine installed in German
had the German LOCALE (#170 generated it) and almost no German MESSAGES: apt,
login, sudo, krb5, cryptsetup, systemd, util-linux and coreutils all printed
English. With the packs installed, 430 catalogs arrived in
`/usr/share/locale-langpack/de/LC_MESSAGES`, and every program that calls
`setlocale()` started speaking German — including the ones something here
parses.

**The harnesses** were the first casualty, because every install plan in this
directory says `de_DE.UTF-8`. `vmconsole.live_login`, `os7lab.py`'s two logins
and `shoot-manual.py`'s sudo all expected the English word.
`vmconsole.PASSWORD_PROMPT` is now the one pattern for both languages, and the
spikes that call `live_login` get it without being edited.

**The product's casualty was `Set-OS7UpdateChannel`** — the step the manual
gives an operator to get updates. Its read-back asks `apt-get update` and keys
on the progress word in front of the source (#121's lesson: apt exits 0 for a
source it could not fetch). In German apt's catalog maps, by msgid:

```
Get:%lu %s  ->  Holen:%lu %s
Hit:%lu %s  ->  OK:%lu %s
Err:%lu %s  ->  Fehl:%lu %s
Ign:%lu %s  ->  Ign:%lu %s
```

Measured on the same machine, the same source, a second apart:
`Test-OS7AptSourceFetched` → `unfetched` in the session's locale, `fetched`
under `LC_ALL=C.UTF-8`. So the verb would have thrown "apt reported nothing at
all for this source" on every machine installed in German.

**Fixed** by asking apt in C: `env LC_ALL=C.UTF-8 apt-get update`.
`LC_ALL=C.UTF-8` beats `LANGUAGE=de` too (measured with krb5's catalog, which
GNOME sessions make relevant). `check-update-logic.py`'s fake apt now answers
in German when the locale says so, with the words above, and the channel
section asks it twice more under `LANG=de_DE.UTF-8`.

**And the sweep, so this is not the one site found by accident.** Two
instruments. Every Get-/Test- verb on the machine, 114 of them, run twice in
one pwsh — once as the session is, once with `LC_ALL=C.UTF-8` for the child
processes — differed only in measurements (clock offsets, latencies, uptime):
the reading surface parses JSON, CSV and properties, not prose. Then a grep for
message text matched against tool output: Directory's `Message stream
modified` IS translated (`Nachrichtendatenstrom geändert`) but reaches the
cmdlet through adcli, which never calls `setlocale()` (`nm -D` finds no import)
and so prints krb5's English; Hardware's `not found in directory` comes from
kmod, which has no catalog; `install ok installed` is a dpkg STATUS value and is
not translated (measured: `unknown ok not-installed` under German). The
installer is not affected — the setup medium sets no locale.

**The rule to carry: text a program PARSES is asked for in C; text it SHOWS
stays in the operator's language.** A machine's language is a fact about its
operator, and since C16 it reaches every program on it. A check that ran in
English proves nothing about a German machine, and every check here ran in
English until this entry, because the messages were not on the image.

## #177 — os7-shell closed the overview from inside its start-up animation, and a fresh install's desktop took no input

**Found 2026-10-29**, on the first graphical login of a machine installed from
1.0.0.247. The session came up on the desktop as Q7 intended — German panel,
no overview — and then did nothing: Ctrl+Alt+T, Super, a click on
`Anwendungen`, Escape, none of it. No window list at the bottom. Nothing in the
journal. `gnome-extensions info` said `os7-shell@os7` and the window list were
both `ACTIVE`; D-Bus said `OverviewActive false`; the user's Shell held all six
`/dev/input/event*` devices, so input was arriving and being swallowed.
**Opening and closing the overview over D-Bus brought it back**: the next
Ctrl+Alt+T opened a terminal and the window list appeared.

**What the extension did:** on the first enable of a session it called
`Main.overview.hide()` (#174 explains why it cannot prevent the overview and
must close it). Logged from `enable()`, the overview's own `_shownState` at
that moment was `SHOWING` in most logins and `SHOWN` in the rest: user
extensions are enabled while the start-up animation is still running as often
as after it. GNOME 50's `overview.js`, read out of `libshell-18.so` on the
machine:

```
async runStartupAnimation() {
    this._shown = true; this._visible = true; this._visibleTarget = true;
    Main.layoutManager.showOverview();
    this._changeShownState(OverviewShownState.SHOWING);
    await this._overview.runStartupAnimation();
    // Overview got hidden during startup animation
    if (this._shownState !== OverviewShownState.SHOWING)
        return;
    ...
```

The start-up animation does not set `_animationInProgress`, so a `hide()` in it
starts the closing animation — and with it the input-blocking cover pane —
over an animation that is still running, and when the start-up animation ends
it finds `HIDING` and returns. GNOME anticipates the case in a comment.

**How often, and what is NOT known.** Twenty-two logins with the shipped
extension on the same bench: **two dead** — the first graphical login after
boot, and the first login of the first scripted round — and twenty that took
input, among them three FIRST logins of a freshly restored install and
seventeen log-out/log-in rounds. In nineteen of the twenty the extension
logged its state at `enable()` and again ten seconds later: `SHOWING` twelve
times, `SHOWN` seven, and every time ten seconds later `HIDDEN`, no animation
running, cover pane down, no modal grab. One of the two dead logins had the first of those lines
and it said `SHOWING`; neither had the second. **So the dead state was never
caught with the probe in it, and the mechanism above is read from the source,
not measured in the failure.** What is measured: a rare race, every observed
instance preceded by a `hide()` from `SHOWING`, and a recovery that a full
open-and-close of the overview performs.

**Fixed** by not doing that: if the overview is `SHOWN`, close it; if it is
`SHOWING`, wait for its `shown` signal and close it from an idle callback, out
of the signal; if anything else closes it first (`hiding`), stand down; any
other state, or no `_shownState` at all, leave it open — the #174 outcome,
which costs a click and never the desktop. Closing from `SHOWN` is the path
Escape takes. `_shownState` is private, so hook 0090 reads the installed
Shell's `overview.js` and requires the five things the extension depends on.

**Measured on the same bench, with the same probe plus a line at each
`hide()`:** nine logins, three of them first logins of a restored install —
all nine took input, all nine ended on the desktop, `enable()` found `SHOWING`
seven times and `SHOWN` twice, and **every `hide()` came from `SHOWN`**. That
proves the fix removes the one interleaving every dead login had; with a
failure rate of two in twenty-two it cannot prove the race is gone, and this
entry does not claim so. The rule to carry: **an extension that drives the
Shell's own state machine does it from a settled state, never from inside an
animation it did not start.**

## #178 — `apt install docker.io` decides where Docker's state goes on a ZFS root, and puts half of it in the boot environment

Measured 2026-10-29 on an installed 1.0.0.245 Headless (bench `ctr`),
`docker.io 29.1.3-0ubuntu4.1` from the pinned archive, nothing done first
([SESSION-CONTAINERS-ZFS.md](SESSION-CONTAINERS-ZFS.md)).

**Ubuntu's postinst creates a dataset by itself.** When `zfs` is executable,
the module loads, and `findmnt -n -o SOURCE /var/lib/docker` is empty or
contains `/ROOT/`, it runs `zfs create -o canmount=off <pool>/var`, the same
for `<pool>/var/lib`, and `zfs create <pool>/var/lib/docker` — the scar tissue
of the zsys era, when the legacy `zfs` graph driver made one dataset per layer
inside the boot environment. On OS/7 that dataset is outside `ROOT` (good) and
outside `rpool/DATA` (not), and **`Get-OS7ServiceDataset`, the backup policy
and `Get-OS7BackupCoverage` all fail to see it**: Docker's volumes are on it,
in no snapshot schedule, with nothing to say so.

**And the other half is not moved at all.** With the containerd image store —
the default on Docker 29 — the images AND every container's writable layer
live under `/var/lib/containerd`, which stayed in `rpool/ROOT/<be>`: an update
clones it, a rollback reverts it, and Docker's records on the other dataset do
neither.

**What works:** create both datasets FIRST (`New-OS7ServiceDataset -Name
docker`, `-Name containerd`). The postinst then sees a ZFS mount not under
`/ROOT/` and steps aside — `rpool/var` is never created and nothing of the
store is under the running environment (measured, same bench). The order is
the decision. The rule to carry: **a package that knows about ZFS roots knows
about Ubuntu's layout, not OS/7's; ask where its state landed before believing
the install.**

## #179 — Docker's default bridge took `172.17.0.0/16`, and the machine stopped answering the SSH session it was installed from

Measured 2026-10-29, same bench. `docker.io` installed cleanly — `dockerd` was
up 106 s into the boot — and **no SSH connection to the machine ever completed
again**. The serial console still answered, which is how it was found:

1. QEMU's slirp table (`info usernet`) showed forwarded connections arriving
   from `172.17.0.4`. On this host QEMU runs inside a Docker Desktop container,
   and slirp passes a non-loopback peer's real address through to the guest.
2. In the guest, `ip route get 172.17.0.4` answered `dev docker0`: the engine
   had taken `172.17.0.0/16` for its bridge.
3. Deleting that ROUTE did not help — SYNs reached `prerouting`, survived
   conntrack, and never reached `input`; where they were dropped was not
   isolated. Deleting `docker0` itself brought SSH back on the next attempt.
4. Control: with `bip` and `default-address-pools` set to `10.213.0.0/24` and
   `10.214.0.0/16` in `/etc/docker/daemon.json` BEFORE the package, SSH
   survived the install, the pulls and the runs, twice.

**The trigger is this bench; the fact is the engine's.** Any machine reached
from `172.16.0.0/12` — a common range for company networks and VPNs — stops
answering that peer the moment the engine starts, with no message anywhere,
and the person cut off is the administrator at the far end of the session.
CONTAINERS-PLAN CT7 now has OS/7 write the ranges before the package and
refuse a collision with the machine's own addresses, its routes, and the peer
doing the install. **For the bench: never install an engine in a guest without
setting the ranges first** — the os7-lab skill says so.

---

## #180 — a probe section whose command printed no trailing newline swallowed the next section's marker, and a check about autostart entries failed about an SVG

**Found 2026-10-29** while teaching `check-image.py` the brand
([BRAND-PLAN.md](BRAND-PLAN.md) BR6): three new `emit` lines brought `os7.svg`,
`os7-logo-login.svg` and `upinblue-logo.svg` home from the squashfs with `cat`,
and the first run against `OS7-1.0.0.245-amd64.iso` failed FOUR checks where
three were expected — the three brand checks, which that medium carries the old
marks for, and this one:

```
FAIL  the update and Ubuntu Pro autostart entries are hidden — <nothing read>
```

The committed `check-image.py`, run against the same ISO in the same minute,
passes that check: `ubuntu-advantage-notification=hidden, update-notifier=hidden`.
So the probe had changed what the autostart section contained, and nothing had
touched that section.

**The measurement.** `read_image()` called from a REPL and its sections printed:

```
desktop keys: [... 'desktop.iconsvg', 'desktop.loginsvg', 'desktop.vendorsvg', 'desktop.relupg', ...]
autostart: None
vendorsvg tail: '...</g>\n</svg><<<desktop.autostart>>>\nupdate-notifier hidden\nubuntu-advantage-notification hidden'
```

`upinblue-logo.svg` on the shipped image ends WITHOUT a newline — its last byte
is the `>` of `</svg>`, the vendor's Illustrator export, carried verbatim
because that is the point of the file. `emit()` printed `<<<key>>>\n`, ran the
command and nothing else; `cat` left the cursor after that `>`; the next
`printf` wrote `<<<desktop.autostart>>>` onto the SAME line;
`parse_sections()` recognises a marker only when it starts its line; and so the
autostart lines became the last two lines of the vendor section while
`desktop.autostart` never existed.

**What it means.** Every `emit` of a FILE's contents had this hole from the day
the probe was written. It was never hit because every file brought home before
today ended in a newline, and `cat` of a file is the natural thing to write.
The failure then reads as a defect in the section AFTER the culprit, about a
check that has nothing to do with the file — the shape #70's CR-LF and #16's
echoed marker have: the framing broke, not the content, and the symptom points
somewhere else.

**The fix** is in `emit()`: it ends every section with an `echo`.
`parse_sections()` strips each section, so the extra line costs nothing, and a
section's content can no longer decide where the next one begins. Re-run on the
245 medium: the three brand checks still red, as they must, and the autostart
check green again.

**The rule:** a framing protocol must terminate its own records and may not
rely on the payload to do so. Anything here that interleaves markers with the
output of arbitrary commands — this probe, the serial-line markers in the
`run-*.py` harnesses, the hooks' `ok`/`note` lines — carries the same
obligation.

## #181 — an OS/7 machine's kernel command line was frozen at its first activation, and update-grub said nothing

**Found 2026-10-29** while giving installed machines the boot splash
([BRAND-PLAN.md](BRAND-PLAN.md) BR8). On a machine installed from
`OS7-1.0.0.245-amd64.iso`, `GRUB_CMDLINE_LINUX_DEFAULT` was set to
`"quiet splash console=ttyS0,115200"` and `update-grub` was run:

```
== entries carrying splash:
4
	linux	"/BOOT/os7_1.0.0.245_…@/vmlinuz-7.0.0-31-generic" root=ZFS="rpool/ROOT/os7_1.0.0.245_…" ro boot=zfs console=ttyS0,115200 crashkernel=…
	linux	"/BOOT/os7_1.0.1.0_…@/vmlinuz-7.0.0-31-generic" … ro boot=zfs console=ttyS0,115200 crashkernel=…
```

All four `10_linux_zfs` entries carried the new words. **Neither OS/7 entry
did** — and `saved_entry=os7-be-os7_1.0.0.245_…`, so the OS/7 entry is the one
the machine boots.

**Why.** `09_os7-boot-environments` does not generate anything: it `cat`s a
fragment `Set-OS7BootEnvironment` wrote, and `New-OS7MenuFragment` builds that
fragment by substitution into a TEMPLATE — the first menu entry whose id names
the running dataset. `09_` sorts before `10_`, so from the second activation on
the first such entry is **OS/7's own previous one**, and its kernel arguments
were copied into the next fragment, and that one's into the next. The command
line was fixed at the first activation and carried forward for ever. An operator
adding `nomodeset`, a serial console or `splash` edits the file Ubuntu documents,
runs the command Ubuntu documents, sees `update-grub` report success, and boots
the old line.

**The fix keeps the template and changes one thing about it.** Everything that
is hard to get right about an entry — the `search --fs-uuid`, the `insmod`s, the
path forms — still comes from a known-good entry by substitution. The ARGUMENTS
after `root=ZFS=<dataset>` now come from 10_linux_zfs's own top-level entry
(`Get-OS7StockKernelArgument`), which update-grub renders from
`/etc/default/grub` and `/etc/default/grub.d/` every time. Two shapes are
excluded by name: an id still holding a `$` (10_linux_zfs emits a zsys-history
FUNCTION whose entries are templates — `gnulinux-${root_dataset}-${kversion}`
with `${kernel}` as their path), and a menu with no stock entry at all, which
keeps the template's arguments as before.

**Measured on the same machine afterwards**: the menu rebuilt by
`Set-OS7BootEnvironment` carried `ro boot=zfs quiet splash console=ttyS0,115200
crashkernel=…`, and removing `console=ttyS0,115200` from the defaults and
rebuilding again removed it from the OS/7 entry too. `check-be-logic.py` holds
it in its own section — the stock arguments arrive, each entry keeps its own
dataset and kernel, a zsys template is never taken for the stock entry, a `$`
in an argument arrives literally (a MatchEvaluator, not a replacement string),
and with no stock entry the template's arguments stand. Against a copy of the
module with the fix removed, the first of those comes back `crashkernel=OLD`.

**Seen beside it, not caused by it**: on that machine the rebuild dropped two
entries, for `os7_1.0.1.0_…` and `os7_1.0.0.246_…`. ZFS has no datasets by those
names — only snapshots of `os7_1.0.0.245_…` carrying them — so the old fragment
had been listing two environments that no longer existed. Rebuilding is what
removed them; how they outlived their datasets is not answered here.

**And `grub-reboot` does not work on this layout**: GRUB prints
`error: sparse file not allowed` when it tries to clear `next_entry` from a
grubenv on ZFS, so a one-time entry becomes the entry for every boot until
`grub-editenv … unset next_entry` is run from Linux. Nothing in OS/7 uses
`grub-reboot`; this is for whoever reaches for it next.

## #182 — with `splash`, the passphrase prompt is redrawn at every keystroke, and a harness waiting for "unlock disk" after typing reads the echo as a rejection

**Found 2026-10-29**, measuring what `quiet splash` does to the harnesses that
drive the passphrase over a serial line (O-BR1 in [BRAND-PLAN.md](BRAND-PLAN.md)).
Two facts, both read off a 1.0.0.245 machine booted with
`quiet splash console=ttyS0,115200` and no TPM:

1. **On a serial console plymouthd never draws a theme.** `plymouthd` carries
   the string `serial consoles detected, managing them with details forced`, and
   that is what happened: the serial line showed `Please unlock disk os7_root`
   from the `details` plugin, the display stayed `Display output is not active`.
   So no theme — Ubuntu's or OS/7's — can change what a harness sees on serial.
   Without `splash` the initramfs never starts plymouthd at all and `askpass`
   prints `Please unlock disk os7_root: ` itself, which is why nothing here had
   met this before.
2. **The prompt is redrawn per keystroke.** Typing a 17-character passphrase put
   `Please unlock disk os7_root*`, `…**`, … `…*****************` on the line —
   the prompt text seventeen more times. A wrong passphrase prints
   `No key available with this passphrase.` and
   `cryptsetup: ERROR: os7_root: cryptsetup failed, bad password or options?`
   and then the bare prompt again.

`run-secureboot.py policy` typed the passphrase and then waited for
`[login:, "unlock disk", "No key available"]`, reading the second as "the
machine asked again". Under `splash` that matches the redraw of the passphrase
being typed — #16's shape, a marker the typing itself produces — and the phase
would have reported the kept keyslot as broken. It now waits for
`cryptsetup failed|bad password` instead, the words a rejection actually
prints. Every other harness waits for a login after typing and was right already;
`run-s5.py`'s `unlock disk` is matched only BEFORE typing, where it is still the
prompt and still matches (measured).

**Then on the gate**: `run-secureboot.py all` on `OS7-1.0.0.249-amd64.iso`,
the first medium whose Setup writes `quiet splash` — 32 ok, 0 failed. Its
`policy.serial.log` carries the prompt seventeen times, `os7_root*` to
`os7_root*****************`, and the phase passed on "and the passphrase still
unlocks it". The old expectation would have stopped at the first of them.

---

## #183 — a rollback INVERTS the clone direction, so the environment you most want gone is the one ZFS will not let go

**Found 2026-09-21 on a machine** (bench `.vm/manual`, a copy of the 1.0.0.245
S5 gate disk taken through `Update-OS7` → 1.0.0.246 → `Restore-OS7`), and
**pre-existing**: `Convert-ZfsClone` has been in the module since 1.0.0.203 and
nothing called it from here.

```
PS> Remove-OS7BootEnvironment -Name os7_1.0.0.246_202609211744 -Confirm:$false
ParentContainsErrorRecordException: zfs destroy -r bpool/BOOT/os7_1.0.0.246_202609211744
exited 1 cannot destroy 'bpool/BOOT/os7_1.0.0.246_202609211744': filesystem has
dependent clones use '-R' to destroy the following datasets:
bpool/BOOT/os7_1.0.0.245_202609211528
```

**Read that dataset name.** The thing ZFS offers to destroy with `-R` is the
RUNNING machine's `/boot`.

**Why it is the way round it is.** A boot environment is a `zfs clone` of a
snapshot of the one before it, so the NEW one depends on the OLD one and the old
one is the un-destroyable half. `Update-OS7` already knows this and promotes the
environment it activates (UL9, and the comment there says "WITHOUT THAT NOTHING
CAN EVER BE REMOVED"). What nothing did was promote on the way BACK:
`Restore-OS7` activated and stopped. So after a rollback the direction is
inverted and stays inverted —

```
bpool/BOOT/os7_1.0.0.245_…   origin = bpool/BOOT/os7_1.0.0.246_…@os7_1.0.0.246_…
rpool/ROOT/os7_1.0.0.245_…   origin = rpool/ROOT/os7_1.0.0.246_…@os7_1.0.0.246_…
```

— and the environment an operator most wants gone after a bad update is the one
thing on the machine that cannot be removed. `Remove-OS7BootEnvironment`'s own
docstring says "without this the pool fills, which is how boot-environment
systems fail in practice". This is that case.

**THE TOPOLOGY IS MIXED, and an implementation that reads it as one direction
gets it wrong.** On the same machine the top-level datasets were 245 ← 246 while
the children under `rpool/ROOT/os7_1.0.0.246_…/var*` were 246 ← 245, because
`zfs promote` is **per-dataset and not recursive**: UL9 promotes the two
top-level halves and the children keep the origins they were cloned with.

So the question to ask is not "is this a clone". It is **"is anything OUTSIDE
this subtree a clone of something INSIDE it"** — a clone inside can always be
destroyed, because it is the ORIGIN that is pinned, never the clone.
`rpool/ROOT/os7_246/var` being a clone of `rpool/ROOT/os7_245/var@…` blocks
nothing; `rpool/ROOT/os7_245` being a clone of `rpool/ROOT/os7_246@…` blocks
everything.

**The fix, in two places, because they answer two different questions.**
`Restore-OS7` promotes both halves of what it rolls back to — UL9's step pointed
the other way — so the state stops arising. That does nothing for a machine
already in it, so `Remove-OS7BootEnvironment` promotes whatever depends on the
environment it is about to destroy, names them in the confirmation and in the
step log, and re-asks after each pass rather than trusting one reading (promote
MOVES origins, #107). If they are still there after that, it refuses in a
sentence that names `Convert-ZfsClone` — because `zfs destroy`'s own message
names a method and a dataset and never the word promote, which is #148's shape.

Both go through the Zfs layer (`Convert-ZfsClone`, `Get-ZfsDataset`); Z1 and
`check-layering.py` stay at seven rules held.

*The general form:* **the direction of a ZFS dependency is not a property of the
data, it is a property of the last promote** — and there are two promoters here
(the update train's, and a rollback's) writing the same pair of datasets from
opposite ends. Anything that reads the relationship has to read it, not assume
which update wrote it last. `Restore-OS7` already knew this for a different
reason: it reads `org.os7:previous` FIRST precisely because promote rotates
origins under it (#107).

## #184 — a precondition in a comment is a comment, and an exit code shared by two branches cannot tell you which one ran

**Found 2026-09-22 while fixing #183**, in `installer/testing/run-s5.py`'s
`timer` phase — which had reported **PASS** on the 1.0.0.245 release gate the
day before. Two independent halves, and the run needed both to be wrong.

**The first half.** The phase said what it depended on:

```python
# The environment the update phase staged and the rollback left behind is
# removed first, so the timer's own staging is what is measured rather than
# found.
text = ps(c, "… | Remove-OS7BootEnvironment -Confirm:$false; @(Get-OS7BootEnvironment).Count")
```

`text` was never read. The removal failed for #183, and — read off
`.vm/s5/timer-1.serial.log` — the count was **never even printed**: the throw
terminated the statement before `@(Get-OS7BootEnvironment).Count` ran, so the
line the code collected did not contain a number at all.

**The second half is the one that made it invisible.** The next assertion reads

```python
code, body = service_status(c, "the check with a reachable channel")
if code == "2":
    print("      ok    3/4 with a channel: exit 2 — staged, reboot pending")
```

and `os7-update-check` has **two** branches that exit 2:

```
staging 1.0.0.246 from channel 'development'      → runs Update-OS7 -Stage
staged: 1.0.0.246 already waits in os7_…          → does NOTHING and exits 2
```

The 245 gate logged the second one, in the check's own words:

```
2026-09-21T15:50:07Z check: staged: 1.0.0.246 already waits in
os7_1.0.0.246_202609211744; activation and a reboot are pending
```

So the phase's 3/4 measured nothing the timer did; its follow-up ("a boot
environment for 1.0.0.246 exists — the release is there") read the release off
the very environment the removal had failed to destroy; and its 4/4 ("a second
run finds it already staged") was true before the first run. Of the phase's four
assertions, **two were satisfied by the leftover and one was true beforehand.**

**The fix is both halves.** The count is asserted and the phase STOPS when more
than the running environment is left — with a `Write-Output "S5BE$(…)"` marker
rather than a bare digit line, so that the absent case reads as absent instead
of as a parse miss. And 3/4 now requires the log to say `staging` and not
`already waits`, so the branch is measured and not only the number.

*The general form, and it is two rules.* **A precondition that is not asserted
is a comment** — the harness had the number in its hand and dropped it. And
**an exit code that two branches share is a diagnostic, not a fact**: this
repository's standing rule is that a program reporting success is not evidence
that the thing changed, and "exit 2 means staged" is that rule with one more
step — exit 2 meant *staged or already staged*, and the whole point of the
assertion was to tell those apart.

---

## #185 — a qcode table that is right for ASCII is silently wrong for everything behind AltGr

`os7lab.py type <bench> 'Get-OS7Version | Format-List'` put
`Get-OS7Version ' Format-List` on the screen, and PowerShell sat at a
continuation prompt waiting for a closing quote. The keystrokes were perfect.

A qcode is a **key position** and the guest's keymap decides what it produces —
which is #34's neighbour and was already written down for `minus`/`ß`. What was
not written down is that the `de` table only listed the positions that MOVED,
and fell through to the US table for everything else. `|` is `shift-backslash`
on a US board and that position is `'` on a German one, so it fell through to a
wrong key rather than to no key.

**Every character German puts behind AltGr was in that state**: `|`, `@`, `\`,
`{`, `[`, `]`, `}`, `~` — and `<` and `>`, which live on the extra key a 105-key
board has and a US one does not (`less`). Ten characters, every one of them
something a PowerShell command line contains.

**The failure is invisible in the obvious place.** The picture showed a shell
waiting for input, which looks like a slow machine. Nothing errored, nothing
exited non-zero, and the harness carried on.

Fixed by adding the AltGr block (`alt_r-…`) and the `less` key, and by entering
`^`, `` ` `` and `´` as **None** so they REFUSE with a sentence: those are dead
keys on a German board and the press produces nothing until the next one. The
backtick is PowerShell's line continuation, so that refusal is load-bearing
rather than pedantic.

**Verified by asking the machine, not by reading a keymap.** Type the characters
at a PowerShell prompt, press ENTER, then read
`(Get-PSReadLineOption).HistorySavePath` back over ssh: PSReadLine records the
line AS IT ARRIVED.

```
sent:     # <>|@\{[]}~ -_+*#'/()=&%$"!?;: ABZYabzy09
arrived:  # <>|@\{[]}~ -_+*#'/()=&%$"!?;: ABZYabzy09
```

And the comment above that table had claimed all along that it was verified by
`os7lab.py type <bench> --verify`. **There is no such option**, in that file or
anywhere in the repository. A comment describing a verification that does not
exist is worse than no comment: it answers the question a reader would otherwise
have asked.

*The general form:* **a lookup table with a fall-through is a table that cannot
say "I do not know".** Every entry it lacks becomes an answer rather than a
question, and the answer is whatever the default happened to be.

---

## #186 — the login screen's own session is a session, and three ways of excluding it were wrong

`shoot-desktop.py` types a password at GDM and then has to know whether anyone
is signed in. Four attempts, and the first three all reported a signed-in
desktop while the password field was still on the screen:

| guard | why it passed anyway |
|---|---|
| compare the screendump before and after, byte for byte | the greeter draws a **clock**; two pictures of the same greeter a minute apart differ |
| `loginctl`, excluding `user != "gdm"` | the greeter runs as **gdm-greeter** |
| `loginctl`, excluding `uid < 1000` | Ubuntu gives that dynamic account **60578** |

The greeter's session is on `seat0` and its type is `wayland`, exactly like a
person's. What separates them is the property logind has for precisely this:
**`Class`** — `greeter` against `user`.

```
c1 gdm-greeter seat0 greeter wayland     <- not a person
c2 os7admin    seat0 user    wayland     <- a person
```

The cost of getting it wrong is not one wrong answer. Every picture taken after
a failed sign-in is a picture of a greeter, and they all look like pictures, so
a whole five-minute run completed and reported nothing wrong.

**The negative control is what proved the fourth version.** Asked at the
greeter, the probe returns nothing — which none of the three earlier rules ever
did. A guard that has never been observed to say "no" has not been tested.

*The general form, and it is this repository's oldest:* **ask the subsystem that
owns the distinction.** Two of these rules tried to reconstruct "is this a real
login" from a name and a number that happen to correlate with it; logind simply
knows.

---

## #187 — step 6 replaced the signatures and would have left every descriptor saying "development"; both published previews are development-signed

**Found 2026-10-29** while preparing to publish the fourth preview, by verifying
the PUBLISHED tree with the release key's public half rather than reading its
file list. Fetched over the read-only sub-account (24 pool files, 234 268 104
bytes, each at the size and sha256 its `Packages` entry records), then:

```
gpgv --keyring <release key alone> dists/os7-1.0/Release.gpg dists/os7-1.0/Release
gpgv:                using EDDSA key 17C460671FF8A8DC2FD8AFA64A0EDD17EF8591AC
gpgv: Can't check signature: No public key
```

`17C46067…` is the DEVELOPMENT key. The `Release`, the `InRelease` and
`index/preview.json.asc` on the server are all signed by it, and so are all four
published descriptors in their own words:

```
releases/1.0.0.175/{amd64,arm64}/release.json  signing.development = true
releases/1.0.0.203/{amd64,arm64}/release.json  signing.development = true
```

So the rule RELEASE-PROCESS §5 puts first — never publish anything signed by a
key whose user ID says NOT FOR RELEASE — has been broken by both publications,
and nothing said so. HANDOFF's "every release the Software Update window can
reach is development-signed" was the symptom, read as a property of benches.

**And the documented fix would not have fixed it.** Step 6 was "replace the three
signatures" (SESSION-PREVIEW-245 §9.3 lists exactly those three files). But every
descriptor `build-os7-repo.sh` writes carries a `signing` block naming the key
the CUT was made with, and `Get-OS7Release` decides `Development` from THAT
block — deliberately: "the channel names an intention, the signing block names a
fact". A cut is always made with the development key, because the release key
is never reachable unattended (C7a). A release re-signed by the release key and
nothing else would still say, inside a file the signed index vouches for, that it
is a development build, and `Update-OS7` would demand `-AllowDevelopment` for it
for ever.

**The fix is `scripts/sign-release.sh`**, which is step 6 in full: for the ONE
version being published it rewrites that version's descriptors to name the key
that signs (in the builder's own JSON form), puts their new sha256 into the
index, signs every suite's `Release` and the index with the release key —
interactively, pinentry, nothing stored — and then asks it all back with a
keyring holding the release key's public half ALONE: one signature each, the
`VALIDSIG` primary fingerprint required to be the release key's, every
descriptor required to hash to its entry, and the published version's required
to say `development=false`. It refuses a key whose user ID says NOT FOR
RELEASE, and a key that is not the public half the media's trust anchor ships —
both proven to fire, with throwaway keys, on a copy of the published tree.

**What it cannot fix: the past.** 1.0.0.175 and 1.0.0.203 stay development by
their own descriptors, which is true of them. Their packages are re-covered by
the release key's signature over the `Release` the next cut writes, and both
releases' trust anchors already hold the release key (read out of their
`os7-release` .debs in the pool), so a machine on either accepts a
release-signed repository. The trust anchor's development key is the open
question HANDOFF already names.

**And the reason the operator thought this step could not run here is a path.**
SESSION-PREVIEW-245 §5 found `~/.os7/gnupg-release` holding an empty keyring and
concluded the secret half was not on this host. That was the WINDOWS profile.
`setup-release-credentials.sh` puts the GNUPGHOME in the WSL home on purpose
(#97: gpg-agent cannot make its socket on a Windows mount), and
`/home/<user>/.os7/gnupg-release` holds `B62CBF99B3F5FAF9`, passphrase-protected.

**And the passphrase prompt itself had to change.** Run from the desktop app's
terminal panel, `sign-release.sh` drew pinentry-curses' dialog and gpg answered
`signing failed: Timeout` about a minute later, twice, with nobody typing and
nothing signed — the descriptors had been rewritten, the signatures had not, so
nothing was in a half state a rerun could not repeat. gpg-agent has no
`pinentry-timeout` set, and in a plain pty under `script` the same dialog waited
the full 150 s until its input closed; a SIGWINCH six seconds in did not end it
either. What closed it in the panel was not found. The script now passes
`--pinentry-mode loopback`, so gpg asks on the terminal itself, and that was
measured before it touched the release key: one `Enter passphrase:`, three gpg
processes after it, three good signatures — gpg-agent caches a loopback
passphrase as it does a pinentry one.

*The general form:* **a signature is not the only statement of who signed.** When
a file inside the signed set says who made it, re-signing the set without
rewriting the file publishes two answers, and the one a reader trusts is the one
the code reads.

---

## #188 — with `splash`, a serial console whose terminal ANSWERS stalls the boot: plymouthd hangs until somebody presses a key

**Found 2026-10-29** on the fourth preview's gate, by `run-firstrun.py`, which
did not reach a login prompt in fifteen minutes on a machine `run-s5.py` had
just booted five times. The serial log held one boot ID and the same block 1 809
times — the initramfs's lines, systemd's terminal queries, and in the end
`[!!!!!!] Failed to start up manager.` — and nothing else.

**What differed was the far end of the serial line.** `vmconsole.Console`
(run-s5, run-secureboot) answers terminal queries only once a `login:` has
appeared, because only PowerShell needs the answers. `os7lab.py login` answered
them from the first byte. Since `quiet splash` (BRAND-PLAN BR8, new in this
release) plymouthd holds a serial console through the boot with its `details`
plugin, and an answered query is INPUT to it.

Three boots of the same disk, 1.0.0.262, kernel 7.0.0-42, systemd 259.9, TPM
attached, `console=ttyS0,115200`, separated by one variable at a time:

| boot | `splash` | the terminal | what happened |
|---|---|---|---|
| A | yes | silent until a prompt | login; 13 of 13 first-run checks |
| B | yes | answers from the first byte (DSR and XTGETTCAP) | **no login in 300 s.** On the machine afterwards: `plymouth-start.service: start-post operation timed out` at 94 s, `plymouth-read-write` finished at 261 s, `multi-user.target reached after 4min 24.940s` — the moment Enter was pressed |
| C | **no** | answers from the first byte | login after 55 s, 30 of them GRUB's menu (BRL8) |

And `run-s5.py`'s own boots of the same disk, with a silent terminal: kdump at
6.7 s, no failed unit. So the trigger is `splash` on a serial console plus a
terminal that answers — not systemd 259.9, which moved under this release too.

**This is a product defect, not only a harness one.** A real terminal on a
serial console answers `ESC[6n` (every VT100 descendant) and often XTGETTCAP
(xterm and its family) — which is what an administrator on a serial console,
an IPMI Serial-over-LAN session or `virsh console` is looking at. OS/7 does not
put `console=ttyS…` on an installed machine (SystemSteps: "an installed machine
gets whatever its firmware gives it"), and the VGA console is measured fine with
the splash (SESSION-BRAND-FREEZE §7d, login 15 s after the passphrase), so a
default install is not affected. A machine an operator has given a serial
console is — and an arm64 server whose firmware names its serial port in SPCR
gets one without anybody asking. Which of the two answers (DSR or XTGETTCAP)
is the trigger was NOT separated.

**What is fixed here is the harness**: `os7lab.py login` answers queries only
after `probe_state()` has found a prompt, vmconsole's rule. **The product is not
fixed in 1.0.0.262**; the workaround is to take `splash` out of
`GRUB_CMDLINE_LINUX_DEFAULT` on such a machine, and the release notes say so.
The obvious product fixes each cost something real: `plymouth.ignore-serial-consoles`
moves the passphrase prompt off the serial line, where a headless machine whose
TPM did not unseal needs it, and dropping `splash` drops BR8.

*The general form:* **the far end of a console is part of the experiment.** Two
harnesses that both "drive the serial line" disagreed about one thing — when to
answer — and only one of them was a terminal an operator might actually have.

---

## #189 — #184's fix asserted a word that `tail -2` can never contain on the run it exists to pass

**Found 2026-10-29**, the first time #184's fix met a machine: `run-s5.py timer`
3/4 went red with

```
2026-10-29T22:15:42Z STAGED 1.0.0.263 into os7_1.0.0.263_202610292214; not activated
2026-10-29T22:15:42Z check: staged: 1.0.0.263 into os7_1.0.0.263_202610292214; activation and a reboot are pending
```

on its screen — the staging #184 asks for, done by that very run. The check
required `"staging "` in the body, and the body is `tail -2` of update.log: when
the check really stages, `Update-OS7` writes its own lines between `staging <v>
from channel` and the verdict, so the word is never in the last two. The rule
could pass only on a run that had staged nothing, which is the opposite of what
it was written to tell apart. SESSION-ROLLBACK-CLONE-PIN §6 had said in as many
words that it had never run on a machine.

The two branches differ in their LAST line — `staged: <v> into <be>` against
`staged: <v> already waits in` — and that is what is asked now, proven on both
recorded tails (today's: staged; 2026-09-21's: already waits).

The same run showed #183's fix working on a machine for the first time: `only
the running environment is left`, after an update, a rollback and the removal
that used to be refused.

*The general form, and it is #184's own:* **a check that has never been run is a
comment with an exit code.**

---

## #190 — the boot splash broke the arm64 build: Ubuntu's plymouth hook needs fontconfig for every graphical theme, and does not depend on it

**Found 2026-10-30**, by the first arm64 build ever made with the OS/7 Plymouth
theme (BRAND-PLAN BR8), 72 minutes in, at hook 0022:

```
update-initramfs: Generating /boot/initrd.img-7.0.0-42-generic
cp: cannot stat '/etc/fonts/fonts.conf': No such file or directory
E: /usr/share/initramfs-tools/hooks/plymouth failed with return 1.
dpkg: error processing package initramfs-tools (--configure):
E: config/hooks/0022-install-os7-packages.hook.chroot failed (exit non-zero).
```

The brand work said "the same theme on both architectures" and listed arm64 as
not measured; nothing had built it. Ubuntu's `hooks/plymouth`, read out of the
package: for any theme that is not `text`, `details`, `tribar` or `ubuntu-text`
it copies `/etc/fonts/fonts.conf` into the initramfs and runs `fc-cache`, under
`set -e`. The amd64 image has fontconfig because a desktop pulls it in; the
arm64 server image has neither file. plymouth does not depend on fontconfig, so
apt was right to leave it out and the hook was wrong to need it.

**The fix is a dependency of the package that brings the theme**, `os7-console:
Depends: fontconfig` — not a package-list line for the arm64 image. The hook runs
at EVERY initramfs rebuild, so the same failure waits for an arm64 machine that
takes os7-console through `Update-OS7`: an image list does not reach a machine
that is already installed, and a Depends does. Asked of an arm64 `ubuntu:26.04`
before the next 75-minute build rather than after it: with `plymouth fontconfig`
installed, `/etc/fonts/fonts.conf` and `fc-cache` exist, `script.so` is in the
plymouth package, and the `ubuntu-logo-text-dark.png` the hook copies next is in
base-files. 3.3 MiB of fonts.

The amd64 medium built beside it, `OS7-1.0.0.262-amd64.iso`, passed its whole
gate and is discarded anyway: a release is both media from one commit
(RELEASE-PROCESS §1.3), and the fix is a commit.

*The general form:* **"both architectures" is a claim about a build that has
run.** It is the same sentence as "not verified on a machine", one level earlier.

---

## #191 — a freshly installed GUI bench under `splash` asks for its passphrase where no harness can answer

**Found** 2026-10-30 on bench `ctgui`, the 1.0.0.264 GUI medium installed by
`os7lab.py install --mode Gui` ([SESSION-CONTAINERS-WINDOW.md](SESSION-CONTAINERS-WINDOW.md) §4).

The install-time TPM seal did not open on the bench's first boot ("TPM policy does not match
current system state"), so the machine needed its passphrase — expected on a bench, which is not
a control for anything PCR-measured. **The prompt never reached the serial console as text.**
What arrived instead, once per attempt, was the OS/7 TPM handler's lines and a block of terminal
queries (XTGETTCAP, two cursor reports, two OSC 3008). `os7lab.py login` waits for `unlock disk`
or `Enter passphrase`, so it waited forever; every probing Enter it sent was an EMPTY passphrase
and started another round. The passphrase typed on the serial line went nowhere, and typed at the
virtual keyboard it only echoed on tty1 — plymouth, with no display yet ("Display output is not
active"), was not reading either.

**The way through, for one boot:** GRUB's editor over the SERIAL line (GRUB draws only on the
screen, but reads serial input): `e`, two lines up from the end, Ctrl-E, append
` plymouth.enable=0`, Ctrl-X. Without plymouth the prompt is ordinary text on the serial console
and `os7lab.py login` types it. A screenshot is how to see where the editor's cursor is.

**What this is not:** a product defect on a real machine, where the prompt is on the screen and a
person types it. It is #188's family — `splash` and a serial harness — at the one boot where a
passphrase is required, which #188's boots did not need. `os7lab.py` does not yet do this by itself.

---

## #192 — `-ErrorAction SilentlyContinue` swallows a `throw` only while nothing up the stack has a `try`

**Found** 2026-10-30 on bench `ct266` (1.0.0.266 GUI), pressing the Containers window's
*Set up the engine…* ([SESSION-CONTAINERS-WINDOW.md](SESSION-CONTAINERS-WINDOW.md) §4b).

`New-OS7ServiceDataset` asked whether its dataset already existed with
`Get-ZfsDataset -Name … -ErrorAction SilentlyContinue`. `Get-ZfsDataset` THROWS for a
dataset that is not there (`Invoke-ZfsNative`; the measured shape is in the Zfs
fixtures `err.*`). Typed over ssh, `Install-OS7ContainerHost` worked — the same day,
on bench `ctgui`. Run by the window's root helper it died on that very line:
*"cannot open 'rpool/DATA/lib/docker': dataset does not exist"*.

**The difference was a `try` two frames up.** `-ErrorAction SilentlyContinue` sets
the preference inside the call, and a `throw` under that preference is suppressed —
unless a `try`/`catch` exists further up the call stack, in which case the `throw`
goes straight to it. The helper wraps every verb in `try`/`catch` (it must: a refusal
is one sentence on stderr). So the same cmdlet behaves differently depending on
whether its CALLER is careful, and the careful caller is the one that breaks.

A reproduction wrapped in `try` threw both with and without
`$ErrorActionPreference = 'Stop'` — which is the trap again, in the measurement.

**Fixed where the engine setup reaches it**: `Get-OS7ExistingZfsDataset`
(OS7.Automation.ps1) asks inside its OWN `try`, turns ZFS's own sentence
*"dataset does not exist"* into an empty answer, and rethrows everything else.
`New-OS7ServiceDataset` and `Get-OS7ServiceDataset` use it.

**Not fixed, same shape, named here so nobody has to find them again:**
`OS7.Storage.ps1:586`, `OS7.Update.ps1:1364` and `OS7.Update.ps1:2171` — each a
`Get-ZfsDataset … -ErrorAction SilentlyContinue` over a dataset that exists on every
machine installed since its layout landed, so the throw has not been seen. The two
in `OS7.Update.ps1` are under `run-s5.py`'s gate, which is the place to change them.

**The rule:** never use `-ErrorAction` to ask whether something exists. Ask in your
own `try`, and decide on the failure's own words.

## #193 — `Get-OS7Release` fetches the index without the credential apt has, so no installed machine can read the published repository

**Found** 2026-10-31 on bench `u264`, the first update ever attempted against the
PUBLISHED repository ([SESSION-PREVIEW-267.md](SESSION-PREVIEW-267.md) §9).

`Set-OS7UpdateChannel -Channel preview` on a fresh 1.0.0.264 worked: it wrote the
source, and its read-back (a real `apt-get update`) fetched, because apt reads the
read-only account from `/etc/apt/auth.conf.d/os7.conf`. The very next command,
`Get-OS7Release`, said *"no release index for channel 'preview'"*.
`Copy-OS7RepoFile` fetches `index/`, its `.asc` and `releases/` with a bare
`curl -fsSL`, and curl does not read apt's auth.conf. Asked on the machine:
anonymous **401**, `curl --netrc-file /etc/apt/auth.conf.d/os7.conf` **200**.

So the credential was built for apt and never reached the update train's own
transport. Every machine installed from 1.0.0.175, .203, .264 and .267 refuses the
published repository at its first step. `Update-OS7`, the Software Update window and
`os7-update-check` all ask `Get-OS7Release` first. The 1.0.0.267 module, once installed,
said the same sentence at the same line.

**Why nothing caught it:** `run-s5.py` serves its repository over plain HTTP with no
authentication, `check-update-logic.py` tests the credential against a fake apt and
`Get-OS7Release` only against `file://` trees, and `check-os7-repo.py` installs with
apt. The two halves were each tested against a server that answered them.

**And the updater that runs is the installed one.** A fix in the next release does
not reach a machine through `Update-OS7`, because the machine's own `Update-OS7` is
the one that cannot read the index.

**Fixed in the tree (1.0.0.268), and run against the real repository.**
`Copy-OS7RepoFile` hands curl apt's own file with `--netrc-file` when the process can
open it, asks curl for the status code instead of using `--fail`, and THROWS on 401
or 403 with one sentence for each case: no credential (*-Credential*), a refused one
(named by its account, never its password, *"may have been rotated"*), and one the
process cannot read (*"only root can read"*, with the `sudo pwsh -c` form). On `u264`,
with the fixed file installed into the 264 module, `Get-OS7Release` as root listed
the published releases and `Update-OS7` took 264 to 267 with nothing patched in memory.
As `os7admin` the same call refused with the root sentence. `check-update-logic.py`
now runs a server that refuses anonymous requests, with the credential file in the
shape the medium ships, and plants the old line in a copy to prove the check fires.

**The window, decided and built the same day.** The Software Update window runs
`Get-OS7Release` as the desktop user and the credential stays `0600 root`. So every
`Get-OS7Release` run AS ROOT against the machine's own source writes what it listed —
or the sentence it failed with — to `/run/os7/releases.json` (0644, in a 0755 directory
only root can create). An unprivileged call starts `os7-release-list.service`, which
runs `Get-OS7Release` as root and nothing else, and reads the result. It refuses a
list written before it asked, one naming another source, channel or release, and one
in a file or directory anyone else could write. A polkit rule
(`49-os7-release-list.rules`, in `os7-release`) lets an active local session start
that one unit without a password; over ssh the default policy refuses and the caller
gets the root sentence with systemd's reason. `/run` and not `/var`: a copy in `/var`
would be cloned into the next boot environment and name the release just installed as
applicable. The window itself did not change.

On `u267gui`, a GUI machine installed from the published 1.0.0.267 medium with the
fixed module and the three files: the window, opened from the start menu after a
sign-in at the greeter, listed all eight published releases with no prompt. The
journal shows the unit run as root, every fetch with `--netrc-file`, in 2.7 s. Over
ssh, the same cmdlet as `os7admin` was refused by polkit (*"interactive authentication
has not been enabled by the calling program"*). The first `check-update-logic.py` run
of this path caught one more defect before any machine did: `Start-SystemdUnit` does
not resolve inside the module until `Import-OS7SystemdLayer` has run.

**And a date the window had always got wrong.** `Released` was `[string]` over the
`[datetime]` ConvertFrom-Json makes, so "2026-09-03T07:53:54Z" arrived as "09/03/2026
07:53:54", and the German bench showed 1.0.0.175 as released 2026-03-09. The window's
self-test had named the limit and called the fix in `Get-OS7Release` owed.
`Format-OS7Timestamp` sends ISO 8601 in UTC. After that, the same window showed
2026-09-03.

**Still open:** no machine in the field can take the fix through its own `Update-OS7`.

## #194 — `os7-release` is `Architecture: all` and carries one architecture's `release.json`, so every amd64 machine that updates becomes "arm64"

**Found** 2026-10-31 on bench `u264`, after the update to 1.0.0.267 had succeeded
(with #193 bypassed in memory, SESSION-PREVIEW-267 §9).

`Get-OS7Version` on the amd64 machine: `Architecture : arm64`, `Built` the arm64
entry's timestamp. `/usr/lib/os7/release.json` is shipped by `os7-release`, which is
`Architecture: all` and is generated from `OS7_ARCH` (its descriptor, and the apt
source's `Architectures:`). The repository is cut once per architecture into one
pool. Both cuts produce `os7-release_<v>_all.deb`, the same file name, and the second
cut's file replaces the first's. **All four published `os7-release` packages, 175 to
267, carry the arm64 descriptor.**

The descriptor is not decoration. `Get-OS7Release` takes the machine's architecture
from it (`$here.Architecture`), so after the update the amd64 machine judged the amd64
entries `ForeignArchitecture: True` and the arm64 ones its own. The next update would
have been chosen by the wrong row. The apt source was saved by `--force-confold`,
because `Set-OS7UpdateChannel` had already edited it. The package set came through
unharmed: identical to a fresh 1.0.0.267 amd64 install, 1 526 packages, no version
apart.

**Why nothing caught it:** `run-s5.py` builds a one-architecture repository, and
RELEASE-PROCESS §7.3 fixed three single-architecture assumptions on 2026-09-01 —
this is a fourth, in the pool rather than the index. No step compares an `_all.deb` a
cut is about to write with the one already in the pool under that name.

**Fixed in the tree (1.0.0.268), three ways.** `os7-release` is one package per
architecture; apt takes `all` → `amd64` of one package name as an ordinary upgrade
(measured in a clean `ubuntu:26.04`: *"1 upgraded … Unpacking demo-release
(1.0.0.268) over (1.0.0.267)"*, then `amd64`). `build-os7-repo.sh` compares an arch:all
file with the pool's copy of that name — every path, mode, link target and file
hash, and `DEBIAN/` — keeps the pool's copy when they are the same package and
REFUSES the cut when they are not. And `Get-OS7Release` takes the machine's
architecture from `dpkg --print-architecture` (`Get-OS7MachineArchitecture`), so a
machine already carrying the wrong descriptor judges correctly. Seen on `u264`, on
1.0.0.267 with the published arm64 descriptor installed and the fixed module: the
amd64 entry `ForeignArchitecture: False`, the arm64 one `True` — the reverse of what
the shipped module said on the same machine.
`check-os7-repo.py` and `check-update-logic.py` hold all three, each proven to fire.
And the guard does not stand in a release's way: the full cut of both architectures
(`make repo-amd64`, then `make repo-arm64` under emulation, into a scratch tree)
found all eight arch:all packages identical and kept them, and each index serves its
own `os7-release`, whose descriptor names its own architecture.

## #195 — `50-tpm2-reseal` waits forever for a passphrase when the seal does not open, and every migration after it waits with it

**Found** 2026-10-31 on bench `u264`, first boot of 1.0.0.267 after the update.

The migration header promises that, with the seal stale and no secret reachable, it
*"says so, names the one command an operator runs, and exits 0"*. It never gets
there. `systemd-cryptenroll --wipe-slot=tpm2 --tpm2-pcrs=7` with no unlock key asks
through systemd's password agents: *"Please enter current passphrase for disk"*,
`NotAfter` unset, and `os7-migrations-firstboot` has `TimeoutStartUSec=infinity`. The
unit stayed `activating`, and 60 to 80 did not run. Answered with the disk passphrase
(the bench's test value) through `systemd-reply-password`, the re-seal worked — *"re-sealed,
and the new seal opens"*, `--token-only` exit 0 — the other six migrations ran, and the
NEXT boot unlocked from the TPM with nothing typed.

The trigger here was the bench: `os7lab.py up` attaches devices the install did not
have, and PCRs 0–7 measure the platform. But a seal that does not open is exactly the
case the migration exists for, a shim or dbx update (UL1), and on that day every
machine in a fleet would hold its firstboot migrations behind a prompt nobody sees.
The exit-0 branch was measured only in a container with no TPM, where the script
leaves at *"no TPM on this machine"*.

**Fixed in the tree (1.0.0.268).** The enrolment runs under `timeout`, 120 s by
default, with stdin closed. A person at the console still has the prompt and can
repair the seal; after the bound the script says *"nobody typed the passphrase
within …"*, names the command, exits 0, and the migrations go on. With the real
`systemd-cryptenroll` on `u264`, on a seal that did not open: 15 s bound,
unanswered — exit 0 after 15 s, no process and no password request left behind;
90 s bound, answered — *"re-sealed, and the new seal opens"*, `--token-only` exit 0.
`installer/testing/check-reseal-migration.py` runs the shipped file against fakes in
seven cases and requires the planted copy without the bound to hang until its outer
limit.

## #196 — live-build installs a `config/archives/` source for the chroot and, in OS/7's configuration, never takes it out again

**Found** 2026-10-31, reading live-build before the first archive exception
(the kernel from `resolute-proposed`, CVE-2026-98432) was built.

`config/archives/<name>.list.chroot` and `<name>.pref.chroot` are live-build's way
to add a source for the chroot stage alone: `lb_chroot_archives chroot install`
copies them to `/etc/apt/sources.list.d/<name>.list` and
`/etc/apt/preferences.d/<name>.pref`, and the `remove` stage is meant to take them
out before the image is packed. In live-build 3.0~a57-1ubuntu54 that stage starts
with an early exit:

    if [ "${LB_PARENT_MIRROR_CHROOT}" = "${LB_PARENT_MIRROR_BINARY}" ] && \
       [ "${LB_PARENT_MIRROR_CHROOT_SECURITY}" = "${LB_PARENT_MIRROR_BINARY_SECURITY}" ] && \
       [ ! -d chroot/root/packages ]
    then ... Restore_packaged_apt_preferences; exit 0

`auto/config` sets every mirror to the one pinned snapshot, and `packages.chroot`
is forbidden (#71), so all three conditions hold on every OS/7 build and the exit
is always taken — before the code that removes `config/archives` sources and
preferences. A chroot-only source would ship on every machine. And
`check-image.py`'s pin check read `sources.list` and `*.sources`, never `*.list`,
which is the name live-build gives such a file, and a snapshot URL passes its
"every source is pinned" test anyway. Two blind spots, lined up.

**Handled, not changed.** Hook 0005 removes the exception's source, preference
and index files itself, after checking what arrived, and fails if apt's
configuration still names the suite. `check-image.py` reads every file in
`sources.list.d` and `preferences.d` and the index directory, and fails on any of
them naming the exception; `--self-test` plants each leftover and requires it
red. The rule for the next person: **a live-build stage that "removes" something
may not run at all; ask the image.**

Measured on the first build that carried an exception (a dirty probe,
`OS7-1.0.0.271-amd64.iso`): hook 0005 found all five kernel packages at
`7.0.0-43.43` with the pinned hashes, of the 1 553 versions the suite offered none
other installed, `/boot` held `vmlinuz-7.0.0-43-generic` alone, and the suite was
removed. `check-image.py amd64` on that medium: the six exception checks green,
and the kernel the medium boots signed by Canonical.


---

## #197 — the build container's toolchain is cached and unpinned, and a NuGet advisory found it two months old

**Found 2026-11-09** by `check-os7-repo.py`, on the tree that became 1.0.0.275,
before any medium was built. It builds every OS/7 package and stopped at the
installer:

    os7-setup.csproj : error NU1903: Warning As Error: Package
    'Microsoft.DotNet.ILCompiler' 10.0.11 has a known high severity
    vulnerability, https://github.com/advisories/GHSA-p3jp-9v83-76w9

GHSA-p3jp-9v83-76w9 is CVE-2026-111497, an out-of-bounds write in .NET's Brotli
decoder, fixed in 10.0.14. GitHub published it on 2026-11-03, three days after
1.0.0.272 was built with the same toolchain, which is why that build passed.

**Where 10.0.11 came from.** `os7-setup` is NativeAOT: the runtime is compiled
INTO the binary, from the ILCompiler package whose version follows the SDK. The
SDK is `dotnet-sdk-10.0` from the Ubuntu archive, installed by the Dockerfile
from `archive.ubuntu.com` — live, not the pinned snapshot. And `make
image-<arch>` is a plain `docker build`, so the `apt-get install` layer is a
CACHE HIT on every run. The `os7-build` images were two months old: SDK
10.0.111, runtime 10.0.11, for every release since they were built. Nothing
the release pins says which .NET is inside `os7-setup`, and nothing checked.

What the advisory does NOT reach, asked rather than assumed: PowerShell carries
its own runtime and is pinned (7.6.9 reports .NET 10.0.14), and the three GUI
applications are framework-dependent on the IMAGE's `dotnet-runtime-10.0`,
which the archive snapshot decides (10.0.14 at 20261109T000000Z).

**Fixed by rebuilding both containers with `--no-cache`**, the old images kept as
`os7-build:<arch>-pre-20261109`. 62 of the amd64 container's 257 packages moved,
among them `dotnet-sdk-10.0` 10.0.111 → 10.0.114 (runtime 10.0.14),
`libfreetype6` 2.14.2+dfsg-1ubuntu0.1 → ubuntu0.2, `systemd`, `libc6` and
`gnupg`; `live-build`, `debootstrap`, `xorriso` and `squashfs-tools` did not
move. `libfreetype` is the one that could have changed the product's pixels
(the pin's console-font section says why), so both console fonts were rebuilt
in the new container before anything else: both PSFs `sha256 ok` against the
pin, bit for bit.

**What is not fixed: the container is still unpinned.** It is the third place a
release takes bytes from somewhere `os7-release.conf` does not reach, beside
Microsoft's unpinned packages (#144) and the libfreetype that the font pins
exist to fence. The release process now says to rebuild the containers without
the cache for a release (RELEASE-PROCESS §3, steps 1–2), and
`check-os7-repo.py` — which runs NuGet's audit as part of building the packages
— is the check that notices when that was forgotten.

*The general form:* **a cache is a pin nobody wrote down.** The Dockerfile says
"the newest SDK", the layer cache said "the one from September", and the second
is what every build got.

---

## #198 — a release's boot-menu configuration reaches an UPDATED machine's menu one release late, because activation builds the new menu in the old environment

**Found 2026-11-09** on bench `p272`, rehearsing the field update 1.0.0.272 →
1.0.0.275 against the cut repository before publication. 275 ships
`/etc/default/grub.d/50-os7-boot-menu.cfg` (a 5-second wait, no memory tests)
and `/etc/grub.d/06_os7_theme` (monochrome) in `os7-console`. After the update
and the reboot both files were installed and `dpkg -S` named `os7-console` for
them — and the menu GRUB had just read held `set timeout=30` twice, Debian's
`cyan/blue` and eight memory-test entries: 272's menu, byte for byte in what
mattered.

**Why.** `Update-OS7` activates through `Set-OS7BootEnvironment`, whose steps 1
and 4 are: run update-grub so *the running environment's* menu lists every
environment, then copy that menu into the target's boot dataset. The running
environment at activation is the PREVIOUS release, and update-grub reads ITS
`/etc/default/grub*` and `/etc/grub.d`. `grub.cfg`'s mtime said so: written at
the activation, before the reboot, and not since. Asked the other way round,
`Set-OS7BootEnvironment` for the now-running 275 environment produced the right
menu at once.

This is #181's shape from the other side: there, OS/7's menu froze the kernel
command line at a machine's first activation; here, activation is correct about
the kernel line and late about everything else the release changes in GRUB's
configuration. A fresh install is never affected — Setup runs update-grub in
the new system.

**Fixed for this configuration** by firstboot migration `81-boot-menu`, which
asks the menu GRUB reads three questions against the running environment's
configuration (the recordfail wait, the memory tests, the colours), rebuilds
through `Set-OS7BootEnvironment` — as `80-boot-splash` does — only when one
disagrees, and asks again afterwards. `check-boot-menu-migration.py` runs the
shipped file against a fake update-grub that decides as grub-mkconfig does:
eight cases, and with the state question removed from a copy the updated
machine keeps its old menu.

**And the first version of that migration failed on the machine while its check
was green** (1.0.0.276, the rehearsal 272 → 276 on the same bench): it found
all three stale, rebuilt a CORRECT menu — no 30-second wait, monochrome, no
memory-test entry — and then failed its own read-back at every boot, with
`os7-migrations-firstboot.service` red. It asked for the WORD `memtest86+`, and
grub-mkconfig writes `### BEGIN /etc/grub.d/20_memtest86+ ###` into every menu
whether that script emits an entry or not. The check's fake generator wrote no
section markers, so it could not see it. Now the migration counts entries
(`menuentry … --class memtest`), the fake writes grub-mkconfig's markers, and a
second plant restores the word — red. The old file against a menu holding only
the marker: exit 1; the new one: exit 0; and the new one on the bench's real
menu: "nothing to do". *A fake that imitates a generator imitates its
bookkeeping too, or it tests a cleaner file than the one on the machine.*

**Not fixed in general.** Any later release that changes `/etc/default/grub*`
or `/etc/grub.d` meets the same delay unless it brings a migration of its own.
Building the target's menu from the TARGET's configuration would be the
general answer, and it reaches into the one function whose order exists to
keep a machine bootable; it is not done here.

*The general form:* **the process that writes a file is not always the release
that ships its inputs.** The configuration arrived with 275; the menu was
written by 272.

## #199 — hook 0075's MOTD keep-list disabled the next OS/7 banner script

**Found 2026-11-09** by `check-image.py amd64` on `OS7-1.0.0.275-amd64.iso`:
`41-os7-update`, the staged-release line `os7-release` ships, was `0644` in the
image. On bench `p272`, which updated to the same release, it was `0755`.

Hook 0075 keeps nothing at login that OS/7 did not put there — a keep-list,
deliberately (IL10) — and the list was two literal names, `00-os7-header` and
`40-os7-storage`. Everything else loses its execute bit, so the third OS/7
script was disabled by the hook that exists to keep OS/7's scripts; and
`run-parts` skips a file it cannot execute without a word. A machine that
updates never runs the hook, which is why the bench was right and the medium
wrong.

**Fixed:** the hook keeps every `NN-os7-*` file by name and gives each the same
rules (executable, no `zfs`/`zpool` call); it still requires the three it knows
to exist and to be executable afterwards. `check-image.py`'s allowed set names
the third. Dry-run against a directory of Ubuntu's drop-ins and OS/7's three:
OS/7's stay `0755`, Ubuntu's lose the bit, `98-reboot-required` stays.

*The general form:* **a keep-list is a list somebody has to remember to extend**
— check-image.py's comment had already said its own set "would have to be
edited again for a third", and the hook's twin of it was the one that was not.

---

## #200 — `Get-OS7Version -CheckDrift` compared nothing on any packaged machine, twice over, and `Update-OS7`'s drift refusal could never fire

**Found 2026-11-09** on a fresh 1.0.0.277 (bench `ts`) while measuring what a
vendor package does to the update train ([SESSION-TAILSCALE.md](SESSION-TAILSCALE.md)
§11, [VENDOR-APPS-PLAN.md](VENDOR-APPS-PLAN.md) VA8).

`(Get-OS7Version -CheckDrift).Drift` answered **`Unknown`** — *"the release
manifest records no packages_manifest hash"*. It read the hash from
`/usr/lib/os7/release.json`; since C7 split the declared release facts
(`release.json`, the package's) from the measured ones (`image.json`, hook
0075's), the hash had lived in `image.json`. Every machine installed from a
packaged medium answered Unknown, and Unknown is not a refusal.

**Under that, a second defect.** Handed the right hash by hand,
`Get-OS7PackageDrift` THREW: without `-Installed`, `@($Installed)` of an unbound
`[string[]]` is `@($null)` — an array of ONE element — so the "ask dpkg" branch
was skipped and `[Array]::Sort` got `$null`. `check-version-rule.py` always
passes `-Installed`, so the branch a machine takes was the one no check ran.
And `Update-OS7` called the check inside `try { } catch { }`, which turned the
exception into "no drift".

**And under that, a design gap:** with both repaired, a fresh 277 is `Drifted` by
five packages — `casper`, `cifs-utils`, `finalrd`, `localechooser-data`,
`user-setup` — which Setup removes from every install after the image was
measured. A drift refusal that worked would have refused every update.

**Fixed (VA8):** the hash is read from `release.json` and then from `image.json`;
the list is `@($Installed | Where-Object { $_ })`; drift is measured against
`/var/lib/os7/packages.baseline`, which OS/7 writes whenever it changes the
package set (first boot, `Update-OS7` in the environment it builds, a vendor
update, a role's install), and every difference is classed Intended, Image or
Unexplained. `Update-OS7` refuses only on Unexplained against a baseline, and
says so when the drift could not be checked. `check-package-source-logic.py`
S11/S12 hold it, and a planted `@($Installed)` turns S12 red.

*The general form:* **a refusal inside `catch { }` is a comment.** The code read
as a gate for months; the one input that could have opened it never arrived.

---

## #201 — `sudo -S` swallows the rest of standard input

**Found 2026-11-09** handing a test auth key to a bench's secret store over SSH
([SESSION-TAILSCALE.md](SESSION-TAILSCALE.md) §2). With the password on the first
line of stdin and the key on the second, `sudo -S -p '' pwsh …` ran pwsh with
**nothing** on stdin: neither `[Console]::In.ReadLine()` nor bash's `read` (the
control) saw the second line, while the same script without sudo read it. Where
the rest goes was not separated; that it does not arrive was measured three ways.

**The way through:** bash reads the password line itself, `sudo -S -v <<< "$pw"`
validates the timestamp, and `sudo -n <command>` then inherits a stdin whose next
line is the data. **Only with the here-string**: `printf … | sudo -S -v` runs sudo
in a pipeline subshell, a different parent from the `sudo -n` after it, and the
second answered *"interactive authentication is required"*.

*The general form:* **a program that reads a secret from stdin may own all of
stdin.** os7lab's `--sudo` sends the password and nothing else, which is why it
never met this.

---

## #202 — a self-test whose checks sit in `try { } finally { }` says PASS after it stopped

**Found 2026-11-10** on the first run of `Test-TailscaleModule`
([SESSION-TAILSCALE-ROLE.md](SESSION-TAILSCALE-ROLE.md) §5). Three checks ran, a
strict-mode `PropertyNotFoundException` was printed, and then:

    Tailscale self-test: 3 passed, 0 failed
    Tailscale self-test: PASS

and pwsh exited 0. A STATEMENT-terminating error inside `try` with no `catch`
abandons the rest of the block, runs `finally` — and execution then CONTINUES
after the `try` statement, measured in a ten-line control. The verdict below it
counts the checks that ran and calls them the whole test. The image check reads
that verdict, so a module whose parser died on its second fixture would ship
green.

**Fixed** in `Test-TailscaleModule` and `Test-AptModule`: a `catch` that records
"the self-test stopped before its end: <message>" as a failure. Proven by
planting the defect it was found with on a copy: red, exit 1. **Still open
elsewhere**, counted by asking the parser for every `Test-*` function whose
top-level `try` holds more than three `Check` calls: `Test-HardwareModule` (52
checks) and `Test-OS7Update` (31) have no `catch`. Docker, Systemd and Time do.

*The general form:* **a verdict is only as good as the count behind it.** A test
that can stop early and still print its verdict needs to know how many checks it
meant to make.

## #203 — `-Confirm:$false` does not cross a module boundary

**Found 2026-11-12** the first time `Install-OS7Tailscale -Adopt -Confirm:$false` ran on a
machine (`run-tailscale.py`, [SESSION-TAILSCALE-ROLE.md](SESSION-TAILSCALE-ROLE.md) §8). It
died at its first step:

    Exception calling "ShouldProcess" with "2" argument(s): "PowerShell is in
    NonInteractive mode. Read and Prompt functionality is not available."

The step was `Stop-SystemdUnit -Name tailscaled.service`, which is `ConfirmImpact = 'High'`
in the Systemd module. A caller's `-Confirm:$false` sets `$ConfirmPreference` in the
CALLER's scope, and a function of ANOTHER module resolves preference variables through its
own module's session state — so the callee saw the global `High`, matched its own impact,
and prompted. Under `-NonInteractive`, which is every unit, job and harness on an OS/7
machine, a prompt is an exception. Within one module the preference does reach the callee,
which is why the same shape inside `OS7` never failed.

`check-tailscale-logic.py` was green: it stubs the systemd verbs in the module's scope, so
the prompt they raise could not happen there. Every other caller of `Stop-`/`Restart-
SystemdUnit` in `powershell/OS7` already passed `-Confirm:$false`; the new file was the one
that did not.

**Fixed** in `OS7.Tailscale.ps1` (all five systemd calls), and **held**: `check-ps-traps.py`
has a seventh rule, asked of the parser — a call to a function the tree defines with
`ConfirmImpact = 'High'`, from a file in a different module, with no `-Confirm` and no splat.
At 0 on the fixed tree; with the defect planted back on a copy (`OS7_SCAN_ROOT`) it names
`OS7.Tailscale.ps1:559  Stop-SystemdUnit (Systemd)` and exits 1.

*The general form:* **a stub removes the behaviour it stands in for, including the parts
nobody thought of as behaviour.** A prompt is a side effect of the callee's declaration, not
of anything it does.

## #204 — a daemon that was running when a CA was added keeps distrusting it

**Found 2026-11-12** on the first run of `run-tailscale.py`
([SESSION-TAILSCALE-ROLE.md](SESSION-TAILSCALE-ROLE.md) §11). The lab makes a new CA on every run
and the bench preparation puts it into the guest's system store with `update-ca-certificates`.
In the same second, on the same machine:

    curl https://headscale.os7.test:8443/health        -> 200
    tailscaled: fetch control key: ... x509: certificate signed by unknown authority

and `tailscale up` timed out waiting for `Running`. Go reads the system's roots once, at the
first TLS handshake, and keeps them for the life of the process; `tailscaled` had been running
since boot, when the store held the previous run's CA. `curl` is a new process every time, so it
was the wrong witness for the daemon's trust. Restarting the daemon after
`update-ca-certificates` fixed it.

The mechanism is Go's — its system pool is loaded once per process — so the other Go daemons on
an OS/7 machine (`azcmagent`, `dockerd`, `containerd`) can be expected to treat a private CA added
while they run the same way, until their next start. Expected, not measured.

*The general form:* **ask the process that has to trust it, not a fresh one.** A check run in a
new process measures the store; the daemon measures what it read when it started.

## #205 — ConvertFrom-Json makes OS/7's own UTC timestamps read an hour early

**Found 2026-11-12** taking the manual's pictures for chapter 13 on release 1.0.0.283
([SESSION-TAILSCALE-ROLE.md](SESSION-TAILSCALE-ROLE.md) §13). On a machine in Europe/Berlin,
culture de-DE:

    Get-OS7PackageSource      VerifiedAt : 09.11.2026 20:33:30
                              Registered : 11/09/2026 20:33:11
    Get-OS7Secret             Created    : 12.11.2026 17:57:17     (18:57 by the machine's clock)

OS/7 writes its timestamps as ISO 8601 in UTC (`2026-11-09T20:33:11Z`). PowerShell 7's
`ConvertFrom-Json` does not hand that string back: it parses anything ISO-shaped into a
`[datetime]` of Kind `Utc`, and PowerShell prints such a value with no zone, in the current
culture — so `20:33:30` stood beside `Get-Date` and the journal, which said 21:33:30. The reader
of the source record had written `[string]$doc.registered`, expecting the string back; a
`[string]` cast of a `[datetime]` is the **invariant** culture's, so one object printed two date
formats a line apart, one of them a string.

No check asked. And one asking in a container would have been answered wrongly by the
container: its zone is UTC, where `Utc` and `Local` print alike.

**Fixed** for the fields the manual shows. `ConvertTo-OS7LocalTime` (private, `OS7.psm1`) turns
either form into local time, and `Get-OS7PackageSource` (`Registered`, `VerifiedAt`, and the
*has not verified since* sentence) and `Get-OS7Secret` (`Created`, `LastDelivered`) read through
it. **Held** by `check-package-source-logic.py` S14 and three probes in
`check-automation-logic.py`, asserted as Kind and instant so the container's zone does not
decide; with the defect planted back, each goes red.

**Not fixed, the same shape:** `Get-OS7JobRecord`'s `Time`, `Get-OS7Job`'s `Started` and
`Get-OS7Lock`'s `Since` pass the `[datetime]` `ConvertFrom-Json` made through
`[datetime]::Parse(…, AdjustToUniversal)`, which turns it into an invariant string and back:
UTC values of Kind `Unspecified`, and the job journal's milliseconds dropped on the way. As
instants they are right, and they are compared with UTC; printed, they read an hour early.
**Beside it, and a different defect:** nothing writes a secret's `lastDelivered` after
`New-OS7Secret` sets it to null, so `Get-OS7Secret`'s `LastDelivered` is empty for every secret,
delivered or not.

*The general form:* **a round trip through JSON is not a round trip in PowerShell.** What
`ConvertTo-Json` wrote as text, `ConvertFrom-Json` hands back as a type — and the type prints
in a way the text did not.


## #206 — GNOME Shell: an extension's stylesheet beats the theme's, whatever the selectors

**Found 2026-12-01 on a machine**, while every check here was green. The Leonardo theme's
`gnome-shell.css` coloured the bottom bar, the menus and the workspace switcher, and the
taskbar's **buttons** stayed light grey (`#c7c7c7`, measured) on a dark bar. The window-list
extension ships its own `stylesheet-light.css` — the Classic session picks the light one —
and it paints `.window-button.focused > StWidget` with `st-darken(#eee, 15%)`.

Specificity did not help. `#panel.bottom-panel .window-button.focused > StWidget` in the
theme lost; so did `!important`. An extension's `stylesheet.css` is loaded as a **custom**
stylesheet, and the Shell applies custom stylesheets over the theme's for every property they
set. What wins is another custom stylesheet loaded later: `os7-shell@os7` is last in
`enabled-extensions`, and the same rules in its `stylesheet.css` turned the focused button
`#1e3a66` on the next frame (measured, after toggling the extensions in that order).

**Fixed** by moving the taskbar's colours into `os7-shell@os7/stylesheet.css`; the theme's
`gnome-shell.css` says where they went. `check-gui-tokens.py` holds both files' literals to
Leonardo's tokens. **Seen at a fresh login the same day**, on a machine installed from
`OS7-1.0.0.281-amd64.iso`: the focused button read `#1e3a66` with nothing toggled by hand.

*The general form:* **in the Shell, where a rule comes from outranks how specific it is.** A
theme cannot restyle what an extension styles; only another extension can.

## #207 — Fluent writes white on every accent fill, and Leonardo's dark accent is light

**Found 2026-12-01 on a machine.** In dark mode the Containers window's one accent button,
"Set up the engine…", was white text on Leonardo's dark accent `far` (`#7fb2f0`): **2.20 : 1**.
Leonardo's `onAccent` for that ground is `depth`, 7.89 : 1. Every token pairing passed
`leonardo.py`'s contrast table; the mapping onto Fluent did not.

Avalonia's Fluent theme draws whatever stands on an accent fill — the accent button's label, a
checked box's tick, a switch's knob — in the palette colour `ChromeWhite`, which is white in
both variants because Fluent's own dark accents are dark. **Fixed** by generating
`ChromeWhite = onAccent` into `FluentPalette.axaml`; measured afterwards on the same button:
text `#0a1a33`.

Two siblings found the same hour, same shape — a Fluent default that is no Leonardo colour,
invisible to every token check because the token was never asked: an empty `ListBox` drew
Fluent's `#f2f2f2` (`ChromeMediumLow`), and a selected row Fluent's accent at reduced opacity
instead of Leonardo's selection (`SystemControlHighlightListAccent{Low,Medium,High}Brush`).
Both are generated now.

*The general form:* **a palette that passes contrast proves nothing about the pairs a toolkit
actually draws.** Ask the toolkit which colour it puts on which.
