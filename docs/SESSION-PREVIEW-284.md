# Session — 1.0.0.284, the seventh preview: vendor sources with Tailscale, Leonardo, the apps' main menu, one Containers sign-in, and the second update from one published release to the next

**2026-12-01.** The owner asked for a new release that existing machines can
update to, and for the commands to do it. Scope chosen: the complete road
including the upload (the signature and the upload typed by the owner, §6); the
whole working tree in one commit; version `1.0.0.<build>`, channel `preview`, the
pin unchanged. Everything below was measured on the x64 Windows host. arm64 was
built and checked as a medium and not booted.

| | |
|---|---|
| version | `1.0.0.284` (preview) |
| commit | `d7ec386` — clean tree; `git rev-list --count HEAD` = 284 |
| archive snapshot | `20261109T000000Z` (unchanged from 1.0.0.277) |
| supersedes | `1.0.0.277` |
| tag | `v1.0.0.284-preview` on `d7ec386` |

## 1. What is in it

Everything since `7e5b516` (1.0.0.277), as the commits say:

* **Vendor package sources and the Tailscale role** (`f8e9270`, `6681515`): a
  vendor's repository is registered, not written; Tailscale is the first role on
  it, and `run-tailscale.py` drives it end to end against a local Headscale.
* **The desktop and OS/7's apps speak Leonardo** (`68accb3`), **and every app has
  a main menu and an About window** (`a935e19`).
* **The Containers window asks once** (`320d5ee`): one polkit sign-in per window,
  and removing is confirmed by the window.
* **The administrator manual's chapter 13** on vendor software, pictures typed at
  a machine (`d7ec386`). That commit also carried the uncommitted working tree
  of the day, which is why "all in one commit" is one commit.

## 2. The commit, and a rule that bit once

The pin did not change, so the release is the tree. The working tree held
uncommitted docs, manual and module changes; they went in as `d7ec386`.
`check-module-parts.py` was red first: seven files had CRLF in the working tree
(CLAUDE.md, the container helper and its polkit policy, CONTAINERS-PLAN.md,
`check-container-session.py`, `SelfTest.cs`, `ContainerChannel.cs`). The content
in git was already LF (#70); converting the working copy made the check green
(45 ok) and `git add -A` left the tree clean. **Nothing may be committed between
this commit and the last built artefact**, or the two architectures get
different build numbers; nothing was.

## 3. The media

* `OS7-1.0.0.284-amd64.iso` — 3,476,664,320 bytes, sha256
  `6c47fafba23c31dbf028b23634d4114be93f6975912c8d43a8877b4af72357f3`
* `OS7-1.0.0.284-arm64.iso` — 1,839,738,880 bytes, sha256
  `de7c42a7905d80530659cd69979ebb656cfa3c5af8ef8c813e356a338ba881a1`

The first amd64 build container died with `Unable to locate package live-build`
(exit 100): `archive.ubuntu.com` and `security.ubuntu.com` were unreachable from
this host while the snapshot, ports and kernel.org mirror answered. The owner
chose to wait; the rebuild after the network answered was green. arm64 ran
emulated, the binfmt registration was checked first (#140).
`check-image.py amd64` and `check-image.py arm64`: no failure on either
(the syntax is the positional architecture, not `--arch`).

## 4. The gate

`run-s5.py all` on amd64: **install, boot, cycle, update and timer all PASS.**
Its update phase builds an internal 1.0.0.285 test release; it does not change
the git state (the commit count stayed at 284, the tree clean).

## 5. The rehearsal (RELEASE-PROCESS step 5b)

The repository was cut into `out/cut-284/os7-repo` on top of the published state
of 1.0.0.277 (compared with the live index first: identical), development-signed,
14 index entries.

* **1.0.0.277 → 1.0.0.284: passed.** `Update-OS7` reported applied and
  activated; after the reboot the machine ran 1.0.0.284 (kernel 7.0.0-43,
  PowerShell 7.6.9) with no failed units, and 277 stayed as a boot environment.
* **1.0.0.272 → 1.0.0.284: NOT measured.** The bench `p272` stalled after the
  passphrase in four attempts, one of them without the GUI — the signature
  BUILD-NOTES #188 describes (systemd's terminal queries, a race). The update
  was never started, so there is no result in either direction. The train is
  the same one 277 → 284 exercised (a full release, not a delta), which is an
  argument and not a measurement. The owner accepted the 277 test as enough.

## 6. Published (RELEASE-PROCESS steps 6–8)

1. **Step 6**, typed by the owner in an interactive WSL shell:
   `scripts/sign-release.sh out/cut-284/os7-repo 1.0.0.284 preview`. Asked back
   afterwards from outside the script: both descriptors carry the release key
   (`E39B3127…B3F5FAF9`) and `development: false`; `index/preview.json.asc`,
   `InRelease` and `Release.gpg` each give a VALIDSIG for that key alone.
2. **The upload script.** `publish-272.sh` and `publish-277.sh` had been lost
   with their scratchpads. 272's was recovered byte for byte from its session
   transcript and moved on to `D:\OS7\work\publish-284.sh` (version, commit,
   tree). Its `--check` first said the index was *not* signed by the release key:
   the script gave `gpgv` the keyring as a process substitution, which `gpgv`
   does not read under WSL, so a signed index reported as unsigned. It now writes
   a keyring file; the check says what the signature says, and step 6 is skipped
   instead of asking for the key's passphrase again. The script is not in the
   repository (it holds the host layout of the credentials).
3. **Step 8**, typed by the owner: the payload to the Storage Box, the images to
   the webspace over SFTP, read back and hashed, the index last.
   1.0.0.277's images came off the webspace because the 10 GB package holds one
   release.

`tools/publish-release.py` in `os7-web` was run **before** the upload, because
the script reads `SHA256SUMS` from it; its output (`releases.json`, `.htaccess`,
the download cards) was committed after, together with the two manual PDFs under
`manual/1.0.0.284/`: `35a38bb`. The deploy "Publish os7.org" succeeded.

## 7. Asked back from outside (step 10)

Over the read-only account: `index/preview.json`, `index/preview.json.asc`,
`dists/os7-1.0/{InRelease,Release,Release.gpg}` and both descriptors answer 200;
the index equals the local one; one VALIDSIG each from the release key; `Release`
says `Version: 1.0.0.284`; both descriptors say `development: false`. In a clean
`ubuntu:26.04` container with the key and the credential, `apt-get update` reads
the signed `InRelease` and `apt-get install -s os7-server=1.0.0.284` plans
`os7-release`, `os7-console`, `os7-powershell`, `os7-module`, `os7-base` and the
rest at 1.0.0.284.

## 8. What is not done, and what is owed

* **The ISO download through os7.org was not fetched.** From this host the name
  resolves through a resolver that does not answer for it (the DNS caveat in
  RELEASE-PROCESS §3 step 8); the images' hashes were read back off the webspace
  by the upload script, the public path was not exercised.
* **The update from 1.0.0.272 and from any machine other than the bench's 277.**
  The bench's boot stall (#188) is why, and `os7lab.py down` on a stalled machine
  can block on ACPI.
* **UL6, the archive of the `.deb`s per release** (RELEASE-PROCESS step 7), was
  not made: no tool builds it, as for every earlier release. The reproducibility
  claim still rests on `snapshot.ubuntu.com`.
* **The desktop's Leonardo look was not looked at on this medium**, and arm64 was
  not booted.
* **`dists/os7-1.0/Release` says `Valid-Until: Thu, 31 Dec 2026 17:25:17 +0000`**
  (the cut was made 2026-12-01): after that date apt refuses the suite until a
  new cut is signed. Whether the signed descriptors carry a shorter window was
  not asked.
