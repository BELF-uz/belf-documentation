# BELF Integrations documentation

Публичная русскоязычная документация REST API и MCP v1. Контракт OpenAPI
зафиксирован на точный commit `belf-saas`; сборка сайта не обращается к SaaS и
не импортирует его исходный код.

## Локальная проверка

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/mkdocs build --strict
```

Контракт обновляется только явно:

```bash
.venv/bin/python scripts/sync_contract.py \
  --source-dir /absolute/path/to/belf-saas \
  --ref 864e89dbb65fdd115f33d2ab42d5f15ce9f0cf59
```
