"""Аутентификация: локальный вход паролем и OIDC (Authentik)."""
import functools
import hashlib
from datetime import datetime, timedelta, timezone
from string import Template

from flask import redirect, request, session, url_for

from .config import Config, load_config_safe


def hash_password(password, salt="secread"):
    return hashlib.sha256((salt + password).encode()).hexdigest()


def check_local_password(config, password):
    if not config.local_password:
        return False
    return hash_password(password) == hash_password(config.local_password)


LOGIN_PAGE = Template("""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>secread — вход</title>
<link rel="stylesheet" href="/static/fonts.css">
<link rel="stylesheet" href="/static/style.css">
<style>
body{display:grid;place-items:center;height:100dvh;overflow:auto;grid-template-columns:1fr}
.login-frame{width:min(420px,92vw);border:1px solid var(--line-strong);border-radius:3px;
  background:color-mix(in oklch,var(--surface-raised) 90%,transparent)}
.login-head{display:flex;justify-content:space-between;padding:13px 16px;
  border-bottom:1px solid var(--line);color:var(--text-warm);
  font:400 12px/1.4 var(--font-mono);letter-spacing:.06em}
.login-body{padding:24px 16px}
.login-body h1{font:600 26px/1.1 var(--font-display);letter-spacing:-.02em;margin-bottom:6px}
.login-body .sub{color:var(--text-muted);font:400 12px/1.5 var(--font-mono);margin-bottom:20px}
.field{margin-bottom:14px}
.field label{display:block;color:var(--accent);font:400 12px/1.5 var(--font-mono);margin-bottom:4px}
.field input{width:100%;min-height:38px;padding:6px 10px;background:transparent;
  border:1px solid var(--line-strong);border-radius:2px;color:var(--text);font:inherit}
.field input:focus{outline:2px solid var(--accent);outline-offset:1px}
.submit{width:100%;min-height:42px;background:var(--accent);color:var(--on-accent);
  border:1px solid var(--accent);border-radius:2px;font:600 14px/1.2 var(--font-display);cursor:pointer}
.submit:hover{transform:translateY(-2px)}
.error{border:1px solid var(--accent-deep);color:var(--text-warm);
  padding:8px 10px;margin-bottom:14px;font:400 12px/1.5 var(--font-mono)}
.divider{display:flex;align-items:center;gap:10px;margin:18px 0;
  color:var(--text-muted);font:400 11px/1 var(--font-mono)}
.divider::before,.divider::after{content:"";flex:1;height:1px;background:var(--line)}
.oidc-btn{display:block;width:100%;min-height:42px;text-align:center;
  border:1px solid var(--line-strong);border-radius:2px;color:var(--text-muted);
  text-decoration:none;font:500 14px/42px var(--font-display)}
.oidc-btn:hover{color:var(--text);border-color:var(--accent)}
</style></head>
<body>
<form class="login-frame" method="post">
  <div class="login-head"><span>SECREAD / ADMIN</span><span>ACCESS CONTROL</span></div>
  <div class="login-body">
    <h1>Вход</h1>
    <div class="sub">// АДМИНИСТРАТИВНАЯ ПАНЕЛЬ</div>
    $error_html
    <div class="field"><label for="username">ЛОГИН</label>
      <input id="username" name="username" autocomplete="username" required autofocus></div>
    <div class="field"><label for="password">ПАРОЛЬ</label>
      <input id="password" name="password" type="password" autocomplete="current-password" required></div>
    <button class="submit" type="submit">Войти</button>
    $oidc_block
  </div>
</form>
</body></html>""")


def render_login_page(error=None, oidc_available=False):
    error_html = f'<div class="error">{error}</div>' if error else ""
    oidc_block = ""
    if oidc_available:
        oidc_block = ('<div class="divider">ИЛИ</div>'
                      '<a class="oidc-btn" href="/login/oidc">Войти через Authentik (OIDC)</a>')
    return LOGIN_PAGE.substitute(error_html=error_html, oidc_block=oidc_block)


def _set_session(username):
    cfg = load_config_safe()
    now = datetime.now(timezone.utc)
    session["user"] = username
    session["login_time"] = now.isoformat()
    session["expiry"] = (now + timedelta(hours=cfg.session_lifetime_hours)).isoformat()


def _session_valid():
    user = session.get("user")
    expiry = session.get("expiry")
    if not user or not expiry:
        return False
    try:
        if datetime.now(timezone.utc) > datetime.fromisoformat(expiry):
            session.clear()
            return False
    except ValueError:
        session.clear()
        return False
    return True


def login_required(f):
    @functools.wraps(f)
    def wrapper(*a, **kw):
        cfg = load_config_safe()
        if not cfg.auth_enabled:
            return f(*a, **kw)
        if not _session_valid():
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrapper


def init_auth(app, config):
    app.secret_key = config.secret_key

    if config.oidc_enabled:
        from authlib.integrations.flask_client import OAuth
        oauth = OAuth(app)
        oauth.register(
            name="authentik",
            client_id=config.oidc_client_id,
            client_secret=config.oidc_client_secret,
            server_metadata_url=config.oidc_discovery_url,
            client_kwargs={"scope": "openid email profile"},
        )
        app.extensions["secread_oauth"] = oauth

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = request.form.get("username", "")
            pwd = request.form.get("password", "")
            if user == config.local_user and check_local_password(config, pwd):
                _set_session(user)
                nxt = request.args.get("next") or url_for("admin.index")
                return redirect(nxt)
            return render_login_page(error="Неверный логин или пароль",
                                     oidc_available=config.oidc_enabled)
        if _session_valid():
            return redirect(url_for("admin.index"))
        return render_login_page(oidc_available=config.oidc_enabled)

    @app.route("/login/oidc")
    def login_oidc():
        if not config.oidc_enabled:
            return "OIDC не настроен", 400
        oauth = app.extensions["secread_oauth"]
        redirect_uri = config.oidc_redirect_uri or url_for("auth_callback", _external=True)
        return oauth.authentik.authorize_redirect(redirect_uri)

    @app.route("/auth/callback")
    def auth_callback():
        if not config.oidc_enabled:
            return "OIDC не настроен", 400
        oauth = app.extensions["secread_oauth"]
        token = oauth.authentik.authorize_access_token()
        info = token.get("userinfo") or {}
        name = info.get("preferred_username") or info.get("email") or "oidc-user"
        _set_session(name)
        return redirect(url_for("admin.index"))

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("home"))
