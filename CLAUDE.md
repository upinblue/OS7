# Working on OS/7

OS/7 is a Microsoft-admin-friendly Linux built on Ubuntu 26.04 LTS: PowerShell as
the interactive shell, Entra ID / Intune / Azure Arc as the management path, ZFS
root with rollback-safe updates, and an OS/7-authored text-mode installer styled
after MS-DOS 6.22 Setup and the Windows 2000 text phase.

Everything runs **locally**. No cloud, no paid services. Builds are Docker; VMs
are QEMU.

**Two hosts, and which one you are on decides what you can do.** This line used
to read "locally on an Apple Silicon Mac", and it stopped being the whole truth
on 2026-08-25:

| host | builds | tests |
|---|---|---|
| **Apple Silicon Mac** | `make build-arm64`, native, ~5 min. amd64 **cannot** be built here (#12/#23) | every `run-*.py` harness, on the arm64 branch of `installer/testing/vmarch.py` — `qemu-system-aarch64 -machine virt,accel=hvf` as a HOST process, byte-identical to the pre-port construction (`check-vm-arch.py` holds it) |
| **x64 Windows + Docker Desktop** | `make build-amd64` — through WSL's make; native, ~20 min ([SESSION-AMD64-ON-WINDOWS.md](docs/SESSION-AMD64-ON-WINDOWS.md)). **And `make build-arm64`, which works here too since 2026-09-09** — emulated, ~1.5 h, after `docker run --privileged --rm tonistiigi/binfmt --install arm64`; `check-image.py arm64` passes on the result. **That registration does NOT survive a Docker Desktop restart** — binfmt_misc lives in the Docker VM's kernel and the VM is recreated, so anything arm64 then dies in zero seconds with `exec /usr/bin/bash: exec format error`, which is the kernel and not the ISO (#140). `docker run --platform linux/arm64 ubuntu:26.04 uname -m` answers in a second. #12/#23 has NO mirror image (#140), so the arm64 MEDIUM no longer needs a Mac — only every arm64 BOOT does | `check-image.py`, `check-os7-repo.py`, the container checks — **and `run-s5.py` since 2026-08-28**: vmarch.py's amd64 branch runs `qemu-system-x86_64 -machine q35,accel=kvm` with OVMF INSIDE the `os7-vm:amd64` container, serial over the docker client's stdio ([SESSION-VM-HARNESS-PORT.md](docs/SESSION-VM-HARNESS-PORT.md)). **`run-phase3.py install` and `walk` since 2026-09-07** — both PASS, and screen 9D drew for the first time; its `boot` phase **cannot** run here, because an installed amd64 machine has no `console=` and the phase watches the serial line (#132, [SESSION-PHASE3-ON-AMD64.md](docs/SESSION-PHASE3-ON-AMD64.md)). **And `run-secureboot.py all` since 2026-09-08** — 32 ok: `VmArch(secure_boot=True)` swaps in the enforcing firmware and the Microsoft-keyed variable store, which is the whole of what Secure Boot testing needs here, and the harness gives the machine a serial console the way run-s5 does ([SESSION-SECUREBOOT-MEDIUM.md](docs/SESSION-SECUREBOOT-MEDIUM.md) §9). The remaining harnesses are ported and UNRUN on this host |

**The x86_64 port exists since 2026-08-28 and `run-s5.py all` has passed on
it IN FULL** — install, boot (which measured #69 for the first time, see
#100), the cycle, `Update-OS7` against a served repository (N → N+1,
firstboot migrations, rollback by recorded ancestry) and the unattended
timer's exit-code contract, on this box, on a fully packaged ISO
(docs/SESSION-UPDATE-DELIVERY.md). `installer/testing/vmarch.py` is the ONE place machine,
accelerator, firmware and execution vehicle come from; `check-vm-arch.py`
rebuilds the pre-port arm64 command lines from commit 8700095's literals and
requires the refactored harnesses to emit exactly those bytes, so the Mac's
branch cannot drift unnoticed while nobody is on a Mac. The KVM facts that
made it possible, re-measured 2026-08-28: WSL2 has nested virtualisation on,
`/dev/kvm` exists, `docker run --device /dev/kvm` passes it through
(`query-kvm → {"enabled": true}`), no elevation, no Hyper-V by hand. Beware
#102 — Git Bash mangles `--device /dev/kvm` into a Windows path; PowerShell
and subprocess do not.

So "not yet verified on a machine" still means different things on the two
hosts — arm64 boots happen only on the Mac — and a session that cannot run a
harness should say so rather than leave the next reader to assume it was run.
There **is** a GitHub Actions workflow (`.github/workflows/build-iso.yml`),
dispatch-only; nothing in this repository depends on it having run.

---

## Where authority lives

Do not decide something these files have already decided. Do not restate them
here either — this file points, they rule.

| Question | The file that answers it |
|---|---|
| What version this is, what archive it was built against, what is in it | [build/config/os7-release.conf](build/config/os7-release.conf) — the pin. **The only place a version number or an archive URL may live.** |
| What is locked, what is still open | [docs/DECISIONS.md](docs/DECISIONS.md) — "Locked decisions" and "Open questions". Moved out of README.md on 2026-08-25; the README is now the public front page and decides nothing |
| The installer: design, screens, decisions D1–D10, limitations L1–L22, phases | [installer/SETUP-PLAN.md](installer/SETUP-PLAN.md) — **authoritative** |
| Versioning, the update train, rollback, `/var` | [docs/RELEASE-AND-UPDATE-PLAN.md](docs/RELEASE-AND-UPDATE-PLAN.md) |
| What the product CONTAINS, how a release is delivered, decisions C1–C12 | [docs/CURATION-AND-DELIVERY-PLAN.md](docs/CURATION-AND-DELIVERY-PLAN.md) — **§9 (C10) CORRECTS three steps of the release plan's §4.2**, so read them together and let C10 win. C7a — where a release signing key lives — is open |
| What the machine calls itself and to whom, the friendly `1.x.x`, `Get-OS7Version`, decisions I1–I10 | [docs/IDENTITY-PLAN.md](docs/IDENTITY-PLAN.md) — **it supersedes the `NAME=` row of the release plan's §3.5** |
| What works today and what to do next | [docs/HANDOFF.md](docs/HANDOFF.md) — **read this first** |
| How an OPERATOR runs one of these machines | [docs/manual/](docs/manual/README.md) — the administrator manual, DE and EN. It decides nothing; it is the product described from the outside, and its examples were typed at a machine. **It carries no maturity markers by request**, so it describes the domain join and backup as usable — which HANDOFF.md does not |
| ZFS from PowerShell: the two layers, decisions Z1–Z14, the v1 surface | [docs/ZFS-POWERSHELL-PLAN.md](docs/ZFS-POWERSHELL-PLAN.md) |
| What OS/7 exposes as cmdlets, what it deliberately does not, how the layers are cut, decisions P1–P7 | [docs/POWERSHELL-SURFACE-PLAN.md](docs/POWERSHELL-SURFACE-PLAN.md) |
| Backup: what is snapshotted, where copies go, how it is verified, B1–B15 | [docs/BACKUP-PLAN.md](docs/BACKUP-PLAN.md) |
| Active Directory: the admin session, the domain join, what is deliberately absent, decisions A1–An | [docs/AD-PLAN.md](docs/AD-PLAN.md) — **authoritative**. Both stages are now proven against a real **Windows Server 2025** DC on a machine ([SESSION-AD-REAL-DC.md](docs/SESSION-AD-REAL-DC.md), [SESSION-AD-JOIN.md](docs/SESSION-AD-JOIN.md)); what is still unexercised is the INSTALLER's road to the join (screen 9D) and arm64 |
| Remote Desktop (RDP) to a machine from PowerShell: the mechanism, the two-stage authentication, where the credential and certificate live, decisions R1–R17 | [docs/REMOTE-DESKTOP-PLAN.md](docs/REMOTE-DESKTOP-PLAN.md) — **the decisions are still *Proposed*; v1 of the surface is BUILT and has run on a machine.** `Enable-`/`Test-`/`Disable-OS7RemoteDesktop` were exercised against the real daemon and a real RDP client on the GUI bench (§13a). The allow-list is built and measured safe in all four quadrants (§13b); a local account signs in over RDP to the OS/7 desktop (M-R50, after #128 withdrew a false defect); the account lockout is built too, in `common-auth` and therefore ACCOUNT-WIDE (`Set-OS7AccountLockout`, §13c). The session verbs are built over the Systemd module's `Get-/Stop-SystemdSession` (§13d); there is no `Disconnect-`, because logind has one verb and it ENDS the session |
| OS/7's own GUI applications: the toolkit, what an app may contain, the design system, decisions G1–G12 | [docs/GUI-APPS-PLAN.md](docs/GUI-APPS-PLAN.md) — **the toolkit is Avalonia and that is decided (2026-09-14); everything from G3 on is a proposal and nothing is built.** The argument is not "we already write C#" — it is that `os7-classic.css` already documents that GTK 4 cannot wear this product's face. Measured before writing: 22.1 MiB framework-dependent against 100.8 MiB self-contained, **13.3 MiB of it identical in every app** (so `os7-ui` is arithmetic, not taste), no Wayland backend in Avalonia 12.1.2 → XWayland, and AT-SPI ships ([SESSION-AVALONIA-FOOTPRINT.md](docs/SESSION-AVALONIA-FOOTPRINT.md)). **An app implements no policy** — it is a front-end over cmdlets that already have a test (P12), which is #66's shape pointed at a new surface. **The first application, Software Update, HAS RUN ON A MACHINE (2026-09-14)**: the window draws with Mutter's themed title bar, lists real releases from a signed repository, and polkit prompts by name before systemd runs `Update-OS7` as root ([SESSION-SOFTWARE-UPDATE-APP.md](docs/SESSION-SOFTWARE-UPDATE-APP.md)). What it has NEVER done is a successful update — every release the bench reaches is development-signed — and no ISO has yet carried the package. **SINCE 2026-12-01 THE DESKTOP AND THE APPS SPEAK LEONARDO** (up in blue's design language, G8b): one token file, `brand/leonardo/leonardo.tokens.json`, generated into GTK 3, GTK 4 (light and dark) and Avalonia by `build/lib/leonardo.py`; the apps run on Avalonia's Fluent theme; Inter is the system typeface; the desktop and login screen stand on Leonardo's depth. Seen on a bench in both variants, NOT yet in a built ISO ([SESSION-LEONARDO-DESKTOP.md](docs/SESSION-LEONARDO-DESKTOP.md), BUILD-NOTES #206, #207) |
| The mark: which file is the logo, what is derived from it and how, which ink on which ground, the boot splash to come, decisions BR1–BR8 | [docs/BRAND-PLAN.md](docs/BRAND-PLAN.md) — **Stage 1 is built (2026-10-29): there is ONE mark, `brand/os7-wordmark.svg`, the website's drawn wordmark moved here shape for shape, and `check-brand.py` holds every copy to it.** The image's three marks were `<text>` in DejaVu Sans Bold on blue until that day; since the same day the icon is a byte copy of the tile and the login lockup is GENERATED from the master (Stage 2, baseline 0, `check-image.py` compares both inside the ISO) — rendered through librsvg, NOT yet seen through the greeter on a machine, and no ISO built with it. **The boot splash (BR8) IS BUILT and has been seen on a 1.0.0.245 bench**: a Plymouth `script` theme in `os7-console` on both architectures, sprites rendered from the master by `build/lib/brand_raster.py` (pure Python, compared with librsvg: +0.1 % ink) and held pixel for pixel, `quiet splash` from Setup and migration 80 for existing machines. Building it found **#181** — OS/7's menu froze the kernel command line at a machine's first activation — and **#182**. On a serial console plymouthd forces `details`, so no theme draws where a harness looks ([SESSION-BRAND-FREEZE.md](docs/SESSION-BRAND-FREEZE.md) §7) |
| What the OS owes an automation workload — and what it deliberately leaves to a product above, decisions AU1–AU14 | [docs/AUTOMATION-PLAN.md](docs/AUTOMATION-PLAN.md) — **PHASE 1 IS BUILT AND HAS RUN ON A MACHINE (2026-09-14)**: secrets, the job journal, the job contract, the service dataset, locks, per-job Kerberos caches and notification, in `powershell/OS7/OS7.Automation.ps1` and `build/packages/os7-automation/` ([SESSION-AUTOMATION-PRIMITIVES.md](docs/SESSION-AUTOMATION-PRIMITIVES.md)). Its governing rule is AU1: **the OS provides primitives, a product above provides policy**, because the alternative is the engine twice in two languages with nobody at the seam (#66) — and it is decidable by grep, held at 0 by `check-automation-logic.py`. `Start-OS7Job` **widens** the templated-unit + polkit + journal pattern the Software Update window proved (O-G6) rather than replacing it. **FOUR OF ITS DECISIONS WERE WRONG AND ARE CORRECTED IN PLACE**, each with the measurement that did it: `--tpm2-pcrs=` defaults to EMPTY so `host+tpm2` does NOT inherit #69/#100 (AUL2 shrinks); systemd's host key lives at `/var/lib/systemd/credential.secret`, which is INSIDE the boot environment, so **`tpm2` alone is the sealing target** and `host+tpm2` would have put the KEY back where AU6 keeps the SECRET out of; AU11 needs **no MTA**; and the journal's schema IS a contract. **AND A MACHINE FOUND THREE DEFECTS WHILE EVERY CHECK HERE WAS GREEN** — a directory the cmdlet's own error message promised and did not create, a property read that throws under strict mode because the journal has two writers, and `RuntimeMaxSec=`, which systemd IGNORES for `Type=oneshot` so that every job ran with no timeout (#155). **AND PHASE 1'S MEASUREMENTS ARE DONE SINCE 2026-09-15** — M-AU3 (the fence, eleven questions asked of the FILESYSTEM after the first probe reported the opposite by asking whether a command threw), M-AU5 (AUL4 is three walls, and the third made `-Identity` unusable: the journal is root-owned, so the STARTER now writes the Result when the job cannot), M-AU7 (a real KDC in a container, no password typed: the ticket lands in the named cache and the default one STAYS EMPTY), M-AU8 (the store is outside `rpool/ROOT` and a new boot environment does not swallow it), a delivered notification, `-Unconfined` (10 of 11, and the eleventh is the TPM it deliberately keeps), and polkit's headless half. **A zero-byte keytab found two more defects**: both refusals blamed the realm for a file on this machine, while `Get-DirectoryKeytabPrincipal` had always said existence proves nothing. What is still owed: **ticket expiry and renewal**, a `Restore-OS7` rollback over a secret, polkit's dialog (needs a seat) and arm64 |
| The identity and access management application on top of OS/7: what it is, the layer cut against the OS, decisions IG1–IG14 | [docs/IAM-PLAN.md](docs/IAM-PLAN.md), with [docs/IAM-SCOPE.md](docs/IAM-SCOPE.md) as its capability scope — **all *Proposed*, nothing built.** It is **not an OS feature and must not become one**: AU1 is the line, and routing roles, attestation and separation of duties through the cmdlet surface would end with two hundred cmdlets of business logic in `powershell/OS7/`. Two decisions do most of the work — **IG5**, every derived fact carries its derivation (without it, individual-versus-role reporting and attestation of any kind are unimplementable *late*), and **IG6**, the plan is an artifact, which turns the reconciler, attestation and separation of duties into producers and validators of plans rather than three more engines. **The AD cmdlets are deliberately NOT its foundation** — a .NET application has `S.DS.P` natively, so what transfers is [AD-PLAN.md](docs/AD-PLAN.md)'s measured knowledge and not its code, and OS/7's AD surface should stop growing toward being a provisioning engine |
| Previous versions of a file, the Time-Machine window, and what happens when the pool fills up, decisions V1–V19 | [docs/VERSIONS-PLAN.md](docs/VERSIONS-PLAN.md) — **the read half is built and has drawn a real file's history on a machine; the storage rule and the restore's safety snapshot are built and measured against real ZFS.** §2 measured that every prerequisite already exists and that the snapshots are ALREADY BEING TAKEN, so this is a READER and must never become a second snapshot policy (V1). The hard part is not the snapshots: it is the disk filling up, and the owner's rule is 70 warn / 80 tighten / 90 refuse, gated on whether thinning could even reach the target. **V19 is what a machine taught it** — `zfs snapshot` is root's, so a file's owner can list every version of it and cannot take the snapshot that makes restoring one undoable (M-V22). The answer is Time Machine's own: Apple takes no pre-restore snapshot either, it moves the existing file aside, so OS/7 keeps what it is about to overwrite by the strongest means available where it stands — a snapshot with privilege, a rename without ([SESSION-VERSIONS-RESTORE-SAFETY.md](docs/SESSION-VERSIONS-RESTORE-SAFETY.md)). **AND SINCE 2026-09-15 DOMAIN USERS HAVE VERSIONS AT ALL** (VL7, closed): `rpool/DATA/lib/os7-domain-homes` — where every domain account's home is — was in no backup policy, so a domain-joined machine snapshotted nobody's work. One line of defaults and a firstboot migration for machines already installed. Measuring it found the bigger one beside it: a dataset with NO snapshots returned an empty list in silence, and the window turned that into a claim — *"1 versions, back to today"* — because it asks with `-IncludeCurrent`, so V6's own sentence was unreachable for every file that EXISTS (#163). Then clicking found the refusal arriving as PowerShell's ConciseView stack trace, drawn twice ([SESSION-VERSIONS-DOMAIN-HOMES.md](docs/SESSION-VERSIONS-DOMAIN-HOMES.md)) |
| Containers on OS/7: which engine, where its data lives, how PowerShell reaches it, who may see it, and the window an administrator controls them from, decisions CT1–CT12 | [docs/CONTAINERS-PLAN.md](docs/CONTAINERS-PLAN.md) — **the window is BUILT AND HAS RUN ON A MACHINE (2026-10-30)**: `Install-OS7ContainerHost` installed the archive's engine on an installed 1.0.0.264 with both stores on their own datasets first, and `os7-containers` drew the engine, signed in through polkit, created a container and cleaned one up ([SESSION-CONTAINERS-WINDOW.md](docs/SESSION-CONTAINERS-WINDOW.md)). The owner decided CT5's channel (a polkit helper, AND the `docker` group as an explicit, root-equivalent opt-in), moved a create dialog into v1, and asked that the window set the engine up itself — a third polkit action. The window ships on the amd64 GUI medium; the engine deliberately does not (CT3) and is set up from the window or `Install-OS7ContainerHost`. A machine found BUILD-NOTES #192 doing it: `-ErrorAction SilentlyContinue` stops swallowing a `throw` the moment a caller has a `try`. Still owed: arm64 boots, Compose deploys, O-M2/O-M6. Its §3 answers the owner's requirement — *easy to keep up to date* — first: every fact in one place and a check on every seam, so the engine version lives in the pin, the API's shape in `powershell/Docker/` (whose range IS its recordings of real engines), the judgements in `OS7.Container.ps1`, and the window renders the cmdlet's object. **Measured on a machine:** the archive's `docker.io` works on OS/7's ZFS root and makes no dataset per layer; a plain `apt install docker.io` puts the image store INSIDE the boot environment and its own dataset where no OS/7 cmdlet sees it, so the store's two datasets come first; and the engine's default bridge `172.17.0.0/16` cut a bench off from its SSH peer, so OS/7 owns and checks the ranges. The generic layer speaks the Engine API and never the CLI, because the CLI exits 0 for a start that started nothing ([SESSION-CONTAINERS-ZFS.md](docs/SESSION-CONTAINERS-ZFS.md), [SESSION-DOCKER-MODULE.md](docs/SESSION-DOCKER-MODULE.md), [SESSION-CONTAINER-STATES.md](docs/SESSION-CONTAINER-STATES.md)). **No image carries the engine yet** |
| Software from a vendor's own apt repository: how a source is admitted, what it may supply, how it is kept current, where its state lives, and Tailscale as the first role, decisions VA1–VA17 | [docs/VENDOR-APPS-PLAN.md](docs/VENDOR-APPS-PLAN.md) — **approved as the basis 2026-11-09; both halves have run on a machine — the Tailscale role end to end since 2026-11-12, by `run-tailscale.py` — and the administrator manual has its chapter (13), pictures typed at that machine.** A vendor source is REGISTERED, not written: its key pinned by fingerprint in the pin, an apt preference that lets its origin supply only the packages named, a record; it moves inside `Update-OS7` and by a timer between releases, and the drift check is measured against a baseline OS/7 writes (#200: it had compared nothing). Tailscale follows its own stable channel (no version in the pin), its state is a dataset made before the package, its login takes a key from the secret store as a FILE, and Tailscale SSH and its own updater are off and reported when on. **M-TS17 corrected VA11 before anything ran: a login REPLACES the preferences `up` has no flag for**, so they are set after it. Everything Tailscale was measured against a local Headscale — the owner ruled out a real tailnet ([SESSION-TAILSCALE.md](docs/SESSION-TAILSCALE.md), [SESSION-VENDOR-SOURCES.md](docs/SESSION-VENDOR-SOURCES.md), [SESSION-TAILSCALE-ROLE.md](docs/SESSION-TAILSCALE-ROLE.md)) |
| Every trap found so far, numbered | [docs/BUILD-NOTES.md](docs/BUILD-NOTES.md) — **read before debugging** |
| What a past session actually measured | `docs/SESSION-*.md` |

**Intune's constraints outrank OS/7's technical preferences** wherever the two
collide (DECISIONS, "Intune compatibility is a hard requirement"). Anything touching
disk layout, encryption, OS identity, desktop or browser gets checked against
Microsoft's live docs *first*.

---

## The commands that work

```bash
make build-arm64                          # the ISO. ~5 min. Docker, privileged.
make build-amd64                          # x86_64 hosts only - refuses elsewhere
make build-amd64-vm                       # on Apple Silicon: a QEMU x86 VM, hours

./installer/testing/check-image.py        # ask a built ISO what it is - no boot.
                                          #   Since 2026-09-07 that includes
                                          #   whether Secure Boot firmware would
                                          #   LOAD the medium: both sides of it,
                                          #   verified with the image's OWN
                                          #   sbverify, and the loader required
                                          #   to be byte-identical to the shim
                                          #   the machine will boot from
./installer/testing/check-image.py --self-test
                                          #   the other half of that rule, which
                                          #   the artefact cannot exercise: the
                                          #   readings of a CORRECT medium, run
                                          #   through the same checks, required
                                          #   to pass. A rule every ISO fails is
                                          #   a rule that might be unsatisfiable.
                                          #   No ISO, no Docker, ~1s, both hosts
make repo-amd64                           # OS/7's own SIGNED package repository
./installer/testing/check-os7-repo.py     # and the check that matters: install
                                          #   from it, in a plain ubuntu:26.04,
                                          #   then swap the key and require apt
                                          #   to REFUSE. No VM, ~4 min
./installer/testing/check-update-logic.py # the update train's DECISIONS and the
                                          #   ORDER of them, against fake zfs,
                                          #   apt and chroot - with REAL mounts
                                          #   and REAL signatures. ~3 min, no VM
./installer/testing/check-ps-traps.py     # SEVEN PowerShell traps this repo has
                                          #   paid for (#65, #91, #82, #112/#119,
                                          #   #121, #127, #203), asked of the parser.
                                          #   Seconds; needs only pwsh. #82 is the
                                          #   import-scope one: it went red on the
                                          #   tree whose ISO build had just died
                                          #   of it, in one second. #112/#119 is
                                          #   the property read off a
                                          #   possibly-empty pipeline, and on the
                                          #   day it was added it found THREE
                                          #   sites in three modules that the grep
                                          #   before it had missed. #121 is the
                                          #   bare $LASTEXITCODE read — a command
                                          #   that never STARTED otherwise reads
                                          #   as an earlier command's success.
                                          #   #127 is a call naming a parameter its
                                          #   callee does not have: PowerShell
                                          #   resolves those at INVOCATION, so it
                                          #   lives only on the line nobody ran —
                                          #   the join called -Enabled on a cmdlet
                                          #   whose parameter is -Startup, inside a
                                          #   catch that made it one warning line.
                                          #   #203 is -Confirm:$false, which does
                                          #   not cross a module boundary: a
                                          #   ConfirmImpact=High verb of another
                                          #   module prompts, and under
                                          #   -NonInteractive the prompt THROWS -
                                          #   Install-OS7Tailscale -Adopt died at
                                          #   Stop-SystemdUnit on its first run on
                                          #   a machine, its logic check green.
                                          #   OS7_SCAN_ROOT redirects the scan, so
                                          #   each rule can be proven to FIRE
                                          #   against a planted defect and not only
                                          #   to stay quiet on a clean tree
./installer/testing/run-phase1.py all     # walk os7-setup in a VM and check it
./installer/testing/run-phase3.py all     # install, BOOT THE DISK ALONE, then
                                          #   install again BY KEYPRESS (walk)
./installer/spikes/run-s1.py all          # the look: palette, font, glyphs, keys
./installer/spikes/run-s3.py all          # install to a disk and boot from it
./installer/spikes/run-s4.py all          # Secure Boot + TPM2 unlock (budget 1h)
./installer/spikes/run-s6.py all          # TPM2 unlock across an update
./installer/spikes/run-s7.py all          # is the version number true (two builds)
./installer/testing/run-s5.py all         # S5 and the update train's gate:
                                          #   install WITH A TPM, boot with no
                                          #   passphrase typed, the clone cycle,
                                          #   then Update-OS7 against a SERVED
                                          #   repository (N -> N+1, firstboot
                                          #   migrations, rollback) and the
                                          #   unattended check's exit codes.
                                          #   Runs on BOTH hosts since
                                          #   2026-08-28 (amd64: KVM in Docker)
./installer/testing/run-secureboot.py all # SECURE BOOT ON A MACHINE, and the
                                          #   only harness here that boots the
                                          #   MEDIUM through its own bootloader
                                          #   - `-cdrom`, no `-kernel`, the
                                          #   firmware finding shim by itself
                                          #   (#134: every other one boots
                                          #   around it, which is how an
                                          #   unsigned loader lived on the ISO
                                          #   for months). It types at GRUB's
                                          #   command line to get a console,
                                          #   because the product's menu puts
                                          #   none there and should not. Four
                                          #   phases: `medium` asks the live
                                          #   system (SecureBoot enabled, the
                                          #   kernel's own line, lockdown
                                          #   [integrity], and zfs.ko loading
                                          #   under it), `install` installs from
                                          #   that verified medium, `disk` boots
                                          #   it with NO medium and requires the
                                          #   TPM to unseal with nothing typed,
                                          #   and `policy` is the control: the
                                          #   same disk under non-enforcing
                                          #   firmware MUST ask for the
                                          #   passphrase, and must still take
                                          #   it. 32 ok on amd64 2026-09-08;
                                          #   arm64 UNRUN. It is also what
                                          #   corrected #100 - the install-time
                                          #   seal DOES open, once the sealing
                                          #   session itself booted through shim
./installer/testing/check-secureboot-logic.py
                                          #   Get-OS7SecureBoot's DECISIONS,
                                          #   against fake roots: three
                                          #   outcomes per answer, because
                                          #   "not a UEFI machine", "this
                                          #   firmware has no Secure Boot" and
                                          #   "supported but off" send an
                                          #   operator three different places.
                                          #   Two cases carry real defects and
                                          #   are proven to FIRE via
                                          #   OS7_SB_MODULE: the efivarfs
                                          #   ATTRIBUTE byte - 0x06 on a real
                                          #   machine, measured, and truthy, so
                                          #   reading byte 0 says "enabled" for
                                          #   every variable in the store - and
                                          #   the BRACKETED lockdown mode
                                          #   (`none [integrity] …` - the
                                          #   first word is the wrong answer).
                                          #   20 checks, seconds, needs pwsh
./installer/testing/check-privilege.py    # #148: a cmdlet that changes the
                                          #   machine must REFUSE as a user, in
                                          #   a sentence. An operator typed
                                          #   `Update-OS7` on 1.0.0.203 and got
                                          #   a .NET message about
                                          #   /run/os7-update.lock being denied,
                                          #   then `sudo Update-OS7` and got
                                          #   "command not found" — every verb
                                          #   here is a FUNCTION and sudo
                                          #   resolves executables. There was no
                                          #   privilege check anywhere in the
                                          #   module. Now Assert-OS7Elevated
                                          #   names the verb, what it does, the
                                          #   uid, and the `sudo pwsh -c` form.
                                          #   The rule is NOT keyed on the verb:
                                          #   88 exported functions mutate and
                                          #   ~20 of them need no root at all —
                                          #   the AD surface writes to a DC over
                                          #   LDAPS as the operator. It reads the
                                          #   BODY instead, through the AST, for
                                          #   system paths (including via
                                          #   $script: variables, which is how
                                          #   this module spells them), for
                                          #   privileged programs, and for the
                                          #   generic layers' write verbs.
                                          #   Baseline 42 UNGUARDED: debt, named
                                          #   on every run, may fall and may not
                                          #   rise. Proven to fire via
                                          #   OS7_SCAN_ROOT. Seconds, needs pwsh
./installer/testing/check-module-parts.py # the OS7 module is one directory
                                          #   named in FOUR places - the .psm1
                                          #   foreach, hook 0060, the .deb's
                                          #   required paths and the manifest's
                                          #   exports - and build-os7-
                                          #   packages.sh said of its own list
                                          #   "asserted equal by nothing".
                                          #   Now asserted. It also requires
                                          #   every module to DELIVER what its
                                          #   manifest promises - a .psd1's
                                          #   FunctionsToExport and a .psm1's
                                          #   Export-ModuleMember are two lists
                                          #   and PowerShell takes the
                                          #   intersection, so a name in one
                                          #   and not the other is a cmdlet an
                                          #   operator is told does not exist.
                                          #   That happened in Systemd one day
                                          #   after this file was written
                                          #   (13 delivered, 21 promised), and
                                          #   OS7_MODULE_ROOT is how the rule
                                          #   is proven to fire. And it holds
                                          #   POWERSHELL-REFERENCE.md's counts
                                          #   against Get-Command, which were
                                          #   stale by 19 the day it was
                                          #   written. Seconds, no Docker
./installer/testing/check-compat-windows.py
                                          #   the WINDOWS NAMES, and the one that
                                          #   lies. 15 of the 62 cmdlets the
                                          #   Microsoft.PowerShell.Management
                                          #   reference documents are ABSENT on
                                          #   Linux; twelve are now supplied, and
                                          #   Restart-/Stop-Computer are supplied
                                          #   too because the shipped ones run
                                          #   `/usr/sbin/shutdown` with NO
                                          #   arguments - systemctl's
                                          #   compatibility interface, whose
                                          #   flagless action is POWEROFF (#142).
                                          #   214 checks: every Windows parameter
                                          #   declared, every refusal reachable,
                                          #   real and PROVEN TO THROW, both
                                          #   mapping tables total, and
                                          #   Restart-Computer asserted to ask
                                          #   for `systemctl reboot` and never
                                          #   for shutdown. The Windows side is
                                          #   RECORDED from a real Windows pwsh
                                          #   7.6.5 and re-asked of 7.6.9 when
                                          #   the pin moved there (2026-11-09,
                                          #   all 14 sets unchanged) - the
                                          #   pinned version - so a difference
                                          #   is a platform one.
                                          #   OS7_MODULE_ROOT plants the defect on
                                          #   a copy and it goes RED. Seconds,
                                          #   needs only pwsh, both hosts
./installer/testing/check-storage-logic.py # what happens when the pool fills
                                          #   up, against a fake pool. The
                                          #   owner's rule (VERSIONS-PLAN V15):
                                          #   70 warns and deletes NOTHING, 80
                                          #   tightens the retention policy and
                                          #   lets SANOID prune under it, 90
                                          #   refuses. One thinner, never two.
                                          #   Two guards carry it and both are
                                          #   checked here. The EFFECTIVENESS
                                          #   GATE: a snapshot holds only the
                                          #   blocks it alone needs, so a pool
                                          #   full of LIVE data does not get
                                          #   better by deleting history —
                                          #   measured 1.9 MiB held against
                                          #   2.8 MiB live — and relief is
                                          #   REFUSED when it could not reach
                                          #   the target, because destructive
                                          #   and ineffective is the worst
                                          #   outcome available. And V16: the
                                          #   running boot environment and the
                                          #   newest one older than it are
                                          #   never pruned, because a machine
                                          #   that freed space by deleting its
                                          #   own way back cannot recover from
                                          #   the update it made room for. The
                                          #   first version of that rule
                                          #   returned a List where the caller
                                          #   expected strings, so -notcontains
                                          #   never matched and the RUNNING
                                          #   environment came back prunable —
                                          #   caught on a machine, and case 4
                                          #   is what stops it returning.
                                          #   AND THE ONE SNAPSHOT OS/7 TAKES
                                          #   OF ITS OWN ACCORD (V8): the one
                                          #   `Restore-OS7File` makes of the
                                          #   live file before it writes over
                                          #   it, so the restore is itself
                                          #   undoable. Sections 7 and 8 run
                                          #   against REAL files with a fake
                                          #   ZFS around them, so "the bytes
                                          #   landed" and "nothing was written"
                                          #   are read off a filesystem. It is
                                          #   taken only where something is
                                          #   actually overwritten, on the
                                          #   DESTINATION's dataset and not the
                                          #   version's, said in the prompt
                                          #   BEFORE it is answered, and pruned
                                          #   by OS/7 because sanoid prunes
                                          #   only what sanoid took (measured)
                                          #   — never matching one of sanoid's,
                                          #   however old. Four planted defects
                                          #   go red. AND V8 HAS NOW RUN
                                          #   AGAINST REAL ZFS: the snapshot
                                          #   holds the bytes the restore
                                          #   destroyed, restoring it gives the
                                          #   work back, and seven restores in
                                          #   four seconds hit the one-second
                                          #   name collision THREE times
                                          #   (#159). That run found what no
                                          #   fake could — `zfs snapshot` is
                                          #   root's, so the OWNER of a file
                                          #   can list every version of it and
                                          #   cannot take the snapshot that
                                          #   makes restoring one undoable.
                                          #   Case I is that refusal, and every
                                          #   clause of it is held by one
                                          #   assertion that fires alone. V19
                                          #   is the answer to that, and it is
                                          #   TIME MACHINE'S OWN: Apple takes no
                                          #   snapshot before a restore either —
                                          #   it moves the existing file aside
                                          #   ("Keep Both") — so OS/7 keeps what
                                          #   it is about to overwrite by the
                                          #   strongest means available where it
                                          #   stands. A snapshot with privilege,
                                          #   a RENAME without: same inode, no
                                          #   bytes, and the owner is never
                                          #   refused their own file. Eight
                                          #   planted defects go red, one per
                                          #   rule.
                                          #   AND THE FOURTH NOTHING (V6, #163):
                                          #   a dataset with NO snapshots is a
                                          #   REFUSAL, not an empty list, and
                                          #   not even with -IncludeCurrent —
                                          #   which is the switch that made the
                                          #   empty branch unreachable for every
                                          #   file that exists, so the window
                                          #   drew "1 versions, back to today"
                                          #   for a file nothing is kept for.
                                          #   Every ZFS dataset outside the
                                          #   backup policy was in that state:
                                          #   /var/log, /var/tmp, and until the
                                          #   same day every DOMAIN user's home.
                                          #   §11 asks it with the window's
                                          #   exact call; §12 holds the
                                          #   migration that takes machines
                                          #   already installed. Remove the
                                          #   guard on a copy (OS7_RESTORE_MODULE)
                                          #   and nine assertions go red with
                                          #   windowCount = 1, the number off
                                          #   the screen.
                                          #   176 checks, no ZFS, seconds
./installer/testing/check-brand.py        # BR1: there is ONE mark. The four
                                          #   shapes of brand/os7-wordmark.svg
                                          #   are recorded in the check; the
                                          #   derived files (white, tile) must
                                          #   be build/lib/brand.py's output
                                          #   byte for byte; nothing in brand/
                                          #   is set in a font; every file has
                                          #   <svg inside byte 256 (#111); the
                                          #   two inks are the only colours;
                                          #   and BR4's contrast numbers still
                                          #   hold - including the one that
                                          #   must FAIL (orange on the Setup
                                          #   field, 2.45:1, which is why the
                                          #   white variant exists). The
                                          #   image's consumers - the icon
                                          #   LOGO=os7 names and the login
                                          #   lockup - must be brand.py's output
                                          #   byte for byte; the BASELINE of
                                          #   consumers that are not is 0 since
                                          #   Stage 2 (it was 2 that morning)
                                          #   and may not rise. AND THE BOOT
                                          #   SPLASH (§9): seven sprites
                                          #   re-rendered by brand_raster.py and
                                          #   required to DECODE to the same
                                          #   pixels (not bytes - zlib differs
                                          #   by host), the script's five layout
                                          #   numbers equal to brand.py's, and
                                          #   every image it loads one the
                                          #   generator makes. 44 checks, 46
                                          #   with a website checkout beside the
                                          #   repository (OS7_WEB_ROOT).
                                          #   check-image.py asks the same two
                                          #   questions of a built ISO, and hook
                                          #   0090 fails a build whose greeter
                                          #   mark contains <text>. --self-test is a
                                          #   CONTROL first - a tree with every
                                          #   consumer branded must pass at
                                          #   baseline 0 - then nine planted
                                          #   defects, one of them a sprite one
                                          #   alpha step off. Pure python, seconds
./installer/testing/check-gui-tokens.py   # G9: OS/7's GUI apps have ONE palette.
                                          #   SINCE 2026-12-01 it is Leonardo's
                                          #   token file and every copy is
                                          #   GENERATED (build/lib/leonardo.py);
                                          #   the check holds the outputs byte for
                                          #   byte, the contrast table, and every
                                          #   Shell CSS literal to a token. The
                                          #   paragraph below describes the pair
                                          #   it held before that day.
                                          #   The 17 Windows 2000 constants live
                                          #   in the desktop theme's gtk.css AND
                                          #   in src/OS7.Ui/Theme/Tokens.axaml,
                                          #   because Avalonia cannot read GTK
                                          #   CSS - so the two are required to
                                          #   agree name for name and value for
                                          #   value, and no colour may be
                                          #   written anywhere else under src/.
                                          #   The netplan two-language renderer
                                          #   arriving somewhere new, caught
                                          #   early. Its first run went red on a
                                          #   BUILD-NOTES reference (#151) and a
                                          #   comment explaining a colour, which
                                          #   is why it blanks comments before
                                          #   scanning: naming a thing is not
                                          #   doing it. --self-test plants three
                                          #   defects and requires each to be
                                          #   caught. Pure python, seconds
./installer/testing/check-gui-logic.py    # G3: a GUI app decides NOTHING a
                                          #   cmdlet has not already decided.
                                          #   Two halves. The LAYER rule, on the
                                          #   source, needs nothing installed:
                                          #   only Os7Cli.cs may start a
                                          #   process, no file may be opened,
                                          #   and no file that can INVOKE
                                          #   anything may name systemctl, zfs
                                          #   or apt - scoped to invoking files
                                          #   on purpose, because ReleaseRow.cs
                                          #   legitimately contains the string
                                          #   `sudo pwsh -c` that #148 requires
                                          #   every refusal to carry. The
                                          #   DECISIONS half drives
                                          #   `os7-software-update --self-test`
                                          #   (51 checks) and needs
                                          #   --docker os7-build:amd64. That
                                          #   found #151 on its first run.
                                          #   Section 2 is #152, which a MACHINE
                                          #   found while all three instruments
                                          #   here were green: a hand-written
                                          #   InitializeComponent compiles,
                                          #   loads the XAML, and leaves every
                                          #   x:Name'd control null - so the
                                          #   window died in its constructor and
                                          #   an operator saw a menu entry that
                                          #   did nothing
./installer/testing/check-automation-logic.py
                                          #   AU14: the automation host's
                                          #   DECISIONS against a scratch tree.
                                          #   56 checks and ELEVEN planted
                                          #   defects (counted 2026-11-12, when
                                          #   #205's three probes and plant came
                                          #   in), every one required to FIRE.
                                          #   It runs
                                          #   ITSELF IN A CONTAINER on a non-Linux
                                          #   host, and that is not convenience:
                                          #   SetUnixFileMode throws on Windows
                                          #   and /proc/<pid> is how a lock's
                                          #   staleness is decided, so two rules
                                          #   are not expressible there at all.
                                          #   AU5's write-ahead is proven with no
                                          #   VM by making the ACTION fail and
                                          #   requiring the INTENT to be on disk
                                          #   already. One rule is NEGATIVE and
                                          #   that is #155's lesson: a check that
                                          #   asserts a directive is PRESENT
                                          #   cannot see one being IGNORED, and
                                          #   RuntimeMaxSec= is ignored for
                                          #   Type=oneshot - so every job ran with
                                          #   no timeout while the unit file
                                          #   looked complete and every other
                                          #   instrument was green
./installer/testing/check-automation-kerberos.py
                                          #   M-AU7 ON A REAL KDC, and the
                                          #   reason it exists is a lesson about
                                          #   being blocked: the measurement
                                          #   looked as though it needed a
                                          #   PERSON, because a keytab means a
                                          #   domain join and a join means an
                                          #   administrator's password. It does
                                          #   not. A domain controller exports
                                          #   keytabs for its own accounts with
                                          #   `samba-tool domain exportkeytab`,
                                          #   as root, with no prompt - and
                                          #   check-ad.py already knew how to
                                          #   start one. 13 checks, ~2 min,
                                          #   needs only docker. It IMPORTS
                                          #   check-ad.py rather than copying
                                          #   its containers (a second copy of
                                          #   those docker invocations is #66
                                          #   waiting), and stop_dc() was pulled
                                          #   out of that file's own finally so
                                          #   both callers use one. What it
                                          #   proves is AU7's whole reason for
                                          #   existing: the ticket lands in the
                                          #   cache the caller named and THE
                                          #   DEFAULT CACHE STAYS EMPTY, two
                                          #   jobs get two caches, and
                                          #   destroying one leaves the other
                                          #   alone. Expiry is NOT measured and
                                          #   it says so on every run: the
                                          #   shortest lifetime a DC will issue
                                          #   is minutes, and a harness that
                                          #   slept for it is one nobody runs
./installer/testing/check-sudo.py --self-test
                                          #   P13: what `sudo <args>` means in a
                                          #   PowerShell session ($PSHOME/
                                          #   profile.ps1) - programs untouched,
                                          #   PowerShell commands elevated, run
                                          #   under de-DE because `1,5` is an
                                          #   array. 13 cases, 3 planted defects,
                                          #   seconds, needs only pwsh
./installer/testing/check-desktop-migrations.py
                                          #   firstboot migrations 72 and 73
                                          #   (#168: the session GDM's fallback
                                          #   wrote, moved ONCE; #170: the
                                          #   locale nobody generated), run in
                                          #   an os7img:* container because
                                          #   run-s5.py is headless and 72 exits
                                          #   there at its first line. Each
                                          #   migration's own read-back is
                                          #   proven to FIRE on a copy with the
                                          #   doing removed. 24 checks, ~20 s
./installer/testing/check-boot-menu-migration.py
                                          #   firstboot migration 81-boot-menu
                                          #   against a fake update-grub that
                                          #   decides as grub-mkconfig does
                                          #   (#198): activation builds the new
                                          #   environment's menu from the OLD
                                          #   one's configuration, so a release's
                                          #   GRUB settings reached an updated
                                          #   machine one release late. Eight
                                          #   cases, an administrator's 30 s left
                                          #   alone; two plants - no state
                                          #   question, and 1.0.0.276's own
                                          #   defect (asking for the WORD
                                          #   memtest86+, which grub-mkconfig's
                                          #   section marker always holds, so the
                                          #   fake writes the markers too). ~10 s
./installer/testing/check-reseal-migration.py
                                          #   firstboot migration 50-tpm2-reseal
                                          #   against fake cryptsetup and
                                          #   systemd-cryptenroll (#195): a seal
                                          #   that does not open used to leave the
                                          #   enrolment waiting for a passphrase
                                          #   with no timeout, and every migration
                                          #   behind it waited too. Seven cases,
                                          #   the blocking one required to END,
                                          #   and a copy without the bound
                                          #   required to hang. ~30 s, docker
./installer/testing/check-vm-arch.py      # the harness port's own check: the
                                          #   arm64 command lines byte-identical
                                          #   to the pre-port construction, the
                                          #   amd64 ones by property - and the
                                          #   Secure Boot firmware mode, whose
                                          #   strongest check builds a whole
                                          #   command line both ways and
                                          #   requires EXACTLY ONE argument to
                                          #   differ. No QEMU, no Docker, ~2s,
                                          #   both hosts, 71 checks - and that
                                          #   is TWO printed totals, 33 and 38,
                                          #   one per firmware mode. Reading the
                                          #   last line of the run answers 38
                                          #   and is wrong by a whole pass
                                          #   (measured 2026-09-15, by nearly
                                          #   correcting this number to it)
./installer/testing/run-firstrun.py       # THE DOCUMENTED FIRST RUN, TYPED BY
                                          #   THE ACCOUNT THE INSTALLER CREATED
                                          #   — the one thing every other
                                          #   harness here could not do, because
                                          #   they all run as root (run-s5 goes
                                          #   through `sudo -S -p '' pwsh`, the
                                          #   check-*.py live in containers whose
                                          #   only account is root). #148 was
                                          #   found by a person in the first hour
                                          #   after a release that had passed 141
                                          #   artefact checks per architecture.
                                          #   Every command is QUOTED from
                                          #   docs/manual/en/ and the run refuses
                                          #   to start if the manual no longer
                                          #   says it, so it follows the
                                          #   documentation in both directions.
                                          #   Reading verbs must WORK; changing
                                          #   ones must REFUSE with a message
                                          #   that names root and carries the
                                          #   `sudo pwsh -c` form — a bare
                                          #   `Exception calling "…"` is #148's
                                          #   and #149's signature and is failed
                                          #   by name. Proven in both directions
                                          #   on a machine: red on 1.0.0.203,
                                          #   green once the guard is on it. It
                                          #   found #150 on its first run
./installer/testing/shoot-manual.py       # the administrator manual's pictures,
                                          #   taken from a machine: boot an
                                          #   installed disk with NO medium, log
                                          #   in as a person does, type 47
                                          #   cmdlets, keep the screen's text AND
                                          #   the screen. --render redraws from
                                          #   the saved bytes with no VM. It is
                                          #   what found #112 and #113. Chapter
                                          #   13's pictures are listed here too
                                          #   (VENDOR_SHOTS) and TAKEN by
                                          #   run-tailscale.py shots, which needs
                                          #   the lab - with this file's capture()
                                          #   and save(), 48 rows high and told
                                          #   so. Taking them found #205
./installer/testing/os7lab.py             # THE WORKBENCH, and the only thing
                                          #   here that is not a batch run: a VM
                                          #   that OUTLIVES the process that
                                          #   started it, so asking a booted
                                          #   machine something costs a command
                                          #   and not a boot. Three channels -
                                          #   the serial line (a kernel is all it
                                          #   needs), ssh (real exit codes, no
                                          #   quoting limit), QMP (the screen and
                                          #   the keyboard). snapshot/restore in
                                          #   0.7s against 25 min for an install.
                                          #   `install` builds its own machine
                                          #   (--mode Gui for the desktop), then
                                          #   `up`, `login`, `exec`, `shot`,
                                          #   `type`, `click`, `snapshot`. It is
                                          #   for LOOKING: what is to count as
                                          #   evidence must still be reproducible
                                          #   by a harness from a named snapshot
./installer/testing/run-surface.py        # every cmdlet TYPED at that machine.
                                          #   Asks the MACHINE what it has, runs
                                          #   the Get- and Test- verbs, records
                                          #   what each printed ->
                                          #   docs/SURFACE-MATRIX.md. 77 in one
                                          #   pass; the one `error` in them was
                                          #   #112/#119, and it is now 48 ok, 0
                                          #   error. --stage write is the 117
                                          #   that change something and REFUSES
                                          #   to run on a bench with no snapshot
./installer/testing/check-be-logic.py     # the BE cmdlets' decisions, no VM, ~11s
                                          #   on Windows (container), 3s natively.
                                          #   39 checks (34 + #181's five, counted
                                          #   2026-10-29), and since 2026-09-22 the
                                          #   CLONE DIRECTION is among them (#183):
                                          #   a boot environment is a `zfs clone`,
                                          #   `Update-OS7` promotes the one it
                                          #   activates (UL9) and `Restore-OS7` now
                                          #   promotes the one it rolls back TO, so
                                          #   the environment a machine rolled back
                                          #   FROM stops being the one thing on it
                                          #   that cannot be destroyed. The fake zfs
                                          #   grew `origin`, `promote` and `destroy`
                                          #   for it, and the refusal ZFS raises is
                                          #   the fake's SECOND load-bearing
                                          #   behaviour — named in the header beside
                                          #   #63's, because a mock that models the
                                          #   bug it was written to catch is the
                                          #   standing hazard.
                                          #   --self-test plants three defects in a
                                          #   COPY of the module (inside the
                                          #   container, since /repo is read-only)
                                          #   and requires each to be caught. It
                                          #   found two on the day it was written,
                                          #   both in that day's own work: an
                                          #   assertion satisfied by a LATER cmdlet's
                                          #   promote, and a fake whose promote moved
                                          #   the origin string and not the snapshot
                                          #   — which let the planted run destroy
                                          #   what a machine refuses to destroy
./installer/testing/check-home-logic.py   # Get-/Move-OS7Home's decisions: a fake
                                          #   zfs whose datasets are real tmpfs
                                          #   mounts. No VM, no ZFS, ~4s. Runs
                                          #   itself in a container (#74, #78)

./installer/testing/run-zfs.py capture    # real ZFS output -> test fixtures
./installer/testing/run-zfs.py test       # Test-ZfsModule -Live, on a booted VM
./installer/testing/check-layering.py     # Z1, P2, P2-time, P2-systemd,
                                          #   P2-directory, P2-hardware,
                                          #   P2-automation, P2-docker, P2-apt,
                                          #   P2-tailscale: does OS7 still reach
                                          #   ZFS, the network, the clock,
                                          #   systemd, the directory, the
                                          #   hardware, systemd's credential
                                          #   tooling, the container engine,
                                          #   apt/dpkg/gpg or the Tailscale
                                          #   client directly. TEN rules since
                                          #   2026-11-10, measured at 0 / 0 / 0
                                          #   / 2 / 1 / 0 / 0 / 0 / 10 / 0
                                          #   against baselines that may fall
                                          #   and may not rise; each non-zero
                                          #   site is NAMED. P2-tailscale
                                          #   matches the program by PATH too,
                                          #   because a job's command is a
                                          #   STRING a unit runs later. P2-docker matches
                                          #   -UnixSocket and docker.sock too,
                                          #   because the way round a module
                                          #   that speaks HTTP is a parameter,
                                          #   not a binary. OS7_LAYER3 points
                                          #   the scan at a copy, so a rule can
                                          #   be proven to fire. This entry said
                                          #   SIX until 2026-10-29, two rules
                                          #   behind the file; it said FOUR and
                                          #   listed four until 2026-09-09,
                                          #   while the prose forty lines
                                          #   further down said five - the file
                                          #   disagreeing with itself about a
                                          #   number the check prints
./installer/testing/check-container-logic.py
                                          #   CONTAINERS-PLAN CT6 and CT8: which
                                          #   containers need attention, and who
                                          #   can reach a published port. 19
                                          #   situations, each the RECORDED
                                          #   inspect object of a real container
                                          #   with its state rewritten, against a
                                          #   fake engine at the Docker module's
                                          #   own seam. The cases that must read
                                          #   as FINE are the point: a stop
                                          #   leaves 143 or 137, and an attention
                                          #   view that called those failures
                                          #   would cry wolf. Since 2026-10-30 a
                                          #   SECOND world: images (the registry
                                          #   three ways), volumes and their
                                          #   backup, networks, applications in
                                          #   dependency order, the clean-up
                                          #   whose preview IS what it removes,
                                          #   the create dialog's cmdlet, the
                                          #   verb table's classes, the operator
                                          #   and the bridge ranges against a
                                          #   recorded /proc/net/tcp. 157 checks;
                                          #   --prove plants 17 defects and
                                          #   requires each RED - two of them
                                          #   are what a MACHINE found while
                                          #   every check was green: side
                                          #   streams on a verb's stdout (#60
                                          #   again) and an unreadable backup
                                          #   policy read as "not backed up".
                                          #   Seconds, needs pwsh
./installer/testing/check-package-source-logic.py
                                          #   VENDOR-APPS-PLAN VA2-VA8 against
                                          #   REAL apt, dpkg and gpg in
                                          #   ubuntu:26.04: a signed repository
                                          #   it builds and serves, two keys, 14
                                          #   scenarios - the fingerprint
                                          #   refusal, the preference that lets
                                          #   an origin supply only what is
                                          #   named, a key that stops verifying,
                                          #   the Signed-By clash that makes apt
                                          #   refuse EVERY source (M-TS15), the
                                          #   timer never running full-upgrade,
                                          #   the drift classes, and (S14, #205)
                                          #   the record's times as LOCAL time,
                                          #   asked as Kind and instant because
                                          #   the container's zone is UTC. 9
                                          #   planted defects red. Docker, minutes
./installer/testing/check-tailscale-logic.py
                                          #   VA9-VA16, the Tailscale role's
                                          #   DECISIONS and their ORDER: 74
                                          #   checks against recorded tailscale
                                          #   1.104.5 output, the side effects
                                          #   stubbed in the module's scope -
                                          #   what an administrator is told, the
                                          #   install plan (dataset before
                                          #   package), the login job THROWING
                                          #   on a failed login (the runner
                                          #   counts only a throw), preferences
                                          #   set AFTER the login (M-TS17), and
                                          #   nothing switching SSH or the
                                          #   client's updater on. --prove: 13
                                          #   planted defects, each RED. Every
                                          #   cmdlet is called INSIDE the
                                          #   module's scope - from outside, the
                                          #   EXPORTED function runs and a plant
                                          #   in its body never does (five MISS
                                          #   until that was found). Seconds,
                                          #   needs pwsh, any account, both hosts
./installer/testing/run-tailscale.py all  # THE TAILSCALE ROLE ON A MACHINE, end
                                          #   to end, against a Headscale, a peer
                                          #   and a CA it makes PER RUN from
                                          #   installer/testing/tailscale-lab/ -
                                          #   never a real tailnet (the owner's
                                          #   rule). An os7lab bench from p1-280:
                                          #   documented login, Update-OS7, -Adopt,
                                          #   a rollback, the timer, SSH by hand,
                                          #   uninstall, logins by key and by URL,
                                          #   VA16. The role's word is checked
                                          #   against witnesses that bypass it:
                                          #   the client's JSON, findmnt, and
                                          #   Headscale's node list. Keys travel
                                          #   on STDIN only. 105 checks, ~20 min,
                                          #   x64 Windows host only (the relay's
                                          #   address is Docker Desktop's). Its
                                          #   first runs found three defects the
                                          #   logic check above had passed, #203
                                          #   among them. A machine snapshot is
                                          #   taken WITH Headscale's database,
                                          #   because the identity lives in both.
                                          #   `shots` - never part of `all` -
                                          #   takes the manual's chapter-13
                                          #   pictures at the serial console;
                                          #   `all shots` was 122 checks, green,
                                          #   on 1.0.0.284
./installer/testing/check-container-session.py
                                          #   the Containers window's root helper
                                          #   as a SESSION (CT5, amended
                                          #   2026-12-01): one sign-in per window,
                                          #   one JSON request per line. Drives
                                          #   the real helper with pwsh, no
                                          #   polkit, no engine: the Install verb
                                          #   refused by name, control characters,
                                          #   non-JSON and unknown verbs refused
                                          #   with the session SURVIVING, a
                                          #   description-reading verb sent none
                                          #   refused AT ONCE (else it reads the
                                          #   request stream and hangs), only the
                                          #   operate helper holds a session, and
                                          #   it ends on closed input and on the
                                          #   idle timeout. 30 checks; --prove
                                          #   plants 5 defects, each RED. Seconds,
                                          #   needs pwsh, both hosts
./installer/testing/capture-docker-fixtures.py desktop | bench <name>
                                          #   record a REAL engine into
                                          #   powershell/Docker/tests/fixtures,
                                          #   which Test-DockerModule replays
                                          #   and holds its API range EQUAL to:
                                          #   record a new engine without
                                          #   widening the range, or widen it
                                          #   without recording, and it fails.
                                          #   Refuses a recording that names
                                          #   this host's user or a Windows
                                          #   path, because the files are public
./installer/testing/check-management-logic.py # Entra/Intune/Arc DECISIONS against
                                          #   a real image with systemd as PID 1.
                                          #   24 checks against os7img:175,
                                          #   counted 2026-09-15; this line said
                                          #   25 and nothing holds it. Proves the thing that
                                          #   matters: brokers.d is EMPTY, so
                                          #   Entra sign-in cannot work (C8a)
./installer/testing/check-ad.py           # the AD surface against a DIRECTORY
                                          #   THAT ANSWERS: a real Samba AD DC
                                          #   in a container, and every write
                                          #   read back with ldbsearch inside
                                          #   it. Stage 1 is run a second time
                                          #   with the join tooling moved out
                                          #   of PATH
./installer/testing/check-directory-logic.py # the Directory DECISIONS, no DC,
                                          #   no VM: 37 checks, seconds
                                          #   (counted 2026-09-15; it said 36,
                                          #   and the leave-stops-resolving case
                                          #   arrived without this line moving). Two fakes,
                                          #   not one — the LDAP connection and the
                                          #   COMMAND runner, so the join's adcli
                                          #   arguments and the leave's cache
                                          #   removal are checked with no realm
                                          #   anywhere
./installer/testing/check-installer-cmdlets.py # does os7-setup call cmdlets
                                          #   that EXIST, with parameters they
                                          #   HAVE. Reads the C# for what will
                                          #   be typed and asks PowerShell what
                                          #   will bind. It found the installer
                                          #   naming -Root and -PasswordFile on
                                          #   a cmdlet that has -TargetRoot and
                                          #   -Password (#108), while six other
                                          #   checks were green
./installer/testing/check-device-logic.py # the DEVICE MANAGER's state rule and
                                          #   the update train's driver gate: 67
                                          #   checks over a sysfs tree it builds
                                          #   and recorded dkms output. No
                                          #   hardware, no dkms, seconds.
                                          #   LINUX ONLY, and nothing said so
                                          #   until 2026-09-15: a PCI address is
                                          #   `0000:00:00.0` and Windows permits
                                          #   no colon in a path, so the tree
                                          #   cannot be built here at all. On
                                          #   the Windows host it gets 33 checks
                                          #   in and then `pwsh exited 1` with a
                                          #   message about path syntax. The 67
                                          #   is a Linux number. Fixing it is
                                          #   check-automation-logic.py's
                                          #   answer - run itself in a container
                                          #   on a non-Linux host - and is not
                                          #   done
./installer/testing/check-service-logic.py # Get-OS7Service's HEALTHY rule: ten
                                          #   unit states, the WORKING ones as
                                          #   carefully as the broken. No systemd
./installer/testing/check-scheduledtask-logic.py # the scheduled-task DECISIONS
                                          #   (the #113 fix, P9): the union that
                                          #   keeps disabled timers listed, the
                                          #   enable-without-start trap as
                                          #   Healthy=$false (#115/#116), run-now
                                          #   starting the SERVICE, Register's
                                          #   validate-before-write and
                                          #   Unregister's refusal of package
                                          #   timers. 64 checks over recorded
                                          #   systemd 259 output, no VM, seconds
./installer/testing/check-remotedesktop-logic.py # the Remote Desktop DECISIONS
                                          #   against a fake daemon: Enable's
                                          #   cert->key->credential->enable
                                          #   order (M-R28), the refusal to
                                          #   open the port with no source
                                          #   scope, that grdctl exiting 0
                                          #   having done nothing is CAUGHT
                                          #   (M-R25), $null-never-$false, and
                                          #   that no stream of Enable- carries
                                          #   the machine credential. Seconds,
                                          #   no VM; --container os7img:<tag>
                                          #   adds the private key's mode on a
                                          #   real Linux filesystem
./installer/testing/check-ssh-login.py    # what an SSH login ACTUALLY lands in,
                                          #   against a REAL sshd: interactive ->
                                          #   PowerShell (with the drop-in moved
                                          #   aside as a control), ssh host cmd
                                          #   -> bash, sftp intact, and
                                          #   Enter-PSSession before AND after
                                          #   Enable-OS7Remoting. Needs an os7img:*
                                          #   container image; says NOT CHECKED
                                          #   without one
./installer/testing/check-network-logic.py # the OS/7 network layer's DECISIONS
                                          #   against a fake ip and a fake
                                          #   netplan - INCLUDING the rollback:
                                          #   34 checks, eleven machines, no
                                          #   network, no VM, seconds
./installer/testing/check-netplan-rule.py # the netplan DOCUMENT, in both
                                          #   languages, BYTE FOR BYTE: 17 cases
                                          #   plus the refusal, no VM, seconds.
                                          #   --docker os7-build:<arch> for the
                                          #   C# half off a Mac or Windows box
./installer/testing/check-version-rule.py # the version DISPLAY RULE, in both
                                          #   languages: 82 checks, no VM, ~10s.
                                          #   --docker os7-build:<arch> for the
                                          #   C# half off a Mac or Windows box

./installer/testing/run-backup.py all     # backup, against real ZFS and real
                                          #   sanoid. NEVER RUN - it is the gate
                                          #   docs/BACKUP-PLAN.md B-5 names
```

The two self-tests need no VM, no ZFS and no ISO, and both are green:

```bash
pwsh -c 'Import-Module ./powershell/Zfs/Zfs.psd1 -Force; Test-ZfsModule'   # 75
pwsh -c 'Import-Module ./powershell/OS7/OS7.psd1 -Force; Test-OS7Backup'   # 69
```

**Boot environments are real since 2026-08-25**, and none of it is a ZFS
operation. `Get-/New-/Set-/Remove-OS7BootEnvironment` and `Restore-OS7` live in
`powershell/OS7/`. Three facts decide what a machine boots, all measured:
**OS/7 writes its own menu** (`/etc/grub.d/09_os7-boot-environments`, one entry
per environment) because `10_linux_zfs` emits only one without `zsys` (#67); a
file on the **ESP** names which environment's menu is read
(`set prefix=($root)'/BOOT/<be>@/grub'`); and `saved_entry` in that
environment's `grubenv` names the entry. No ZFS property takes part.
[docs/SESSION-BOOT-ENVIRONMENTS.md](docs/SESSION-BOOT-ENVIRONMENTS.md).

**The update train HAS RUN ON A MACHINE since 2026-08-28, on this Windows box.**
`Update-OS7` in `powershell/OS7/OS7.Update.ps1` is §4.2's sequence as C10
corrects it: clone the pair, assemble it, point apt at both repositories,
`apt install os7-<mode>=<version>` → `full-upgrade` → `autoremove`, run the
release's migrations, rebuild the initramfs, regenerate the menu, activate and
prune. `Get-OS7Release` verifies the signed index and each descriptor's hash
before it lists anything; `Set-OS7UpdateChannel` switches on the apt source
`os7-release` deliberately ships disabled. **`run-s5.py all` is the gate and it
PASSES on x64 Windows** — install, TPM boot, cycle, a served 1.0.0.137 -> .138
update and the unattended timer, all five, on fully packaged ISOs
([docs/SESSION-UPDATE-DELIVERY.md](docs/SESSION-UPDATE-DELIVERY.md)). Four runs,
four numbered defects (#104-#107), zero flakes. This paragraph said "NEVER RUN"
and "needs the Mac" until the 2026-08-28 merge, because the branch that ran it
and the branch carrying this sentence could not see each other. What arm64 owes
is the same gate on HVF: ported, byte-identical, never executed.

**`Active` on a boot environment is ZFS's `mounted` — "mounted ANYWHERE" — and
an update mounts a clone.** So there is a `Running` beside it, computed from the
dataset the kernel says serves `/`, and everything that means "the system that is
running" reads that. Reading `Active` as "running" put the running machine's
kernel into another environment's menu entry, which is §4.3's half-activated
pair reached by a road nothing checks.
[docs/SESSION-UPDATE-TRAIN.md](docs/SESSION-UPDATE-TRAIN.md).

**Ten PowerShell modules since 2026-11-10, and the direction between them
matters.** `powershell/Zfs/`, `powershell/Net/`, `powershell/Time/`,
`powershell/Systemd/`, `powershell/Directory/`, `powershell/Hardware/`,
`powershell/Docker/`, `powershell/Apt/` and `powershell/Tailscale/` are the
generic layers — none knows anything about OS/7, and all nine would run on any
Ubuntu host. `powershell/OS7/` is the product layer on top, and it is
**206 of the 378 functions** — measured 2026-11-10 by asking the modules, when the
Tailscale role put six more here and seven in the new `powershell/Tailscale/`
(200 of 365 on 2026-11-09, when the vendor package sources put five here and
twelve in the new `powershell/Apt/`; 195 of 348 on 2026-10-30, 176 of 313 the
day before). Asking is the only way
this line has ever been right for long: on 2026-09-15 it read 170 of 295, and
it had drifted by six again within a day. (It said 164 of 288 that morning, and 140 of 243 the morning before;
`check-module-parts.py` holds POWERSHELL-REFERENCE.md's per-module rows against
`Get-Command` and was GREEN throughout, because nothing holds this sentence —
which is the argument for reading the reference file and not this one.) It said "126 of 229" that morning, and
the fourteen that changed it are not OS/7 names at all: since P1a
(2026-09-09) the module also supplies **the Windows names Microsoft's
`Microsoft.PowerShell.Management` does not ship on Linux** — `Get-Service` and
the service family, `Set-TimeZone`, `Get-ComputerInfo`, `Rename-Computer`, and
`Restart-`/`Stop-Computer`. See the paragraph below and
[docs/SESSION-WINDOWS-COMPAT.md](docs/SESSION-WINDOWS-COMPAT.md). It said "109 of 202" that morning and
had been wrong for two commits: Systemd had grown `Get-SystemdSession` and OS7
the Remote Desktop session verbs and the account lockout, neither of which
touched the file. **`check-module-parts.py` now holds this count and the six
per-module rows in [docs/POWERSHELL-REFERENCE.md](docs/POWERSHELL-REFERENCE.md)
against `Get-Command`**, so the next drift fails a check instead of surviving
in prose. (Earlier readings, kept because they date the surface: 101 of 194
until eight AD cmdlets landed on 2026-09-07; 95 of 185 until the
scheduled-task surface landed on 2026-08-29.)
**And since 2026-09-09 the surface answers to Windows' names as well as its
own, which reverses half of P1.** 15 of the 62 cmdlets the
`Microsoft.PowerShell.Management` reference documents are ABSENT on Linux
(measured against the shipped ISO's own pwsh and an installed machine), and
twelve of them are now supplied as FUNCTIONS with Windows' parameters, loaded by
default — not the opt-in aliases P1 planned, because "the name resolves" and "a
copied script runs" are different products.
**The other two are `Restart-Computer` and `Stop-Computer`, which exist and are
shadowed anyway: both run `/usr/sbin/shutdown` with NO arguments, which on
Ubuntu is systemctl's compatibility interface defaulting to POWEROFF — so the
shipped `Restart-Computer` powers an OS/7 machine off and reports success**
(#142; upstream PowerShell/PowerShell#14684 since 2021; the product's own manual
told operators to type it). Every Windows parameter is declared and either
honoured or refused BY NAME with a reason; `check-compat-windows.py` drives that
table against parameter sets recorded from a real Windows pwsh 7.6.5 (and
re-asked of 7.6.9, the pin since 2026-11-09: identical).

Z1 says OS7 reaches ZFS only through Zfs, P2 says the same about the network,
**P2-time** about the clock, **P2-systemd** about units, **P2-directory**
about the directory, **P2-hardware** about devices and DKMS, and — since
2026-09-14 — **P2-automation** about `systemd-creds`, `systemd-run` and
`systemd-analyze`, and — since 2026-10-29 — **P2-docker** about the container
engine, whose way round is not a program but `-UnixSocket` on a product cmdlet,
and — since 2026-11-09 and -10 — **P2-apt** about apt, dpkg and gpg (started at
11 on purpose, 10 now) and **P2-tailscale** about the Tailscale client;
`check-layering.py` holds **all ten** at baselines that may fall and may not
rise. P2-automation is a rule of its own rather than more
tokens on P2-systemd because that one stands at 2 and can therefore never assert
that a subsystem is at ZERO — only that it has not got worse. The full inventory, generated by asking the modules rather
than written from memory, is [docs/POWERSHELL-REFERENCE.md](docs/POWERSHELL-REFERENCE.md).

This line said "four" until 2026-08-28 and had been wrong since `Systemd` landed.
A count in prose has nothing checking it, which is the argument for the reference
file being generated rather than maintained.

**P2-hardware started above zero and was fixed to zero the same hour**, which is
the argument for writing a rule as a check: `Repair-OS7Driver` called
`Invoke-HardwareCommand -Command 'modprobe'` — routing *through* the Hardware
module and still deciding, in Layer 3, to run modprobe. Widening the invoker
pattern to catch that shape is what found it. It held at 0 again when the device
manager was merged forward on 2026-09-10, which is the first time one of these
rules was asked about 78 commits of code written after it.

**P2-time was 1 for about ten minutes**, and that is the argument for a check
rather than a paragraph: `Sync-OS7Time` called `chronyc makestep` itself, under a
file header that said in capitals it did no such thing. The paragraph was already
written; the code under it did the other thing.

**The clock is chrony, not systemd-timesyncd**, and `powershell/Time/` exists
because measuring that corrected the plan — `POWERSHELL-SURFACE-PLAN.md` P2 had
offered the time zone as the example of a subsystem too thin to deserve a module.
`Get-OS7TimeSynchronization` has **three** outcomes: `$null` when chronyd could
not be asked, `$false` when it was asked and is not disciplining, `$true` when it
is. Time is Tier 1 because Kerberos refuses a ticket more than five minutes out,
and a drifting clock does not report a clock problem — it reports that the
password is wrong.

**No OS/7 machine has ever joined a domain, and administering Active Directory
does not need one.** An administrator signs in to a domain controller *from* an
OS/7 machine with their own AD admin account and works as themselves; that is an
outbound LDAPS connection and nothing else — no machine account, no keytab, no
new package. The last clause is a measurement rather than a hope:
`System.DirectoryServices.Protocols` ships **inside** pwsh 7.6.5 on Linux (and
7.6.9, asked 2026-11-09),
resolves with no `Add-Type` and reaches `libldap`, and `libldap2` is a Depends of
`libcurl4t64` while `curl` is in `os7-base.list.chroot`, so it is there on both
architectures. `System.DirectoryServices` (ADSI) loads on the same host and
*then* throws "not supported on this platform" — one of those two is a
foundation and the other is a trap, and only asking separates them. A second
measurement decides the credential path: `AuthType.Negotiate` with an explicitly
supplied credential returns **LDAP rc 92**, AD refuses a simple bind on port 389,
and `SessionOptions.Sealing` throws on Linux, so it is a simple bind over LDAPS
on 636 and there is no third option. `powershell/Directory/` is the generic layer
(P2-directory, the first layering rule to start at **1**, with its one site named
in the rule); `OS7.Directory.ps1`, `OS7.DirectoryObject.ps1` and `OS7.Domain.ps1`
are the product layer on top. **The join (Stage 2) HAS run on a machine since
2026-09-07**, against the Hyper-V Windows Server 2025 test DC: account created in
the named OU, keytab used to get a ticket, sssd resolving domain accounts, the
allow list enforced, the sudoers rule accepted by `visudo`, a domain user's home
created, and the machine leaving again
([docs/SESSION-AD-JOIN.md](docs/SESSION-AD-JOIN.md)). It needed
`-UseLdapPassword`, which did not exist: behind NAT adcli's Kerberos
set-password path fails with "Message stream modified" and an LDAP modify of
`unicodePwd` works. This line said "never run on a machine, green in a
container" — the container part was never true either: `check-ad.py` performs no
join at all, so Stage 2 had run nowhere. **Screen 9D has still never drawn on a
machine**, and arm64 is unmeasured — but it CAN pass the new switch since
2026-09-07: `DomainStep` retries once when the cmdlet's own failure message
names it, there is deliberately no screen field (nobody at a text-mode installer
knows whether this machine reaches the DC through NAT), and `--self-test`
asserts that it retries when told, not on a wrong password, and never twice. **A9 is now achieved**:
`New-OS7Storage` creates `rpool/DATA/lib/os7-domain-homes` for
`/var/lib/os7/domain-homes` and a firstboot migration moves existing machines,
content carried across rather than hidden under the new mount. The mount is the
domain-home root and NOT `/var/lib/os7`, because C10's migration record has to
keep rolling back with the release. [docs/AD-PLAN.md](docs/AD-PLAN.md).
**The device manager exists since 2026-08-27, and the only reason it is worth
building is a word that does not exist.** `Get-OS7Device` returns the devices
that need attention — `-All` for the rest — in four states with a sentence and a
command for each. Three of the four are ordinary. The fourth, `NeedsRebuild`, is
the distinctly Linux failure a Windows admin has no model for: a DKMS driver is
compiled per kernel, a kernel update means a new build, and **when that build
fails `dkms status` says `added`** — byte for byte what it says about a module
nobody has ever tried to build. `added`, `built`, `installed` is the complete
vocabulary; there is no `failed` and no `broken` (measured, dkms 3.2.2). So
nothing in this product looks for a bad word: it asks whether an `installed` row
EXISTS for the kernel in question, and treats absence as the answer. And it
never passes `-k` to dkms, because `dkms status -k <kernel>` does not filter —
asked about a kernel with no builds at all it lists every module in the `added`
shape and exits 0.

**Update-OS7 step 6'' refuses to activate a boot environment whose drivers
regressed.** A DKMS module that works on this machine NOW and did not build for
the kernel the new environment boots stops the update; one that was already
broken warns, because blocking on that would make a machine carrying one
abandoned module permanently un-updatable. `-IgnoreDriverRebuild` overrides.
[docs/SESSION-DEVICE-MANAGER.md](docs/SESSION-DEVICE-MANAGER.md).

**Devices come from sysfs, never from lspci**, and `hw-probe` is deliberately
NOT on an OS/7 image (C13). `lspci -mm -vkn` on a machine that cannot load
libkmod resources drops every `Module:` line — the half that says which drivers
COULD handle a device — and still exits 0; pciutils is also a package a minimal
image lacks. `/sys/bus/pci` is the kernel itself.

**The netplan document is generated in two languages and that is temporary.**
`NetworkPlan.ToNetplanYaml` (C#, what `os7-setup` writes) and
`New-NetplanDocument` (PowerShell, what the cmdlets will write) are one
specification written twice — BUILD-NOTES #66's shape, and the failure it makes
is a machine netplan configures with nothing and complains about not at all.
`check-netplan-rule.py` owns the cases and requires the two to agree **byte for
byte**; P3 in
[docs/POWERSHELL-SURFACE-PLAN.md](docs/POWERSHELL-SURFACE-PLAN.md) is the
two-step plan for deleting one of them, and step 2 needs the Mac. The Zfs module checks itself
against **recorded real ZFS output** shipped beside it:

```bash
pwsh -c 'Import-Module ./powershell/Zfs/Zfs.psd1 -Force; Test-ZfsModule'
```
**Backups are sanoid and syncoid, wrapped — not reimplemented.** `powershell/OS7`
decides which datasets, which targets and *whether it actually worked*; the
snapshot policy, the retention thinning and the `zfs send`/`receive` are the
`sanoid` package's, shelled out to (GPL-3.0+, never vendored). The wrapper
exists because **both tools report success in cases where nothing happened** —
sanoid exits 0 after a failed `zfs snapshot`, and its `--monitor-snapshots`
answers from a cache deliberately allowed to be five hours old (#73). So
`Get-OS7BackupStatus` asks ZFS, on the source and over ssh on the target, and
never asks either tool. [docs/BACKUP-PLAN.md](docs/BACKUP-PLAN.md).


**One file defines the release:**
[build/config/os7-release.conf](build/config/os7-release.conf) — the version, the
archive snapshot, and every component version and hash. Nothing else in the repo
may carry a version number or an archive URL. The build turns it into
`/usr/lib/os7/release.json`, `IMAGE_VERSION` in `/etc/os-release`, the ISO
filename and the boot-environment name, so those four cannot disagree. What a
built ISO actually contains is beside it:

```bash
./installer/testing/check-image.py        # seconds, no VM
```

That last one is the check nothing else can make: it reads
`/etc/apt/sources.list` out of the **shipped** image and fails if a single source
escaped the pin. Hook 0075 runs mid-build and cannot see what live-build does to
apt afterwards.

**A person is shown three fields, a machine four** (2026-08-26,
[docs/IDENTITY-PLAN.md](docs/IDENTITY-PLAN.md) §5). `1.0.0 (development)` is
chrome — the title row, `PRETTY_NAME`, `/etc/issue`, the MOTD,
`Get-OS7Version`; `1.0.0.95` is anything that has to tell two builds apart —
dataset names, `IMAGE_VERSION`, the ISO filename, `--version`, the
boot-environment menu, the Complete screen. It is a **display rule, not a second
number**, implemented **four times** — `Model/Release.cs` `Short`/`Full`,
`Get-OS7Version`, `installer/testing/os7version.py` and
`build/lib/version-rule.sh` — so `check-version-rule.py` owns the case table and
drives all four, and says which ones a given run reached. `Get-OS7Version` reads
the same `/usr/lib/os7/release.json` os7-setup and `New-OS7BootEnvironmentName`
read, and its `Drift` is **empty until `-CheckDrift`, never `$false`**.

**And the machine says OS/7 where a person looks, Ubuntu where software does.**
`PRETTY_NAME`, `/etc/issue`, the MOTD header and the GRUB menu are branded;
`NAME`, `ID`, `ID_LIKE`, `VERSION`, `VERSION_ID`, `VERSION_CODENAME`,
`/etc/lsb-release` and `uname` are not, and **`NAME` is on that list because
Microsoft's Arc onboarding script reads it and exits 133 on anything without
`buntu` in it** (#80). Every branded surface reads
`/usr/lib/os7/product` — OS/7's own file — so if `PRETTY_NAME` ever has to be
given back, nothing else changes.

Building `os7-setup` alone, without an ISO:

```bash
docker run --rm --platform linux/arm64 -v "$PWD":/work os7-build:arm64 bash -c \
  'cd /work/installer/src/OS7.Setup && dotnet publish -c Release -r linux-arm64 \
   -p:PublishAot=true -o /tmp/pub && /tmp/pub/os7-setup --self-test'
```

`--self-test` is the first thing to run when anything about Setup looks wrong. It
also runs **inside the chroot during the ISO build** (hook 0080), so a missing
font or palette fails the build rather than a boot.

---

## How work is done here

This is not a style preference; the repo is built on it and the docs assume it.

**Measure, do not assert.** Every claim in `docs/` has a number behind it and
says how it was obtained. When a session finds something, it writes a
`docs/SESSION-*.md` with what was measured, what was *not*, and what it changes
in the plan. Commit messages are long-form: what was found, what it means, what
it changed.

**A diagnostic must not depend on the subsystem it is diagnosing**, and **a
diagnostic must be checked against the thing it claims to check.** Both rules are
in BUILD-NOTES because both were learned by getting a confident, wrong answer.
The recurring shape of the expensive bugs in this repo is: *a program reported
success and the thing it was meant to change did not change.* An exit code is a
diagnostic. So is a log line. Ask the thing itself.

**Spikes are evidence, not templates.** `installer/spikes/` records what was
done and what it taught. Do not "fix" a spike to match a later decision —
`s3-zfs-luks.sh` predates D10 and is meant to.

**`os7-setup` installs a machine that boots** (Phase 3, 2026-08-24). From screen
10 onwards it writes to the disk, and screen 6 is the gate before that. The
proof is `run-phase3.py boot`: a VM with **no ISO attached**, starting the disk
Setup installed. Any claim about the installer that has not been through that is
a claim about code, not about a computer.

---

## The traps that cost the most

Full list and evidence in [docs/BUILD-NOTES.md](docs/BUILD-NOTES.md). These are
the ones a fresh session hits first.

- **#13 — hooks must be at `config/hooks/*.chroot`, FLAT.** Wrong layout and
  live-build runs nothing, prints "Begin executing hooks…", and **exits 0**.
  Never conclude a hook ran because the build succeeded.
- **#12 / #23 — amd64 ISOs cannot be built on Apple Silicon** (ENOSYS in
  debootstrap's tar under Docker emulation), but amd64 **.NET binaries can**. Do
  not generalise the first into the second.
- **#80 — `/etc/os-release` is a folk convention, not a contract.** Three
  Microsoft consumers read three different field sets: Arc's onboarding script
  keys on **`NAME`** and exits 133 without ever reading `ID`; `intune-agent`
  reads `ID`, `VERSION`, `VERSION_ID` **and** `PRETTY_NAME`. D8 branded `NAME`
  because "Intune matches on `ID`" — never verified, and wrong for at least one
  tool. Never protect "the field they match on"; make the brand independent of
  all of them ([docs/IDENTITY-PLAN.md](docs/IDENTITY-PLAN.md) I1).
- **#85 — a theme can be installed, verified, and never loaded.** Hook 0090
  reported the classic desktop verified and every statement was true; the screen
  was Ubuntu's, because `00-os7-classic` set sixty keys and not
  `org.gnome.desktop.session session-name`, and `modes/ubuntu.json` carries its
  own `stylesheetName` that no user theme beats. Same shape as #62: every
  declaration satisfied, and the thing they were about decided elsewhere. The
  second half of the fix is checking that the session the key names **exists** —
  dconf stores any string and GDM falls back silently.
- **#110 — the LOGIN screen reads a different database, and GNOME's documented
  way of branding it does nothing on Ubuntu.** `/usr/share/dconf/profile/gdm`
  has **no `system-db:`** — only `file-db:/var/lib/gdm3/greeter-dconf-defaults`,
  which `gdm.service`'s `ExecStartPre` recompiles from **`/usr/share/gdm/dconf/`**
  at every start. So a keyfile in `/etc/dconf/db/gdm.d/` compiles, stores, and is
  read by nobody. And the Ubuntu logo and the orange accent are *named* in
  `10_ubuntu-settings.gschema.override`, owned by a package
  `ubuntu-desktop-minimal` Depends on: they cannot be removed, only **out-ranked**
  — a dconf value beats a schema default. The check that means anything is a
  CONTROL: ask GSettings through the compiled database, then ask again with the
  keyfile removed and require Ubuntu's answer back.
- **#111 — the login screen came up EMPTY, because the check used a tool the
  greeter does not.** gnome-shell loads the greeter logo through **GdkPixbuf**,
  which decides whether a file is an image by SNIFFING A 256-BYTE PREFIX rather
  than parsing it; a 35-line documentation header put `<svg` at byte 2764.
  `load_file_sync` then THROWS inside `LoginDialog`, mid-construction, so what
  is lost is not the logo but the whole dialog. Hook 0035 had rasterised the
  same file with `rsvg-convert` and reported it green, because rsvg parses and
  never sniffs. Ask which program actually opens the file. (And `--` inside an
  XML comment is illegal, which fails the same way with a different message.)
- **#84 — GNOME 50 will not draw 1-bit text.** `font-antialiasing='none'` was a
  deliberate Windows-2000 choice against a GNOME that no longer honours it: GTK 4
  loses vertical stems, GTK 3 on the same screen at the same size does not.
  Twelve renderings outside the desktop say the font is fine. Never conclude a
  font is at fault before rendering it somewhere the toolkit is not.
- **#86 — `/etc/profile.d` is read by LOGIN shells, and a terminal window is not
  one.** PowerShell greeted every console and ssh login and never once greeted a
  GUI terminal, because a terminal emulator starts bash non-login and
  `/etc/bash.bashrc` on this image sources nothing at all. Fixed with
  `login-shell=true` on gnome-terminal's default profile, so the *same* guarded
  hand-off runs. Hook 0050 now proves it by piping a PowerShell expression into
  `bash --login -i` and requiring the pinned version back.
  **And since 2026-08-27 the ssh half is tested too**, which it never was:
  `check-ssh-login.py` runs a REAL sshd and shows `PS /home/os7admin>` for an
  interactive login and `logout` with the drop-in moved aside as a control. The
  same run proves `ssh host 'command'` stays in **bash** — if that guard ever
  went, the symptom would not be a PowerShell prompt, it would be every scp,
  git and rsync to the machine breaking, with nothing to connect it to a shell
  setting. Writing that check also walked straight into **#16**: the first
  version grepped for a marker the pty had merely ECHOED.
- **#93 — a container image made from an ISO is NOT the ISO.** `os7img:*` is a
  fast way to ask an OS/7 image questions and it may carry anything anybody did
  to it after the ISO was written. One measurement in seven this way was
  contaminated, and it was a PAM stack that read as a serious identity defect;
  two files that `pam-auth-update` writes in one run carried timestamps three
  hours apart, which is what caught it. **`check-image.py` mounts the ISO's own
  squashfs — that is the authority.**
- **#15 — a ZFS root needs `boot=zfs` on the kernel command line**, and nothing
  generates it for you.
- **#16 — driving a serial console:** Enter is `\r`; an unanswered terminal query
  kills PowerShell; and never expect a marker the typed command itself contains,
  or the shell's echo reports success for a command that never ran.
- **#25 — Ubuntu's `setvtrgb.service` replaces the console palette** set on the
  kernel command line, before anything is ever displayed and without an error.
  Ship `/etc/vtrgb` or apply it yourself.
- **#31 — fbcon DEFERS taking the console over** and completes it only when
  something *writes*. Until then tty1 is the dummy device and `KDFONTOP` returns
  ENOSYS. `fbcon=nodefer`.
- **#33 — `Conflicts=` is resolved when systemd builds the transaction;
  `Condition…=` when the job runs.** An enabled unit with a failing condition has
  already conflicted its target away.
- **#43 — in a git WORKTREE, `.git` is a FILE pointing outside the bind mount**,
  so git in the build container cannot answer and every ISO came out `1.0.0.0`,
  commit "unknown". Build through the **Makefile**, which asks git on the host
  (`scripts/os7-source-facts.sh`) and hands the three facts in; `build.sh` now
  refuses rather than inventing a version. Claude Code sessions run in a
  worktree by default, so this is hit on the first build, not the tenth.
- **#45 — a screen must validate only what IT collected.** Screen 6 checked the
  whole plan, including an account nobody had been asked for yet, and screen 7
  was unreachable for a whole commit. `--unattend`, `--storage-only` and the
  screen-walking harness each missed it for a different reason. The whole plan is
  checked once, at `ExecuteScreen.Start`.
- **#74 — `/home/<user>` was NOT on a USERDATA dataset unless the account was
  called `os7`.** `New-OS7Storage`'s `-UserName` defaulted to `os7` and
  `os7-setup` never passed it, so the machine this repo has booted has an empty
  dataset at `/home/os7` and the real home inside the boot environment — where
  `Restore-OS7` rolls it back and no snapshot policy may follow. Fixed in code
  2026-08-26 and **VERIFIED ON A MACHINE 2026-09-07**: `run-phase3.py install`
  and `walk` both passed on the x64 Windows host, and the installed machine
  reads `rpool/USERDATA/os7admin_0f855748 → /home/os7admin` — a dataset of its
  own, not a directory in the boot environment
  ([SESSION-PHASE3-ON-AMD64.md](docs/SESSION-PHASE3-ON-AMD64.md)). Nothing in
  `installer/testing/` had looked at `/home` — which is why an installer that
  passed `run-phase3.py all` still had the bug — and checks 9 and 10 are what
  stop that recurring. They were read off the screen rather than reported by the
  harness, because `boot` cannot see an installed amd64 machine at all (#132).
- **#78 — `useradd -m` does NOTHING when the home directory already exists.**
  It warns, **exits 0**, copies no `/etc/skel` and changes no ownership
  (measured on this image's `passwd`). Since #74's fix the home is always there
  first, so this is the only path an OS/7 install takes: the naive one-parameter
  fix yields a correctly-placed home that is `root:root`, empty, and unwritable
  by its owner. `AccountStep` finishes the job and proves it from `stat`.
- **#79 — the setup medium boots a DESKTOP's background workload while it
  installs, and `loglevel=0` does not keep the kernel off Setup's screen.**
  Both halves measured out of the shipped amd64 squashfs after a 6 GB VM's
  install died at the pool step: the Install entry's `multi-user.target` pulls
  in **39** units and **15** timers — `unattended-upgrades`, six `snapd` units,
  `apt-daily.timer` — onto a medium whose writable root is RAM and which has no
  swap, with `zfs_arc_max` at its default half of memory; and
  `/usr/lib/sysctl.d/55-console-messages.conf` sets `kernel.printk = 4 4 1 7`,
  so `systemd-sysctl` undoes the command line before the first frame. Fixed by
  `os7-setup-quiesce` (a *generator*, so nothing is started and then stopped;
  keyed to `os7.setup=1`, so the live entry is untouched),
  `InstallerEnvironmentStep` (caps the ARC and reads it back), and
  `Terminal.QuietTheKernel`. **Not verified on a machine.**
- **#66 — code that replaces a spike must be DIFFED against it.** The installer's
  TPM step was written from the same notes as `s4-tpm-enroll.sh` and took a
  different route: no LUKS2 token handler in the initramfs, and
  `systemd-cryptsetup attach` instead of `cryptsetup open --token-only`. The
  spike boots; the paraphrase never had.
- **#69 — sealing to PCR 7 from the installer seals against the INSTALLER's
  PCR 7.** The live session boots with `-kernel`; the installed machine boots
  through shim, which extends PCR 7. Same TPM, different measurement, and
  `cryptsetup` says "TPM policy does not match current system state".
  **This paragraph then said "enrolment belongs on FIRST BOOT" and that was the
  HARNESS talking** (measured 2026-09-08, #100): PCR 7 measures the Secure Boot
  policy and the CERTIFICATE shim validated with, not the binary — which lands
  in PCR 4 and is not sealed to. Boot the medium the way a person does, through
  shim, and the live session's PCR 7 equals the installed machine's: the
  install-time seal opens on the first boot, twice, in
  `./installer/testing/run-secureboot.py`. What still moves PCR 7 for real is a
  shim or `dbx` update after the install (S6, and `run-secureboot.py policy`),
  so the UL1 firstboot re-seal keeps its job — as a belt for a policy CHANGE
  rather than for every install. Under `-kernel` shim never runs at all, which
  is why spike S4 worked and every harness that boots that way saw the other
  answer.
- **#67 — `10_linux_zfs` lists ONE boot environment per machine without zsys.**
  Its `history` section is zsys-only, and the running environment always sorts
  first, so a second one can never appear in a menu generated from the first.
  OS/7 writes its own entries (`/etc/grub.d/09_os7-boot-environments`), built by
  substitution into the running entry.
- **#65 — `$from` IS the `-From` parameter.** PowerShell variable names are
  case-insensitive and a typed parameter coerces silently, so a hashtable
  assigned to `$from` became the string "System.Collections.Hashtable". Never
  reuse a parameter name for a local. `installer/testing/check-be-logic.py`
  finds this class in seconds instead of a VM cycle.
- **#64 — an early `exit 0` in an initramfs script is invisible.** The TPM
  handler asked for `/usr/lib/systemd/systemd-cryptsetup`, which is
  `/usr/bin/systemd-cryptsetup` on resolute, and gave up silently on every boot
  while three checks reported it present. Search for a binary, never name it,
  and say why you gave up.
- **#63 — a `zfs clone` does not carry the origin's local properties**, and
  `canmount` does not inherit at all, so a cloned boot environment comes out
  `canmount=on mountpoint=none` — mountable over the running root, and invisible
  to `10_linux_zfs`, which finds boot environments by `mountpoint=/`. Set both
  explicitly and ask ZFS back.
- **#62 — the package lists do not decide which kernel is installed.** In
  `--mode ubuntu` live-build derives `LB_LINUX_PACKAGES="linux"` and installs
  `linux-generic` beside whatever the lists name, so swapping the list entry
  removed nothing and the build was green. Set `--linux-packages` in
  `auto/config`, and read `config/chroot` back — the same rule as #36.

---

## Repository layout

```
build/                      the ISO: live-build config, hooks, and build.sh
  config/auto/config        live-build configuration (DISTRIBUTION=resolute)
  config/hooks/             common hooks, FLAT (trap #13); hooks-amd64/ for x86
  config/package-lists/     common; -amd64/ and -arm64/ for the split
  config/includes.chroot/   files copied verbatim into the image
  lib/build-console-font.sh Fixedsys TTF -> two PSFs, coverage and shape asserted
                            (os7-setup's font, D9)
  lib/build-installed-console-font.sh
                            Cascadia Mono .deb -> two PSFs (the INSTALLED
                            console, D15). A second route because otf2bdf
                            cannot reach an 8x16 cell from that font (#52)
  lib/cellfont.py           rasterise an outline font into an EXACT console
                            cell and write PSF2; skips what the cmap lacks (#57)
  lib/psf.py                the font subset table, the fixes, and the guard -
                            shared by both fonts, deliberately
  lib/palette.py            the palette, and D5's contrast check
  lib/brand.py              the mark's generator: reads brand/os7-wordmark.svg,
                            refuses anything that is not its four shapes,
                            derives the white variant and the tile, and holds
                            BR4's contrast numbers. Imports palette.py for the
                            field colour rather than spelling it twice
  lib/brand_raster.py       the boot splash's renderer: the master's shapes as
                            polygons, filled with exact coverage, written and
                            read as PNG. Pure python and only + - * / sqrt, so
                            a sprite re-rendered on any host has the same
                            PIXELS - which is what the checks compare
  config/os7-release.conf   THE PIN: version, archive snapshot, component hashes
  config/hooks/0075-*       turns the pin into os-release, release.json and the
                            package manifest - and checks what it wrote
  lib/efi-remaster.sh       neither arch gets a usable bootloader out of
                            live-build; this makes the ISO boot, and owns
                            and owns the ISO's GRUB menu
installer/
  SETUP-PLAN.md             the installer design. Authoritative.
  src/OS7.Setup/            os7-setup itself
  assets/                   the systemd unit
  spikes/                   Phase 0 spikes: evidence, not templates
  testing/                  the VM harness: vmconsole (serial), vmscreen
                            (framebuffer, QMP, reading the screen back through
                            the console font), run-phase1.py
brand/                      THE MARK (docs/BRAND-PLAN.md). os7-wordmark.svg
                            is the logo - the website's drawn wordmark, four
                            shapes, no <text>, no font; the white variant and
                            the tile beside it are GENERATED by
                            build/lib/brand.py and never edited. The website
                            copies from here (BR3), not the other way round.
                            The icon LOGO=os7 names, the login lockup and the
                            boot splash's sprites (os7-console) are its output
                            since 2026-10-29
src/                        OS/7's own GUI applications and the design system
                            they share (docs/GUI-APPS-PLAN.md). NOT
                            installer/src/, which is os7-setup's and is NativeAOT
                            because it must run with .NET deleted
  Directory.Packages.props  the Avalonia version, ONCE. The authoritative home
                            is the pin (C14) and this says so at length; moving
                            it belongs to the release that first carries the
                            component
  OS7.Ui/                   the design system: LEONARDO ON AVALONIA'S FLUENT
                            THEME since 2026-12-01 (G8b). Theme/Tokens.axaml,
                            FluentPalette.axaml, LeonardoTokens.cs and
                            Brand/UpInBlue.axaml are GENERATED by
                            build/lib/leonardo.py and held byte for byte by
                            check-gui-tokens.py; Os7Theme.axaml carries the
                            content layer (type roles, panes, status dot).
                            About/ is every application's main menu and About
                            window (G8c): the version asked of Get-OS7Version,
                            up in blue's wordmark from Leonardo's brand/ files.
                            BevelBorder and the Windows 2000 constants are gone
  OS7.Shell/                the ONE channel from an application to the
                            PowerShell surface (G4). Small, and shared rather
                            than copied because everything it gets right was got
                            wrong first and cost a machine run: PlainText
                            rendering (a window drew `[31;1m` at an operator),
                            an ANSI strip as the belt, NormalView (PowerShell's
                            default renders a `throw` as a SOURCE EXCERPT with
                            the sentence in `| ` fragments beneath it, #163), and
                            Message, which drops what NormalView appends and the
                            OS7-STEP progress lines - never "the first line",
                            because a refusal may be several on purpose
  OS7.App.SoftwareUpdate/   the first application. amd64 GUI only. It implements
                            no policy: Applicable is READ off Get-OS7Release and
                            never recomputed, and the update runs in
                            os7-update@<version>.service so the app never has
                            root. --self-test is 60 decisions with no display
  OS7.App.Containers/       the third, and the first whose cmdlets were built
                            FOR it (docs/CONTAINERS-PLAN.md CT9-CT12):
                            Computer Management's idiom for one engine. Every
                            word it shows is a cmdlet's, through ONE verb table
                            (Invoke-OS7ContainerVerb) that its root helper ends
                            in too; check-gui-logic.py holds the window's copy
                            of the verbs equal to the module's, class for
                            class. The details pane renders the cmdlet's
                            object. --self-test is 60 decisions with no display
  OS7.App.Versions/         the second. `os7-versions <path>` is the WHOLE
                            contract with whatever file manager is installed
                            (V3), and the window decides nothing a cmdlet has
                            not: it calls Get-OS7FileVersion for what to show
                            and Restore-OS7File to put one back - no copy, no
                            rename, no snapshot of its own. Four of its files
                            LEFT when V18 made it ask rather than compute.
                            --self-test is 70 decisions with no ZFS and no
                            display
powershell/Directory/       the GENERIC directory layer (P2-directory). LDAP
                            over System.DirectoryServices.Protocols, which ships
                            inside pwsh and needs no Add-Type, plus realm
                            membership through adcli, kinit and getent. Knows
                            nothing about Active Directory's POLICY and nothing
                            about OS/7
powershell/Net/             the GENERIC network layer (P2). Knows netplan,
                            iproute2, networkd, NetworkManager and resolved;
                            knows nothing about OS/7. New-NetplanDocument is the
                            PowerShell half of the two-language renderer P3 is
                            collapsing
powershell/Time/            the GENERIC clock layer (P2). chrony's CSV (-c, so
                            no table parsing), the /etc/localtime symlink and
                            the /etc/adjtime RTC question. NTP servers go in
                            sources.d, NOT chrony.conf - measured
powershell/OS7/             the OS7 module - ONE source. It reaches an image as
                            the os7-module .deb (hook 0022) and NOT by staging;
                            build.sh stages the tests/ fixtures alone
  OS7.Backup*.ps1           backup: policy, targets, restore, self-test. Four of
                            the TWENTY-THREE files DOT-SOURCED by OS7.psm1, so a
                            copy that took the .psm1 alone is a real failure
                            mode - hook 0060 names all twenty-three, and so does
                            the .deb content check since the 2026-08-28 merge.
                            THIS NUMBER HAS BEEN WRONG SEVEN TIMES: it said
                            "four ... all five" while the file said FOURTEEN
                            sixty lines below it; FOURTEEN again when
                            OS7.ScheduledTask.ps1 made it fifteen; FIFTEEN
                            until 2026-09-09, by which point AccountLockout,
                            RemoteDesktop and SecureBoot had made it eighteen;
                            EIGHTEEN for the rest of that same day, until
                            OS7.Compat.Windows.ps1 made it nineteen; and
                            and NINETEEN until 2026-09-14, when it was wrong
                            by TWO at once and in two directions: OS7.Storage.ps1
                            and OS7.Automation.ps1 landed the same afternoon,
                            from two sessions in one worktree, and each edited
                            the four asserted places without either touching
                            this line. The correct number was twenty-two and
                            BOTH sessions' first correction of it said twenty.
                            OS7.Container.ps1 made it TWENTY-THREE on
                            2026-10-29, and this line moved in the same commit.
                            check-module-parts.py caught every asserted list;
                            this sentence is the one thing it cannot hold, which
                            is the argument for reading it as a map and asking
                            the check for the number.
                            SINCE 2026-09-09 IT IS CHECKED:
                            installer/testing/check-module-parts.py requires
                            the .psm1 foreach, hook 0060, the .deb's required
                            paths and the directory itself to name the same set,
                            so the next one to add a file cannot get three of
                            four right. The number in this sentence still has
                            nothing checking it, which is why the check exists
                            and this table should be read as the map it is
powershell/Docker/          the GENERIC container layer (CONTAINERS-PLAN CT4):
                            the Engine API over its unix socket, NEVER the
                            docker CLI - which exits 0 for a start that started
                            nothing, where the API answers 304. The version is
                            negotiated, and the range it will speak is held
                            EQUAL to its recordings of real engines in
                            tests/fixtures. One function reaches the engine,
                            Invoke-DockerApi, and it is not exported
powershell/Hardware/        the GENERIC hardware layer (P2). PCI and USB from
                            SYSFS - not lspci, which drops its Module: lines and
                            exits 0 when libkmod fails. DKMS, modprobe,
                            ubuntu-drivers and hw-probe, wrapped. Knows nothing
                            about OS/7: which state a device is in is a product
                            judgement and lives one layer up
powershell/OS7/             the OS7 module - ONE source, staged by build.sh
  OS7.Backup*.ps1           backup: policy, targets, restore, self-test. Four
                            files DOT-SOURCED by OS7.psm1, so a staging that
                            copied the .psm1 alone is a real failure mode -
                            hook 0060 checks all five
  OS7.Home.ps1              where a home directory lives, and the migration for
                            machines installed before Setup passed -UserName
                            (#74). Dot-sourced too - it was the fifth of five
                            when this table was written, and is one of nineteen
  OS7.Network.ps1           the network as an operator asks about it: Get-/Set-
                            OS7NetworkAdapter, Get-OS7NetworkConfiguration,
                            Test-OS7Network, Get-OS7Endpoint. Set- verifies by
                            asking ip and ROLLS BACK when nothing came up;
                            RollbackFailed is the outcome that must never be
                            quiet. The endpoints are a DATA FILE beside the
                            module (sovereign clouds have other hostnames).
                            Contains NO call to ip/netplan/nmcli - that is P2 and
                            check-layering.py holds it. The first code here that
                            says L28 out loud: a netplan document matching no
                            adapter on this machine is REPORTED, where netplan
                            accepts it in silence
  OS7.Time.ps1              the clock as an operator asks about it. Carries the
                            one piece of OS/7 policy here: FIVE MINUTES, the
                            Kerberos skew, past which a clock problem presents
                            as a failed sign-in
  OS7.Directory.ps1         the admin session: which controller, and who the
                            SERVER says you are (RFC 4532 - a bind that raised
                            no exception is not proof of identity, and that is
                            what catches a fall back to anonymous). The
                            credential is used and then forgotten; a session
                            that could re-authenticate is a password at rest
  OS7.DirectoryObject.ps1   users, groups, computers and OUs - and raw filters,
                            DNs and attribute names beside them, because a
                            curated directory surface that cannot be escaped
                            would have to be complete
  OS7.Domain.ps1            the join, the logon policy and Kerberos tickets.
                            Domain users' homes are put OUTSIDE the boot
                            environment, which is #74's shape in a second place
  OS7.ScheduledTask.ps1     the Task Scheduler question, answered over systemd
                            timers (P9, the #113 fix): Get-/Enable-/Disable-/
                            Start-/Register-/Unregister-OS7ScheduledTask.
                            Healthy names the enable-without-start trap (#115),
                            disabled tasks stay listed (#116), run-now starts
                            the SERVICE, and Unregister refuses anything not
                            named os7-task-* BEFORE touching systemd
  OS7.Compat.Windows.ps1    the Windows names PowerShell does not ship on
                            Linux, as FUNCTIONS with Windows' parameters and
                            Windows' output columns (P1a). SECOND TO LAST of the
                            nineteen, because it calls across nearly all of
                            them. Two of its fourteen shadow a cmdlet that
                            EXISTS - Restart-/Stop-Computer, which run
                            `shutdown` with no arguments and therefore power the
                            machine off (#142)
  OS7.Device.ps1            the DEVICE MANAGER, and the update train's driver
                            gate. The default view hides working devices on
                            purpose (P10): a wall of forty devices in equal weight
                            is what `lspci -k` already is. Get-OS7DriverRegression
                            is what Update-OS7 asks before it activates anything
  OS7.Automation.ps1        the automation host (docs/AUTOMATION-PLAN.md phase
                            1): secrets sealed by systemd-creds, the job
                            journal, the job contract, named locks, per-job
                            Kerberos caches and notification. AU1 is its line
                            and it is decidable by grep - no cmdlet here
                            contains `approval`, `target system`, `role`,
                            `entitlement` or `connector`, and
                            check-automation-logic.py holds that at 0.
                            Start-OS7Job is os7-update@'s proven pattern
                            WIDENED, not a second job starter: a packaged
                            template unit, Start-SystemdUnit, polkit, the
                            journal. The fence lives in the PACKAGE
                            (build/packages/os7-automation), where it is
                            signed, readable and rolled back with the release;
                            only the per-run drop-in is written at run time
  OS7.Container.ps1         containers as an operator asks about them
                            (docs/CONTAINERS-PLAN.md CT6, CT8): what needs
                            attention by default, a published port in words,
                            and a read refused in #148's words, because the
                            engine's socket is root's. Since 2026-10-30 also
                            images, volumes, networks, applications, the
                            clean-up, New-OS7Container, the host role, the
                            operators and the window's verb table. No call to
                            `docker` and no request to the socket - P2-docker
  OS7.Update.ps1            the update train: Update-OS7, Get-OS7Release,
                            Set-OS7UpdateChannel, Test-OS7Update. LAST of the
                            TWENTY-THREE dot-sourced files, and last because it
                            calls every helper above it and PowerShell defines
                            functions as the script runs - which is the one
                            thing about the list that is ORDER and not a set,
                            so check-module-parts.py compares membership and
                            leaves the ordering to this comment
build/packages/             OS/7's own .debs (C7). Each is a control.in plus an
                            optional tree/; build/lib/build-os7-packages.sh
                            builds them from the SAME sources build.sh stages
                            from, and build-os7-repo.sh signs a suite over them
  os7-release/tree/usr/lib/os7/migrations/README
                            the migration contract C10 asked for and no document
                            had written down: <version>/<chroot|firstboot>/NN-name
build/config/includes.chroot/
                            files copied verbatim into the image: the console
                            defaults, and the os7-backup units and their scripts
docs/                       plans, handoff, build notes, session results
out/, .vm/                  artefacts and VM state. Both gitignored.
```

**The website is NOT in this repository.** `web/` was here from 2026-08-27 to
2026-08-28 and now lives in **`upinblue/os7-web`**, which is PRIVATE while this
one is public. The pages' history went with it. Nothing here depends on it, and
the reverse dependency is one way and worth knowing about: `tools/prepare-
images.py` over there reads **this** repository's gitignored
`out/screenshots`, and `tools/publish-release.py` is pointed at ISOs in
`out/`, both assuming the two checkouts are siblings.

Two things over there that this repository will eventually meet. Its
`infra/main.bicep` creates a second blob container, `repo`, on the same storage
account as the ISOs, for the signed suite `build/lib/build-os7-repo.sh`
produces — so when `OS7_REPO_URI` in the pin finally points somewhere, that is
where. And the storage account name is unchosen: it lands in every published
download URL and in the apt source of every installed machine.

**arm64 and amd64 are different products** (DECISIONS): arm64 is server-only — no
GNOME, no Edge, no Intune — because Microsoft ships no arm64 desktop stack.
That split is still true. **"Everything proven is arm64 only; no amd64 ISO has
ever been built" was this line until 2026-08-28 and had been wrong for days** -
amd64 ISOs are built routinely on the x64 Windows host, four of them carried the
update train through its gate, and `out/` holds several
([SESSION-AMD64-ON-WINDOWS.md](docs/SESSION-AMD64-ON-WINDOWS.md),
[SESSION-UPDATE-DELIVERY.md](docs/SESSION-UPDATE-DELIVERY.md)). What is arm64-only
is the DESKTOP evidence and every `run-*.py` harness except `run-s5.py`,
`run-phase3.py` (`install` and `walk`; not `boot`, #132) and
`run-secureboot.py` — and the last of those inverts the usual direction:
**Secure Boot on a machine is measured on amd64 and UNMEASURED on arm64.**
Its MEDIUM is no longer behind, though: `OS7-1.0.0.194-arm64.iso` carries
the signed chain and `check-image.py arm64` passes on it, both produced on the
Windows box under emulation (#140). What arm64 owes is a BOOT, which needs
HVF and therefore the Mac.
