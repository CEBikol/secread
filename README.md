secread v0.2.0
==============

Ридер и менеджер личной библиотеки стандартов ИБ.
Публичная часть — просмотр документов. Управление вынесено в админ-панель.

    /          ридер библиотеки (локально без входа, на VPS за Caddy+Authentik)
    /admin     админ-панель: репозитории, индекс, cron, система
    /healthz   проверка живости для мониторинга


Структура библиотеки (SEC_LIB, по умолчанию ~/sec-lib)
------------------------------------------------------

    standards/nist/         документы NIST
    standards/methodology/  PTES, OSSTMM
    owasp/                  WSTG, ASVS
    taxonomy/               ATT&CK STIX, CWE
    wikis/                  клоны репозиториев
    notes/                  твои конспекты (версионируется отдельно)
    _meta/                  index.json, manifest, логи


Установка и запуск
------------------

    cd secread-project
    poetry install
    cp .env.example .env        # заполнить пароли и пути
    set -a; source .env; set +a
    poetry run secread index
    poetry run secread serve

Ридер:   http://127.0.0.1:8778
Админка: http://127.0.0.1:8778/admin


Режимы аутентификации
---------------------

Локально, без входа (удобно для чтения):
    SEC_AUTH_ENABLED=false

Локальный пароль (по умолчанию):
    SEC_AUTH_ENABLED=true
    SEC_LOCAL_USER=admin
    SEC_LOCAL_PASSWORD=твой-пароль

OIDC через Authentik (дополнительно к паролю):
    SEC_OIDC_ENABLED=true
    SEC_OIDC_CLIENT_ID=secread
    SEC_OIDC_CLIENT_SECRET=секрет-из-authentik
    SEC_OIDC_DISCOVERY_URL=https://id.твой-домен/application/o/secread/.well-known/openid-configuration
    SEC_OIDC_REDIRECT_URI=https://lib.твой-домен/auth/callback

Настройка в Authentik: Applications -> Providers -> OAuth2/OpenID Provider,
тип клиента Confidential, в Redirect URIs добавить оба адреса callback
(локальный http://127.0.0.1:8778/auth/callback и боевой).
Provider привязать к Application со slug, указанным в discovery URL.


Команды CLI
-----------

    secread serve [--host H] [--port P] [--debug]
    secread index [--quiet]
    secread update [--pull] [--repo NAME] [--json]
    secread status [--json]
    secread config          показать эффективную конфигурацию (секреты маскируются)
    secread cron install|uninstall|list [--name NAME] [--json]


Cron пресеты
------------

    update-check      понедельник 07:00, проверка обновлений
    update-pull       среда 06:30, pull --ff-only
    rebuild-index     ежедневно 06:15

Строки помечены "# secread-auto", uninstall удаляет только их.
Управление также доступно кнопками в админ-панели.


Сборка библиотеки
-----------------

    ./build-library.sh              документы и вики
    ./build-library.sh --git        плюс git init для notes/


Переменные окружения
--------------------

    SEC_LIB                 путь к библиотеке
    SEC_HOST, SEC_PORT      адрес сервера
    SEC_DEBUG               режим отладки
    SEC_SECRET_KEY          ключ сессий
    SEC_AUTH_ENABLED        включить вход в админку
    SEC_LOCAL_USER          логин локального входа
    SEC_LOCAL_PASSWORD      пароль локального входа
    SEC_OIDC_*              параметры Authentik
    SEC_SESSION_HOURS       время жизни сессии


Шрифты
------

Положи в secread/static/fonts/:
    plex-regular.ttf  plex-medium.ttf  plex-semibold.ttf  pixelify-bold.ttf
Лицензия шрифтов: SIL Open Font License, редистрибуция разрешена.
