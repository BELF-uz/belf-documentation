# Первый модуль и CLI

Соберите шаблон Calendar на локальном компьютере. Получится тестовый пакет
с интерфейсом и обработчиком проверки состояния. Логику встреч предстоит
добавить отдельно. Доступ к облачному аккаунту BELF для этого не нужен.

## Подготовка

Откройте Bash в пустом каталоге. Нужны Git с поддержкой репозиториев
SHA-256, стабильный Rust с Cargo и поддержкой редакции 2024, Node.js и npm.
Пример проверен с Rust 1.101.0 и Node.js 24.23.0. При первой сборке Cargo
загрузит зависимости. `doctor` покажет и инструменты для других шаблонов.
Для Calendar достаточно Git, Rust, Node.js и npm.

```bash
git clone https://github.com/BELF-uz/belf-sdk.git
cd belf-sdk
git checkout --detach 98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765
cargo build --locked -p belf-cli
export PATH="$PWD/target/debug:$PATH"
cd ..
belf doctor
belf module new calendar --preset fullstack
cd calendar
belf module generate
belf module validate
belf module check
belf module test
belf module package --output dist
```

## Что проверить

1. `new` создаёт каталог `calendar` с [манифестом](manifest.md), кодом и тестами.
2. `generate` обновляет файлы в `contracts/generated/`. После изменения исходного контракта повторите этот шаг.
3. `validate` проверяет структуру, а `check` дополнительно проверяет тесты, документацию и сгенерированные файлы. Обе команды должны сообщить о нуле ошибок.
4. `test` запускает команды из манифеста. В примере проверяются ответы обработчика `runtime/index.js` на сообщения протокола и обращение интерфейса к приложению. Запускайте тесты только для проверенного исходного кода.
5. В `dist/` появится [пакет](packaging.md) `calendar-0.1.0.belf.zip`.

## Добавьте команду для списка встреч

В созданном каталоге `calendar` выполните команды ниже.

```bash
belf module add route list-events
belf module generate
belf module validate
```

CLI добавит право `calendar.list-events` и маршрут `POST /list-events` в
`belf.module.yaml`. Запрос и ответ появятся в `contracts/module.contract.json`.
Адаптер `adapters/http/calendar-list-events-route.ts` проверяет организацию,
подключение модуля, право и контракт, затем вызывает сервис
`services/calendar-list-events-service.ts`.

Замените пустой список `entityIds` в сервисе выборкой встреч по
`organizationId` из проверенного контекста. Добавьте тесты в
`tests/contracts/` и `tests/permissions/`. Если `belf module check --format json`
показывает `BELF-TEST-LAYER-MISSING`, проверьте, что в указанном каталоге
есть тесты активного слоя. Повторите генерацию после правок контракта,
затем запустите `belf module check`, `belf module test` и сборку пакета.

## Запустите пример с готовыми сервисами

В копии репозитория SDK есть отдельный Calendar с маршрутами, событиями,
SQL и тестами. После сборки CLI выполните из корня `belf-sdk`.

```bash
belf module check examples/modules/calendar
belf module test examples/modules/calendar
```

Дальше можно [построить реестр для приложения BELF](host-integration.md).

[Справочник CLI этой версии](https://github.com/BELF-uz/belf-sdk/blob/98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765/docs/cli.md)
содержит полный список команд и параметров.
