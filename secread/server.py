from string import Template
from pathlib import Path
from urllib.parse import quote

from flask import Flask, abort, jsonify, request, send_from_directory

from .indexer import build_index, kind_of, load_index
from .paths import lib_dir
from .updater import scan_repos, update_repos


def render_markdown(text):
    try:
        import markdown
        return markdown.markdown(
            text, extensions=["tables", "fenced_code", "toc", "sane_lists"])
    except ImportError:
        from html import escape
        return "<pre>" + escape(text) + "</pre>"


PAGE = '''<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>secread</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
</head>
<body>
  <aside>
    <div class="brand">
      <span class="brand-name">SECREAD</span>
      <span class="brand-badge">LIBRARY</span>
    </div>
    <div class="search"><input id="q" placeholder="Search files..."></div>
    <div id="tree"></div>
    <div class="repos">
      <div class="repos-head">
        <span>WIKI REPOS</span><span id="repos-time"></span>
      </div>
      <div id="rlist" class="repos-body">loading...</div>
      <div class="repos-actions">
        <button id="btn-check">Check</button>
        <button id="btn-pull">Pull</button>
      </div>
    </div>
  </aside>
  <main>
    <div class="topbar">
      <span class="crumb" id="crumb"><strong>//</strong> select a document</span>
      <span class="spacer"></span>
      <button id="btn-refresh">Rebuild index</button>
    </div>
    <iframe id="viewer" src="about:blank"></iframe>
  </main>
  <script src="/static/app.js"></script>
</body></html>'''


FRAME = Template('''<!DOCTYPE html><html><head><meta charset="utf-8"><title>$title</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<style>body{margin:0}iframe{width:100vw;height:100vh;border:0;background:var(--surface)}</style>
</head><body><iframe src="$src"></iframe></body></html>''')


MD_PAGE = Template('''<!DOCTYPE html><html><head><meta charset="utf-8"><title>$title</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
</head><body>
<article class="md-view">
  <div class="eyebrow">// DOCUMENT</div>
  <h1>$title</h1>
  $body
</article>
</body></html>''')


def create_app():
    app = Flask(__name__, static_folder="static", static_url_path="/static")

    @app.get("/")
    def home():
        return PAGE

    @app.get("/api/index")
    def api_index():
        rebuild = request.args.get("rebuild") == "1"
        return jsonify(load_index(force_rebuild=rebuild))

    @app.post("/api/index/rebuild")
    def api_rebuild():
        return jsonify(build_index())

    @app.get("/api/repos")
    def api_repos():
        fetch = request.args.get("fetch") == "1"
        from datetime import datetime, timezone
        return jsonify({"checked": datetime.now(timezone.utc).isoformat(),
                        "repos": scan_repos(fetch=fetch)})

    @app.post("/api/repos/update")
    def api_update():
        pull = request.args.get("pull") == "1"
        return jsonify({"results": update_repos(pull=pull)})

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
            html = render_markdown(p.read_text(encoding="utf-8", errors="replace"))
            return MD_PAGE.substitute(title=p.name, body=html)
        return FRAME.substitute(title=p.name, src=src)

    return app
