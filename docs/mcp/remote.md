# Remote MCP

Уточните у администратора, включён ли MCP для вашей организации.
Для локального подключения см. [инструкцию по stdio](stdio.md).

Адрес облачного сервера `https://mcp.belf.uz/mcp`. Он использует stateless
Streamable HTTP в JSON response mode; legacy SSE endpoint отсутствует.

Сохраните токен в защищённом secret storage MCP host и настройте Bearer header,
например через поддерживаемую host-переменную `${BELF_TOKEN}`:

```json
{
  "mcpServers": {
    "belf": {
      "url": "https://mcp.belf.uz/mcp",
      "headers": {
        "Authorization": "Bearer ${BELF_TOKEN}"
      }
    }
  }
}
```

Не вставляйте секрет буквально в конфигурацию, issue или лог. Конкретный
синтаксис secret interpolation зависит от MCP host.

## Tools

| Tool | Scope | Действие |
| --- | --- | --- |
| `list_projects` | `projects:read` | Список видимых проектов |
| `list_project_members` | `projects:read` | Активные участники проекта |
| `list_tasks` | `tasks:read` | Список и поиск задач |
| `create_task` | `tasks:write` | Идемпотентное создание задачи |
| `update_task` | `tasks:write` | Версионное изменение задачи |
| `add_task_comment` | `comments:write` | Идемпотентный комментарий |

При подключении server проверяет `/me`. Профиль `read_only` увидит три read
tools, а `read_write` — все шесть при наличии соответствующих scopes. Каждый
вызов всё равно проходит проверки организации, включённого модуля и проектной
роли в SaaS.

Каждый write tool принимает `requestId` UUID и передаёт его как
`Idempotency-Key`. При повторе после timeout не генерируйте новый UUID.

Remote request не может изменить upstream URL. Endpoint требует корректные
Host/Origin, ограничивает body размером 1 MiB и не хранит MCP session.
