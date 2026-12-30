import os
import shlex
import subprocess

MARKER = "# secread-auto"

PRESETS = {
    "update-check": {
        "schedule": "0 7 * * 1",
        "args": ["update", "--json"],
        "log": "update.log",
    },
    "update-pull": {
        "schedule": "30 6 * * 3",
        "args": ["update", "--pull", "--json"],
        "log": "pull.log",
    },
    "rebuild-index": {
        "schedule": "15 6 * * *",
        "args": ["index", "--quiet"],
        "log": "index.log",
    },
}


class Crontab:
    def __init__(self, lines):
        self.lines = lines

    @classmethod
    def read(cls):
        r = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
        if r.returncode == 0:
            return cls(r.stdout.splitlines())
        if "no crontab" in r.stderr.lower():
            return cls([])
        raise RuntimeError(f"Cannot read crontab: {r.stderr.strip()}")

    def write(self):
        body = chr(10).join(self.lines)
        if body and not body.endswith(chr(10)):
            body += chr(10)
        subprocess.run(["crontab", "-"], input=body, text=True, check=True)

    def secread_lines(self):
        return [l for l in self.lines if l.strip().endswith(MARKER)]

    def remove_secread(self):
        self.lines = [l for l in self.lines if not l.strip().endswith(MARKER)]


def _secread_bin():
    import sys
    here = os.path.realpath(sys.executable)
    candidate = os.path.join(os.path.dirname(here), "secread")
    if os.path.isfile(candidate) and os.access(candidate, os.X_OK):
        return candidate
    return "secread"


def _lib_dir():
    return os.environ.get("SEC_LIB", str(os.path.expanduser("~/sec-lib")))


def _build_line(name, preset):
    bin_path = _secread_bin()
    lib = _lib_dir()
    log_path = os.path.join(lib, "_meta", preset["log"])
    args = " ".join(shlex.quote(a) for a in preset["args"])
    env = f"SEC_LIB={shlex.quote(lib)}"
    return (
        f"{preset['schedule']} "
        f"{env} {shlex.quote(bin_path)} {args} "
        f">> {shlex.quote(log_path)} 2>&1 {MARKER}"
    )


def install(names=None):
    tab = Crontab.read()
    tab.remove_secread()
    targets = names or list(PRESETS)
    added = []
    for n in targets:
        if n not in PRESETS:
            raise ValueError(f"Unknown task: {n}")
        tab.lines.append(_build_line(n, PRESETS[n]))
        added.append(n)
    tab.write()
    return {"added": added, "total_secread": len(tab.secread_lines())}


def uninstall(names=None):
    tab = Crontab.read()
    before = len(tab.secread_lines())
    if names is None:
        tab.remove_secread()
        removed = before
    else:
        to_remove = set()
        for l in tab.lines:
            for n in names:
                if l.strip().endswith(MARKER) and f" {n} " in l.lower():
                    to_remove.add(l)
        tab.lines = [l for l in tab.lines if l not in to_remove]
        removed = len(to_remove)
    tab.write()
    return {"removed": removed, "remaining": len(tab.secread_lines())}


def list_tasks():
    tab = Crontab.read()
    installed = []
    for l in tab.secread_lines():
        for n, p in PRESETS.items():
            if p["schedule"] in l:
                installed.append({"name": n, "schedule": p["schedule"], "line": l})
                break
        else:
            installed.append({"name": "(unknown)", "line": l})
    return {"installed": installed, "available": list(PRESETS)}
