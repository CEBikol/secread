import subprocess
from pathlib import Path
from .paths import lib_dir


def _git(cwd, *args, timeout=120):
    return subprocess.run(["git", *args], cwd=cwd,
                          capture_output=True, text=True, timeout=timeout)


def iter_repos():
    wd = lib_dir() / "wikis"
    if not wd.is_dir():
        return []
    return sorted(d for d in wd.iterdir() if (d / ".git").exists())


def repo_info(repo, fetch=False):
    def out(*a):
        r = _git(repo, *a)
        return r.stdout.strip() if r.returncode == 0 else None

    info = {
        "name": repo.name,
        "path": str(repo),
        "branch": out("rev-parse", "--abbrev-ref", "HEAD"),
        "remote": out("remote", "get-url", "origin"),
        "last_commit_date": out("log", "-1", "--format=%cI"),
        "last_commit_subject": out("log", "-1", "--format=%s"),
        "dirty": bool(out("status", "--porcelain")),
    }

    if fetch:
        r = _git(repo, "fetch", "--quiet", "--prune")
        if r.returncode != 0:
            info["status"] = "fetch-error"
            info["error"] = r.stderr.strip()
            return info

    if out("rev-parse", "--abbrev-ref", "@{upstream}"):
        behind = out("rev-list", "--count", "HEAD..@{upstream}")
        ahead = out("rev-list", "--count", "@{upstream}..HEAD")
        info["behind"] = int(behind) if behind and behind.isdigit() else None
        info["ahead"] = int(ahead) if ahead and ahead.isdigit() else None
        if info["behind"] is None:
            info["status"] = "error"
        elif info["behind"] == 0:
            info["status"] = "fresh"
        else:
            info["status"] = "behind"
    else:
        info["status"] = "no-upstream"
    return info


def scan_repos(fetch=False):
    return [repo_info(r, fetch=fetch) for r in iter_repos()]


def update_repos(pull=False, repo_filter=None):
    results = []
    for repo in iter_repos():
        if repo_filter and repo.name != repo_filter:
            continue
        info = repo_info(repo, fetch=True)
        if pull and info.get("status") == "behind":
            if info["dirty"]:
                info["pulled"] = False
                info["pull_error"] = "dirty working tree, pull skipped"
            else:
                r = _git(repo, "pull", "--ff-only", timeout=300)
                info["pulled"] = (r.returncode == 0)
                if r.returncode == 0:
                    info["status"], info["behind"] = "fresh", 0
                else:
                    info["pull_error"] = r.stderr.strip()
        results.append(info)
    return results
