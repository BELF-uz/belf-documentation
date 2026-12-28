# Документация BELF

Руководства по BELF, разработке модулей с SDK, администрированию и интеграциям
через REST API и MCP. Сайт собирается с помощью Material for MkDocs.
Публичные страницы находятся в `docs/`. Исходные материалы переноса и
рабочие планы хранятся в `docs/internal/` и `docs/superpowers/`.

## Локальный запуск

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/mkdocs serve
```

Откройте <http://127.0.0.1:8000/>. Изменения Markdown и CSS подхватываются
автоматически.

## Проверка перед изменением сайта

```bash
./.venv/bin/python -m unittest discover -s tests -v
./.venv/bin/python scripts/check_docs.py
./.venv/bin/mkdocs build --strict
```

Проверки работают локально с закреплённой копией OpenAPI. Они сверяют схему,
сгенерированные файлы, навигацию, ссылки и примеры. Готовый сайт появится
в `site/`.

## Обновление контракта API

При обновлении Integrations API возьмите опубликованный контракт из нужной
ревизии `belf-saas`. Передайте путь к локальной копии репозитория и полный
хеш коммита. В примере указан коммит, на котором закреплён текущий контракт.

```bash
./.venv/bin/python scripts/sync_contract.py \
  --source-dir /absolute/path/to/belf-saas \
  --ref e3d8b8142a65f19d3ac4bdfa0108c8641df6eb12
./.venv/bin/python scripts/generate_reference.py
./.venv/bin/python scripts/generate_postman.py
```

После проверки сохраните в одном коммите lock, контракт OpenAPI,
сгенерированный справочник и коллекцию Postman.

## Проверка опубликованной версии

После сборки из того же коммита с теми же версиями зависимостей выполните
`python scripts/check_public_site.py`. Для проверки предварительной версии
добавьте `--origin https://example.pages.dev`, указав адрес вашего проекта Pages.

Скрипт сверяет главную страницу, руководства по модулям, диагностике и MCP,
а также файлы OpenAPI и Postman с локальной сборкой. Перенаправление,
ошибка сети или отличие байтов дают ненулевой код выхода. Если CDN меняет HTML,
сравните ответы с артефактом сборки перед выводом о причине расхождения.
Проверка выполняет только GET и запускается отдельно от автономных тестов.
