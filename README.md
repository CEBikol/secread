secread
=======

Локальный ридер и менеджер библиотеки стандартов информационной безопасности.
Веб-интерфейс для чтения PDF / Markdown / HTML документов.
Проверка обновлений вики-репозиториев. Управление cron через CLI.


Структура библиотеки
--------------------

Путь задаётся переменной SEC_LIB. По умолчанию ~/sec-lib

    sec-lib/
      standards/nist/           документы NIST
      standards/methodology/    PTES, OSSTMM
      owasp/                    WSTG, ASVS
      taxonomy/                 ATT&CK STIX, CWE
      wikis/                    клоны репозиториев
      _meta/                    index.json, логи


Быстрый старт
-------------

Установка poetry (если ещё нет):

    curl -sSL https://install.python-poetry.org | python3 -
    export PATH="$HOME/.local/bin:$PATH"

Установка зависимостей и запуск:

    cd secread-project
    poetry install
    export SEC_LIB=$HOME/sec-lib
    poetry run secread index
    poetry run secread serve

Откроется на 127.0.0.1:8778


Команды
-------

    secread serve
        Запустить веб-интерфейс.
        Флаги: --host, --port, --debug

    secread index
        Пересобрать индекс библиотеки.
        Флаг: --quiet

    secread status
        Быстрый статус вики-репозиториев без сети.
        Флаг: --json

    secread update
        Проверить обновления. С флагом --pull подтянуть.
        Флаги: --pull, --repo NAME, --json

    secread cron install
        Добавить задачи в crontab.
        Флаг: --name NAME (конкретная задача)

    secread cron uninstall
        Убрать задачи из crontab.
        Флаг: --name NAME

    secread cron list
        Показать установленные задачи.
        Флаг: --json


Cron пресеты
------------

    update-check      понедельник 07:00, проверка обновлений
    update-pull       среда 06:30, автоподтягивание (pull --ff-only)
    rebuild-index     ежедневно 06:15, пересборка индекса

Строки в crontab помечены комментарием "# secread-auto".
uninstall удаляет только их.


pipx (глобальная команда)
-------------------------

    sudo apt install -y pipx
    pipx ensurepath
    exec $SHELL

    poetry build
    pipx install dist/secread-0.1.0-py3-none-any.whl

Для активной разработки:

    pipx install -e .

После правок кода:

    pipx uninstall secread
    pipx install dist/secread-0.1.0-py3-none-any.whl

Проверка:

    secread --help
    pipx list
    pipx uninstall secread


systemd для VPS
---------------

Файл /etc/systemd/system/secread.service

    [Unit]
    Description=secread library reader
    After=network.target

    [Service]
    User=secread
    Environment=SEC_LIB=/srv/sec-lib
    WorkingDirectory=/opt/secread
    ExecStart=/opt/secread/.venv/bin/secread serve --host 127.0.0.1 --port 8778
    Restart=on-failure

    [Install]
    WantedBy=multi-user.target

Активация:

    sudo systemctl daemon-reload
    sudo systemctl enable --now secread


Шрифты
------

Положи файлы в secread/static/fonts/

    plex-regular.ttf
    plex-medium.ttf
    plex-semibold.ttf
    pixelify-bold.ttf

IBM Plex Sans: https://github.com/IBM/plex/releases
Pixelify Sans: https://fonts.google.com/specimen/Pixelify+Sans

Без шрифтов интерфейс работает системным шрифтом.


Переменные окружения
--------------------

    SEC_LIB           путь к библиотеке, по умолчанию ~/sec-lib
