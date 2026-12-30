#!/usr/bin/env python3
"""Сборщик библиотеки secread v3.

Категории: standards / owasp / offensive / rf / notes.
Вики клонируются поверхностно (blob:none + sparse), в рабочей копии
остаются только Markdown и языки en/ru. Идемпотентен.

    python3 build_library.py                  основная сборка
    python3 build_library.py --with-seclists  плюс SecLists (>1 ГБ)
    python3 build_library.py --with-taxonomy  плюс ATT&CK STIX и CWE xml
    python3 build_library.py --force          перекачать документы
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

LIB = Path(os.environ.get("SEC_LIB", "~/sec-lib")).expanduser()
UA = "secread-library-fetch/3.0"

# Языковые директории, которые исключаем из рабочей копии
LANG_EXCLUDE = [
    "ar", "cs", "de", "el", "es", "fa", "fr", "he", "hu", "id", "it",
    "ja", "ko", "nl", "pl", "pt", "pt-br", "pt-pt", "tr", "uk", "vi",
    "zh", "zh-cn", "zh-tw",
]

MD_PATTERNS = ["*.md", "LICENSE", "/README.md"] + [f"{d}/" for d in LANG_EXCLUDE]
ASVS_PATTERNS = ["/5.0/en/", "/5.0/ru/", "/4.0/en/", "/4.0/ru/", "/*.md", "LICENSE"]

REPOS = [
    ("owasp/wstg", "https://github.com/OWASP/wstg", MD_PATTERNS),
    ("owasp/asvs", "https://github.com/OWASP/ASVS", ASVS_PATTERNS),
    ("owasp/cheatsheets", "https://github.com/OWASP/CheatSheetSeries", MD_PATTERNS),
    ("offensive/hacktricks", "https://github.com/HackTricks-wiki/hacktricks", MD_PATTERNS),
    ("offensive/payloads", "https://github.com/swisskyrepo/PayloadsAllTheThings", MD_PATTERNS),
]
REPO_PREFIXES = [r[0] for r in REPOS] + ["offensive/seclists"]

DOCS = [
    ("https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-115.pdf",
     "standards/nist/SP800-115.pdf"),
    ("https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf",
     "standards/nist/SP800-61r3.pdf"),
    ("https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf",
     "standards/nist/CSF-2.0.pdf"),
    ("https://pentest-standard.readthedocs.io/_/downloads/en/latest/pdf/",
     "standards/methodology/PTES.pdf"),
    ("https://www.isecom.org/OSSTMM.3.pdf",
     "standards/methodology/OSSTMM-3.pdf"),
    ("https://github.com/OWASP/wstg/releases/download/v4.2/wstg-v4.2.pdf",
     "owasp/WSTG-v4.2.pdf"),
    ("https://regulhub.kaspersky.ru/upload/iblock/fda/2o63jxzcuc7rlhrkbx57din7fphh891i.pdf",
     "rf/GOST-R-57580.2-2018.pdf"),
    ("https://www.cbr.ru/crosscut/lawacts/file/9945",
     "rf/CB-RF-821-P.pdf"),
]

TAXONOMY = [
    ("https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/"
     "enterprise-attack/enterprise-attack.json", "taxonomy/enterprise-attack.json"),
    ("https://cwe.mitre.org/data/xml/cwec_latest.xml.zip", "taxonomy/cwec_latest.xml.zip"),
]

OK = SKIP = FAIL = 0


def dl(url, dest):
    global OK, SKIP, FAIL
    dest = LIB / dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 10_000:
        print(f"  [skip] {dest.name}")
        SKIP += 1
        return
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        data = urllib.request.urlopen(req, timeout=90).read()
        if len(data) < 10_000:
            raise ValueError(f"подозрительно мало байт: {len(data)}")
        dest.write_bytes(data)
        print(f"  [ok]   {dest.name} ({len(data)//1024} КБ)")
        OK += 1
    except Exception as e:
        print(f"  [fail] {url}: {e}")
        FAIL += 1


def release_asset(repo, needle):
    import json as _j
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/releases/latest",
            headers={"User-Agent": UA})
        data = _j.load(urllib.request.urlopen(req, timeout=30))
        for a in data.get("assets", []):
            if needle in a["name"]:
                return a["browser_download_url"]
    except Exception:
        pass
    return None


def _git(cwd, *args, stdin=None, timeout=300):
    return subprocess.run(["git", "-C", str(cwd), *args],
                          capture_output=True, text=True,
                          input=stdin, timeout=timeout)


def sparse_set(repo, patterns):
    _git(repo, "sparse-checkout", "init", "--no-cone")
    r = _git(repo, "sparse-checkout", "set", "--stdin",
             stdin="\n".join(patterns) + "\n")
    if r.returncode != 0:
        print(f"  [warn] sparse-set: {r.stderr.strip()[:200]}")


def clone_or_update(rel, url, patterns):
    dest = LIB / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if (dest / ".git").exists():
        sparse_set(dest, patterns)
        r = _git(dest, "pull", "--ff-only", "--depth", "1")
        state = "ok" if r.returncode == 0 else "warn"
        print(f"  [{state}]   {rel} (update)")
        return
    dest.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(
        ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse",
         url, str(dest)], capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(f"  [fail] clone {url}: {r.stderr.strip()[:200]}")
        global FAIL
        FAIL += 1
        return
    sparse_set(dest, patterns)
    print(f"  [ok]   {rel} (clone)")
    global OK
    OK += 1

def _in_repo(rel):
    pos = rel.as_posix()
    return any(pos.startswith(pref + "/") for pref in REPO_PREFIXES)


def manifest_and_sums():
    meta = LIB / "_meta"
    meta.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(LIB.rglob("*")):
        if not p.is_file() or ({"_meta", ".git"} & set(p.parts)):
            continue
        files.append({"path": p.relative_to(LIB).as_posix(),
                      "size": p.stat().st_size})
    (meta / "manifest.json").write_text(json.dumps(
        {"generated": datetime.now(timezone.utc).isoformat(),
         "count": len(files)}, indent=1), encoding="utf-8")
    hashes = []
    for p in sorted(LIB.rglob("*")):
        rel = p.relative_to(LIB)
        if not p.is_file() or ({"_meta", ".git"} & set(p.parts)):
            continue
        if rel.parts[0] == "notes" or _in_repo(rel):
            continue
        if p.stat().st_size < 100 * 1024 * 1024:
            hashes.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    (meta / "SHA256SUMS").write_text("\n".join(hashes) + "\n", encoding="utf-8")
    print(f"  [ok]   manifest: {len(files)} файлов")

def text_layer():
    if not shutil.which("pdftotext"):
        print("  [info] pdftotext не найден (sudo apt install poppler-utils)")
        return
    n = 0
    for p in LIB.rglob("*.pdf"):
        out = p.with_suffix(".txt")
        if not out.exists():
            subprocess.run(["pdftotext", "-layout", str(p), str(out)],
                           capture_output=True)
            n += 1
    print(f"  [ok]   текстовый слой: +{n} txt")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-seclists", action="store_true")
    ap.add_argument("--with-taxonomy", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    print(f"Библиотека: {LIB}")
    (LIB / "notes").mkdir(parents=True, exist_ok=True)

    print("== Документы ==")
    for url, dest in DOCS:
        dl(url, dest)
    u = release_asset("OWASP/ASVS", "en.pdf")
    if u:
        dl(u, "owasp/ASVS-en.pdf")
    u = release_asset("OWASP/ASVS", "en.csv")
    if u:
        dl(u, "owasp/ASVS-en.csv")

    if a.with_taxonomy:
        print("== Таксономия (опция) ==")
        for url, dest in TAXONOMY:
            dl(url, dest)

    print("== Вики (sparse, только md, en/ru) ==")
    for rel, url, patterns in REPOS:
        clone_or_update(rel, url, patterns)

    if a.with_seclists:
        clone_or_update("offensive/seclists",
                        "https://github.com/danielmiessler/SecLists", ["*.txt", "LICENSE"])

    print("== Служебное ==")
    manifest_and_sums()
    text_layer()
    print(f"Итог: ok={OK} skip={SKIP} fail={FAIL}")
    print("Дальше: secread index && secread serve")


if __name__ == "__main__":
    main()
