# 13 Software from vendors

Some of the software an OS/7 machine needs is not OS/7's to ship: a VPN
client, a monitoring agent, a vendor's management tool. Its maker publishes it
in an apt repository of their own and releases it on their own schedule. OS/7
lets such a repository onto a machine as a **registered source**, and
Tailscale is the first piece of software that arrives that way as a finished
role (13.5 onwards).

Every command in this chapter that changes something needs an elevated
session — see *Elevation* in chapter 1.

## 13.1 What a registered source is

A vendor's own installation instructions usually come down to two steps: put
their key where apt reads it, and add their repository to
`/etc/apt/sources.list.d/`. That works, and it gives the repository more than
anybody meant to give it. apt will then take **any** package from it — a newer
build of a system library too, if the vendor ever publishes one — and every
update of the machine draws on it, with nothing recording what came from
where.

A registered source is the same repository with limits written around it:

| What | Where | What it does |
|---|---|---|
| the vendor's key, **checked against a fingerprint** before anything is written | `/etc/os7/keyrings/<name>.gpg` | a key that is not the one named is refused, and nothing is left behind |
| the repository, signed by exactly that key | `/etc/apt/sources.list.d/os7-vendor-<name>.sources` | |
| an apt preference | `/etc/apt/preferences.d/os7-vendor-<name>.pref` | **only the packages named** may come from this host; everything else it offers is at priority −1 — never installed, never an upgrade |
| a record | `/etc/os7/package-sources/<name>.json` | what was admitted, by whom and when |

Before it returns, registering updates this one source's index and requires
the signature to verify. A repository that signs with a different key from
the one pinned is taken out again, and the command fails. One that cannot be
reached at all stays registered and says it is not verified yet.

## 13.2 The sources on this machine

```powershell
Get-OS7PackageSource
```

![The registered sources: the key, whether the index verified, and what the source supplies on this machine.](images/v0-package-sources.png)

`KeyringIntact` says whether the key on disk is still exactly the one that was
admitted. `Verified` and `VerifiedAt` say whether the index verified the last
time it was asked — and, if it no longer does, since when. `Installed` is what
this source supplies that is on the machine, `Updates` what it would move.
Asking fetches nothing. When something is wrong, `Attention` says what, and
which command answers it.

`-All` lists every other apt source on the machine as well, each with a class:

```powershell
Get-OS7PackageSource -All | Format-Table Name,Class,Enabled
```

![Every apt source on the machine, classified.](images/v1-package-sources-all.png)

| Class | What it is |
|---|---|
| `Release` | the pinned Ubuntu archive and the OS/7 repository. `Update-OS7` writes them |
| `Image` | vendor sources the installation medium shipped — on amd64, Microsoft's for Edge, VS Code, the Intune portal and the Azure CLI. They are not confined, and `Attention` says so |
| `Registered` | the ones this chapter is about |
| `Unregistered` | anything else: a file somebody added by hand. It takes part in every update with nothing limiting it, and `Attention` says that too |

> **One unregistered file stops every update**: a file that names the same
> repository as a registered source **with a different key**. apt then refuses
> to read any source at all (*Conflicting values set for option Signed-By*).
> `Get-OS7PackageSource -All` names the file, `Register-OS7PackageSource`
> refuses to register beside it, and `Update-OS7` refuses until one of the two
> is gone.

## 13.3 Registering a repository

A source the release already describes — Tailscale's is one — takes only its
name:

```powershell
Register-OS7PackageSource -Name tailscale -FromRelease
```

The release supplies the address and the key's fingerprint, the vendor the
version. Any other repository is named in full:

```powershell
Register-OS7PackageSource -Name example `
    -Uri https://pkgs.example.com/ubuntu -Suite resolute `
    -KeyUri https://pkgs.example.com/key.gpg `
    -Fingerprint 0123456789ABCDEF0123456789ABCDEF01234567 `
    -Package example-agent
```

| Parameter | What it is |
|---|---|
| `-Fingerprint` | the key's fingerprint, **from the vendor's documentation** — read there, not out of the key file it is meant to check |
| `-KeyUri` / `-KeyFile` | where the key comes from: an `https` address, or a file you already have |
| `-Package` | the packages this source may supply |
| `-UpdatePolicy` | `Follow` (the default) lets the daily timer move them forward (13.4); `Manual` leaves that to you |

Registering admits; it installs nothing. `apt install example-agent` does, or
the role's own command where there is one.

Removing a source:

```powershell
Unregister-OS7PackageSource -Name example
```

It refuses while a package from that source is still installed: without its
source a package stays at its version for good, and nothing says why.
`-Force` leaves it there on purpose.

## 13.4 Keeping it current

A vendor's software follows the vendor's versions, not the release's. Two
things move it.

**Every update.** `Update-OS7` (chapter 6) takes the registered sources into
the new boot environment. Each source's key is read back first; a source whose
key no longer matches is left out of that update rather than trusted. The
result names every vendor package that changed version in `VendorPackages` —
the package, from which version to which, its source and the source's class —
and the same lines go into the update log.

**Between releases, a timer.** `os7-vendor-update.timer` runs once a day and
moves the registered packages forward **in place**: for each source whose
policy is `Follow`, the key is checked, that source's index is updated on its
own and must verify, and then only the packages this source supplies and that
are installed are upgraded. Never a full upgrade: the Ubuntu archive moves
with a release and not between them.

```powershell
Get-OS7ScheduledTask os7-vendor-update.timer
```

![The daily vendor update, as a scheduled task.](images/v2-vendor-timer.png)

`NextRun` and `Healthy` are the answer to whether it will run. `StartupType`
reads `disabled`, as it does for the update check in 6.8: the package wires
both timers into `timers.target` itself rather than through `/etc`, and the
column comes from `systemctl is-enabled`, which only looks in `/etc`.

What moved is written to `/var/log/os7/vendor-update.log`, outside the boot
environment. The same run, by hand:

```powershell
Update-OS7PackageSource -All
Update-OS7PackageSource -Name tailscale     # also for a source set to Manual
```

Because the timer works in place and not in a new boot environment, a
`Restore-OS7` takes a vendor package back to the version the older environment
had. The next run of the timer moves it forward again.

## 13.5 Tailscale: installing

Tailscale joins machines into a private network — a *tailnet* — over
WireGuard, wherever they are. On OS/7 it is a role: it is not on the
installation medium, it is installed on purpose, and its version follows
Tailscale's stable channel.

```powershell
Install-OS7Tailscale
```

The command asks for confirmation first. In the picture `-Confirm:$false`
answers in advance, and the result goes into `$r`, so what is on the screen is
the steps as they happen:

```powershell
$r = Install-OS7Tailscale -Confirm:$false
```

![Install-OS7Tailscale on a machine without it, step by step.](images/v3-tailscale-install.png)

What it does, in this order — and the order is the point:

1. It creates `rpool/DATA/lib/tailscale` and mounts it at `/var/lib/tailscale`
   **before** the package exists. That directory holds the machine's identity
   in the tailnet, its private key included. On a dataset of its own it stays
   the same through updates and rollbacks (13.9), and it is deliberately
   **not** in the backup policy: a node key restored onto a second machine
   makes two machines with one identity.
2. It registers Tailscale's repository from the release (13.3). Only the
   package `tailscale` may come from it.
3. It installs the package.
4. It starts the daemon with Tailscale SSH and Tailscale's own updater **off**
   (13.7).
5. It records the package set, so the next update does not call the new
   package drift.
6. It asks every one of these back. `Checks` in the result is that list, each
   with its own answer — 13.8 shows it for an adoption.

Run again on a machine it set up, it changes nothing and checks again.

After the installation the machine is in no tailnet yet:

```powershell
Get-OS7Tailscale
```

![Installed, not logged in — and Attention says how to log in.](images/v4-tailscale-needslogin.png)

`Attention` names what is missing and the command that answers it. An empty
`Attention` means there is nothing to do.

## 13.6 Logging in

There are two ways, and both end with the daemon's own word: `BackendState`
`Running`, and an address in the tailnet.

**With an auth key**, for a machine nobody sits in front of. The key is made
in the tailnet's administration — Tailscale's admin console, or the control
server's own command. On OS/7 it goes into the **secret store** first, sealed
to this machine's TPM, and it is never typed on a command line:

```powershell
New-OS7Secret -Name tailscale-authkey -Value (Read-Host -AsSecureString -Prompt 'Auth key')
Get-OS7Secret tailscale-authkey
```

![The secret store shows a secret's name, how it is sealed and when it was made — never its value.](images/v5-secret.png)

```powershell
Connect-OS7Tailscale -AuthKeySecret tailscale-authkey
```

The key does not leave the store as a value: a job receives it as a file and
hands `tailscale up` the file's path. A machine that logs in to a control
server other than Tailscale's — a self-hosted Headscale — names it with
`-LoginServer`. The picture is from such a machine:

```powershell
$ls = 'https://headscale.os7.test:8443'
Connect-OS7Tailscale -AuthKeySecret tailscale-authkey -LoginServer $ls
```

![Logged in from the secret store: Running, an address in the tailnet, Tailscale SSH and the updater off.](images/v6-tailscale-connect.png)

A secret that does not exist is refused by its name. A key the control server
does not accept ends with the login's own reason — for example:

```
…the login job tailscale-login-14f6a2cd failed: tailscale up did not log in:
backend error: handling register with auth key: failed to parse auth-key: key
too short, expected at least 77 chars after prefix, got 32
```

A **tagged** auth key makes a node whose key does not expire. With an untagged
key the node's key expires on the tailnet's schedule, and `Attention` says so
fourteen days ahead.

**By URL**, when a person is there:

```powershell
Connect-OS7Tailscale
```

The command prints a login URL and waits — up to `-TimeoutSec`, five minutes
by default — for somebody to open it and approve the machine. The URL appears
after about ten seconds. `-NoWait` returns it at once; the login then
completes whenever the person gets there, and running `Connect-OS7Tailscale`
again afterwards does what 13.7 describes.

`-Hostname` sets the node's name, `-AdvertiseTag` its tags, `-AcceptDns`
whether it uses the tailnet's DNS.

Leaving the tailnet:

```powershell
Disconnect-OS7Tailscale            # down: still enrolled, not connected
Disconnect-OS7Tailscale -Logout    # out of the tailnet altogether
```

## 13.7 What OS/7 switches off, and how it says so

After every login OS/7 switches two of Tailscale's features off, and
`Set-OS7Tailscale` can only ever switch them **off**:

* **Tailscale SSH** answers on port 22 of the tailnet address in place of
  OpenSSH. A command sent over it runs even when the account checks refuse the
  account — an expired account, `/etc/nologin` — and on a domain member those
  checks include Active Directory's logon rules. OpenSSH over the tailnet
  address applies them.
* **Tailscale's own updater** runs apt in the running system, with downgrades
  allowed, beside the update OS/7 already runs for this package (13.4) — at a
  time the tailnet's administrator decides.

It happens after every login because a login replaces the settings
`tailscale up` has no option for; switching them off beforehand would be a
statement the login then undoes.

Whoever wants either of them anyway switches it on with Tailscale's own
command — and OS/7 then says so:

```powershell
tailscale set --ssh=true --auto-update=true
Get-OS7Tailscale | Format-List Attention
```

![Both switched on by hand: each is named, with what it means and the command that switches it off.](images/v7-tailscale-attention.png)

```powershell
Set-OS7Tailscale -TailscaleSsh $false -TailscaleAutoUpdate $false
```

![Switched off again — the answer is the daemon asked afterwards, not an exit code.](images/v8-tailscale-set.png)

`-Hostname` and `-AcceptDns` change the node's name and its DNS setting in the
same way.

> **The machine's firewall does not filter the tailnet.** What may reach the
> machine over the tailnet is decided by the tailnet's access policy. `Notes`
> says so on every connected machine, and it is also why a Remote Desktop
> scope set with `-AllowFrom` does not apply to tailnet addresses.

## 13.8 A machine that already has Tailscale

If Tailscale was installed the vendor's way — their script, or their two apt
lines — its state is a directory **inside the boot environment**.
`Get-OS7Tailscale` reports that, and what it means:

```powershell
Get-OS7Tailscale
```

![The state inside the boot environment: Attention says what that means, and names -Adopt.](images/v9-tailscale-documented.png)

`Install-OS7Tailscale` refuses on such a machine and changes nothing.
`-Adopt` takes it over and **keeps the identity** — afterwards the tailnet
sees the same machine as before:

```powershell
$r = Install-OS7Tailscale -Adopt -Confirm:$false
```

![The adoption, step by step: the state copied onto its own dataset, the old copy removed only at the end.](images/va-tailscale-adopt.png)

```powershell
$r.Checks | Format-Table Ok,Check,Detail -Wrap
```

![What the adoption asked back afterwards — the last check is the one it exists for.](images/vb-tailscale-adopt-checks.png)

In order: the daemon is stopped; the state is copied onto the new dataset with
its permissions; the dataset is mounted in place of the directory; the
vendor's own source file is removed and the release's registered; the daemon
is started, and **the same node** has to answer. Only then is the copy inside
the boot environment deleted. If the node does not come back as itself, the
adoption keeps the old state aside and says so.

> **Older boot environments still hold the key.** Every boot environment from
> before the adoption — and every snapshot of one — keeps its own copy of
> `/var/lib/tailscale`, private key included; `-Adopt` cannot reach them. The
> copies go when those environments are removed (chapter 5).

## 13.9 Updates and rollbacks

On its dataset the identity is the same in every boot environment.
`Update-OS7` does not copy it and `Restore-OS7` does not take it back: after a
rollback the machine is the same node in the tailnet as before.

The package is different. It lives in the boot environment like everything
installed, so after `Restore-OS7` the older environment runs the Tailscale
version it had then. That version reads the state on the dataset, which the
newer one wrote, and the machine answers as the same node; the next run of the
timer brings the package forward again.

A rollback to an environment from **before** an adoption also finds that
environment's own `/var/lib/tailscale` directory — with the key from back
then. The dataset is mounted over it there too, so it is not used; it is a
copy of a private key on disk until that environment is removed.

## 13.10 Removing Tailscale

```powershell
Uninstall-OS7Tailscale
```

The command logs the machine out of the tailnet, removes the package and
unregisters its source. It removes and never purges: Tailscale's purge would
empty the dataset and then fail on the mount point. The dataset, with what is
left in it, is kept.

`-KeepIdentity` skips the logout, so a later `Install-OS7Tailscale` comes back
as the same node with no login. `-RemoveState` destroys the dataset as well:

```powershell
Uninstall-OS7Tailscale -RemoveState
```

![Removed: logged out, the package and its source gone, the dataset destroyed.](images/vc-tailscale-uninstall.png)

## 13.11 Containers on a tailnet machine

Tailscale's addresses are `100.64.0.0/10`, and on a tailnet node traffic from
that range is dropped on every other interface. A container network inside
that range would be unreachable, so `Install-OS7ContainerHost` refuses one
before it writes anything:

```
Install-OS7ContainerHost refused before writing anything: … 100.70.0.1/24
overlaps this machine's tailnet (Tailscale drops traffic from it on every
other interface), 100.64.0.0/10. Choose other ranges with -Bridge and
-AddressPool.
```
