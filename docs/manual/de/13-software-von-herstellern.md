# 13 Software von Herstellern

Manche Software, die eine OS/7-Maschine braucht, liefert nicht OS/7 aus: ein
VPN-Client, ein Überwachungsagent, das Verwaltungswerkzeug eines Herstellers.
Der Hersteller veröffentlicht sie in einem eigenen apt-Repository und in
seinem eigenen Takt. OS/7 lässt ein solches Repository als **registrierte
Quelle** auf eine Maschine, und Tailscale ist die erste Software, die auf
diesem Weg als fertige Rolle kommt (ab 13.5).

Jeder Befehl in diesem Kapitel, der etwas verändert, braucht eine erhöhte
Sitzung — siehe *Erhöhte Rechte* in Kapitel 1.

## 13.1 Was eine registrierte Quelle ist

Die Installationsanleitung eines Herstellers läuft meist auf zwei Schritte
hinaus: seinen Schlüssel dorthin legen, wo apt ihn liest, und sein Repository
in `/etc/apt/sources.list.d/` eintragen. Das funktioniert, und es gibt dem
Repository mehr, als irgendjemand ihm geben wollte. apt nimmt dann **jedes**
Paket daraus — auch einen neueren Build einer Systembibliothek, falls der
Hersteller je einen veröffentlicht — und jedes Update der Maschine bedient
sich dort, ohne dass festgehalten wird, was woher kam.

Eine registrierte Quelle ist dasselbe Repository mit Grenzen drumherum:

| Was | Wo | Was es bewirkt |
|---|---|---|
| der Schlüssel des Herstellers, **gegen einen Fingerabdruck geprüft**, bevor irgendetwas geschrieben wird | `/etc/os7/keyrings/<name>.gpg` | ein anderer als der genannte Schlüssel wird abgewiesen, und es bleibt nichts zurück |
| das Repository, signiert mit genau diesem Schlüssel | `/etc/apt/sources.list.d/os7-vendor-<name>.sources` | |
| eine apt-Präferenz | `/etc/apt/preferences.d/os7-vendor-<name>.pref` | **nur die genannten Pakete** dürfen von diesem Host kommen; alles andere, was er anbietet, steht auf Priorität −1 — nie installiert, nie ein Upgrade |
| ein Eintrag | `/etc/os7/package-sources/<name>.json` | was zugelassen wurde, von wem und wann |

Bevor der Befehl zurückkehrt, aktualisiert er den Index genau dieser einen
Quelle und verlangt, dass die Signatur stimmt. Ein Repository, das mit einem
anderen als dem festgelegten Schlüssel signiert, wird wieder entfernt, und der
Befehl schlägt fehl. Eines, das gar nicht erreichbar ist, bleibt registriert
und sagt, dass es noch nicht geprüft ist.

## 13.2 Die Quellen dieser Maschine

```powershell
Get-OS7PackageSource
```

![Die registrierten Quellen: der Schlüssel, ob der Index geprüft wurde, und was die Quelle auf dieser Maschine liefert.](images/v0-package-sources.png)

`KeyringIntact` sagt, ob der Schlüssel auf der Platte noch genau der
zugelassene ist. `Verified` und `VerifiedAt` sagen, ob der Index bei der
letzten Abfrage geprüft werden konnte — und, wenn nicht mehr, seit wann nicht.
`Installed` ist, was diese Quelle auf der Maschine liefert, `Updates`, was sie
bewegen würde. Die Abfrage lädt nichts herunter. Stimmt etwas nicht, sagt
`Attention`, was, und welcher Befehl es behebt.

`-All` listet zusätzlich jede andere apt-Quelle der Maschine, jede mit einer
Klasse:

```powershell
Get-OS7PackageSource -All | Format-Table Name,Class,Enabled
```

![Jede apt-Quelle der Maschine, eingeordnet.](images/v1-package-sources-all.png)

| Klasse | Was es ist |
|---|---|
| `Release` | das festgeschriebene Ubuntu-Archiv und das OS/7-Repository. `Update-OS7` schreibt sie |
| `Image` | Herstellerquellen, die das Installationsmedium mitgebracht hat — auf amd64 die von Microsoft für Edge, VS Code, das Intune-Portal und die Azure CLI. Sie sind nicht eingegrenzt, und `Attention` sagt das |
| `Registered` | die, um die es in diesem Kapitel geht |
| `Unregistered` | alles andere: eine Datei, die jemand von Hand angelegt hat. Sie nimmt an jedem Update teil, ohne dass sie etwas begrenzt, und auch das sagt `Attention` |

> **Eine einzige nicht registrierte Datei hält jedes Update an**: eine, die
> dasselbe Repository wie eine registrierte Quelle nennt, **aber mit einem
> anderen Schlüssel**. apt liest dann überhaupt keine Quelle mehr
> (*Conflicting values set for option Signed-By*). `Get-OS7PackageSource -All`
> nennt die Datei, `Register-OS7PackageSource` registriert nicht daneben, und
> `Update-OS7` verweigert, bis eine der beiden weg ist.

## 13.3 Ein Repository registrieren

Eine Quelle, die das Release schon beschreibt — die von Tailscale ist eine —,
braucht nur ihren Namen:

```powershell
Register-OS7PackageSource -Name tailscale -FromRelease
```

Das Release liefert die Adresse und den Fingerabdruck des Schlüssels, der
Hersteller die Version. Jedes andere Repository wird vollständig angegeben:

```powershell
Register-OS7PackageSource -Name example `
    -Uri https://pkgs.example.com/ubuntu -Suite resolute `
    -KeyUri https://pkgs.example.com/key.gpg `
    -Fingerprint 0123456789ABCDEF0123456789ABCDEF01234567 `
    -Package example-agent
```

| Parameter | Was es ist |
|---|---|
| `-Fingerprint` | der Fingerabdruck des Schlüssels, **aus der Dokumentation des Herstellers** — dort abgelesen, nicht aus der Schlüsseldatei, die er prüfen soll |
| `-KeyUri` / `-KeyFile` | woher der Schlüssel kommt: eine `https`-Adresse oder eine Datei, die schon vorliegt |
| `-Package` | die Pakete, die diese Quelle liefern darf |
| `-UpdatePolicy` | `Follow` (die Vorgabe) lässt den täglichen Timer sie weiterbewegen (13.4); `Manual` überlässt das Ihnen |

Registrieren lässt zu, installiert aber nichts. Das tut `apt install
example-agent` — oder der eigene Befehl der Rolle, wo es einen gibt.

Eine Quelle entfernen:

```powershell
Unregister-OS7PackageSource -Name example
```

Der Befehl verweigert, solange ein Paket aus dieser Quelle installiert ist:
Ohne seine Quelle bleibt ein Paket für immer auf seiner Version stehen, und
nichts sagt, warum. `-Force` lässt es absichtlich so zurück.

## 13.4 Aktuell halten

Die Software eines Herstellers folgt dessen Versionen, nicht denen des
Release. Zwei Dinge bewegen sie.

**Jedes Update.** `Update-OS7` (Kapitel 6) nimmt die registrierten Quellen mit
in die neue Bootumgebung. Der Schlüssel jeder Quelle wird zuerst
zurückgelesen; eine Quelle, deren Schlüssel nicht mehr passt, bleibt bei
diesem Update außen vor, statt dass ihr vertraut wird. Das Ergebnis nennt in
`VendorPackages` jedes Herstellerpaket, das seine Version gewechselt hat — das
Paket, von welcher zu welcher Version, seine Quelle und deren Klasse —, und
dieselben Zeilen stehen im Update-Protokoll.

**Zwischen den Releases ein Timer.** `os7-vendor-update.timer` läuft einmal am
Tag und bewegt die registrierten Pakete **an Ort und Stelle** weiter: Für jede
Quelle mit der Richtlinie `Follow` wird der Schlüssel geprüft, der Index
dieser Quelle allein aktualisiert und muss geprüft werden können, und dann
werden nur die installierten Pakete aktualisiert, die diese Quelle liefert.
Nie ein vollständiges Upgrade: Das Ubuntu-Archiv bewegt sich mit einem Release
und nicht dazwischen.

```powershell
Get-OS7ScheduledTask os7-vendor-update.timer
```

![Das tägliche Herstellerupdate, als geplante Aufgabe.](images/v2-vendor-timer.png)

`NextRun` und `Healthy` beantworten, ob er laufen wird. `StartupType` zeigt
`disabled`, wie bei der Update-Prüfung in 6.8: Das Paket hängt beide Timer
selbst an `timers.target` statt über `/etc`, und die Spalte kommt von
`systemctl is-enabled`, das nur in `/etc` nachsieht.

Was sich bewegt hat, steht in `/var/log/os7/vendor-update.log`, außerhalb der
Bootumgebung. Derselbe Lauf von Hand:

```powershell
Update-OS7PackageSource -All
Update-OS7PackageSource -Name tailscale     # auch für eine Quelle auf Manual
```

Weil der Timer an Ort und Stelle arbeitet und nicht in einer neuen
Bootumgebung, nimmt ein `Restore-OS7` ein Herstellerpaket auf die Version
zurück, die die ältere Umgebung hatte. Der nächste Lauf des Timers bewegt es
wieder nach vorn.

## 13.5 Tailscale: installieren

Tailscale verbindet Maschinen zu einem privaten Netz — einem *Tailnet* — über
WireGuard, wo immer sie stehen. Auf OS/7 ist es eine Rolle: Es ist nicht auf
dem Installationsmedium, es wird bewusst installiert, und seine Version folgt
dem stabilen Kanal von Tailscale.

```powershell
Install-OS7Tailscale
```

Der Befehl fragt zuerst nach einer Bestätigung. Im Bild beantwortet
`-Confirm:$false` sie vorab, und das Ergebnis geht in `$r`, sodass auf dem
Bildschirm die Schritte stehen, während sie geschehen:

```powershell
$r = Install-OS7Tailscale -Confirm:$false
```

![Install-OS7Tailscale auf einer Maschine ohne Tailscale, Schritt für Schritt.](images/v3-tailscale-install.png)

Was er tut, in dieser Reihenfolge — und die Reihenfolge ist der Kern:

1. Er legt `rpool/DATA/lib/tailscale` an und hängt es unter
   `/var/lib/tailscale` ein, **bevor** es das Paket gibt. Dieses Verzeichnis
   enthält die Identität der Maschine im Tailnet, einschließlich ihres privaten
   Schlüssels. Auf einem eigenen Dataset bleibt sie über Updates und
   Rücksprünge hinweg dieselbe (13.9), und sie ist bewusst **nicht** in der
   Sicherungsrichtlinie: Ein Knotenschlüssel, der auf eine zweite Maschine
   zurückgespielt wird, ergibt zwei Maschinen mit einer Identität.
2. Er registriert das Repository von Tailscale aus dem Release (13.3). Nur das
   Paket `tailscale` darf von dort kommen.
3. Er installiert das Paket.
4. Er startet den Dienst mit Tailscale SSH und dem eigenen Updater von
   Tailscale **aus** (13.7).
5. Er hält den Paketbestand fest, damit das nächste Update das neue Paket
   nicht als Abweichung meldet.
6. Er fragt jeden dieser Punkte zurück. `Checks` im Ergebnis ist diese Liste,
   jeder Punkt mit seiner eigenen Antwort — 13.8 zeigt sie für eine Übernahme.

Ein zweiter Aufruf auf einer Maschine, die er eingerichtet hat, ändert nichts
und prüft erneut.

Nach der Installation ist die Maschine noch in keinem Tailnet:

```powershell
Get-OS7Tailscale
```

![Installiert, nicht angemeldet — und Attention sagt, wie man sich anmeldet.](images/v4-tailscale-needslogin.png)

`Attention` nennt, was fehlt, und den Befehl, der es behebt. Ein leeres
`Attention` heißt: Es ist nichts zu tun.

## 13.6 Anmelden

Es gibt zwei Wege, und beide enden mit dem eigenen Wort des Dienstes:
`BackendState` `Running` und eine Adresse im Tailnet.

**Mit einem Auth-Key**, für eine Maschine, vor der niemand sitzt. Der
Schlüssel entsteht in der Verwaltung des Tailnets — in der Admin-Konsole von
Tailscale oder mit dem eigenen Befehl des Steuerservers. Auf OS/7 kommt er
zuerst in den **Geheimnisspeicher**, versiegelt an das TPM dieser Maschine,
und er wird nie auf einer Befehlszeile getippt:

```powershell
New-OS7Secret -Name tailscale-authkey -Value (Read-Host -AsSecureString -Prompt 'Auth-Key')
Get-OS7Secret tailscale-authkey
```

![Der Geheimnisspeicher zeigt den Namen eines Geheimnisses, wie es versiegelt ist und wann es angelegt wurde — nie seinen Wert.](images/v5-secret.png)

```powershell
Connect-OS7Tailscale -AuthKeySecret tailscale-authkey
```

Der Schlüssel verlässt den Speicher nicht als Wert: Ein Job bekommt ihn als
Datei und gibt `tailscale up` den Pfad dieser Datei. Eine Maschine, die sich an
einem anderen Steuerserver als dem von Tailscale anmeldet — einem selbst
betriebenen Headscale —, nennt ihn mit `-LoginServer`. Das Bild stammt von
einer solchen Maschine:

```powershell
$ls = 'https://headscale.os7.test:8443'
Connect-OS7Tailscale -AuthKeySecret tailscale-authkey -LoginServer $ls
```

![Angemeldet aus dem Geheimnisspeicher: Running, eine Adresse im Tailnet, Tailscale SSH und der Updater aus.](images/v6-tailscale-connect.png)

Ein Geheimnis, das es nicht gibt, wird mit seinem Namen abgewiesen. Ein
Schlüssel, den der Steuerserver nicht annimmt, endet mit dem Grund der
Anmeldung selbst — zum Beispiel:

```
…the login job tailscale-login-14f6a2cd failed: tailscale up did not log in:
backend error: handling register with auth key: failed to parse auth-key: key
too short, expected at least 77 chars after prefix, got 32
```

Ein **getaggter** Auth-Key ergibt einen Knoten, dessen Schlüssel nicht
abläuft. Mit einem Schlüssel ohne Tag läuft der Knotenschlüssel nach dem
Zeitplan des Tailnets ab, und `Attention` sagt das vierzehn Tage vorher.

**Per URL**, wenn ein Mensch dabei ist:

```powershell
Connect-OS7Tailscale
```

Der Befehl gibt eine Anmelde-URL aus und wartet — bis zu `-TimeoutSec`,
standardmäßig fünf Minuten —, bis jemand sie öffnet und die Maschine
freigibt. Die URL erscheint nach etwa zehn Sekunden. `-NoWait` gibt sie sofort
zurück; die Anmeldung wird dann fertig, wann immer der Mensch dazu kommt, und
ein erneutes `Connect-OS7Tailscale` danach erledigt, was 13.7 beschreibt.

`-Hostname` setzt den Namen des Knotens, `-AdvertiseTag` seine Tags,
`-AcceptDns`, ob er das DNS des Tailnets verwendet.

Das Tailnet verlassen:

```powershell
Disconnect-OS7Tailscale            # down: noch eingetragen, nicht verbunden
Disconnect-OS7Tailscale -Logout    # ganz aus dem Tailnet heraus
```

## 13.7 Was OS/7 abschaltet, und wie es das sagt

Nach jeder Anmeldung schaltet OS/7 zwei Funktionen von Tailscale ab, und
`Set-OS7Tailscale` kann sie nur jemals **ab**schalten:

* **Tailscale SSH** antwortet an Port 22 der Tailnet-Adresse anstelle von
  OpenSSH. Ein darüber geschickter Befehl läuft auch dann, wenn die
  Kontoprüfungen das Konto abweisen — ein abgelaufenes Konto, `/etc/nologin` —,
  und auf einem Domänenmitglied gehören zu diesen Prüfungen die
  Anmelderegeln des Active Directory. OpenSSH über die Tailnet-Adresse wendet
  sie an.
* **Der eigene Updater von Tailscale** lässt apt im laufenden System laufen,
  mit erlaubten Downgrades, neben dem Update, das OS/7 für dieses Paket schon
  betreibt (13.4) — zu einem Zeitpunkt, den der Administrator des Tailnets
  bestimmt.

Das geschieht nach jeder Anmeldung, weil eine Anmeldung die Einstellungen
ersetzt, für die `tailscale up` keine Option hat; sie vorher abzuschalten wäre
eine Aussage, die die Anmeldung wieder zurücknimmt.

Wer eine davon trotzdem will, schaltet sie mit dem eigenen Befehl von Tailscale
ein — und OS/7 sagt es dann:

```powershell
tailscale set --ssh=true --auto-update=true
Get-OS7Tailscale | Format-List Attention
```

![Beides von Hand eingeschaltet: jedes wird benannt, mit dem, was es bedeutet, und dem Befehl, der es abschaltet.](images/v7-tailscale-attention.png)

```powershell
Set-OS7Tailscale -TailscaleSsh $false -TailscaleAutoUpdate $false
```

![Wieder abgeschaltet — die Antwort ist der danach befragte Dienst, kein Exit-Code.](images/v8-tailscale-set.png)

`-Hostname` und `-AcceptDns` ändern den Namen des Knotens und seine
DNS-Einstellung auf dieselbe Weise.

> **Die Firewall der Maschine filtert das Tailnet nicht.** Was die Maschine
> über das Tailnet erreichen darf, entscheidet die Zugriffsrichtlinie des
> Tailnets. `Notes` sagt das auf jeder verbundenen Maschine, und deshalb gilt
> auch ein mit `-AllowFrom` gesetzter Bereich für Remote Desktop nicht für
> Tailnet-Adressen.

## 13.8 Eine Maschine, die Tailscale schon hat

Wurde Tailscale auf dem Weg des Herstellers installiert — mit seinem Skript
oder seinen zwei apt-Zeilen —, liegt sein Zustand als Verzeichnis **in der
Bootumgebung**. `Get-OS7Tailscale` meldet das, und was es bedeutet:

```powershell
Get-OS7Tailscale
```

![Der Zustand liegt in der Bootumgebung: Attention sagt, was das bedeutet, und nennt -Adopt.](images/v9-tailscale-documented.png)

`Install-OS7Tailscale` verweigert auf einer solchen Maschine und ändert
nichts. `-Adopt` übernimmt sie und **behält die Identität** — das Tailnet sieht
danach dieselbe Maschine wie vorher:

```powershell
$r = Install-OS7Tailscale -Adopt -Confirm:$false
```

![Die Übernahme, Schritt für Schritt: der Zustand auf ein eigenes Dataset kopiert, die alte Kopie erst ganz am Ende entfernt.](images/va-tailscale-adopt.png)

```powershell
$r.Checks | Format-Table Ok,Check,Detail -Wrap
```

![Was die Übernahme danach zurückgefragt hat — die letzte Prüfung ist die, für die es sie gibt.](images/vb-tailscale-adopt-checks.png)

Der Reihe nach: Der Dienst wird angehalten; der Zustand wird mit seinen
Rechten auf das neue Dataset kopiert; das Dataset wird anstelle des
Verzeichnisses eingehängt; die Quelldatei des Herstellers wird entfernt und die
des Release registriert; der Dienst wird gestartet, und **derselbe Knoten** muss
antworten. Erst dann wird die Kopie in der Bootumgebung gelöscht. Kommt der
Knoten nicht als er selbst zurück, legt die Übernahme den alten Zustand
beiseite und sagt das.

> **Ältere Bootumgebungen enthalten den Schlüssel noch.** Jede Bootumgebung von
> vor der Übernahme — und jeder Snapshot davon — behält ihre eigene Kopie von
> `/var/lib/tailscale`, einschließlich des privaten Schlüssels; `-Adopt` kommt
> an sie nicht heran. Die Kopien verschwinden, wenn diese Umgebungen entfernt
> werden (Kapitel 5).

## 13.9 Updates und Rücksprünge

Auf seinem Dataset ist die Identität in jeder Bootumgebung dieselbe.
`Update-OS7` kopiert sie nicht, und `Restore-OS7` nimmt sie nicht zurück: Nach
einem Rücksprung ist die Maschine im Tailnet derselbe Knoten wie vorher.

Beim Paket ist das anders. Es liegt in der Bootumgebung wie alles Installierte,
also läuft nach `Restore-OS7` in der älteren Umgebung die Tailscale-Version,
die sie damals hatte. Diese Version liest den Zustand auf dem Dataset, den die
neuere geschrieben hat, und die Maschine antwortet als derselbe Knoten; der
nächste Lauf des Timers bringt das Paket wieder nach vorn.

Ein Rücksprung in eine Umgebung von **vor** einer Übernahme findet außerdem das
eigene `/var/lib/tailscale`-Verzeichnis dieser Umgebung vor — mit dem
Schlüssel von damals. Das Dataset ist auch dort darüber eingehängt, also wird
es nicht benutzt; es ist eine Kopie eines privaten Schlüssels auf der Platte,
bis diese Umgebung entfernt wird.

## 13.10 Tailscale entfernen

```powershell
Uninstall-OS7Tailscale
```

Der Befehl meldet die Maschine vom Tailnet ab, entfernt das Paket und hebt die
Registrierung seiner Quelle auf. Er entfernt und löscht nie vollständig
(*purge*): Das Purge von Tailscale würde das Dataset leeren und dann am
Einhängepunkt scheitern. Das Dataset bleibt mit dem, was darin übrig ist,
erhalten.

`-KeepIdentity` lässt die Abmeldung aus, sodass ein späteres
`Install-OS7Tailscale` ohne Anmeldung als derselbe Knoten zurückkommt.
`-RemoveState` zerstört auch das Dataset:

```powershell
Uninstall-OS7Tailscale -RemoveState
```

![Entfernt: abgemeldet, Paket und Quelle weg, das Dataset zerstört.](images/vc-tailscale-uninstall.png)

## 13.11 Container auf einer Tailnet-Maschine

Die Adressen von Tailscale sind `100.64.0.0/10`, und auf einem Tailnet-Knoten
wird Verkehr aus diesem Bereich auf jeder anderen Schnittstelle verworfen. Ein
Containernetz in diesem Bereich wäre unerreichbar, also verweigert
`Install-OS7ContainerHost` es, bevor er irgendetwas schreibt:

```
Install-OS7ContainerHost refused before writing anything: … 100.70.0.1/24
overlaps this machine's tailnet (Tailscale drops traffic from it on every
other interface), 100.64.0.0/10. Choose other ranges with -Bridge and
-AddressPool.
```
