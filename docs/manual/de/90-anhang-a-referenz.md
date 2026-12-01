# Anhang A  Alle Befehle

Diese Liste wurde **erzeugt, indem die Module gefragt wurden** — jeder Name, jede Beschreibung und jede Parameterliste stammt von `Get-Command` und `Get-Help` auf einer OS/7-Maschine. Was hier fehlt, gibt es nicht; was hier steht, existiert mit genau diesen Parametern.

Die Beschreibungen sind die englischen Originaltexte der Module — es ist derselbe Satz, den `Get-Help <Befehl>` auf der Maschine ausgibt. Eine übersetzte Fassung an dieser Stelle wäre eine zweite Beschreibung neben der, die ein Administrator tatsächlich zu sehen bekommt.

**Pflichtparameter sind fett.** Ein Cmdlet mit mehreren Parametersätzen hat mehrere Pflichtparameter, von denen jeweils nur einer gebraucht wird — `Get-Help <Befehl>` zeigt die Sätze einzeln.

## Die zehn Module

| Modul | Schicht | Befehle |
|---|---|---|
| `powershell/Zfs/` | generisch | 27 |
| `powershell/Net/` | generisch | 11 |
| `powershell/Time/` | generisch | 9 |
| `powershell/Systemd/` | generisch | 26 |
| `powershell/Directory/` | generisch | 36 |
| `powershell/Hardware/` | generisch | 16 |
| `powershell/Docker/` | generisch | 28 |
| `powershell/Apt/` | generisch | 12 |
| `powershell/Tailscale/` | generisch | 7 |
| `powershell/OS7/` | das Produkt | 206 |

## `Zfs`

ZFS: Pools, Datasets, Snapshots. Kennt nichts von OS/7.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Clear-ZfsProperty` | Return a property to its inherited or default value. `zfs inherit`. | **Name**, **Property**, Recurse |
| `Clear-ZpoolLabel` | Remove ZFS's label from a device, so a pool can be created on it again. | **Device**, Force |
| `Convert-ZfsClone` | Promote a clone so it no longer depends on its origin. `zfs promote`. | **Name** |
| `Dismount-ZfsDataset` | Unmount a dataset. `zfs unmount`. | Name, All, Force |
| `Export-Zpool` | Export a pool, so it can be imported elsewhere. | **Name**, Force |
| `Format-ZfsSize` | A byte count as a human-readable binary size. The display half of Z6. | Size |
| `Get-ZfsDataset` | Filesystems, volumes and snapshots, as objects. | Name, Type, Recurse, Depth, Property, ComputerName, SshArgument |
| `Get-ZfsPool` | The pools, and how full they are. | Name |
| `Get-ZfsProperty` | Properties of a dataset, one object per property, with their source. | **Name**, Property |
| `Get-ZfsSnapshot` | Snapshots, as objects. | Name, NoRecurse, ComputerName, SshArgument |
| `Get-ZfsSpace` | Where a dataset's space has actually gone. | Name, Recurse |
| `Get-Zpool` | The ZFS storage pools on this system. | Name, ComputerName, SshArgument |
| `Get-ZpoolStatus` | Pool health with the vdev tree as objects, not as indented text. | Name, Flat |
| `Import-Zpool` | Import a pool. | Name, All, Directory, AltRoot, Force |
| `Mount-ZfsDataset` | Mount a dataset, and confirm from ZFS that it is mounted. | Name, All, Overlay |
| `New-ZfsClone` | Create a writable clone of a snapshot. | **Snapshot**, **Name**, Property, Parents |
| `New-ZfsDataset` | Create a filesystem or a volume. | **Name**, Property, Size, Parents, Sparse |
| `New-ZfsSnapshot` | Snapshot a dataset. | **Name**, **SnapshotName**, Recurse, Property |
| `New-Zpool` | Create a storage pool. | **Name**, **Device**, Layout, Property, FilesystemProperty, AltRoot, Force |
| `Remove-ZfsDataset` | Destroy a dataset. Irreversible. | **Name**, Recurse |
| `Remove-ZfsSnapshot` | Destroy a snapshot. Irreversible. | **Name**, Recurse |
| `Remove-Zpool` | Destroy a pool and everything in it. Irreversible. | **Name**, Force |
| `Rename-ZfsDataset` | Rename or move a dataset. | **Name**, **NewName**, Parents, Force |
| `Restore-ZfsSnapshot` | Roll a dataset back to a snapshot. DESTRUCTIVE. | **Name**, Force, DestroyClones |
| `Set-ZfsProperty` | Set one or more properties on a dataset, and report what ZFS then holds. | **Name**, **Property**, **PropertyName**, **Value** |
| `Start-ZpoolScrub` | Start, pause or stop a scrub, and report what the pool then says. | **Name**, Stop, Pause |
| `Test-ZfsModule` | Check the module against recorded real ZFS output, or against real ZFS. | Live, LiveWrite, Pool, FixturePath |

## `Net`

Das Netzwerk: `ip`, netplan, networkd, NetworkManager, resolved.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Get-NetLink` | The network links this kernel has, with the addresses actually on them. | Name, SysfsRoot |
| `Get-NetplanConfiguration` | What netplan is configured to do — merged, with the files it was merged from named separately. | RootDir |
| `Get-NetRadio` | Whether any radio is blocked — and whether that question could be answered at all. | *keine* |
| `Get-NetRoute` | The routes this kernel has. | Family |
| `Invoke-NetplanApply` | Runs `netplan apply`. DOES NOT JUDGE WHETHER IT WORKED. | *keine* |
| `New-NetplanDocument` | Renders a netplan document. A pure function — it touches no file, no interface and no running system. | **Renderer**, **Version**, WrittenBy, InterfaceName, MacAddress, Wireless, **Method**, Address, Gateway, Nameserver, SearchDomain, Ssid, Hidden, Security, Psk, Identity, AnonymousIdentity, Password, CaCertificate |
| `Remove-NetplanDocument` | Deletes a netplan document. Used to undo a document that did not exist before. | **Path** |
| `Resolve-NetSrvRecord` | The SRV records for a name — and whether the resolver could be asked at all. | **Name**, Server, Tool |
| `Set-NetplanDocument` | Writes a netplan document, and hands back what was there before. | **Path**, **Content** |
| `Test-NetModule` | Checks this module's own contract. Needs no network and no root. | FixturePath |
| `Wait-NetLinkAddress` | Waits for a link to have an address, and answers by asking the kernel. | **Name**, TimeoutSeconds, RequireGateway |

## `Time`

Die Uhr: chrony, Zeitzone, Hardware-Uhr.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Get-ChronySource` | The time sources chrony knows about, and what it thinks of each. | *keine* |
| `Get-ChronySourceFile` | Where chrony reads NTP sources from, and what is in each file. | Root |
| `Get-ChronyTracking` | What chrony is doing with this clock — whether it is disciplined, by whom, and how far off it is. | *keine* |
| `Get-SystemClock` | The clock: local, UTC, and whether the hardware clock is kept in local time. | Root |
| `Get-SystemTimeZone` | The zone this machine is in, read from the only thing that decides it. | Root |
| `Set-ChronySource` | Writes one `.sources` file and asks chrony to reload — without restarting it. | **Name**, Server, Pool, Root |
| `Set-SystemTimeZone` | Sets the zone by writing the symlink, and reads it back. | **Id**, Root |
| `Sync-ChronyClock` | Tells chronyd to STEP the clock now rather than slew it. | *keine* |
| `Test-TimeModule` | Checks this module against RECORDED REAL chrony output and a zone tree it builds. No daemon, no root, no network. | FixturePath |

## `Systemd`

Units und das Journal.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Get-SystemdHostName` | The static, transient and pretty host names, from the places that hold them. | *keine* |
| `Get-SystemdJournal` | The journal, as objects with real types. | Unit, Identifier, Priority, Since, Until, Tail, Boot |
| `Get-SystemdSession` | Who is signed in to this machine, and how. | Id, User, Remote, Class |
| `Get-SystemdTimer` | The timers this machine has: what they will run, when they will next run, and when they last did. | Name, Detailed |
| `Get-SystemdUnit` | The units this machine has, and what state they are in. | Name, Type, State, Detailed |
| `Get-SystemdUnitFreezerState` | `running`, `freezing`, `frozen` or `thawing` for one unit — or $null when systemd would not say. | **Name** |
| `Invoke-SystemdShutdown` | Reboots, powers off or halts this machine — the action always spelled out. | **Action**, Delay, Message |
| `New-SystemdCredential` | Seals a value into a `systemd-creds` blob, and asks the machine to open it again before saying it worked. | **Name**, **Value**, **Path**, With, Pcrs, Force |
| `New-SystemdService` | Writes a .service unit and asks systemd whether it loaded. | **Name**, **Command**, Description, DependsOn, User, Enabled, Force |
| `New-SystemdTimer` | Writes a timer and the service it activates, and asks systemd whether it loaded them. | **Name**, **Command**, **OnCalendar**, Description, User, Persistent, RandomizedDelay, Force |
| `New-SystemdUnitDropIn` | Writes a drop-in for one unit — including one INSTANCE of a template — and asks systemd whether the unit still loads. | **Unit**, **Name**, **Content** |
| `Remove-SystemdService` | Removes a .service unit file this module could have written, and asks systemd whether it is gone. | **Name** |
| `Remove-SystemdTimer` | Removes a timer unit pair this module could have written, and asks systemd whether it is gone. | **Name** |
| `Remove-SystemdUnitDropIn` | Removes a drop-in directory this module could have written. | **Unit** |
| `Restart-SystemdUnit` | Restarts a unit and reports what it became. | **Name** |
| `Resume-SystemdUnit` | Thaws a frozen unit's processes, and reads the freezer back. | **Name** |
| `Set-SystemdHostName` | Sets the machine's name — static and transient together — and reads it back from the kernel. | **Name**, Pretty, SkipHostsFile |
| `Set-SystemdUnitStartup` | Whether a unit starts at boot, and reports what it became. | **Name**, **Startup** |
| `Start-SystemdUnit` | Starts a unit and reports what it became. | **Name**, NoBlock |
| `Stop-SystemdSession` | End a session: everything running in it is stopped. | **Id**, Force |
| `Stop-SystemdUnit` | Stops a unit and reports what it became. | **Name** |
| `Suspend-SystemdUnit` | Freezes a unit's processes, and reads the freezer back. | **Name** |
| `Test-SystemdModule` | Checks this module against RECORDED REAL systemctl and journalctl output. Needs no systemd, no root and no journal. | FixturePath |
| `Test-SystemdTpm2` | Can this machine seal to a TPM2 at all? | *keine* |
| `Unprotect-SystemdCredential` | Opens a `systemd-creds` blob and returns a [securestring]. | **Name**, **Path** |
| `Update-SystemdUnit` | Tells a running unit to re-read its own configuration — `systemctl reload`. | **Name** |

## `Directory`

LDAP, Kerberos und die Realm-Mitgliedschaft. Kennt nichts von Active Directorys Richtlinien und nichts von OS/7.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Connect-DirectoryServer` | Open a bound connection to an LDAP server and return a session object. | **Server**, Credential, Port, AuthType, NoTls, TimeoutSeconds |
| `ConvertFrom-DirectoryFileTime` | An AD FILETIME (100-ns ticks since 1601) as a DateTime, or $null. | Value |
| `ConvertFrom-DirectoryGeneralizedTime` | An LDAP generalized time (20260827190803.0Z) as a DateTime, or $null. | Value |
| `ConvertFrom-DirectoryGuid` | An objectGUID byte array as a GUID string, or $null. | Bytes |
| `ConvertFrom-DirectorySid` | An objectSid byte array as S-1-5-21-... , or $null. | Bytes |
| `ConvertTo-DirectoryDnValue` | Escape one RDN value for use in a distinguished name (RFC 4514). | **Value** |
| `ConvertTo-DirectoryDomainDn` | A DNS domain name as a distinguished name: os7.test -> DC=os7,DC=test. | **DnsDomain** |
| `ConvertTo-DirectoryFilterValue` | Escape a value for use inside an LDAP search filter (RFC 4515). | **Value** |
| `ConvertTo-DirectoryInt64` | Internal. An LDAP integer string, parsed invariantly. $null on failure. | Value |
| `Disconnect-DirectoryServer` | Close a session's connection. Safe to call twice. | **Session** |
| `Get-DirectoryAccountControl` | Decode userAccountControl into named flags and the two answers an operator actually asks for. | Value |
| `Get-DirectoryAttributeScalar` | The first value of one attribute, or $null. Never a character. | **Attributes**, **Name** |
| `Get-DirectoryAttributeValues` | Every value of one attribute, ALWAYS as an array — empty when absent. | **Attributes**, **Name** |
| `Get-DirectoryErrorMeaning` | Turn an LdapException into a sentence about what is wrong. | **Exception** |
| `Get-DirectoryIdentityResolution` | Whether the name service can resolve a directory account on this host. | **Name** |
| `Get-DirectoryKeytabPrincipal` | The principals in a keytab, read with klist -k. | KeytabPath |
| `Get-DirectoryLdapException` | Internal. Dig the LdapException out of whatever PowerShell wrapped it in. | Exception |
| `Get-DirectoryRealmConfiguration` | What this host is configured to believe about a realm, read off disk. | SssdConfPath, KeytabPath, Krb5ConfPath |
| `Get-DirectoryRootDse` | The server's own description of itself: naming contexts, functional levels, the DC's name. | **Session** |
| `Get-DirectoryTicket` | Get-DirectoryTicket [[-CachePath] <string>] | CachePath |
| `Get-DirectoryWhoAmI` | Ask the SERVER who it thinks this connection is (RFC 4532). | **Session** |
| `Join-DirectoryRealm` | Join this host to a Kerberos realm with adcli, and write sssd's configuration for it. | **Domain**, UserName, Password, OneTimePassword, ComputerName, OrganizationalUnit, KeytabPath, SssdConfPath, AllowGroup, AllowAllDomainUsers, HomeDirectoryTemplate, LoginShell, UseLdapPassword |
| `Move-DirectoryEntry` | Move or rename one object. | **Session**, **DistinguishedName**, **NewParentDistinguishedName**, NewName |
| `New-DirectoryEntry` | Create one object. | **Session**, **DistinguishedName**, **ObjectClass**, Attribute |
| `New-DirectorySssdConfiguration` | The text of an sssd.conf for a realm. A pure function, so it can be checked without a domain. | **Domain**, AllowGroup, AllowAllDomainUsers, HomeDirectoryTemplate, LoginShell |
| `New-DirectoryTicket` | Obtain a Kerberos ticket for a principal. | **Principal**, **Password**, **Keytab**, CachePath |
| `Remove-DirectoryEntry` | Delete one object. | **Session**, **DistinguishedName** |
| `Remove-DirectoryRealm` | Leave a realm: delete the computer account, the keytab, and the cached identities the realm put on this host. | **Domain**, UserName, Password, KeytabPath, SssdConfPath, CacheDirectory |
| `Remove-DirectoryTicket` | Destroy the credential cache. | CachePath |
| `Search-Directory` | Run one LDAP search, following the pages to the end. | **Session**, **SearchBase**, **Filter**, Scope, Property, PageSize, SizeLimit |
| `Set-DirectoryEntry` | Modify attributes of one object. | **Session**, **DistinguishedName**, **Name**, **Value**, Operation |
| `Set-DirectoryPassword` | Set an account's password through unicodePwd. | **Session**, **DistinguishedName**, **NewPassword**, CurrentPassword |
| `Split-DirectoryDn` | Split a distinguished name into its components, honouring escapes. | **DistinguishedName** |
| `Test-DirectoryModule` | Check this module against recorded output from a real directory. | Quiet |
| `Test-DirectoryTool` | Whether a program this module needs is present. Never throws. | **Name** |
| `Update-DirectoryRealm` | Renew this host's machine account password and keytab. | Domain, KeytabPath |

## `Hardware`

Geräte aus sysfs, Kerneltreiber und DKMS.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Add-KernelModule` | Load a kernel module, and then ask /proc/modules whether it is loaded. | **Name**, Root |
| `ConvertFrom-DkmsStatus` | `dkms status` output as objects — one per module and version, with the kernels it is built for. | Text |
| `ConvertFrom-UbuntuDriversDevices` | `ubuntu-drivers devices` output as objects. | Text |
| `Get-DkmsModule` | The DKMS modules registered on a machine, and which kernels each is actually installed for. | Name, Kernel, Root |
| `Get-HardwareDevice` | The PCI and USB devices on this machine, and the module bound to each. | Bus, Root |
| `Get-HardwareIdName` | The human name for a PCI vendor, device or class id. | VendorId, DeviceId, ClassId |
| `Get-HwProbe` | Whether hw-probe is on this machine, and where it would send. | Version, Root |
| `Get-KernelModule` | The modules loaded into the running kernel. | Name, Root |
| `Get-UbuntuDriver` | The driver packages ubuntu-drivers offers for the devices on this machine. | Root |
| `Install-HwProbe` | Install hw-probe from Ubuntu universe, and ask afterwards whether it is there. | Root |
| `Install-UbuntuDriver` | Install a driver package through ubuntu-drivers, then ask dpkg whether it is there. | Package, Root |
| `Invoke-DkmsBuild` | Build and install a DKMS module for a kernel, then ask dkms whether it worked. | Name, Version, Kernel, Root |
| `Resolve-KernelModule` | Which modules claim a modalias — $null when the question could not be asked at all. | **Modalias**, Kernel, Root |
| `Send-HwProbe` | Run hw-probe and UPLOAD the result to linux-hardware.org. | Root |
| `Test-HardwareModule` | Checks this module against RECORDED real dkms, ubuntu-drivers and sysfs output, and a sysfs tree it builds. No hardware, no root, no dkms. | FixturePath |
| `Wait-UdevSettle` | Wait for udev to finish acting on the events already in its queue. | TimeoutSeconds, Root |

## `Docker`

Die Container-Engine, über ihre eigene API und nie über die Kommandozeile.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Add-DockerSocketMember` | Adds an account to the group that owns the engine's socket. That account becomes root-equivalent, from its next login. | **UserName** |
| `Get-DockerContainer` | Containers, as the engine describes them: a list, or one inspected in full. | **Name**, All, Filter |
| `Get-DockerContainerLog` | The last lines a container wrote, each marked stdout or stderr. | **Name**, Tail, Timestamps |
| `Get-DockerDaemonConfiguration` | The engine's daemon.json, as an ordered table — or $null when there is none. | Path |
| `Get-DockerDiskUsage` | What the engine says its images, containers, volumes and build cache occupy. | *keine* |
| `Get-DockerDistribution` | What a registry says a tag names NOW, without pulling it. | **Reference** |
| `Get-DockerEngine` | Which engine answers on the socket, which API version was negotiated with it, and which storage it actually chose. | *keine* |
| `Get-DockerImage` | The images the engine holds: a list, or one inspected in full. | **Name**, Filter |
| `Get-DockerNetwork` | The networks the engine has made, with their address ranges. | Filter |
| `Get-DockerPackage` | Which of the engine's packages dpkg says are installed, at which version. | *keine* |
| `Get-DockerSocketMember` | The accounts in the group that owns the engine's socket — each of them root-equivalent on this machine. | *keine* |
| `Get-DockerVolume` | The volumes the engine holds, and where each one is on disk. | Filter |
| `Install-DockerEngine` | Installs the engine from the machine's configured package sources, enables its socket and service, and waits until the engine ANSWERS. | TimeoutSeconds |
| `New-DockerContainer` | Creates a container — and does not start it. | **Name**, **Image**, PortBinding, Mount, Environment, RestartPolicy, Label, Command |
| `Receive-DockerImage` | Pulls an image, and says whether anything changed. | **Reference** |
| `Remove-DockerContainer` | Removes a container, and asks the engine afterwards whether it is gone. | **Name**, Force, RemoveVolumes |
| `Remove-DockerImage` | Removes an image or one of its tags, and asks the engine afterwards. | **Name**, Force |
| `Remove-DockerNetwork` | Removes a network the engine made, and asks the engine afterwards. | **Name** |
| `Remove-DockerSocketMember` | Takes an account out of the group that owns the engine's socket. A session that is already open keeps the group until it logs out. | **UserName** |
| `Remove-DockerVolume` | Removes a volume — its data with it — and asks the engine afterwards. | **Name** |
| `Restart-DockerContainer` | Restarts a container, and says whether it is running afterwards. | **Name**, TimeoutSeconds |
| `Restart-DockerEngine` | Restarts the engine so it reads daemon.json again, and waits until it answers. | TimeoutSeconds |
| `Set-DockerDaemonConfiguration` | Merges settings into daemon.json and reads the file back. | **Setting**, Path |
| `Split-DockerReference` | Internal. An image reference as repository, tag and digest. | **Reference** |
| `Start-DockerContainer` | Starts a container, and says whether it was ALREADY running. | **Name** |
| `Stop-DockerContainer` | Stops a container, and says whether it was ALREADY stopped. | **Name**, TimeoutSeconds |
| `Test-DockerModule` | Checks this module against RECORDED engine responses, one set per engine version. No engine, no root, no network. | FixturePath, Live |
| `Test-DockerSocketAccess` | Can THIS process talk to the engine? $true, $false, or $null when there is no engine socket at all. | *keine* |

## `Apt`

Paketquellen, Schlüsselbunde, Präferenzen und Pakete.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Get-AptKeyring` | The OpenPGP keys in a keyring file — binary or armored — with their fingerprints. | **Path** |
| `Get-AptPackage` | Packages dpkg knows, with version, architecture and state — all of them, or the named ones. | Name, Root |
| `Get-AptPolicy` | What apt would install for each named package, from where, at which priority — `apt-cache policy`, as objects. | **Package**, Root |
| `Get-AptPreference` | The apt preferences (pins) on this machine, one object per stanza. | Directory, Path |
| `Get-AptSource` | Get-AptSource [[-Directory] <string>] [[-Path] <string>] [<CommonParameters>] | Directory, Path |
| `Install-AptPackage` | apt-get install, then asks dpkg whether it happened. | **Name**, OnlyUpgrade, NoInstallRecommends, AllowDowngrades, Root |
| `Remove-AptPackage` | apt-get remove (or purge), then asks dpkg whether it happened. | **Name**, Purge, Root |
| `Remove-AptSource` | Deletes one source file. Returns $true when it was there and is gone. | **Path** |
| `Set-AptPreference` | Writes ONE preferences file from a list of stanzas and reads it back. | **Path**, **Stanza**, Comment |
| `Set-AptSource` | Writes ONE deb822 source file and reads it back. | **Path**, **Uri**, **Suite**, Component, SignedBy, Architecture, Type, Disabled, Comment |
| `Test-AptModule` | Checks this module against RECORDED real apt, apt-cache, dpkg-query and gpg output from an OS/7 machine. No apt, no root, any host. | FixturePath |
| `Update-AptIndex` | `apt-get update`, made to FAIL when a signature does not verify — for the whole machine, or for the named source files only. | SourceFile, Root |

## `Tailscale`

Der Tailscale-Client, als Objekte. Nimmt nie einen Auth-Key als Wert entgegen.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Connect-Tailscale` | `tailscale up`: log in with an auth key read from a FILE, or start an interactive login and return its URL. | AuthKeyFile, LoginServer, Hostname, AdvertiseTag, AcceptDns, Reset, TimeoutSec |
| `Disconnect-Tailscale` | `tailscale down` — still enrolled, not connected — or with -Logout, `tailscale logout`: the node leaves the tailnet and its key is expired. | Logout |
| `Get-TailscalePreference` | How the client is set: control server, hostname, whether it wants to run, Tailscale SSH, DNS, tags — and its own updater, three-valued. | *keine* |
| `Get-TailscaleStatus` | What the client is connected to: its backend state, tailnet, name and addresses, its health messages and its peers — or that the daemon could not be asked, and the CLI's sentence for why. | *keine* |
| `Get-TailscaleVersion` | The installed client's version, or $null when there is no `tailscale` on this machine. | *keine* |
| `Set-TailscalePreference` | `tailscale set`, then the daemon asked back: what it reports is the result, not the exit code. | Hostname, AcceptDns, Ssh, AutoUpdate |
| `Test-TailscaleModule` | Checks this module against RECORDED real `tailscale` output from an OS/7 machine (1.104.5, a local Headscale). No tailscale, no root, any host. | FixturePath |

## `OS7`

Die Produktschicht: Bootumgebungen, Releases, Sicherung, Verwaltung, Verzeichnis, Container, Software von Herstellern — alles, was OS/7-spezifisch ist.

| Befehl | Beschreibung | Parameter |
|---|---|---|
| `Add-OS7ADGroupMember` | Add one or more members to a group. | **Identity**, **Member**, Session |
| `Add-OS7ContainerOperator` | Lets a local account operate containers without elevating. That account becomes ROOT-EQUIVALENT on this machine. | **UserName** |
| `Add-OS7DirectoryTrust` | Trust a domain controller's issuing certificate authority, machine-wide. | **Path**, Name |
| `Add-OS7RemoteDesktopUser` | Let an account sign in over Remote Desktop. | **Name** |
| `Connect-OS7Tailscale` | Logs this machine in to a tailnet — with an auth key from OS/7's secret store, or by a login URL a person opens — and then sets what a login resets and asks the daemon what happened. | AuthKeySecret, LoginServer, Hostname, AdvertiseTag, AcceptDns, TimeoutSec, NoWait |
| `Disable-OS7ADAccount` | Disable a user or computer account. | **Identity**, Session |
| `Disable-OS7Backup` | Stop taking scheduled snapshots. Destroys nothing. | *keine* |
| `Disable-OS7RemoteDesktop` | Turn Remote Desktop off. | KeepCredential |
| `Disable-OS7Remoting` | Stops offering the PowerShell subsystem. | *keine* |
| `Disable-OS7ScheduledTask` | Stops a task's schedule — now, and at the next boot. | **Name** |
| `Disconnect-OS7Tailscale` | Takes this machine off its tailnet: `down` (still enrolled), or with -Logout, out of the tailnet altogether. | Logout |
| `Dismount-OS7BackupTarget` | Export a local backup pool and lock its container, so the drive can go. | **Name** |
| `Enable-OS7ADAccount` | Enable a user or computer account. | **Identity**, Session |
| `Enable-OS7Backup` | Turn scheduled snapshots on, writing a default policy if there is none. | *keine* |
| `Enable-OS7RemoteDesktop` | Turn Remote Desktop on, so this machine can be reached with mstsc. | AllowFrom, AllowAnySource, Port |
| `Enable-OS7Remoting` | Makes `Enter-PSSession -HostName` work against this machine. | *keine* |
| `Enable-OS7ScheduledTask` | Makes a task run on its schedule — from now on, and after reboots. | **Name** |
| `Enter-OS7AdminSession` | Sign in to Active Directory with an administrative account, for this shell. | **Domain**, Credential, Server, UseKerberos, AllowUnencrypted, TimeoutSeconds |
| `Exit-OS7AdminSession` | Close the directory session and forget it. | Session |
| `Get-ComputerInfo` | What this machine is, under the property names a Windows script reads. | Property |
| `Get-OS7AccountLockout` | Whether a wrong password costs anything on this machine, and to whom. | *keine* |
| `Get-OS7ADComputer` | Find computer accounts in Active Directory. | Identity, Filter, SearchBase, Property, Session |
| `Get-OS7ADDomain` | What the domain controller says about the domain. | Session |
| `Get-OS7ADDomainController` | The domain controllers a domain publishes in DNS. | **Domain**, First |
| `Get-OS7ADGroup` | Find groups in Active Directory. | Identity, Filter, SearchBase, Property, Session |
| `Get-OS7ADGroupMember` | The members of a group. | **Identity**, Recursive, SearchBase, Session |
| `Get-OS7AdminSession` | The directory session this shell is signed in with, if any. | *keine* |
| `Get-OS7ADObject` | One object by distinguished name, with every attribute it carries. | **DistinguishedName**, Property, Session |
| `Get-OS7ADOrganizationalUnit` | Find organisational units. | Identity, SearchBase, Session |
| `Get-OS7ADPrincipalGroupMembership` | The groups an account is in — the inverse of Get-OS7ADGroupMember. | **Identity**, Recursive, ExcludePrimaryGroup, SearchBase, Session |
| `Get-OS7ADUser` | Find users in Active Directory. | Identity, Filter, SearchBase, Property, Session |
| `Get-OS7ArcStatus` | Azure Arc: whether the Connected Machine agent is installed, and what it says about itself. | *keine* |
| `Get-OS7BackupCoverage` | Which home directories the policy actually reaches — and which it cannot. | Policy |
| `Get-OS7BackupPolicy` | What this machine is configured to snapshot, and what it actually has. | ConfigOnly |
| `Get-OS7BackupStatus` | Whether this machine's data is actually backed up, asked of ZFS. | SkipTargets |
| `Get-OS7BackupTarget` | Where copies go, and what is actually there. | Name, SkipProbe |
| `Get-OS7BootEnvironment` | The boot environments on this machine, with what is active and what boots. | Name |
| `Get-OS7Container` | The containers that need attention — or, with -All, every container — each with a state, a sentence and a command. | **Name**, All |
| `Get-OS7ContainerApplication` | The applications on this machine — Compose projects, read off their containers' labels — and whether each one is whole. | Name |
| `Get-OS7ContainerHost` | Whether this machine runs a container engine, whether THIS session may talk to it, and whether its data stands where OS/7 needs it. | *keine* |
| `Get-OS7ContainerImage` | The images on this machine: their size, which containers use them, and — with -CheckUpdate — whether the registry has a newer image under the same tag. | Name, CheckUpdate |
| `Get-OS7ContainerLog` | The last lines a container wrote, each marked stdout or stderr. | **Name**, Tail |
| `Get-OS7ContainerNetwork` | The networks the engine has made: their address range, and which containers are attached. | Name |
| `Get-OS7ContainerOperator` | The accounts that may operate containers without elevating — each of them root-equivalent on this machine, which is what they were chosen as. | *keine* |
| `Get-OS7ContainerUnused` | What a clean-up would remove, each item with its size and why it counts as unused. Removes nothing. | IncludeNamedVolumes |
| `Get-OS7ContainerVerb` | The verbs the container window may send and the helper may run: each one's class and the one cmdlet it calls. | *keine* |
| `Get-OS7ContainerVolume` | The volumes on this machine: their size, which containers use them, and whether the backup reaches them. | Name, IncludeVersions |
| `Get-OS7Device` | The devices on this machine that need attention — and, with -All, the ones that do not. | Name, Class, State, Address, Bus, All, Kernel, Root |
| `Get-OS7DeviceStatus` | One screen: what is wrong with this machine's hardware, and what to do. | Kernel, Root |
| `Get-OS7Domain` | Whether this machine is a member of a domain, as configured and as it actually stands. | ProbeAccount |
| `Get-OS7DomainLogonPolicy` | Which domain groups may sign in to this machine, and which administer it. | SudoersPath |
| `Get-OS7Driver` | The drivers on this machine that are compiled rather than shipped — and whether each is built for the kernel that matters. | Name, Unhealthy, Kernel, Root |
| `Get-OS7DriverRegression` | Compare a machine's compiled drivers before and after — and separate a driver that BROKE from one that was already broken. | **Root**, **Kernel**, Before |
| `Get-OS7Endpoint` | The named services OS/7 knows how to test for, out of the data file beside this module. | Cloud, Name |
| `Get-OS7EntraStatus` | Whether this machine can sign a user in with Entra ID — and if not, why not. | *keine* |
| `Get-OS7FileVersion` | Every version of a file or folder that a snapshot still holds. | **Path**, Newest, DistinctOnly, IncludeCurrent, IncludeAbsent |
| `Get-OS7Home` | Every home directory on this machine, and whether it has a dataset. | UserName |
| `Get-OS7InstallLog` | What os7-setup did when this machine was installed. | Path |
| `Get-OS7IntuneEnrollment` | What can be said about Intune on this machine — and what cannot. | *keine* |
| `Get-OS7Job` | The jobs this machine has run, from the journal, with the unit's state beside each. | Id, Days |
| `Get-OS7JobRecord` | Reads the machine's job journal. | JobId, Days |
| `Get-OS7KerberosTicket` | The Kerberos tickets this session holds. | *keine* |
| `Get-OS7Lock` | The locks this machine holds, who holds each and since when. | Name |
| `Get-OS7Log` | The system log, as objects. | Unit, Priority, Since, Until, Tail, Boot, OS7Only |
| `Get-OS7ManagementStatus` | The three management paths in one answer: can this machine sign users in, be managed, and be inventoried? | SkipNetwork |
| `Get-OS7NetworkAdapter` | The network adapters this machine has, and what is actually on them. | Name, IncludeLoopback |
| `Get-OS7NetworkConfiguration` | What this machine is CONFIGURED to do about the network, and what it is ACTUALLY doing — as two separate answers. | *keine* |
| `Get-OS7NotificationSink` | Where this machine sends its own bad news. | *keine* |
| `Get-OS7PackageSource` | The vendor sources this machine has registered — and with -All, every other apt source, classified. | Name, All |
| `Get-OS7ProtectedBootEnvironment` | The boot environments no pressure may remove. | *keine* |
| `Get-OS7Release` | What OS/7 releases this machine's channel offers. | Available, Channel, Source |
| `Get-OS7RemoteDesktop` | Whether this machine can be reached with Remote Desktop, and whether it actually would be. | *keine* |
| `Get-OS7RemoteDesktopCertificate` | The certificate this machine presents to a Remote Desktop client — the one on disk, and the one the daemon is actually serving. | Port |
| `Get-OS7RemoteDesktopSession` | Who is signed in over Remote Desktop right now. | UserName |
| `Get-OS7RemoteDesktopUser` | Who may sign in to this machine over Remote Desktop. | *keine* |
| `Get-OS7Remoting` | Whether this machine can be reached with PowerShell — both ways it can be meant. | *keine* |
| `Get-OS7RestoreAside` | The files a restore put aside, what they cost, and whether ZFS still has them. | Dataset, OlderThanDays |
| `Get-OS7ScheduledTask` | What runs on a schedule on this machine, and whether it actually will. | Name, OS7Only, Detailed |
| `Get-OS7Secret` | The secrets on this machine — METADATA ONLY. It cannot return a value. | Name, TestOpen |
| `Get-OS7SecureBoot` | Whether this machine booted with Secure Boot enforcing, and what that does to the running kernel. | Root |
| `Get-OS7Service` | The services on this machine, and whether they are actually well. | Name, State, OS7Only, Detailed |
| `Get-OS7ServiceDataset` | The service datasets on this machine, and whether each one is really outside the boot environment. | Name, Pool |
| `Get-OS7StoragePressure` | How full the pool is, what level that is, and whether thinning would help. | Pool |
| `Get-OS7StorageThreshold` | The pool-capacity levels at which OS/7 warns, tightens and refuses. | *keine* |
| `Get-OS7Tailscale` | This machine's Tailscale: installed, connected to what, where its state lives — and what needs attention, first. | *keine* |
| `Get-OS7Theme` | Reports which desktop appearance this session is actually using. | *keine* |
| `Get-OS7Time` | The clock: local, UTC, the zone, and whether the hardware clock is kept in local time. | *keine* |
| `Get-OS7TimeSynchronization` | Whether this machine's clock is being disciplined, by whom, and whether it is close enough for Entra sign-in to work. | *keine* |
| `Get-OS7Version` | Which OS/7 this is. | Detailed, CheckDrift, Path |
| `Get-OS7VersionStore` | What a machine's file history costs, and how far back it reaches. | Dataset |
| `Get-Service` | The services on this machine, in Windows' vocabulary. | Name, **DisplayName**, InputObject, Include, Exclude, DependentServices, RequiredServices |
| `Install-OS7ContainerHost` | Makes this machine a container host: the engine's two stores on datasets of their own FIRST, its configuration second, the package third — and then asks every one of those back. | Bridge, AddressPool, PoolSubnetLength |
| `Install-OS7Driver` | Install a driver package that Ubuntu offers for a device. | Package, Device, Recommended, Root |
| `Install-OS7Tailscale` | Installs Tailscale as an OS/7 role: its state on a dataset of its own FIRST, the vendor's source registered from the release, the package, the preferences — and then asks every one of those back. | Adopt |
| `Invoke-OS7ContainerVerb` | Runs one verb of the container window's table and writes its result as JSON — the wire format both channels speak (GUI-APPS-PLAN G4). | **Verb**, Argument, InputJson, Class |
| `Invoke-OS7StorageRelief` | Act on storage pressure: tighten retention, prune spare boot environments. | Pool, Force |
| `Join-OS7Domain` | Join this machine to an Active Directory domain. | **Domain**, UserName, Password, OneTimePassword, ComputerName, OrganizationalUnit, AllowGroup, AdministratorGroup, HomeDirectoryTemplate, TargetRoot, SkipServiceRestart, UseLdapPassword |
| `Lock-OS7Resource` | Takes a named lock, recording who holds it and since when. | **Name**, Holder, Force |
| `Mount-OS7BackupTarget` | Unlock and import a local backup pool that is not currently available. | **Name**, Passphrase |
| `Move-OS7ADObject` | Move an object to another container. | **DistinguishedName**, **TargetPath**, Session |
| `Move-OS7Home` | Move an existing home directory onto a USERDATA dataset of its own. | **UserName**, RemoveOriginal, SkipContentVerify |
| `New-OS7ADGroup` | Create a group. | **Name**, **Path**, Scope, DistributionList, Description, Session |
| `New-OS7ADOrganizationalUnit` | Create an organisational unit. | **Name**, **Path**, Description, Session |
| `New-OS7ADUser` | Create a user account. | **Name**, **Path**, Password, DisplayName, GivenName, Surname, UserPrincipalName, Mail, Description, Enabled, Session |
| `New-OS7BackupTarget` | Define where backups go — and, with -CreateOn, build it. | **Name**, **Pool**, **ComputerName**, **CreateOn**, Dataset, **ConfirmDisk**, Passphrase, PoolName, SshKey, Enabled |
| `New-OS7BootEnvironment` | Clone the running boot environment into a new one, inactive. | Name, From, Release |
| `New-OS7BootEnvironmentName` | The name of a new boot environment: os7_<release>_<yyyyMMddHHmm>. | Release, When |
| `New-OS7Container` | Creates a container from an image — pulling it if this machine does not have it — and starts it, or with -ValidateOnly says what it WOULD do. | **Name**, **Image**, Port, Volume, Environment, RestartPolicy, NoStart, ValidateOnly |
| `New-OS7JobTicket` | A Kerberos ticket for a job, from a keytab, in a cache of the job's own. AU7. | **Keytab**, **Principal**, **CachePath** |
| `New-OS7KerberosTicket` | Obtain a Kerberos ticket for a principal. | **Principal**, Credential |
| `New-OS7RemoteDesktopCertificate` | Generate the TLS certificate the RDP listener presents. | Days, Force |
| `New-OS7Secret` | Seals a secret so that systemd can hand it to a job, and never returns it. | **Name**, **Value**, **Credential**, SealTo, Pcrs, Force |
| `New-OS7ServiceDataset` | Creates a dataset for a service's durable state, OUTSIDE the boot environment, and asks ZFS back. | **Name**, MountPoint, Pool, Backup, NoLayout |
| `New-OS7Storage` | Create bpool and rpool and lay down the OS/7 dataset hierarchy. | **Root**, **RootDevice**, **BootDevice**, **BootEnvironment**, UserName |
| `New-Service` | Writes a new service unit and asks systemd whether it loaded. | **Name**, **BinaryPathName**, DisplayName, Description, StartupType, DependsOn, Credential, SecurityDescriptorSddl |
| `Register-OS7PackageSource` | Admits a vendor's apt repository: its key pinned by fingerprint, an apt preference that lets it supply ONLY the packages named, and a record. | **Name**, **Uri**, Suite, Component, **Fingerprint**, KeyUri, KeyFile, **Package**, **FromRelease**, UpdatePolicy, Force |
| `Register-OS7ScheduledTask` | Creates a scheduled task and reports it armed. | **Name**, Command, Execute, Arguments, Daily, Weekly, DayOfWeek, At, OnCalendar, User, Description, Persistent, RandomizedDelay, Disabled, Force |
| `Remove-OS7ADGroup` | Delete a group, named the way an operator names one. | **Identity**, Session |
| `Remove-OS7ADGroupMember` | Remove one or more members from a group. | **Identity**, **Member**, Session |
| `Remove-OS7ADObject` | Delete an object. | **DistinguishedName**, Session |
| `Remove-OS7ADOrganizationalUnit` | Delete an organisational unit, refusing while anything is still in it. | **Identity**, Session |
| `Remove-OS7ADUser` | Delete a user account, named the way an operator names one. | **Identity**, Session |
| `Remove-OS7BackupTarget` | Forget a target. Destroys nothing on it. | **Name**, KeepSyncSnapshots |
| `Remove-OS7BootEnvironment` | Destroy a boot environment, both halves. | **Name** |
| `Remove-OS7Container` | Removes a container. Its NAMED volumes stay, and the result says which. | **Name**, Force, RemoveVolumes |
| `Remove-OS7ContainerImage` | Removes an image. One a container uses is refused, in the engine's words. | **Name**, Force |
| `Remove-OS7ContainerNetwork` | Removes a network the engine made. Its own three, and one a container is attached to, are refused in the engine's words. | **Name** |
| `Remove-OS7ContainerOperator` | Takes an account's container access away. A session it already has open keeps the access until it logs out. | **UserName** |
| `Remove-OS7ContainerUnused` | Removes exactly the items Get-OS7ContainerUnused listed — each one checked again first — and says what happened to every one. | **InputObject** |
| `Remove-OS7ContainerVolume` | Removes a volume and the data in it. One a container uses is refused. | **Name** |
| `Remove-OS7Domain` | Leave the domain: delete the computer account and remove the credential. | **Domain**, UserName, Password |
| `Remove-OS7KerberosTicket` | Destroy this session's Kerberos tickets. | *keine* |
| `Remove-OS7RemoteDesktopUser` | Stop an account signing in over Remote Desktop. | **Name** |
| `Remove-OS7Secret` | Deletes a sealed secret and its metadata. | **Name** |
| `Remove-Service` | Removes a service unit this layer could have written. | **Name**, **InputObject** |
| `Rename-Computer` | Renames this machine. | **NewName**, ComputerName, DomainCredential, LocalCredential, WsmanAuthentication, Force, Restart, PassThru |
| `Rename-OS7ADObject` | Rename an object, leaving it where it is. | **DistinguishedName**, **NewName**, Session |
| `Repair-OS7Domain` | Renew this machine's domain credential after it has gone stale. | Domain |
| `Repair-OS7Driver` | Rebuild a driver that is not built for this kernel, or load one that is built and not loaded — and then check that it worked. | Name, Driver, Address, All, Kernel, Root |
| `Reset-OS7ADAccountPassword` | Set a user's password. | **Identity**, **NewPassword**, CurrentPassword, MustChangeAtNextLogon, Session |
| `Restart-Computer` | Restarts this machine — and restarts it, rather than powering it off. | ComputerName, Credential, Force, Wait, Timeout, For, Delay, WsmanAuthentication, Message |
| `Restart-OS7Container` | Restarts a container, and says what it is doing afterwards. | **Name**, TimeoutSeconds |
| `Restart-OS7Service` | Restarts a service and reports what it became. | **Name** |
| `Restart-Service` | Restarts a service and reports what it became. | **Name**, **DisplayName**, **InputObject**, Include, Exclude, Force, PassThru |
| `Restore-OS7` | Roll the system back to a previous OS/7 boot environment. | BootEnvironment |
| `Restore-OS7File` | Copy a file or folder back out of a snapshot. | **Path**, Snapshot, AsOf, Destination, Force, NoSafetyPoint |
| `Resume-Service` | Thaws a frozen service's processes. | **Name**, **DisplayName**, **InputObject**, Include, Exclude, PassThru |
| `Save-OS7PackageBaseline` | Records the package set as it is now as the one OS/7 made — the reference `Get-OS7Version -CheckDrift` measures against. | Reason, Root |
| `Search-OS7AD` | Run a raw LDAP filter and get the rows back undecorated. | **Filter**, SearchBase, Scope, Property, Session |
| `Send-OS7HardwareProbe` | UPLOAD a description of this machine's hardware to the Linux Hardware Database, so that a device with no driver can be looked up against other people's reports. | InstallTool, Root |
| `Send-OS7Notification` | Sends the machine's own bad news to every enabled sink, and reports which ones took it. | **Subject**, Body, Severity, To, Sink |
| `Set-OS7AccountLockout` | Turn the account lockout on or off, and set what it costs. | Attempts, LockoutMinutes, ResetMinutes, Disable |
| `Set-OS7ADAccountExpiration` | Set or clear the date an account stops working. | **Identity**, **DateTime**, **Never**, Session |
| `Set-OS7ADGroup` | Change a group's description, mail address or display name. | **Identity**, Description, Mail, DisplayName, Attribute, Session |
| `Set-OS7ADObject` | Set any attribute on any object. | **DistinguishedName**, **Name**, **Value**, Operation, Session |
| `Set-OS7ADOrganizationalUnit` | Change an organisational unit's description. | **Identity**, Description, Attribute, Session |
| `Set-OS7ADUser` | Change attributes of a user account. | **Identity**, DisplayName, GivenName, Surname, Mail, Title, Department, Description, Attribute, Session |
| `Set-OS7BackupPolicy` | Decide what this machine snapshots, and how long it keeps it. | Dataset, Retention, Enabled, Force |
| `Set-OS7BootEnvironment` | Make a boot environment the one this machine boots. | **Name**, SkipGrubUpdate |
| `Set-OS7DomainLogonPolicy` | Grant a domain group the right to administer this machine. | **AdministratorGroup**, TargetRoot, SudoersPath |
| `Set-OS7Mode` | STUB. Sets the OS/7 system mode. | **Mode** |
| `Set-OS7NetworkAdapter` | Configures an adapter, applies it, checks that it worked — and puts the old configuration back when it did not. | **Name**, **Dhcp**, **Address**, Gateway, Nameserver, SearchDomain, TimeoutSeconds, Force |
| `Set-OS7NotificationSink` | Adds or replaces one notification sink. | **Name**, Type, Target, From, Enabled, Remove |
| `Set-OS7RemoteDesktopCertificate` | Use a certificate and key of your own — one issued by an enterprise CA. | **CertPath**, **KeyPath**, InPlace |
| `Set-OS7RemoteDesktopCredential` | Rotate, or deliberately reveal, the machine-wide Remote Desktop credential. | Rotate, Reveal |
| `Set-OS7Service` | Whether a service starts at boot. | **Name**, **StartupType** |
| `Set-OS7Tailscale` | Switches Tailscale SSH or the client's own updater OFF, or changes the node's name or DNS setting — and reads it back. | TailscaleSsh, TailscaleAutoUpdate, Hostname, AcceptDns |
| `Set-OS7Theme` | Switches this user's desktop between OS/7 Classic and stock GNOME. | **Name** |
| `Set-OS7TimeSynchronization` | Points this machine at NTP servers. | NtpServer, Pool, Exclusive |
| `Set-OS7TimeZone` | Sets this machine's time zone. | **Id** |
| `Set-OS7UpdateChannel` | Point this machine at an OS/7 repository, and choose its channel. | Channel, Uri, Credential, Disable |
| `Set-Service` | Changes whether a service starts at boot, or starts and stops it. | **Name**, **InputObject**, DisplayName, Description, StartupType, Status, Credential, SecurityDescriptorSddl, Force, PassThru |
| `Set-TimeZone` | Sets this machine's time zone. | **Id**, **Name**, **InputObject**, PassThru |
| `Start-OS7Backup` | Snapshot now, replicate now, or both — without waiting for the timer. | Snapshot, Replicate, Target |
| `Start-OS7BackupReplication` | Send this machine's snapshots to its targets, and check they arrived. | Target, Force |
| `Start-OS7Container` | Starts a container, and says what it is doing afterwards. | **Name** |
| `Start-OS7ContainerApplication` | Starts every container of an application, dependencies first, and says what each is doing afterwards. | **Name** |
| `Start-OS7Job` | Runs a job under the OS/7 job contract: a slice, limits, a timeout, isolation, an input document on stdin, a sealed secret and a private Kerberos cache — and a journal record written BEFORE it starts. | **Name**, **Command**, **ScriptPath**, InputObject, Secret, Identity, DynamicUser, Keytab, Principal, TimeoutSec, MemoryMax, CpuQuota, TasksMax, Unconfined, NoWait |
| `Start-OS7ScheduledTask` | Runs a task now, waits for it, and reports what happened. | **Name** |
| `Start-OS7Service` | Starts a service and reports what it became. | **Name** |
| `Start-Service` | Starts a service and reports what it became. | **Name**, **DisplayName**, **InputObject**, Include, Exclude, PassThru |
| `Stop-Computer` | Powers this machine off. | ComputerName, Credential, Force, WsmanAuthentication, Delay, Message |
| `Stop-OS7Container` | Stops a container, and says what it is doing afterwards. | **Name**, TimeoutSeconds |
| `Stop-OS7ContainerApplication` | Stops every container of an application, dependants first. | **Name** |
| `Stop-OS7RemoteDesktopSession` | Sign a Remote Desktop user out, ending everything they had open. | **Id**, Force |
| `Stop-OS7Service` | Stops a service and reports what it became. | **Name** |
| `Stop-Service` | Stops a service and reports what it became. | **Name**, **DisplayName**, **InputObject**, Include, Exclude, Force, NoWait, PassThru |
| `Suspend-Service` | Freezes a service's processes — systemd's nearest thing to a paused Windows service. | **Name**, **DisplayName**, **InputObject**, Include, Exclude, PassThru |
| `Sync-OS7Time` | Asks chrony to correct the clock now, and reports what it did. | SettleSeconds |
| `Test-OS7Backup` | Check the backup layer's decisions, offline or against this machine. | Live |
| `Test-OS7BackupTarget` | Is this target reachable, healthy, and holding what it should? | Name |
| `Test-OS7Directory` | Whether this machine can reach and use a domain controller, and which part is broken when it cannot. | **Domain**, Server, Credential, AllowUnencrypted |
| `Test-OS7Domain` | Whether the domain membership actually works, and which part does not. | Domain, ProbeAccount |
| `Test-OS7Network` | Whether this machine can actually reach the network, its resolver and the services OS/7 exists to reach. | Endpoint, Cloud, TimeoutSeconds |
| `Test-OS7RemoteDesktop` | Check the Remote Desktop configuration on this machine, one question at a time. | *keine* |
| `Test-OS7Update` | Check the update train's decisions. No ZFS, no repository, no VM. | *keine* |
| `Uninstall-OS7Tailscale` | Removes Tailscale: logs the node out (unless -KeepIdentity), removes the package, unregisters its source — and with -RemoveState destroys the state dataset. | KeepIdentity, RemoveState |
| `Unlock-OS7Account` | Clear an account's failed sign-in count, so it can be used again. | **Name** |
| `Unlock-OS7ADAccount` | Unlock an account that lockout policy has locked. | **Identity**, Session |
| `Unlock-OS7Resource` | Releases a named lock. | **Name**, Force |
| `Unprotect-OS7Secret` | Opens a sealed secret and returns a [securestring]. THE DELIBERATE EXCEPTION. | **Name** |
| `Unregister-OS7PackageSource` | Removes a registered source: its apt source, its preference, OS/7's copy of its key, its record and its status. | **Name**, Force |
| `Unregister-OS7ScheduledTask` | Removes a task Register-OS7ScheduledTask created — and only such a task. | **Name** |
| `Update-OS7` | Apply the next curated OS/7 release into a new boot environment. | Version, Channel, Source, Stage, Reboot, Keep, AllowDevelopment, Force, IgnoreDriverRebuild |
| `Update-OS7PackageSource` | Brings what registered sources supply up to date, IN PLACE, between releases — the timer's verb (VA7). | **Name**, **All** |
| `Write-OS7JobRecord` | Appends one record to the machine's job journal, and flushes it to the disk before returning. | **JobId**, **Phase**, Record |

