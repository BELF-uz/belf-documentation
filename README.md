# Документация BELF

Публичная документация BELF собирается с помощью MkDocs и Material for MkDocs.
Визуальная тема использует фирменные цвета, Inter Variable и SVG-логотипы BELF.

## Локальный запуск

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
./.venv/bin/mkdocs serve
```

Сайт будет доступен по адресу <http://127.0.0.1:8000/>. Сервер автоматически
пересобирает страницы после изменения Markdown или CSS.

## Проверка сборки

```bash
./.venv/bin/mkdocs build --strict
```

Готовый статический сайт создаётся в `site/`. Публичные страницы находятся в
`docs/`; рабочие планы в `docs/internal/` и `docs/superpowers/` намеренно
исключены из сайта через `exclude_docs`.

