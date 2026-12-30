"""Админ-панель: репозитории, индекс, cron, система. Всё за login_required."""
from datetime import datetime, timezone

from flask import Blueprint, jsonify, render_template_string, request, session

from .auth import login_required
from .cron_manager import install as cron_install
from .cron_manager import list_tasks as cron_list
from .cron_manager import uninstall as cron_uninstall
from .indexer import build_index, load_index
from .paths import lib_dir
from .updater import scan_repos, update_repos

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

ADMIN_HTML = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>secread — админ-панель</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<link rel="stylesheet" href="/static/admin.css">
</head>
<body class="admin-body">
<header class="admin-header">
  <div class="admin-header-inner">
    <span class="brand-name">SECREAD</span>
    <span class="brand-badge">ADMIN</span>
    <span class="spacer"></span>
    <span class="who">{{ user }}</span>
    <a class="logout" href="/logout">ВЫХОД</a>
    <a class="logout" href="/">РИДЕР</a>
  </div>
</header>
<main class="admin-main">
  <nav class="tabs">
    <button class="tab active" data-tab="repos">РЕПОЗИТОРИИ</button>
    <button class="tab" data-tab="index">ИНДЕКС</button>
    <button class="tab" data-tab="cron">CRON</button>
    <button class="tab" data-tab="system">СИСТЕМА</button>
  </nav>

  <section id="tab-repos" class="tab-content active">
    <div class="actions">
      <button id="btn-check" class="btn">Проверить (fetch)</button>
      <button id="btn-pull" class="btn accent">Подтянуть все (pull)</button>
    </div>
    <div id="repos-list" class="cards">загрузка...</div>
  </section>

  <section id="tab-index" class="tab-content">
    <div class="actions">
      <button id="btn-rebuild" class="btn accent">Пересобрать индекс</button>
    </div>
    <div id="index-info" class="card">загрузка...</div>
  </section>

  <section id="tab-cron" class="tab-content">
    <div class="actions">
      <button id="btn-cron-install" class="btn accent">Установить все задачи</button>
      <button id="btn-cron-uninstall" class="btn danger">Удалить все задачи</button>
    </div>
    <div id="cron-list" class="cards">загрузка...</div>
  </section>

  <section id="tab-system" class="tab-content">
    <div id="system-info" class="card">загрузка...</div>
  </section>
</main>
<script src="/static/admin.js"></script>
</body></html>"""


@admin_bp.route("/")
@login_required
def index():
    return render_template_string(ADMIN_HTML, user=session.get("user", "?"))


@admin_bp.get("/api/repos")
@login_required
def api_repos():
    fetch = request.args.get("fetch") == "1"
    return jsonify({"checked": datetime.now(timezone.utc).isoformat(),
                    "repos": scan_repos(fetch=fetch)})


@admin_bp.post("/api/repos/update")
@login_required
def api_repos_update():
    data = request.get_json(silent=True) or {}
    results = update_repos(pull=bool(data.get("pull")),
                           repo_filter=data.get("repo"))
    return jsonify({"updated": datetime.now(timezone.utc).isoformat(),
                    "results": results})


@admin_bp.get("/api/index")
@login_required
def api_index():
    idx = load_index()
    return jsonify({"generated": idx["generated"], "root": idx["root"],
                    "count": idx["count"]})


@admin_bp.post("/api/index/rebuild")
@login_required
def api_index_rebuild():
    idx = build_index()
    return jsonify({"rebuilt": idx["generated"], "count": idx["count"],
                    "root": idx["root"]})


@admin_bp.get("/api/cron")
@login_required
def api_cron():
    return jsonify(cron_list())


@admin_bp.post("/api/cron/install")
@login_required
def api_cron_install():
    data = request.get_json(silent=True) or {}
    return jsonify(cron_install(data.get("names")))


@admin_bp.post("/api/cron/uninstall")
@login_required
def api_cron_uninstall():
    data = request.get_json(silent=True) or {}
    return jsonify(cron_uninstall(data.get("names")))


@admin_bp.get("/api/system")
@login_required
def api_system():
    return jsonify({
        "lib_dir": str(lib_dir()),
        "user": session.get("user"),
        "login_time": session.get("login_time"),
        "expiry": session.get("expiry"),
        "server_time": datetime.now(timezone.utc).isoformat(),
    })
