"""Публичный ридер библиотеки. Управление вынесено в админ-панель (/admin)."""
from html import escape
from urllib.parse import quote

from flask import Flask, abort, jsonify, request, send_from_directory

from .admin import admin_bp
from .auth import init_auth
from .config import load_config
from .indexer import kind_of, load_index
from .paths import lib_dir


def render_markdown(text):
    try:
        import markdown
        return markdown.markdown(
            text, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    except ImportError:
        return "<pre>" + escape(text) + "</pre>"


def _page(template, **vals):
    """Безопасная подстановка: не падает на символе $ в именах и тексте."""
    out = template
    for key, value in vals.items():
        out = out.replace("__" + key.upper() + "__", value)
    return out


PAGE = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>secread — библиотека стандартов</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<style>.topbar a.admin-link{color:var(--accent);font:500 12px/1.3 var(--font-display);
text-decoration:none;border:1px solid var(--line-strong);border-radius:2px;
padding:4px 10px;min-height:30px;display:inline-flex;align-items:center}
.topbar a.admin-link:hover{color:var(--text);border-color:var(--accent)}</style>
</head>
<body>
  <aside>
    <div class="brand">
      <span class="brand-name">SECREAD</span>
      <span class="brand-badge">LIBRARY</span>
    </div>
    <div class="search"><input id="q" placeholder="Поиск по имени файла..."></div>
    <div id="tree"></div>
  </aside>
  <main>
    <div class="topbar">
      <span class="crumb" id="crumb"><strong>//</strong> выбери документ</span>
      <span class="spacer"></span>
      <a class="admin-link" href="/admin">ADMIN</a>
    </div>
    <iframe id="viewer" src="about:blank"></iframe>
  </main>
  <script src="/static/app.js"></script>
</body></html>"""


FRAME = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>__TITLE__</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<style>body{margin:0}iframe{width:100vw;height:100vh;border:0;background:var(--surface)}</style>
</head><body class="page-single"><iframe src="__SRC__"></iframe></body></html>"""


MD_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>__TITLE__</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
</head><body class="page-single">
<article class="md-view">
  <div class="eyebrow">// DOCUMENT</div>
  <h1>__TITLE__</h1>
  __BODY__
</article>
</body></html>"""


PAPER_KINDS = {"text", "csv", "json", "xml", "code", "config"}

PAPER_PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><title>__TITLE__</title>
<link rel="stylesheet" href="/static/fonts.css">
<style>
body{margin:0;background:#1b1917;padding:40px 12px 80px;
  font-family:"IBM Plex Sans",Verdana,sans-serif}
.sheet{max-width:880px;margin:0 auto;background:#fdfdfb;color:#141210;
  padding:64px 72px;border-radius:2px;box-shadow:0 10px 44px rgba(0,0,0,.55);
  min-height:1120px}
.sheet h1{font-size:19px;font-weight:600;margin:0 0 28px;padding-bottom:14px;
  border-bottom:1px solid #d8d4cc;color:#141210}
.sheet pre{font-family:"Courier New",monospace;font-size:13px;line-height:1.65;
  white-space:pre-wrap;overflow-wrap:anywhere;margin:0;color:#141210}
@media (max-width:720px){.sheet{padding:32px 20px;min-height:auto}}
</style></head>
<body class="page-single">
<div class="sheet"><h1>__TITLE__</h1><pre>__BODY__</pre></div>
</body></html>"""


def create_app():
    config = load_config()
    app = Flask(__name__, static_folder="static", static_url_path="/static")

    init_auth(app, config)
    app.register_blueprint(admin_bp)

    @app.get("/")
    def home():
        return PAGE

    @app.get("/healthz")
    def healthz():
        return jsonify({"status": "ok"})

    @app.get("/api/index")
    def api_index():
        return jsonify(load_index())

    @app.get("/file/<path:relpath>")
    def file_(relpath):
        return send_from_directory(lib_dir(), relpath)

    @app.get("/view/<path:relpath>")
    def view(relpath):
        p = lib_dir() / relpath
        if not p.is_file():
            abort(404)
        src = "/file/" + quote(relpath)
        kind = kind_of(p)
        if kind == "markdown":
            body = render_markdown(p.read_text(encoding="utf-8", errors="replace"))
            return _page(MD_PAGE, title=escape(p.name), body=body)
        if kind in PAPER_KINDS:
            body = escape(p.read_text(encoding="utf-8", errors="replace"))
            return _page(PAPER_PAGE, title=escape(p.name), body=body)
        return _page(FRAME, title=escape(p.name), src=src)

    return app
