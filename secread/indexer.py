import json
from datetime import datetime, timezone
from pathlib import Path
from .paths import lib_dir, meta_dir, INDEX_FILE
from .updater import scan_repos

SECTION_LABELS = {
    "standards": "СТАНДАРТЫ И МЕТОДОЛОГИИ",
    "owasp": "OWASP",
    "offensive": "OFFENSIVE",
    "rf": "РФ НОРМАТИВКА",
    "notes": "ЗАМЕТКИ",
    "taxonomy": "ТАКСОНОМИЯ",
}

EXT_KIND = {
    ".pdf": "pdf", ".md": "markdown", ".markdown": "markdown",
    ".html": "html", ".htm": "html", ".json": "json", ".csv": "csv",
    ".tsv": "csv", ".xml": "xml", ".zip": "archive", ".gz": "archive",
    ".txt": "text", ".rst": "text", ".yaml": "config", ".yml": "config",
    ".toml": "config", ".py": "code", ".sh": "code", ".js": "code",
    ".css": "code",
}

SKIP_DIRS = {".git", ".venv", "node_modules", "__pycache__", "_meta"}
MAX_SIZE = 50 * 1024 * 1024


def kind_of(path):
    return EXT_KIND.get(path.suffix.lower(), "other")


def section_of(rel):
    top = rel.parts[0] if len(rel.parts) > 1 else "(корень)"
    return SECTION_LABELS.get(top, top)


def build_index():
    root = lib_dir()
    files = []
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(part in SKIP_DIRS or part.startswith(".") for part in rel.parts):
            continue
        if p.is_dir():
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        if st.st_size > MAX_SIZE:
            continue
        files.append({
            "path": rel.as_posix(),
            "name": p.name,
            "section": section_of(rel),
            "kind": kind_of(p),
            "size": st.st_size,
            "mtime": datetime.fromtimestamp(st.st_mtime, tz=timezone.utc).isoformat(),
        })

    index = {
        "generated": datetime.now(timezone.utc).isoformat(),
        "root": str(root),
        "count": len(files),
        "files": files,
        "repos": scan_repos(fetch=False),
    }
    (meta_dir() / INDEX_FILE).write_text(
        json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")
    return index


def load_index(force_rebuild=False):
    f = meta_dir() / INDEX_FILE
    if force_rebuild or not f.exists():
        return build_index()
    return json.loads(f.read_text(encoding="utf-8"))
