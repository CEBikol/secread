"""Централизованная конфигурация secread из переменных окружения."""
import os
from dataclasses import dataclass, field
from pathlib import Path


def _env(name, default=""):
    return os.environ.get(name, default)


def _env_bool(name, default="false"):
    return _env(name, default).lower() in ("1", "true", "yes")


def _env_int(name, default):
    try:
        return int(_env(name, str(default)))
    except ValueError:
        return default


@dataclass
class Config:
    lib_dir: Path = field(default_factory=lambda: Path(_env("SEC_LIB", "~/sec-lib")).expanduser())
    host: str = field(default_factory=lambda: _env("SEC_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: _env_int("SEC_PORT", 8778))
    debug: bool = field(default_factory=lambda: _env_bool("SEC_DEBUG"))

    secret_key: str = field(default_factory=lambda: _env("SEC_SECRET_KEY", "dev-secret-change-me"))

    auth_enabled: bool = field(default_factory=lambda: _env_bool("SEC_AUTH_ENABLED", "true"))
    local_user: str = field(default_factory=lambda: _env("SEC_LOCAL_USER", "admin"))
    local_password: str = field(default_factory=lambda: _env("SEC_LOCAL_PASSWORD", ""))

    oidc_enabled: bool = field(default_factory=lambda: _env_bool("SEC_OIDC_ENABLED"))
    oidc_client_id: str = field(default_factory=lambda: _env("SEC_OIDC_CLIENT_ID"))
    oidc_client_secret: str = field(default_factory=lambda: _env("SEC_OIDC_CLIENT_SECRET"))
    oidc_discovery_url: str = field(default_factory=lambda: _env("SEC_OIDC_DISCOVERY_URL"))
    oidc_redirect_uri: str = field(default_factory=lambda: _env("SEC_OIDC_REDIRECT_URI"))

    session_lifetime_hours: int = field(default_factory=lambda: _env_int("SEC_SESSION_HOURS", 24))

    def validate(self):
        errors = []
        if self.auth_enabled and not self.oidc_enabled and not self.local_password:
            errors.append("SEC_AUTH_ENABLED=true: задай SEC_LOCAL_PASSWORD или включи OIDC")
        if self.oidc_enabled:
            missing = [n for n, v in (
                ("SEC_OIDC_CLIENT_ID", self.oidc_client_id),
                ("SEC_OIDC_CLIENT_SECRET", self.oidc_client_secret),
                ("SEC_OIDC_DISCOVERY_URL", self.oidc_discovery_url),
            ) if not v]
            if missing:
                errors.append("OIDC включён, но не заданы: " + ", ".join(missing))
        if self.auth_enabled and self.secret_key == "dev-secret-change-me":
            errors.append("Задай SEC_SECRET_KEY (случайная строка) для продакшена")
        if errors:
            raise ValueError("Конфигурация некорректна:\n  " + "\n  ".join(errors))


def load_config():
    c = Config()
    c.validate()
    return c


def load_config_safe():
    """Без валидации — для рантайм-проверок в декораторах."""
    return Config()
