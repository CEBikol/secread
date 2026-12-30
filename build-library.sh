#!/usr/bin/env bash
# build-library.sh — сборка библиотеки ИБ-стандартов и вики.
# Идемпотентен: существующие файлы и клоны пропускает, если не указан --force.
#
# Использование:
#   ./build-library.sh                 # полная сборка
#   ./build-library.sh --no-repos      # без клонирования вики
#   ./build-library.sh --with-seclists # добавить тяжёлый SecLists (>1 ГБ)
#   ./build-library.sh --git           # git init в библиотеке (версионируется только notes/)
#   ./build-library.sh --force         # перекачать и перетянуть всё заново
#
# Путь библиотеки: переменная SEC_LIB или ~/sec-lib

set -uo pipefail

LIB="${SEC_LIB:-$HOME/sec-lib}"
UA="secread-library-fetch/1.0"
FORCE=0
NO_REPOS=0
WITH_SECLISTS=0
GIT_INIT=0
OK=0; SKIP=0; FAIL=0

usage() {
  grep '^# ' "$0" | sed 's/^# //'
  exit 0
}

for arg in "$@"; do
  case "$arg" in
    --force) FORCE=1 ;;
    --no-repos) NO_REPOS=1 ;;
    --with-seclists) WITH_SECLISTS=1 ;;
    --git) GIT_INIT=1 ;;
    -h|--help) usage ;;
    *) echo "Неизвестный флаг: $arg"; exit 1 ;;
  esac
done

mkdir -p "$LIB"/standards/nist "$LIB"/standards/methodology \
         "$LIB"/owasp "$LIB"/taxonomy/cwe "$LIB"/wikis \
         "$LIB"/notes "$LIB"/_meta
touch "$LIB/notes/.gitkeep"

echo "Библиотека: $LIB"
echo ""

dl() {
  local url="$1" dest="$2"
  if [[ -s "$dest" && "$FORCE" != 1 ]]; then
    echo "  [skip] $(basename "$dest") уже есть"
    SKIP=$((SKIP+1)); return 0
  fi
  if curl -fL --retry 3 --connect-timeout 20 -A "$UA" -o "$dest.part" "$url"; then
    mv "$dest.part" "$dest"
    echo "  [ok]   $(basename "$dest")"
    OK=$((OK+1))
  else
    echo "  [fail] $url"
    rm -f "$dest.part"
    FAIL=$((FAIL+1))
  fi
}

clone_repo() {
  local url="$1" dest="$2"
  if [[ -d "$dest/.git" ]]; then
    echo "  [pull] $(basename "$dest")"
    git -C "$dest" pull --ff-only --depth 1 >/dev/null 2>&1 \
      || echo "  [warn] pull не удался (локальные изменения или нет сети)"
    return 0
  fi
  if git clone --quiet --depth 1 "$url" "$dest"; then
    echo "  [ok]   $(basename "$dest")"
  else
    echo "  [fail] $url"
    FAIL=$((FAIL+1))
  fi
}

# Достаёт ссылку на ассет из последнего релиза через GitHub API
release_asset() {
  local repo="$1" pattern="$2"
  python3 - "$repo" "$pattern" <<'PYEOF'
import json, sys, urllib.request
try:
    req = urllib.request.Request(
        f"https://api.github.com/repos/{sys.argv[1]}/releases/latest",
        headers={"User-Agent": "secread-fetch"})
    data = json.load(urllib.request.urlopen(req, timeout=30))
    for a in data.get("assets", []):
        if sys.argv[2] in a["name"]:
            print(a["browser_download_url"])
            break
except Exception:
    pass
PYEOF
}

echo "== NIST =="
dl https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-115.pdf \
   "$LIB/standards/nist/SP800-115.pdf"
dl https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-61r3.pdf \
   "$LIB/standards/nist/SP800-61r3.pdf"
dl https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf \
   "$LIB/standards/nist/CSF-2.0.pdf"

echo "== Методологии =="
dl "https://pentest-standard.readthedocs.io/_/downloads/en/latest/pdf/" \
   "$LIB/standards/methodology/PTES.pdf"
dl https://www.isecom.org/OSSTMM.3.pdf \
   "$LIB/standards/methodology/OSSTMM-3.pdf"

echo "== OWASP =="
dl https://github.com/OWASP/wstg/releases/download/v4.2/wstg-v4.2.pdf \
   "$LIB/owasp/WSTG-v4.2.pdf"
url=$(release_asset OWASP/ASVS en.pdf)
if [[ -n "$url" ]]; then
  dl "$url" "$LIB/owasp/ASVS-en.pdf"
else
  echo "  [fail] ASVS PDF: ассет не найден в релизах"
  FAIL=$((FAIL+1))
fi
url=$(release_asset OWASP/ASVS en.csv)
[[ -n "$url" ]] && dl "$url" "$LIB/owasp/ASVS-en.csv" \
  || echo "  [warn] ASVS CSV: ассет не найден"

echo "== Таксономия =="
dl "https://raw.githubusercontent.com/mitre-attack/attack-stix-data/master/enterprise-attack/enterprise-attack.json" \
   "$LIB/taxonomy/enterprise-attack.json"
dl "https://cwe.mitre.org/data/xml/cwec_latest.xml.zip" \
   "$LIB/taxonomy/cwec_latest.xml.zip"
if [[ -f "$LIB/taxonomy/cwec_latest.xml.zip" ]] && command -v unzip >/dev/null; then
  unzip -oq "$LIB/taxonomy/cwec_latest.xml.zip" -d "$LIB/taxonomy/cwe" \
    && echo "  [ok]   CWE распакован"
fi

if [[ $NO_REPOS == 0 ]]; then
  echo "== Вики-репозитории (поверхностные клоны) =="
  clone_repo https://github.com/OWASP/wstg                    "$LIB/wikis/wstg"
  clone_repo https://github.com/OWASP/CheatSheetSeries        "$LIB/wikis/CheatSheetSeries"
  clone_repo https://github.com/OWASP/ASVS                    "$LIB/wikis/ASVS"
  clone_repo https://github.com/HackTricks-wiki/hacktricks    "$LIB/wikis/hacktricks"
  clone_repo https://github.com/swisskyrepo/PayloadsAllTheThings "$LIB/wikis/PayloadsAllTheThings"
  if [[ $WITH_SECLISTS == 1 ]]; then
    clone_repo https://github.com/danielmiessler/SecLists     "$LIB/wikis/SecLists"
  else
    echo "  [info] SecLists пропущен (>1 ГБ, словарь для атак). Флаг --with-seclists"
  fi
fi

echo "== Текстовый слой для поиска =="
if command -v pdftotext >/dev/null; then
  find "$LIB/standards" "$LIB/owasp" -name '*.pdf' 2>/dev/null | while read -r f; do
    [[ -f "${f%.pdf}.txt" ]] || pdftotext -layout "$f" "${f%.pdf}.txt" 2>/dev/null
  done
  echo "  [ok]   текстовые копии рядом с PDF (для rg)"
else
  echo "  [info] pdftotext не найден — поставь: sudo apt install poppler-utils"
fi

echo "== Манифест и контрольные суммы =="
python3 - "$LIB" <<'PYEOF'
import json, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone
root = Path(sys.argv[1])
files = [
    {"path": p.relative_to(root).as_posix(), "size": p.stat().st_size}
    for p in sorted(root.rglob("*"))
    if p.is_file() and not ({".git", "_meta"} & set(p.parts))
]
(root / "_meta" / "manifest.json").write_text(
    json.dumps({"generated": datetime.now(timezone.utc).isoformat(),
                "root": str(root), "count": len(files)}, indent=1),
    encoding="utf-8")
hashes = []
for p in sorted(root.rglob("*")):
    if (p.is_file() and not ({".git", "_meta", "wikis"} & set(p.parts))
            and p.stat().st_size < 100 * 1024 * 1024):
        hashes.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root)}")
(root / "_meta" / "SHA256SUMS").write_text("\n".join(hashes) + "\n", encoding="utf-8")
print(f"  [ok]   файлов в манифесте: {len(files)}")
PYEOF

echo "== .gitignore библиотеки =="
cat > "$LIB/.gitignore" <<'EOF'
# Всё, что скачано скриптом, не версионируем — оно перекачивается заново
standards/
owasp/
taxonomy/
wikis/
_meta/

# Версионируется только написанное тобой:
#   notes/        — методички, конспекты, заготовки публикаций
#   .gitignore
EOF
echo "  [ok]   $LIB/.gitignore"

if [[ $GIT_INIT == 1 && ! -d "$LIB/.git" ]]; then
  git -C "$LIB" init -q
  git -C "$LIB" add .gitignore notes
  git -C "$LIB" -c user.name=secread -c user.email=secread@local \
      commit -qm "library bootstrap" 2>/dev/null || true
  echo "  [ok]   git init выполнен (в коммитах только notes/)"
fi

echo ""
echo "Итог: скачано $OK, пропущено $SKIP, ошибок $FAIL"
echo "Размер библиотеки: $(du -sh "$LIB" 2>/dev/null | cut -f1)"
echo "Дальше: export SEC_LIB=$LIB && secread index && secread serve"
