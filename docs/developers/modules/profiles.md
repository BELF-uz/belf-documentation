# Среда выполнения

В [версии SDK из примера](cli.md) команда `module new` выбирает шаблон
через `--preset`, а язык — через `--language`. Без `--language` берётся язык
шаблона по умолчанию. В манифесте проверьте список `executionProfiles`:
у каждого профиля есть `id`, вид `kind`, язык `language`, точка входа
`entrypoint` и способ связи `transport`.

| Шаблон | Языки | Профиль в манифесте |
| --- | --- | --- |
| `fullstack` | TypeScript | `server`: `worker`, `runtime/index.js`, с интерфейсом |
| `backend` | TypeScript | `server`: `worker`, `runtime/index.js`, без интерфейса |
| `frontend` | TypeScript | `server`: `worker`, `runtime/index.js`, с интерфейсом |
| `native` | C# (по умолчанию), Rust, Go, Python, Java, Kotlin | `desktop`: `native-sidecar`, отдельный процесс |
| `wasm` | Rust | `server`: `worker`, `dist/<id>.wasm` |
| `integration` | Описание в JSON | Прежнее поле `runtime` вида `remote` |

Например, `belf module new billing-sync --preset native --language go`
создаёт модуль на Go. Неподдерживаемое сочетание шаблона и языка CLI
отклоняет до создания файлов и перечисляет допустимые языки.

Наличие шаблона в SDK не подтверждает поддержку запуска в конкретной версии BELF.
Уточните, какой процесс запускает приложение, где он работает и какие возможности
требуются. Если модулю нужен установленный клиент, проверьте `clientRequirements`,
диапазон версий и список возможностей. Один язык реализации этого не определяет.

Параметра `--profile` в CLI нет: профиль задаёт шаблон, а дальнейшие изменения
вносят в манифест. Правила описаны в
[справочнике профилей исполнения](https://github.com/BELF-uz/belf-sdk/blob/98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765/docs/execution-profiles.md).
Перед переносом на другую версию SDK проверьте `belf module new --help`.
