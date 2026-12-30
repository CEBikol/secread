"""Публичный ридер библиотеки. Управление вынесено в админ-панель (/admin)."""
from string import Template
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
        from html import escape
        return "<pre>" + escape(text) + "</pre>"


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


FRAME = Template("""<!DOCTYPE html><html><head><meta charset="utf-8"><title>$title</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<style>body{margin:0}iframe{width:100vw;height:100vh;border:0;background:var(--surface)}</style>
</head><body><iframe src="$src"></iframe></body></html>""")


MD_PAGE = Template("""<!DOCTYPE html><html><head><meta charset="utf-8"><title>$title</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
</head><body>
<article class="md-view">
  <div class="eyebrow">// DOCUMENT</div>
  <h1>$title</h1>
  $body
</article>
</body></html>""")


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
        if kind_of(p) == "markdown":
            html = render_markdown(p.read_text(encoding="utf-8", errors="replace"))
            return MD_PAGE.substitute(title=p.name, body=html)
        return FRAME.substitute(title=p.name, src=src)

    return app
