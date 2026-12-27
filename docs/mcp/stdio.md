# Локальный MCP через stdio

Установленный executable `belf-mcp` подключает MCP host к тому же REST API v1.
Токен передаётся только через environment host-процесса — не как CLI argument.

```json
{
  "mcpServers": {
    "belf": {
      "command": "/absolute/path/to/belf-mcp",
      "env": {
        "BELF_API_TOKEN": "$BELF_TOKEN"
      }
    }
  }
}
```

Подставьте секрет через механизм защищённых переменных вашего MCP host. Не
сохраняйте реальное значение в JSON. Production upstream по умолчанию —
`https://cloud.belf.uz/api/v1`; менять его разрешено только для loopback mock в
локальном test mode.

## Tools

| Tool | Scope | Действие |
| --- | --- | --- |
| `list_projects` | `projects:read` | Список видимых проектов |
| `list_project_members` | `projects:read` | Активные участники проекта |
| `list_tasks` | `tasks:read` | Список и поиск задач |
| `create_task` | `tasks:write` | Идемпотентное создание задачи |
| `update_task` | `tasks:write` | Версионное изменение задачи |
| `add_task_comment` | `comments:write` | Идемпотентный комментарий |

После `/me` server регистрирует только разрешённые scopes: `read_only` не видит
write tools. Write `requestId` остаётся тем же UUID при безопасном повторе.

Stdout зарезервирован для MCP protocol frames. Диагностика идёт в stderr без
токена, Authorization header, upstream body или stack trace. Отсутствующий,
истёкший или отозванный токен завершает startup с кодом 1.
