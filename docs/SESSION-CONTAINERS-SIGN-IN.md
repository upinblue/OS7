# Session: the Containers window asks once (2026-11-13 – 2026-12-01)

A colleague reported that the Containers window asks for the administrator's
password at every step. This session found why, changed the window so that it
asks once per window, and — by the owner's decision — stopped asking polkit a
second time for removals. CONTAINERS-PLAN CT5 is amended in place.

## 1. Why it asked at every step (read from the code and M-CT22)

| Cause | Effect |
|---|---|
| Every verb was its own `pkexec /usr/libexec/os7-container-helper…` | one polkit question per verb whenever polkit had nothing remembered |
| `auth_admin_keep` holds for about five minutes **from sign-in**, not from last use (M-CT22, measured 2026-10-30) | anyone working longer was asked again, click by click |
| Removing used `org.os7.containers.destroy`, `auth_admin` every time | the window's own question, then polkit, then — after five minutes — the redraw's prompt |
| A remote session (RDP) gets `allow_any` = `auth_admin` for every action | one click on Start was **three** dialogs: the verb, then `host` and `list` to redraw |

polkit's five minutes are hard-coded in polkit and cannot be configured, so
no policy change could have fixed the first two rows.

## 2. What changed

- **`os7-container-helper session [idle-seconds]`** (`container-helper.ps1`):
  started once by *Sign in…*, it writes a ready line (the window's proof that
  polkit said yes — pkexec starts the helper only then), then reads one JSON
  request per line and answers one marked line per request. It ends when its
  standard input closes — the window closed or died — or after 900 s with no
  request. Only the operate helper holds a session.
- **What it refuses is unchanged in kind:** the channel is the wrapper's, the
  class wall is `Invoke-OS7ContainerVerb -Class` (now `Read, Operate, Destroy`;
  `Install` is refused by name), every argument passes the control-character
  rule, and names are matched case-sensitively (`-cnotmatch`: `-notmatch`
  ignores case, found on the first run). New: a verb that reads a description
  and was sent none is refused at once — left alone it would fall through to
  `[Console]::In.ReadToEnd()` and read the session's own request stream.
- **`PolkitSession`** in `OS7.Shell` (over an `ILineTransport`, so a self-test
  can hold the conversation with no process), and `ContainerChannel` opens it
  lazily: a session that ended by itself is replaced on the next click, so the
  click is not lost; one that ends *while* a verb runs is reported and not
  retried, because `create` twice is not `create` once. The window ends the
  session when it closes.
- **Removing goes down the session** (owner, 2026-12-01). The window's own
  question names what is lost — for a volume, its data. Installing keeps its
  own helper and its own prompt. `os7-container-helper-destroy` and its
  `auth_admin` action stay, unused by the window, and the operate action's
  message now says the sign-in covers removing for as long as the window is
  open.

## 3. What was measured

| Check | Result |
|---|---|
| `check-container-session.py` (new; the real helper driven by pwsh 7.6.9, no polkit, no engine) | 30 ok |
| `check-container-session.py --prove` | 5 of 5 planted defects RED |
| `os7-containers --self-test` (run with the host's .NET; Docker Desktop was off) | 71 ok, 10 of them new |
| `check-gui-logic.py`, `--self-test` | all ok; 6 ok |
| `check-container-logic.py` | GREEN |

## 4. What was NOT measured

- **polkit itself.** No run on a machine yet: that exactly one dialog appears
  per window, that nothing asks again within the idle time, that the session
  survives in an RDP session, and that no root `pwsh` is left after the window
  closes. That is the next step, on a GUI bench under `D:\OS7\work`.
- `check-gui-logic.py --docker os7-build:amd64` — Docker Desktop was off; the
  self-test ran on the host instead.
- arm64, as for the whole window.
