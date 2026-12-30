import argparse
import json
import os
import sys
from datetime import datetime, timezone

from .cron_manager import install as cron_install
from .cron_manager import list_tasks as cron_list
from .cron_manager import uninstall as cron_uninstall
from .indexer import build_index
from .paths import lib_dir
from .updater import scan_repos, update_repos


def cmd_serve(a):
    from .config import load_config
    try:
        config = load_config()
    except ValueError as e:
        print(e)
        sys.exit(2)
    app_mod = __import__("secread.server", fromlist=["create_app"])
    app = app_mod.create_app()
    host = a.host or config.host
    port = a.port or config.port
    if a.debug or config.debug:
        print(f"secread (debug): http://{host}:{port}, админка: /admin")
        app.run(host=host, port=port, debug=True)
        return
    try:
        from waitress import serve
    except ImportError:
        print("waitress не установлен, использую Flask dev-сервер")
        app.run(host=host, port=port)
        return
    print(f"secread: http://{host}:{port}")
    print(f"Библиотека: {lib_dir()}")
    print(f"Админ-панель: http://{host}:{port}/admin")
    serve(app, host=host, port=port, threads=8)


def cmd_index(a):
    idx = build_index()
    if not a.quiet:
        print(f"Проиндексировано файлов: {idx['count']}")
        print(f"Индекс: {lib_dir()}/_meta/index.json")


def _print_repos(repos):
    for r in repos:
        st = r["status"]
        extra = ""
        if st == "behind":
            extra = f", позади на {r['behind']}"
        elif st in ("fetch-error", "error"):
            extra = f", {r.get('error', 'ошибка')}"
        if r.get("pulled") is True:
            extra += ", pull выполнен"
        elif r.get("pull_error"):
            extra += f", pull: {r['pull_error']}"
        print(f"{r['name']:<28} {st:<12} ветка {r.get('branch', '?')}{extra}")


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
        print("(без fetch: цифры отражают состояние последнего fetch)")


def cmd_config(a):
    from .config import load_config_safe
    c = load_config_safe()

    def mask(s):
        return (s[:2] + "***") if s else "(не задано)"

    print(f"lib_dir        : {c.lib_dir}")
    print(f"host:port      : {c.host}:{c.port}")
    print(f"auth_enabled   : {c.auth_enabled}")
    print(f"local_user     : {c.local_user}")
    print(f"local_password : {mask(c.local_password)}")
    print(f"oidc_enabled   : {c.oidc_enabled}")
    print(f"oidc_client_id : {c.oidc_client_id or '(не задано)'}")
    print(f"oidc_secret    : {mask(c.oidc_client_secret)}")
    print(f"session_hours  : {c.session_lifetime_hours}")


def cmd_cron_install(a):
    r = cron_install(a.name)
    print(f"Добавлено задач: {len(r['added'])} ({', '.join(r['added'])})")
    print(f"Всего secread-задач в crontab: {r['total_secread']}")


def cmd_cron_uninstall(a):
    r = cron_uninstall(a.name)
    print(f"Удалено: {r['removed']}, осталось: {r['remaining']}")


def cmd_cron_list(a):
    r = cron_list()
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return
    if not r["installed"]:
        print("Задачи secread в crontab не установлены.")
        print(f"Доступные пресеты: {', '.join(r['available'])}")
        return
    print("Установленные задачи:")
    for t in r["installed"]:
        print(f"  {t.get('name', '?'):<16} {t.get('schedule', ''):<14}  {t['line']}")
    print(f"Доступные пресеты: {', '.join(r['available'])}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="secread",
        description="Ридер и менеджер библиотеки ИБ-стандартов")
    ap.add_argument("--lib", help="путь к библиотеке (иначе SEC_LIB или ~/sec-lib)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("serve", help="запустить веб-интерфейс и админку")
    p.add_argument("--host")
    p.add_argument("--port", type=int)
    p.add_argument("--debug", action="store_true")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("index", help="пересобрать индекс библиотеки")
    p.add_argument("--quiet", action="store_true")
    p.set_defaults(func=cmd_index)

    p = sub.add_parser("update", help="проверить и подтянуть обновления вики")
    p.add_argument("--pull", action="store_true")
    p.add_argument("--repo")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_update)

    p = sub.add_parser("status", help="состояние репозиториев без сети")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("config", help="показать эффективную конфигурацию")
    p.set_defaults(func=cmd_config)

    p = sub.add_parser("cron", help="управление cron-задачами")
    cron_sub = p.add_subparsers(dest="cron_cmd", required=True)
    q = cron_sub.add_parser("install")
    q.add_argument("--name", action="append")
    q.set_defaults(func=cmd_cron_install)
    q = cron_sub.add_parser("uninstall")
    q.add_argument("--name", action="append")
    q.set_defaults(func=cmd_cron_uninstall)
    q = cron_sub.add_parser("list")
    q.add_argument("--json", action="store_true")
    q.set_defaults(func=cmd_cron_list)

    a = ap.parse_args(argv)
    if a.lib:
        os.environ["SEC_LIB"] = a.lib
    a.func(a)
