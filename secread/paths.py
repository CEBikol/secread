import os
from pathlib import Path

DEFAULT_LIB = Path.home() / "sec-lib"


def lib_dir() -> Path:
    return Path(os.environ.get("SEC_LIB", DEFAULT_LIB)).expanduser()


def meta_dir() -> Path:
    d = lib_dir() / "_meta"
    d.mkdir(parents=True, exist_ok=True)
    return d


INDEX_FILE = "index.json"
