# Первый модуль и CLI

Соберите шаблон Calendar на локальном компьютере. Получится тестовый пакет
с интерфейсом и обработчиком проверки состояния. Логику встреч предстоит
добавить отдельно. Доступ к облачному аккаунту BELF для этого не нужен.

## Подготовка

Откройте Bash в пустом каталоге. Нужны Git с поддержкой репозиториев SHA-256, стабильный Rust с Cargo
и поддержкой редакции 2024, Node.js и npm. Пример проверен с Rust 1.100.1
и Node.js 24. Первая сборка загружает зависимости. Команда `doctor`
также проверяет инструменты других языков. Go и .NET для этого шаблона
не требуются.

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

## Следующий шаг

Команда `belf module add route list-events` добавляет маршрут и связанные файлы.
Реализуйте выборку встреч в `services/`, добавьте тесты контракта и прав
и повторите шаги начиная с `generate`. Если каталог уже существует, продолжайте
в нём без повторного запуска `new`.

[Справочник CLI этой версии](https://github.com/BELF-uz/belf-sdk/blob/98c265704abe8b3056e3d43e5082c88831efd7311c02fad339cd919c191a4765/docs/cli.md)
содержит полный список команд и параметров.
