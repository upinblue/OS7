#!/usr/bin/env python3
"""
The Containers window's root helper as a SESSION — its trust boundary, driven
the way the window drives it, with no polkit and no engine.

    ./check-container-session.py           the cases
    ./check-container-session.py --prove   plant defects; each must go RED

WHY THIS EXISTS. Until 2026-11-13 the window started one pkexec per verb, and
polkit remembers an administrator's password for five minutes FROM SIGN-IN
(M-CT22) and not at all in a remote session — so a click on Start over RDP was
three password dialogs. The helper now keeps one process per window and reads
one request per line (container-helper.ps1, "THE SESSION"). That turns a
process that used to live for one verb into one that lives for as long as the
window, so what it REFUSES matters more than it did, and is what this asks:

  * the Install verb sent down the session is refused BY NAME and nothing
    runs (removing runs here since 2026-12-01: the window's question confirms
    it) — the class wall is the same one the one-shot path
    has, reached a new way;
  * an argument with a control character, a request that is not one JSON
    object, an unknown verb and `session` itself are refused, and the session
    SURVIVES each refusal (one bad line must not cost the operator a sign-in);
  * a verb that reads a description and was sent none is refused AT ONCE —
    left alone it would fall through to [Console]::In.ReadToEnd() and read the
    session's own request stream, which is a hang, not an error;
  * only the operate helper holds a session at all;
  * closing standard input ends it — which is what happens when the window
    closes or dies, and the only way, since the window cannot kill root's
    process — and so does the idle timeout, by itself.

What this does NOT ask: polkit (pkexec is not in the path here; that needs a
seat, and the GUI bench is where it is measured) and any verb's ANSWER, which
is check-container-logic.py's against a fake engine. A verb that reaches the
engine here gets whatever the engine-less host says; the check requires only
that an answer of the right SHAPE comes back and that the session lives on.

Needs pwsh. Seconds. Both hosts.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
HELPER = os.path.join(REPO, "build", "packages", "os7-app-containers", "tree",
                      "usr", "lib", "os7", "container-helper.ps1")
MODULES = os.path.join(REPO, "powershell")

FAILS = []


def check(ok, what, detail=""):
    print(f"      {'ok  ' if ok else 'FAIL'}  {what}" + (f"   [{detail}]" if detail else ""))
    if not ok:
        FAILS.append(what)


class Session:
    """One helper process, spoken to the way OS7.Shell's PolkitSession does."""

    def __init__(self, helper, channel="operate", *args):
        env = dict(os.environ)
        env["PSModulePath"] = MODULES + os.pathsep + env.get("PSModulePath", "")
        self.p = subprocess.Popen(
            ["pwsh", "-NoProfile", "-NonInteractive", "-File", helper,
             "-Channel", channel, "session", *args],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env=env, text=True, encoding="utf-8", bufsize=1)
        self.lines = []
        self.stray = []
        self.cond = threading.Condition()
        self.stderr = ""
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._err, daemon=True).start()
        self.next_id = 0

    def _read(self):
        for line in self.p.stdout:
            with self.cond:
                text = line.strip()
                if text.startswith('{"') and '"os7session"' in text:
                    self.lines.append(json.loads(text))
                elif text:
                    self.stray.append(text)
                self.cond.notify_all()
        with self.cond:
            self.lines.append(None)
            self.cond.notify_all()

    def _err(self):
        self.stderr = self.p.stderr.read()

    def take(self, timeout):
        deadline = time.time() + timeout
        with self.cond:
            while not self.lines:
                left = deadline - time.time()
                if left <= 0:
                    return "TIMEOUT"
                self.cond.wait(left)
            return self.lines.pop(0)

    def raw(self, text, timeout=60):
        self.p.stdin.write(text + "\n")
        self.p.stdin.flush()
        return self.take(timeout)

    def ask(self, verb, args=None, input_=None, timeout=60):
        self.next_id += 1
        line = json.dumps({"id": self.next_id, "verb": verb, "args": args or [], "input": input_})
        answer = self.raw(line, timeout)
        return answer

    def close(self, timeout=20):
        try:
            self.p.stdin.close()
        except OSError:
            pass
        try:
            return self.p.wait(timeout)
        except subprocess.TimeoutExpired:
            self.p.kill()
            return "TIMEOUT"


def refused(answer, *words):
    return (isinstance(answer, dict) and answer.get("exit", 0) != 0
            and all(w in answer.get("stderr", "") for w in words))


def cases(helper):
    print("  1. The session starts, and says so first")
    s = Session(helper)
    ready = s.take(120)
    check(isinstance(ready, dict) and ready.get("ready") is True,
          "the first line is the ready line — the window's proof polkit said yes", str(ready)[:120])
    check(isinstance(ready, dict) and ready.get("idleSeconds") == 900,
          "and with no argument the idle time is the 900-second ceiling")

    print()
    print("  2. What the operate session refuses, and survives")
    a = s.ask("install-host")
    check(refused(a, "Install", "not run"),
          "the Install verb down the session is refused by name", (a or {}).get("stderr", "")[:100] if isinstance(a, dict) else str(a))
    a = s.ask("remove", ["web"])
    check(isinstance(a, dict) and "not run" not in a.get("stderr", ""),
          "a Destroy verb is NOT refused by the class wall - removing is confirmed by the window (2026-12-01)", str(a)[:120])
    check(isinstance(a, dict) and a.get("id") == s.next_id, "an answer carries its request's id")
    a = s.ask("start", ["web\nrm"])
    check(refused(a, "control character") and a.get("exit") == 2,
          "an argument with a line break is refused before anything runs")
    a = s.ask("start", [5])
    check(refused(a, "not a string"), "an argument that is not a string is refused")
    a = s.raw("this is not json")
    check(refused(a, "not one JSON object"), "a line that is not a JSON object is refused")
    a = s.raw("[1,2]")
    check(refused(a, "not one JSON object"), "and so is JSON that is not an object")
    a = s.ask("Remove")
    check(refused(a, "no verb"), "a verb outside the name pattern is refused")
    a = s.ask("session")
    check(refused(a, "no verb"), "`session` inside a session is refused")
    a = s.ask("detonate")
    check(refused(a, "not a container verb"), "a verb the table does not have is refused by the table's own sentence")
    a = s.ask("start", ["a"] * 17)
    check(refused(a, "16 arguments"), "more than 16 arguments are refused")

    started = time.time()
    a = s.ask("validate", [], None, timeout=20)
    check(refused(a, "reads a description", "carried none"),
          "a verb that reads a description and was sent none is refused",
          str(a)[:120])
    check(time.time() - started < 15,
          "AT ONCE — not by reading the session's own request stream", f"{time.time() - started:.1f}s")
    a = s.ask("validate", [], 7)
    check(refused(a, "not a string"), "a description that is not a string is refused")

    print()
    print("  3. A verb that may run gets an answer of the right shape, and the session lives on")
    a = s.ask("host", timeout=120)
    check(isinstance(a, dict) and isinstance(a.get("exit"), int)
          and isinstance(a.get("stdout"), str) and isinstance(a.get("stderr"), str),
          "`host` (Read) answers with exit, stdout and stderr", str(a)[:140])
    if isinstance(a, dict) and a.get("exit") == 0:
        try:
            parsed = json.loads(a["stdout"])
            check(isinstance(parsed, list), "and its stdout is the verb's JSON array, whole")
        except ValueError as ex:
            check(False, "and its stdout is the verb's JSON array, whole", str(ex))
    a = s.ask("validate", [], json.dumps({"Name": "web", "Image": "nginx:1.27"}), timeout=120)
    check(isinstance(a, dict) and "carried none" not in a.get("stderr", ""),
          "a description in `input` reaches the verb", str(a)[:140])
    a = s.ask("install-host")
    check(refused(a, "Install"), "after all of that the session is still there, and still refuses")
    check(not s.stray, "nothing but answer lines reached standard output (#60)", "; ".join(s.stray[:2]))

    print()
    print("  4. How it ends")
    code = s.close()
    check(code == 0, "closing standard input ends it — the window closing, or dying", f"exit {code}")

    s = Session(helper, "operate", "2")
    ready = s.take(120)
    check(isinstance(ready, dict) and ready.get("idleSeconds") == 2, "an idle time can be asked for")
    started = time.time()
    try:
        code = s.p.wait(30)
    except subprocess.TimeoutExpired:
        code = "TIMEOUT"
        s.p.kill()
    s.take(5)
    check(code == 0 and time.time() - started < 25,
          "and with no request for that long it ends by itself", f"exit {code}, {time.time() - started:.1f}s")
    check("ended after 2 seconds" in s.stderr, "saying why on standard error", s.stderr.strip()[:100])

    for bad in ("0", "901", "abc"):
        s = Session(helper, "operate", bad)
        code = s.close()
        check(code == 2 and isinstance(s.take(5), (type(None), str)),
              f"an idle time of '{bad}' is refused before a session exists")

    for channel in ("destroy", "install"):
        s = Session(helper, channel)
        first = s.take(60)
        code = s.close()
        check(code == 2 and first is None and "only the operate helper" in s.stderr,
              f"the {channel} helper holds no session — polkit asks for every one of its verbs")


def prove():
    print("OS/7 container helper session — do the rules FIRE?")
    plants = [
        ("the class wall removed from the session",
         "-Class 'Read', 'Operate', 'Destroy' -ErrorVariable", "-ErrorVariable",
         "the Install verb down the session is refused by name"),
        ("the empty-description refusal removed",
         "if ($readsInput[$requestVerb] -and", "if ($false -and $readsInput[$requestVerb] -and",
         "a verb that reads a description and was sent none is refused"),
        ("the argument rule removed",
         "-or $a -notmatch '^[^\\x00-\\x1f\\x7f]{0,256}\\z'", "",
         "an argument with a line break is refused before anything runs"),
        ("a session allowed on every channel",
         "if ($Channel -ne 'operate') {", "if ($false) {",
         "the destroy helper holds no session — polkit asks for every one of its verbs"),
        ("the idle timeout removed",
         "[TimeSpan]::FromSeconds($idleSeconds)", "[System.Threading.Timeout]::InfiniteTimeSpan",
         "and with no request for that long it ends by itself"),
    ]
    original = open(HELPER, encoding="utf-8").read()
    results = []
    work = tempfile.mkdtemp(prefix="os7-session-")
    try:
        for name, old, new, expected in plants:
            if old not in original:
                results.append((name, False, "the plant's text is no longer in the helper"))
                continue
            path = os.path.join(work, "container-helper.ps1")
            with open(path, "w", encoding="utf-8") as h:
                h.write(original.replace(old, new, 1))
            FAILS.clear()
            print()
            print(f"  -- planted: {name}")
            cases(path)
            results.append((name, expected in FAILS, f"{len(FAILS)} red"))
    finally:
        shutil.rmtree(work, ignore_errors=True)

    print()
    print("  Every plant must be caught by the case written for it:")
    missed = 0
    for name, caught, detail in results:
        print(f"      {'RED ' if caught else 'MISS'}  {name}   [{detail}]")
        missed += 0 if caught else 1
    return 1 if missed else 0


def main():
    if shutil.which("pwsh") is None:
        sys.exit("pwsh is not on PATH")
    if "--prove" in sys.argv:
        return prove()

    print("OS/7 container helper session")
    print()
    cases(HELPER)
    print()
    if FAILS:
        print(f"  {len(FAILS)} failed:")
        for f in FAILS:
            print(f"    - {f}")
        return 1
    print("  every check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
