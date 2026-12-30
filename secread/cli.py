import argparse
import json
import sys
from datetime import datetime, timezone

from .indexer import build_index
from .paths import lib_dir
from .server import create_app
from .updater import scan_repos, update_repos
from .cron_manager import install as cron_install
from .cron_manager import uninstall as cron_uninstall
from .cron_manager import list_tasks as cron_list


def cmd_serve(a):
    app = create_app()
    if a.debug:
        app.run(host=a.host, port=a.port)
        return
    try:
        from waitress import serve
    except ImportError:
        app.run(host=a.host, port=a.port)
        return
    print(f"secread: http://{a.host}:{a.port} (lib: {lib_dir()})")
    serve(app, host=a.host, port=a.port, threads=8)


def cmd_index(a):
    idx = build_index()
    if not a.quiet:
        print(f"Indexed files: {idx['count']}")
        print(f"Index: {lib_dir()}/_meta/index.json")


def _print_repos(repos):
    for r in repos:
        st = r["status"]
        extra = ""
        if st == "behind":
            extra = f", behind {r['behind']}"
        elif st in ("fetch-error", "error"):
            extra = f", {r.get('error', 'error')}"
        if r.get("pulled") is True:
            extra += ", pulled"
        elif r.get("pull_error"):
            extra += f", pull: {r['pull_error']}"
        print(f"{r['name']:<28} {st:<12} branch {r.get('branch', '?')}{extra}")


def cmd_update(a):
    results = update_repos(pull=a.pull, repo_filter=a.repo)
    if a.json:
        print(json.dumps({"checked": datetime.now(timezone.utc).isoformat(),
                          "pull": a.pull, "results": results},
                         ensure_ascii=False, indent=1))
    else:
        _print_repos(results)
    if not a.pull and any(r["status"] == "behind" for r in results):
        sys.exit(1)


def cmd_status(a):
    repos = scan_repos(fetch=False)
    if a.json:
        print(json.dumps(repos, ensure_ascii=False, indent=1))
    else:
        _print_repos(repos)
        print("(no fetch: data reflects last fetch state)")


def cmd_cron_install(a):
    r = cron_install(a.name)
    print(f"Added: {len(r['added'])} ({', '.join(r['added'])})")
    print(f"Total secread tasks in crontab: {r['total_secread']}")


def cmd_cron_uninstall(a):
    r = cron_uninstall(a.name)
    print(f"Removed: {r['removed']}, remaining: {r['remaining']}")


def cmd_cron_list(a):
    r = cron_list()
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    if not r["installed"]:
        print("No secread tasks in crontab.")
        print(f"Available presets: {', '.join(r['available'])}")
        return
    print("Installed tasks:")
    for t in r["installed"]:
        print(f"  {t.get('name', '?'):<16} {t.get('schedule', ''):<14}  {t['line']}")
    print(f"Available presets: {', '.join(r['available'])}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="secread",
        description="Library reader and manager for security standards")
    ap.add_argument("--lib", help="library path (else SEC_LIB or ~/sec-lib)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("serve", help="run web interface")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8778)
    p.add_argument("--debug", action="store_true")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("index", help="rebuild library index")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_index)

    p = sub.add_parser("update", help="check/pull wiki repo updates")
    p.add_argument("--pull", action="store_true", help="git pull --ff-only")
    p.add_argument("--repo", help="only this repo")
    p.add_argument("--json", action="store_true", help="JSON output")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("status", help="quick repo status without network")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("cron", help="manage cron tasks")
    cron_sub = p.add_subparsers(dest="cron_cmd", required=True)

    q = cron_sub.add_parser("install", help="add tasks to crontab")
    q.add_argument("--name", action="append")
    q.set_defaults(func=cmd_cron_install)

    q = cron_sub.add_parser("uninstall", help="remove tasks from crontab")
    q.add_argument("--name", action="append")
    q.set_defaults(func=cmd_cron_uninstall)

    q = cron_sub.add_parser("list", help="show installed tasks")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_cron_list)

    a = ap.parse_args(argv)
    if a.lib:
        import os
        os.environ["SEC_LIB"] = a.lib
    a.func(a)
