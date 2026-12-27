# План исправления архитектуры, React-кода и качества BELF

## 1. Статус документа

Этот документ — актуальный исполняемый план следующего цикла рефакторинга BELF.
Он дополняет завершённую миграцию CSS Modules и заменяет старые планы в части
будущих работ.

План составлен по состоянию проекта на 16 сентября 2026 года. Исходный baseline:

- `npm run check` — PASS;
- Vitest — 17 тестов PASS;
- Playwright — 96 тестов PASS на шести viewport;
- production и SSR/prerender build — PASS;
- полный recommended preset установленного `eslint-plugin-react-hooks` — FAIL:
  одна ошибка `react-hooks/set-state-in-effect` в `NavigationOverlay`;
- текущие ESLint boundary rules допускают запрещённые относительные импорты;
- keyboard focus в открытом modal navigation может выйти за пределы dialog.

Работа по этому плану считается завершённой только после одновременного
прохождения всех пунктов Final Quality Gate из раздела 13.

## 2. Цели

1. Исправить все обнаруженные ошибки, не меняя согласованный дизайн и контент.
2. Сделать архитектурные границы автоматически проверяемыми, а не только
   описанными в документации.
3. Привести React-код к полному recommended preset используемой версии
   `eslint-plugin-react-hooks`.
4. Сделать modal navigation корректным для клавиатуры и assistive technologies.
5. Исключить молчаливые ошибки в связке `modules ↔ pricing`.
6. Создать единый источник истины для контактов, site identity и SEO metadata.
7. Разделить крупные файлы по самостоятельным обязанностям без
   over-componentization.
8. Сделать код предсказуемым для чтения: единые импорты, имена, public API,
   расположение тестов и правила владения стилями.
9. Усилить CI так, чтобы регрессия архитектуры, accessibility, типов, поведения,
   визуала или bundle size блокировала deploy.
10. Построить устойчивое SEO для брендовых и предметных запросов: сделать BELF
    однозначной поисковой сущностью, расширить индексируемую информационную
    архитектуру и измерять позиции, видимость и органические обращения.

## 3. Неприкосновенные ограничения

Во время выполнения запрещено:

- менять тексты, цены, маршруты, anchors, контакты и SEO-смысл без отдельного
  продуктового требования;
- менять согласованные размеры, цвета, spacing, typography, breakpoints и
  анимации только ради рефакторинга;
- обновлять visual snapshots до установления точной причины расхождения и
  ручного подтверждения изменения;
- отключать правила ESLint, TypeScript, Stylelint или accessibility-проверки;
- добавлять `eslint-disable`, `@ts-ignore`, `@ts-nocheck`, `any`, необоснованные
  type assertions или `!important` для прохождения gate;
- ослаблять assertions, coverage threshold или visual threshold ради зелёного
  CI;
- смешивать исправление поведения, перенос файлов и массовое форматирование в
  одной итерации;
- создавать компоненты, hooks, types или директории «на будущее»;
- создавать глобальные barrel-файлы, скрывающие направление зависимостей;
- добавлять runtime dependency, если задача решается React, DOM API или текущими
  библиотеками;
- удалять или перезаписывать несвязанные пользовательские изменения;
- выполнять commit, push, merge или deploy без отдельного запроса владельца.

Для SEO дополнительно запрещено:

- обещать гарантированное первое место или фиксированный срок выхода в топ;
- создавать doorway pages, массовые шаблонные страницы или тексты только ради
  вариаций ключевого запроса;
- использовать keyword stuffing, скрытый текст, покупные ссылки, cloaking или
  ложные отзывы;
- публиковать неподтверждённые цифры, кейсы, сертификаты, интеграции и
  сравнения;
- добавлять structured data, содержание которого не видно пользователю или не
  соответствует странице.

Допустимая визуальная дельта по умолчанию — нулевая. Исключение: технически
необходимая кнопка закрытия внутри modal navigation. Она должна визуально
совпасть с текущей кнопкой-крестиком и пройти отдельное ручное подтверждение.

## 4. Целевая архитектура

### 4.1. Слои

```text
app → pages → widgets → features → shared
```

Разрешённые зависимости:

| Слой       | Может импортировать                                 |
| ---------- | --------------------------------------------------- |
| `app`      | `pages`, `widgets`, `features`, `shared`            |
| `pages`    | локальные sections, `widgets`, `features`, `shared` |
| `widgets`  | `features`, `shared`                                |
| `features` | `shared`                                            |
| `shared`   | только другие модули `shared` и внешние пакеты      |

Дополнительные правила:

- одна страница не импортирует внутренности другой страницы;
- feature не знает, в какой странице или widget она отображается;
- widget не импортирует page-specific data или page CSS;
- shared не содержит бизнес-сценариев страницы;
- cross-layer import использует `@/...`;
- относительный `./...` используется только внутри одной директории модуля;
- parent-relative imports `../...` запрещены;
- внутренние файлы feature/widget не импортируются снаружи в обход его public
  API;
- допустим только локальный `index.ts` на корне самостоятельного feature/widget;
  общий `src/index.ts` не создаётся.

### 4.2. Целевая структура

```text
src/
  app/
    entrypoints/
      home.tsx
      partners.tsx
      careers.tsx
    entry-server.tsx
    mountApp.tsx

  pages/
    home/
      HomePage.tsx
      sections/
        HeroSection/
          HeroSection.tsx
          HeroSection.module.css
        SignalStrip/
          SignalStrip.tsx
          SignalStrip.module.css
        PlatformSection/
        ModulesSection/
        ProctoringSection/
        DeploymentSection/
        CalculatorSection/
          CalculatorSection.tsx
          CalculatorSection.module.css
        ClosingSections/
    partners/
      PartnersPage.tsx
      data.ts
      components/
        ApplicationForm/
      sections/
    careers/
      CareersPage.tsx
      data.ts
      components/
        ResumeForm/
      sections/

  widgets/
    site-header/
      index.ts
      SiteHeader.tsx
      SiteHeader.module.css
      SiteHeader.test.tsx
      NavigationDialog.tsx
      NavigationDialog.module.css
      NavigationDialog.test.tsx
      navigation-dialog.model.ts
      navigation-dialog.model.test.ts
      NavigationGroups.tsx
      NavigationContact.tsx
    site-footer/
      index.ts
      SiteFooter.tsx
      SiteFooter.module.css

  features/
    navigation-theme/
      index.ts
      NavigationThemeProvider.tsx
      NavThemeRegion.tsx
      useHeaderTheme.ts
      navigation-theme.model.ts
      navigation-theme.model.test.ts
    calculator/
      index.ts
      Calculator.tsx
      Calculator.test.tsx
      components/
        CalculatorForm/
          CalculatorForm.tsx
          CalculatorForm.module.css
          CalculatorForm.test.tsx
        CalculatorQuote/
          CalculatorQuote.tsx
          CalculatorQuote.module.css
      model/
        calculator.types.ts
        calculator.ts
        calculator.test.ts

  shared/
    config/
      site.ts
      seo.ts
    data/
      modules.ts
      pricing.ts
    lib/
      clipboard.ts
      mailto.ts
    ui/
    assets/

  styles/
    fonts.css
    tokens.css
    reset.css
    global.css
    home-utilities.css
    partners-utilities.css
    careers-utilities.css
```

Это целевое дерево, а не требование создать все папки заранее. Директория
создаётся только вместе с реальным владельцем и тестом.

### 4.3. Правило выделения компонента

Новый компонент создаётся, если выполняется хотя бы одно условие:

- блок имеет самостоятельную пользовательскую или бизнес-ответственность;
- у блока есть собственное состояние, effect, accessibility contract или тест;
- блок повторяется минимум в двух местах;
- блок имеет самостоятельный CSS-владелец;
- имя компонента объясняет код лучше, чем чтение его JSX;
- часть можно изменить независимо от родителя.

Не выделять компонент:

- ради уменьшения количества строк без смысловой границы;
- вокруг одного `div`, заголовка или иконки;
- если единственный результат — прокидывание тех же props через дополнительный
  слой;
- если компонент получает неявный контракт вроде
  `styles: Record<string, string>`;
- если разделение создаёт циклическую зависимость или скрывает владельца данных.

## 5. Обязательные стандарты кода

### 5.1. React

- включён полный `eslint-plugin-react-hooks` recommended preset;
- components и hooks чистые и детерминированные во время render;
- hook вызывается только на верхнем уровне компонента или custom hook;
- effect используется только для синхронизации с внешней системой;
- синхронный `setState` внутри effect запрещён;
- derived values не хранятся в state;
- props, state и hook arguments не мутируются;
- DOM globals не читаются во время SSR render без SSR-safe abstraction;
- timers, observers и event listeners всегда имеют cleanup;
- async effect защищён от stale completion или поддерживает cancellation;
- interactive state проверяется component test;
- `StrictMode` остаётся включённым;
- SSR output и первый client render должны совпадать без hydration warning.

### 5.2. TypeScript

- `strict: true` сохраняется;
- включаются `noUncheckedIndexedAccess`, `exactOptionalPropertyTypes`,
  `noFallthroughCasesInSwitch` и `noImplicitOverride`;
- запрещены `any`, необоснованный non-null assertion и широкие `string` там, где
  существует закрытый домен;
- состояния UI с несколькими режимами описываются discriminated union;
- конфиги проверяются через `satisfies`, чтобы сохранить литеральные типы;
- типы бизнес-модели не объявляются внутри UI-компонента;
- парсинг внешних JSON/API-данных имеет runtime validation на границе;
- функция не принимает состояние, невозможное в пользовательском интерфейсе, без
  явной валидации.

### 5.3. Имена и файлы

- компонент и файл компонента имеют одинаковое PascalCase-имя;
- hooks начинаются с `use` и отражают один сценарий;
- `model.ts` заменяется предметным именем, если в директории больше одной
  модели;
- булевы значения именуются `is*`, `has*`, `can*` или `should*`;
- обработчики: `handle*` внутри компонента, `on*` в props;
- magic numbers получают предметное имя или token;
- default export допустим для page entry; reusable feature/widget использует
  named exports через локальный public API;
- комментарий объясняет причину или ограничение, а не пересказывает код.

### 5.4. Ограничения сложности

Значения являются blocking threshold, а не целью искусственно дробить код:

- cyclomatic complexity функции — не более 10;
- вложенность — не более 3 уровней;
- функция/компонент — не более 80 значимых строк;
- TS/TSX-файл — не более 220 значимых строк;
- CSS Module — не более 300 строк;
- при обоснованном исключении требуется ADR или комментарий в quality report;
  inline-disable не допускается.

Для существующего файла выше порога сначала определяется смысловая граница, и
только затем выполняется разбиение.

### 5.5. Стили

- компонент импортирует только собственный CSS Module;
- CSS Module не передаётся другому компоненту через props;
- глобальные стили содержат только fonts, reset, tokens и доказанно общие
  utilities;
- повторяемые цвета, spacing, radius, shadow и z-index получают семантические
  tokens;
- уникальное иллюстративное значение может остаться локальным;
- новые hardcoded brand colors запрещены;
- `!important` запрещён;
- focus-visible state обязателен для интерактивных элементов;
- `prefers-reduced-motion` обязателен для значимой анимации.

### 5.6. Тесты

- тест проверяет наблюдаемое поведение, а не внутреннюю реализацию;
- query priority Testing Library: role/name → label → text → test id;
- `data-testid` используется только при отсутствии устойчивой семантики;
- каждый исправленный дефект сначала получает падающий regression test;
- pure model/lib code покрывается минимум на 95% lines/functions и 90% branches;
- общий threshold: 85% lines/statements, 90% functions, 80% branches;
- на новых и изменённых строках coverage не ниже 90%;
- accessibility проверяется автоматикой и отдельными keyboard-сценариями;
- visual test не заменяет semantic или behavioral assertion.

## 6. Этап 0 — неизменяемый baseline

Перед первой реализационной правкой:

1. Зафиксировать `git status --short` и не смешивать пользовательские изменения.
2. Выполнить `npm ci` в чистом CI окружении.
3. Выполнить `npm run check`, `npm run test:e2e` и `git diff --check`.
4. Сохранить число unit/component/e2e tests и список snapshots.
5. Зафиксировать production bundle sizes.
6. Сохранить representative screenshots: mobile 390, tablet 768, desktop 1440.
7. Проверить прямое открытие `/`, `/partners/`, `/careers/`.

### Gate 0

- [ ] исходный git status записан;
- [ ] `npm run check` — PASS;
- [ ] 17 текущих Vitest tests — PASS;
- [ ] 96 текущих Playwright tests — PASS;
- [ ] build и prerender — PASS;
- [ ] screenshots проходят без update;
- [ ] bundle baseline записан;
- [ ] известные ошибки из раздела 1 воспроизводятся отдельными probe/tests.

При красном baseline сначала документируется исходная ошибка. Рефакторинг поверх
необъяснённого FAIL не начинается.

## 7. Этап 1 — regression tests до исправлений

### 7.1. Navigation accessibility

Добавить тесты, которые до исправления должны падать:

- при открытии focus перемещается внутрь dialog;
- активный элемент является потомком `[role="dialog"]`;
- `Tab` с последнего элемента переходит на первый внутри dialog;
- `Shift+Tab` с первого элемента переходит на последний внутри dialog;
- focus не попадает на logo, header CTA, `main` или footer;
- внутри dialog есть видимая кнопка закрытия с accessible name;
- `Escape` закрывает dialog и возвращает focus на trigger;
- закрытие по кнопке, backdrop и navigation link возвращает ожидаемое состояние;
- закрытый overlay не находится в accessibility tree и tab order;
- повторное открытие не создаёт дубликатов listeners или portal nodes.

### 7.2. Architecture probes

Добавить lint fixtures или programmatic tests, доказывающие, что CI отклоняет:

- `shared → pages` через alias и через relative import;
- `shared → features/widgets/app`;
- `features → pages/widgets/app`;
- `widgets → pages/app`;
- импорт внутреннего feature-файла в обход public API;
- cross-page import;
- любой parent-relative import `../...`.

### 7.3. Calculator contracts

Добавить тесты:

- каждый `ModuleId` имеет self/cloud pricing;
- pricing не содержит orphan module id;
- неизвестный module id невозможно передать на уровне TypeScript;
- допустимые months — только `1 | 6 | 12`;
- employees/computers/servers — целые числа в заданном диапазоне;
- недопустимые значения не попадают в расчёт и estimate;
- ни одна корректная конфигурация не возвращает `NaN`, `Infinity` или
  отрицательную итоговую цену.

### Gate 1

- [ ] новые regression tests воспроизводят каждую проблему;
- [ ] каждый тест красный по ожидаемой причине;
- [ ] существующие тесты не изменены и не ослаблены;
- [ ] snapshots не обновлены;
- [ ] `git diff --check` — PASS.

## 8. Этап 2 — modal navigation и React rules

### 8.1. Исправление modal navigation

1. Сохранить trigger в `SiteHeader`, но использовать его только для открытия.
2. Разместить визуально доступную кнопку закрытия внутри dialog DOM subtree.
3. При открытии перемещать focus на осмысленный элемент внутри dialog.
4. Focus trap должен вычислять только видимые и доступные descendants dialog.
5. Всё вне активного dialog должно быть inert; предыдущее значение `inert`
   необходимо сохранить и восстановить.
6. При закрытии восстановить body overflow, padding и focus на исходный trigger.
7. Cleanup должен быть корректен при unmount и React StrictMode remount.
8. Portal/client-ready механизм переписать без синхронного `setState` в effect и
   без hydration mismatch.
9. Сохранить текущую геометрию, цвета и responsive-поведение overlay.

### 8.2. Полный React lint

1. Подключить flat recommended preset установленного
   `eslint-plugin-react-hooks`.
2. Удалить ручное дублирование правил, уже входящих в preset.
3. Исправить все diagnostics без disable-комментариев.
4. Добавить отдельную проверку отсутствия hydration warnings в Playwright.
5. Проверить работу StrictMode в dev и hydration production build.

### Gate 2

- [ ] полный React recommended preset — 0 errors, 0 warnings;
- [ ] все navigation regression tests из Gate 1 — PASS;
- [ ] Tab/Shift+Tab остаются внутри dialog во всех шести viewport;
- [ ] `Escape` и кнопка закрытия возвращают focus на trigger;
- [ ] внешняя страница inert, scroll заблокирован и полностью восстанавливается;
- [ ] нет hydration warning, `pageerror` и `console.error`;
- [ ] visual snapshots navigation — PASS без необъяснённого update;
- [ ] `npm run check` — PASS;
- [ ] релевантные Playwright tests — PASS.

## 9. Этап 3 — реальные архитектурные границы

1. Переименовать общий слой `components` в `widgets`, потому что header/footer —
   составные блоки страницы, а не атомарные shared UI-компоненты.
2. Выделить `features/navigation-theme` как самостоятельный механизм темы
   header.
3. Убрать зависимость calculator от navigation widget: page-specific
   `CalculatorSection` владеет `NavThemeRegion`, feature `Calculator` — только
   состоянием, формой, расчётом и quote.
4. Перенести cross-layer imports на `@/...`; оставить `./...` внутри директории.
5. Запретить parent-relative imports ESLint-правилом.
6. Настроить ограничения из таблицы раздела 4 для всех способов импорта.
7. Добавить локальные public API для `site-header`, `site-footer`,
   `navigation-theme`, `calculator`.
8. Добавить cycle detection в CI; допустимое число циклов — 0.
9. Обновить `docs/architecture.md` и `CONTRIBUTING.md` одновременно с кодом.

### Gate 3

- [ ] все architecture fixtures из Gate 1 отклоняются линтером;
- [ ] фактический import graph соответствует таблице раздела 4;
- [ ] parent-relative imports отсутствуют;
- [ ] cross-page imports отсутствуют;
- [ ] deep imports в feature/widget internals отсутствуют;
- [ ] циклических зависимостей — 0;
- [ ] orphan exports и orphan files — 0;
- [ ] документация совпадает с фактическим деревом;
- [ ] `npm run typecheck`, `npm run lint`, `npm run test`, `npm run build` —
      PASS.

## 10. Этап 4 — типобезопасные данные и единый site config

### 10.1. Calculator domain

1. Ввести `ModuleId` как литеральный union, выведенный из единого каталога
   модулей либо объявленный один раз.
2. Связать pricing с `ModuleId` через `satisfies Record<ModuleId, ...>`.
3. Сделать `Hosting`, `Installation`, `BillingPeriod` и `Adjustment` закрытыми
   доменами.
4. Вынести parsing/clamping input values в чистые функции модели.
5. Удалить fallback `?? 0` для отсутствующей цены: это ошибка конфигурации, а не
   бесплатный модуль.
6. Проверять целые min/max значения в модели, а не только HTML attributes.
7. Разделить calculation, validation и estimate formatting.

### 10.2. Site identity и SEO

1. Создать `shared/config/site.ts` с названием, legal name, base URL,
   контактами, social links и текущим copyright policy.
2. Создать типизированный page metadata config.
3. Генерировать или проверять canonical, Open Graph, Twitter и JSON-LD из этого
   config во время build.
4. Удалить ручные копии телефона, email, social URL и Organization JSON-LD из
   HTML shells.
5. Build должен падать при невалидном JSON-LD, несовпадении canonical route или
   отсутствии обязательного metadata field.

### Gate 4

- [ ] `modules` и `pricing` имеют compile-time полное взаимное соответствие;
- [ ] неизвестная цена не превращается в `0`;
- [ ] calculator property/boundary tests — PASS;
- [ ] результаты всех существующих валидных конфигураций не изменились;
- [ ] контакты и organization identity объявлены один раз;
- [ ] UI, mailto, JSON-LD и social metadata получают одинаковые значения;
- [ ] JSON-LD валиден для всех трёх страниц;
- [ ] canonical URL соответствует маршруту;
- [ ] SSR/prerender build — PASS;
- [ ] calculator и metadata coverage соответствуют разделу 5.6.

## 11. Этап 5 — SEO уровня production

### 11.1. Принцип и ожидаемый результат

SEO не может гарантировать первое место Google: итоговая позиция зависит от
конкуренции, истории домена, качества и известности продукта, внешних упоминаний
и алгоритмов поисковой системы. Технический результат этапа — устранить все
контролируемые препятствия и создать сильнейшие доступные сигналы релевантности,
доверия и идентичности BELF.

Целевые результаты:

- по брендовым запросам `BELF`, `Белф`, `BELF Uzbekistan`, `belf.uz`,
  `BELF Proctor` официальный сайт однозначно идентифицируется как основной
  источник о продукте;
- для каждого подтверждённого продуктового поискового намерения существует одна
  лучшая, содержательная и индексируемая страница;
- Google получает полностью отрендеренный HTML, согласованные canonical,
  sitemap, metadata и structured data без необходимости угадывать назначение
  страницы;
- органический трафик оценивается не только позициями, но и qualified clicks,
  CTR, заявками и долей брендовой/небрендовой видимости;
- рост достигается people-first содержанием и реальной репутацией, без
  манипулятивных SEO-техник.

### 11.2. SEO baseline и исследование спроса

До изменения структуры или текстов:

1. Подключить и подтвердить domain property в Google Search Console.
2. Зафиксировать индексирование через URL Inspection и отчёт Pages.
3. Выгрузить последние доступные данные Search Console: queries, pages,
   countries, devices, impressions, clicks, CTR и average position.
4. Проверить фактическую выдачу в целевых регионах и языках для брендовых
   написаний, транслитераций и опечаток.
5. Собрать семантическое ядро из реальных формулировок потенциальных клиентов,
   Search Console, интервью продаж и конкурентной выдачи.
6. Разделить запросы по намерению:
   - узнать категорию решения;
   - решить конкретную операционную проблему;
   - сравнить способы или продукты;
   - проверить функции, безопасность, размещение и интеграции;
   - узнать цену и условия внедрения;
   - найти именно BELF;
   - стать партнёром или специалистом по внедрению.
7. Для каждого кластера зафиксировать аудиторию, ситуацию, главный вопрос,
   доказательства, целевую страницу и conversion event.
8. Не утверждать список ключевых слов до подтверждения спроса и релевантности.

#### SEO Gate 5.1 — baseline

- [ ] Search Console domain property подтверждён;
- [ ] XML sitemap отправлен и прочитан Google;
- [ ] все текущие canonical URL проверены через URL Inspection;
- [ ] baseline брендовых и небрендовых queries сохранён;
- [ ] определены целевые регионы и реальные языки продукта;
- [ ] каждому keyword cluster назначено одно поисковое намерение и одна primary
      page;
- [ ] в semantic map нет кластеров без связи с реальной возможностью BELF;
- [ ] baseline содержит дату, источник и не смешивает desktop/mobile или разные
      страны без пометки.

### 11.3. Поисковая информационная архитектура

Текущих трёх страниц недостаточно, чтобы полноценно отвечать на широкий набор
продуктовых запросов. Новые страницы создаются только под самостоятельное
намерение и реальную полезность, а не под перестановки ключевых слов.

Предварительная карта, которую необходимо подтвердить исследованием:

```text
/
  BELF: категория продукта, основная ценность и выбор следующего шага

/platform/
  единая платформа, роли, доступ, модули и интеграции

/modules/<module-slug>/
  отдельная подтверждённая задача и возможности конкретного модуля

/proctoring/
  рабочий контекст, события, приватность, ограничения и сценарии использования

/deployment/
  self-hosted и cloud: требования, различия, безопасность и внедрение

/pricing/
  модель расчёта, состав цены, условия и калькулятор

/security/
  архитектура защиты, хранение, доступ и подтверждённые меры

/integrations/
  реальные поддерживаемые интеграции и порядок подключения

/use-cases/<verified-use-case>/
  конкретная роль/задача, процесс, результат и ограничения

/customers/<verified-case>/
  проверяемый кейс с разрешёнными фактами и доказательствами

/docs-or-help/
  индексируемые ответы на вопросы выбора и внедрения, если они полезны до покупки

/partners/
/careers/
/about/
/contact/
```

Правила:

- URL короткий, стабильный, человекочитаемый и написан в одном выбранном языке;
- один URL соответствует одному основному намерению;
- canonical указывает на саму страницу;
- важная страница доступна обычной HTML-ссылкой максимум за три перехода от
  главной;
- orphan pages запрещены;
- одинаковые страницы по городам, отраслям или языкам без уникальной пользы
  запрещены;
- filter/query/hash URL не индексируются как отдельные контентные страницы;
- удалённая страница получает релевантный `301`, а не redirect на главную;
- отсутствующий URL возвращает настоящий HTTP `404`;
- sitemap содержит только canonical indexable URLs с кодом `200`;
- `lastmod` меняется только при существенном изменении страницы.

#### SEO Gate 5.2 — информационная архитектура

- [ ] утверждена карта `intent → primary URL → CTA → evidence`;
- [ ] keyword cannibalization отсутствует;
- [ ] doorway, duplicate и orphan pages — 0;
- [ ] глубина перехода к priority pages — не более 3;
- [ ] internal links используют canonical URLs и описательный anchor text;
- [ ] каждый новый маршрут добавлен в prerender, sitemap, navigation context и
      e2e crawl;
- [ ] каждый несуществующий маршрут возвращает корректный `404`;
- [ ] redirect chains и loops — 0.

### 11.4. Архитектура сообщений и on-page SEO

Каждая поисковая страница проектируется для конкретной аудитории и этапа
решения. Порядок сообщения:

```text
релевантность → ценность → механизм → доказательство → ограничения → действие
```

Обязательные требования:

1. Первый экран отвечает: что это, для кого, какую задачу решает и какой
   следующий шаг доступен.
2. Один уникальный `<title>` точно называет тему и BELF; длина не оптимизируется
   механически, смысл важнее числа символов.
3. Один видимый `h1` соответствует главному намерению страницы; уровни `h2–h3`
   образуют логичную структуру без пропусков ради дизайна.
4. Meta description уникально и честно описывает пользу страницы; она не
   повторяет title и не содержит неподтверждённых обещаний.
5. Основные термины используются естественно в title, h1, вводном тексте,
   ссылках и alt только там, где помогают человеку.
6. Сильное утверждение сопровождается рядом расположенным доказательством:
   механизмом, демонстрацией, документом, разрешённым кейсом или точным
   ограничением.
7. Нельзя придумывать ROI, проценты эффективности, отзывы, число клиентов,
   соответствие стандартам или превосходство над конкурентами.
8. CTA соответствует готовности посетителя: изучить модуль, посмотреть пример,
   рассчитать цену, обсудить внедрение.
9. Изображения получают описательные filename/alt, если несут содержание;
   декоративные изображения имеют пустой alt.
10. Видео получает индексируемое название, описание, poster и transcript, если
    оно важно для страницы.
11. FAQ создаётся из реальных вопросов клиентов; FAQ structured data добавляется
    только если текущая документация Google делает страницу подходящей для
    соответствующего rich result.
12. Дата обновления показывается только для материалов, где свежесть важна, и
    меняется при содержательном обновлении.

Контентные типы для устойчивого роста:

- подробные страницы модулей и deployment;
- документация по требованиям, внедрению и интеграциям;
- проверяемые кейсы с исходной ситуацией, процессом, результатом и
  ограничениями;
- сравнения подходов, основанные на проверяемых критериях, а не на нападках на
  конкурентов;
- glossary только для терминов, которые действительно ищет и использует
  аудитория;
- статьи-ответы на сложные вопросы покупателей, если ответ нельзя качественно
  разместить на основной product page.

#### SEO Gate 5.3 — content quality

- [ ] у каждой страницы есть content brief: audience, intent, message, evidence,
      CTA;
- [ ] title, description, h1 и основной текст уникальны;
- [ ] одна страница полностью отвечает на назначенное намерение;
- [ ] все факты имеют внутренний источник и владельца подтверждения;
- [ ] неподтверждённые claims, искусственные superlatives и keyword stuffing —
      0;
- [ ] текст понятен без внутренней терминологии компании;
- [ ] proof находится рядом с утверждением;
- [ ] CTA продолжает решение пользователя и объясняет следующий шаг;
- [ ] контент прошёл редакторскую, продуктовую и юридическую проверку;
- [ ] массово сгенерированный или поверхностно перефразированный контент — 0.

### 11.5. Brand/entity SEO для запроса BELF

1. Зафиксировать одно основное имя `BELF` и допустимые варианты написания.
2. На главной ясно связать `BELF`, категорию продукта, разработчика Digital
   Revolution Makers и официальный домен `belf.uz`.
3. Создать содержательные `/about/` и `/contact/` с проверяемыми сведениями о
   компании и едиными контактами.
4. Размещать `Organization` JSON-LD только на главной или основной странице
   организации; использовать постоянный `@id`.
5. Связать `Organization`, `WebSite`, `SoftwareApplication` и WebPage через
   стабильные `@id`, `publisher`, `provider`, `isPartOf` и `about`.
6. Указать только реальные `sameAs`, logo, contactPoint, address и legal data.
7. Проверить единообразие названия, логотипа, описания и URL на официальных
   социальных профилях и авторитетных отраслевых площадках.
8. Получать внешние упоминания через реальные партнёрства, кейсы, публикации и
   полезные материалы; покупка ссылок запрещена.
9. Добавить `WebSite`/site name signals, favicon и согласованные Open Graph
   данные, чтобы официальный результат визуально распознавался.
10. Ежемесячно проверять branded SERP на конкурирующие сущности, неверные title,
    sitelinks и неофициальные страницы.

#### SEO Gate 5.4 — бренд

- [ ] главная однозначно объясняет, что такое BELF;
- [ ] официальный домен, бренд и разработчик связаны видимым текстом и schema;
- [ ] Organization существует в одном согласованном варианте;
- [ ] logo/favicon доступны Googlebot, индексируемы и соответствуют бренду;
- [ ] все `sameAs` ведут на официальные подтверждённые профили;
- [ ] NAP/contact data согласованы на сайте и внешних официальных профилях;
- [ ] запросы `BELF`, `Белф`, `BELF Proctor`, `belf.uz` отслеживаются отдельно;
- [ ] целевой внешний KPI: официальный сайт занимает позицию 1 по однозначным
      брендовым запросам в целевом регионе после периода переиндексации;
- [ ] отсутствие позиции 1 не маскируется техническим PASS: создаётся отдельная
      гипотеза по данным Search Console и выдачи.

### 11.6. Technical SEO и structured data

Для каждого indexable URL build обязан проверять:

- HTTP `200`, валидный `lang`, viewport и charset;
- уникальные server-rendered `title`, meta description и self-canonical;
- один canonical, согласованный с sitemap, internal links и redirect policy;
- `robots` разрешает индексирование, если страница предназначена для поиска;
- важный текст и ссылки присутствуют в prerendered HTML до выполнения JS;
- heading outline, link names и image alt валидны;
- Open Graph и Twitter metadata используют абсолютные доступные URLs;
- social image имеет корректный MIME type, размеры и content;
- JSON-LD синтаксически валиден и соответствует видимому содержанию;
- `Organization`, `WebSite`, `SoftwareApplication`, `BreadcrumbList` и другие
  типы добавляются только на подходящие страницы;
- fake review/rating, неподтверждённый Offer и нерелевантная schema запрещены;
- sitemap генерируется из page registry и не редактируется вручную;
- `robots.txt` содержит абсолютный sitemap URL и не блокирует CSS, JS,
  изображения или indexable routes;
- ссылки доступны как `<a href>`, а не только через click handler;
- отсутствуют broken internal links, mixed content и redirect chains;
- mobile и desktop получают эквивалентные content и metadata;
- hreflang добавляется только при существовании полноценной переведённой версии,
  содержит reciprocal links и корректный `x-default`.

Добавить автоматический SEO audit, который сканирует production preview, а не
исходные шаблоны.

#### SEO Gate 5.5 — technical

- [ ] все indexable URLs: `200`, self-canonical, index/follow;
- [ ] blocked/redirect/error URLs отсутствуют в sitemap;
- [ ] canonical conflicts и duplicate canonical — 0;
- [ ] duplicate/missing title, description и h1 — 0;
- [ ] broken internal links — 0;
- [ ] structured data: 0 critical и 0 non-critical validation errors;
- [ ] Rich Results Test пройден для поддерживаемых типов;
- [ ] rendered HTML содержит основной content и crawlable links без JS;
- [ ] robots.txt, sitemap.xml и page registry согласованы;
- [ ] hreflang errors — 0 либо hreflang отсутствует до появления переводов;
- [ ] mobile parity — PASS;
- [ ] `npm run test:seo` — PASS.

### 11.7. Производительность и Core Web Vitals

SEO performance gate измеряется отдельно для mobile и desktop. Основным
результатом являются field data на 75-м процентиле; Lighthouse используется как
лабораторная защита до накопления field data.

Обязательные пороги:

- LCP ≤ 2.5 s;
- INP ≤ 200 ms;
- CLS ≤ 0.1;
- TTFB ≤ 0.8 s как внутренний диагностический бюджет;
- изображения выше fold имеют заданные размеры и не вызывают layout shift;
- основной LCP asset не lazy-load, имеет корректный priority/preload только при
  доказанной необходимости;
- below-fold media lazy-load;
- font loading не скрывает содержимое и не создаёт заметный CLS;
- third-party scripts не добавляются без performance budget и consent review.

#### SEO Gate 5.6 — performance

- [ ] Lighthouse SEO = 100 на всех indexable page templates;
- [ ] Lighthouse median из трёх mobile запусков: Performance ≥ 90;
- [ ] field Core Web Vitals имеют статус Good на 75-м процентиле после
      достаточного периода сбора данных;
- [ ] LCP, INP и CLS соответствуют указанным порогам;
- [ ] новый route не превышает bundle budgets Final Quality Gate;
- [ ] изображения имеют width/height, responsive sources и подходящий формат;
- [ ] regression budget блокирует ухудшение LCP/CLS/bundle в CI.

### 11.8. Измерение результата и непрерывное улучшение

Технический gate и внешний SEO outcome разделяются. Код можно признать
технически корректным после прохождения audit, но нельзя объявлять SEO успешным
без данных поисковой выдачи.

Отслеживать еженедельно в первые восемь недель, затем ежемесячно:

- indexed canonical pages и причины исключения;
- crawl errors, manual actions и security issues;
- брендовые и небрендовые impressions/clicks/CTR/average position;
- долю целевых запросов в top 3, top 10 и top 20;
- landing pages с impressions, но низким CTR;
- queries с позицией 4–20 и достаточными impressions;
- органические CTA, qualified leads и конверсию landing pages;
- Core Web Vitals field data;
- branded SERP и корректность site name/logo/sitelinks.

Цели фиксируются после baseline, а не придумываются заранее. Для каждой цели
указываются исходное значение, целевой период, рынок и владелец. Изменение
оценивается минимум после полного цикла crawl/index/re-ranking; краткосрочные
колебания не считаются доказательством.

#### SEO Gate 5.7 — post-release outcome

- [ ] Search Console не показывает manual actions или security issues;
- [ ] все priority pages проиндексированы с ожидаемым Google-selected canonical;
- [ ] брендовые queries имеют отдельный dashboard;
- [ ] небрендовые clusters имеют измеримые impressions и landing pages;
- [ ] органические conversion events проверены end-to-end;
- [ ] для страниц с падением зафиксированы данные и гипотеза, а не выполнено
      бесконтрольное переписывание;
- [ ] monthly SEO report содержит изменения, причины, риски и следующий
      эксперимент;
- [ ] контент без показов/ценности улучшается, объединяется или удаляется только
      после анализа и корректной redirect/canonical стратегии.

### Gate 5 — SEO release

- [ ] SEO Gates 5.1–5.6 — PASS до production release;
- [ ] SEO Gate 5.7 имеет настроенный мониторинг и владельца;
- [ ] people-first content и Google Search Essentials соблюдены;
- [ ] spam/doorway/keyword-stuffing techniques отсутствуют;
- [ ] site config, page registry, sitemap, metadata и structured data имеют один
      источник истины;
- [ ] SEO audit является blocking частью CI;
- [ ] post-release KPI не выдаются за гарантированный результат алгоритма.

### 11.9. Нормативные источники SEO

Реализацию и review сверять с актуальными официальными источниками:

- [Google Search Essentials](https://developers.google.com/search/docs/essentials);
- [SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide);
- [Crawling and indexing](https://developers.google.com/search/docs/crawling-indexing);
- [JavaScript SEO](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics);
- [Canonical URLs](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls);
- [Sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap);
- [Organization structured data](https://developers.google.com/search/docs/appearance/structured-data/organization);
- [Breadcrumb structured data](https://developers.google.com/search/docs/appearance/structured-data/breadcrumb);
- [Google spam policies](https://developers.google.com/search/docs/essentials/spam-policies);
- [Core Web Vitals thresholds](https://web.dev/articles/defining-core-web-vitals-thresholds).

Перед реализацией перепроверить даты обновления документации и доступность
конкретных rich result: поддержка Google меняется со временем.

## 12. Этап 6 — компоненты и читаемость

Миграция выполняется по одному владельцу. Сначала перенос без изменения
поведения, затем отдельным изменением — упрощение.

### 12.1. Navigation

- `SiteHeader` владеет шапкой и trigger;
- `NavigationDialog` владеет modal semantics, portal и focus lifecycle;
- `navigation-dialog.model` владеет поиском focusable elements и переходами;
- `NavigationGroups` только отображает группы ссылок;
- `NavigationContact` только отображает контактный CTA;
- дочерние компоненты импортируют собственный CSS либо остаются приватными
  частями одного файла; `styles` через props не передаётся.

### 12.2. Home

- выделить `SignalStrip` из `HeroSection` с собственным JSX и CSS Module;
- сохранить `DashboardPreview` самостоятельным визуальным компонентом;
- `HeroSection` оставить композицией hero content и preview;
- разделить `ClosingSections` на `CustomSection` и `ContactSection`, если они
  имеют разные anchors, данные и стили;
- page component сохраняет только порядок секций.

### 12.3. Calculator

- page `CalculatorSection` владеет заголовком, theme region и layout секции;
- feature `Calculator` владеет состоянием и orchestration;
- `CalculatorForm` разделить на именованные private blocks только потому, что
  каждый fieldset имеет самостоятельный набор данных и событий:
  `HostingFieldset`, `ScaleFieldset`, `ModulesFieldset`, `InstallationFieldset`;
- повторяемые radio options описать типизированными данными, не дублировать JSX;
- `CalculatorQuote` остаётся одним компонентом, пока не превышает thresholds;
- бизнес-расчёт и validation не находятся в JSX.

### 12.4. Partners и careers

- сохранить page-specific формы рядом со страницами;
- вынести form serialization/navigation side effect в testable hook или action;
- вынести `Client` и registry state из UI-файла в предметную модель;
- runtime-валидировать client registry JSON на входной границе;
- объединять partners/careers footer только если появился стабильный общий
  контракт; визуально похожий JSX сам по себе не является основанием;
- не создавать универсальный `Section`, если он скрывает семантику и anchors.

### 12.5. Design tokens

- проинвентаризировать повторяющиеся цвета и размеры;
- создать только семантические tokens: surface, text, border, brand, feedback,
  overlay, focus ring;
- заменять hardcoded values небольшими партиями с visual regression после
  каждой;
- не создавать token для уникального декоративного значения.

### Gate 6

- [ ] каждый компонент соответствует правилу раздела 4.3;
- [ ] page components содержат только providers, header/footer и порядок секций;
- [ ] feature calculator не импортирует navigation/widget/page code;
- [ ] `styles: Record<string, string>` и передача CSS Module через props
      отсутствуют;
- [ ] файлы и функции проходят thresholds раздела 5.4;
- [ ] один CSS Module имеет одного владельца;
- [ ] глобальные CSS не содержат selectors конкретных компонентов;
- [ ] повторяемые brand/design values используют семантические tokens;
- [ ] DOM order, texts, routes и anchors не изменились;
- [ ] full-page snapshots — PASS на шести viewport;
- [ ] component/unit/e2e tests — PASS.

## 13. Final Quality Gate

Работа завершена только при одновременном PASS всех пунктов.

### 13.1. Статика и форматирование

- [ ] `npm run format:check` — 0 differences;
- [ ] `npm run lint` — 0 errors, 0 warnings;
- [ ] полный React recommended preset включён, а не запускается отдельной
      пробой;
- [ ] `npm run lint:css` — 0 errors, 0 warnings;
- [ ] `npm run typecheck` — PASS с усиленными compiler options;
- [ ] `git diff --check` — PASS;
- [ ] нет `eslint-disable`, `@ts-ignore`, `@ts-nocheck`, необоснованного `any` и
      новых `!important`;
- [ ] dependency cycles — 0;
- [ ] orphan source files/exports — 0.

### 13.2. Unit и component tests

- [ ] все regression tests добавлены до исправления и теперь PASS;
- [ ] все pure models/utils имеют ≥95% lines/functions и ≥90% branches;
- [ ] global coverage: ≥85% lines/statements, ≥90% functions, ≥80% branches;
- [ ] changed-line coverage ≥90%;
- [ ] тесты проходят минимум три последовательных запуска без flaky retry;
- [ ] fake timers используются для timer-dependent component tests;
- [ ] rejected promises и console errors приводят к FAIL.

### 13.3. Accessibility

- [ ] axe-проверка трёх маршрутов — 0 serious/critical violations;
- [ ] axe-проверка открытого navigation dialog — 0 violations;
- [ ] весь сайт проходим только клавиатурой;
- [ ] focus всегда видим;
- [ ] modal focus не покидает dialog;
- [ ] после закрытия focus возвращается на trigger;
- [ ] interactive elements имеют role/name/state;
- [ ] reduced-motion режим проверен;
- [ ] таблица registry имеет корректные row/header/cell semantics.

### 13.4. Browser и SSR

- [ ] `npm run build` — PASS;
- [ ] prerender создаёт три ожидаемые страницы;
- [ ] hydration warnings — 0;
- [ ] `pageerror` — 0;
- [ ] `console.error` и необъяснённые `console.warn` — 0;
- [ ] `/`, `/partners/`, `/careers/` открываются напрямую;
- [ ] все anchors и navigation links работают;
- [ ] forms создают корректные mailto URLs;
- [ ] calculator выдаёт утверждённые результаты;
- [ ] registry корректно показывает success/loading/error/empty states;
- [ ] horizontal overflow — 0 на всех поддерживаемых viewport;
- [ ] CLS, вызванный hydration/navigation, отсутствует.

### 13.5. Visual regression

- [ ] 96 существующих Playwright scenarios — PASS;
- [ ] новые keyboard/accessibility scenarios — PASS;
- [ ] navbar closed/open screenshots — PASS для 3 routes × 6 viewport;
- [ ] partners/careers full-page screenshots — PASS для 2 routes × 6 viewport;
- [ ] home получает full-page baseline для 6 viewport;
- [ ] `maxDiffPixelRatio` не выше `0.003`;
- [ ] snapshots не обновлялись автоматически;
- [ ] каждое намеренное visual изменение просмотрено и записано в отчёт.

### 13.6. Производительность и bundle

- [ ] initial route JavaScript ≤100 KiB gzip для каждого маршрута;
- [ ] общий shared JavaScript ≤85 KiB gzip;
- [ ] новый runtime dependency имеет записанное обоснование;
- [ ] отсутствуют duplicate package versions без причины;
- [ ] Lighthouse median из трёх запусков: Performance ≥90, Accessibility ≥95,
      Best Practices ≥95, SEO =100;
- [ ] production dependencies: 0 high/critical security advisories;
- [ ] изображения и шрифты не загружаются повторно без необходимости.

### 13.7. Архитектура и читаемость

- [ ] import graph соответствует `app → pages → widgets → features → shared`;
- [ ] все boundary rules проверены отрицательными fixtures;
- [ ] public API существуют только у самостоятельных feature/widget;
- [ ] page-specific data остаются в page scope;
- [ ] общие site identity и contacts имеют один источник истины;
- [ ] отсутствуют широкие типы для закрытых бизнес-доменов;
- [ ] нет компонентов без самостоятельной ответственности;
- [ ] нет крупных компонентов, скрывающих несколько независимых сценариев;
- [ ] README, architecture и contribution guide соответствуют коду;
- [ ] новый разработчик по документации может добавить секцию, module и route
      без изучения истории рефакторинга.

### 13.8. SEO

- [ ] SEO Gates 5.1–5.6 — PASS;
- [ ] Search Console подключён, sitemap принят, priority URLs доступны для
      индексирования;
- [ ] каждый indexable URL имеет уникальные title, description, h1 и
      self-canonical;
- [ ] основной content и links присутствуют в prerendered HTML;
- [ ] sitemap, robots, canonical, internal links и page registry согласованы;
- [ ] broken links, orphan pages, duplicate metadata и canonical conflicts — 0;
- [ ] structured data соответствует видимому content и проходит validation;
- [ ] BELF, официальный домен, продукт и разработчик связаны едиными entity
      signals;
- [ ] keyword map не содержит cannibalization, doorway или недоказанных
      запросов;
- [ ] content briefs содержат audience, intent, message, evidence и CTA;
- [ ] keyword stuffing, hidden text, cloaking, link spam и fake claims — 0;
- [ ] Core Web Vitals соответствуют Good thresholds на 75-м процентиле после
      появления достаточных field data;
- [ ] брендовые и небрендовые KPI измеряются раздельно;
- [ ] настроен post-release мониторинг индексирования, позиций, CTR и organic
      conversions;
- [ ] позиция в выдаче не заявляется как гарантированный результат.

### 13.9. CI и поставка

- [ ] `npm run quality` локально запускает тот же обязательный набор, что и CI;
- [ ] CI использует `npm ci` и закреплённую поддерживаемую версию Node;
- [ ] deploy зависит от static, unit, accessibility, e2e и build gates;
- [ ] test/Playwright reports загружаются при FAIL;
- [ ] snapshot update не выполняется в CI;
- [ ] исходные пользовательские изменения сохранены;
- [ ] итоговый `git status --short` приложен к отчёту;
- [ ] commit, push и deploy выполнены только при отдельном разрешении.

## 14. Обязательные команды

Итоговый публичный интерфейс проверок должен быть таким:

```text
npm run format:check
npm run lint
npm run lint:css
npm run typecheck
npm run test
npm run test:coverage
npm run test:a11y
npm run test:e2e
npm run test:seo
npm run test:architecture
npm run check:cycles
npm run check:bundle
npm run check:links
npm run check:lighthouse
npm run build
npm run quality
```

`npm run quality` обязан запускать все blocking checks либо быть CI-агрегатором,
который гарантирует тот же набор. Команды из документации не могут ссылаться на
несуществующий script.

## 15. Порядок поставки

Рекомендуемые независимые изменения:

1. Regression tests navigation и architecture probes.
2. Исправление modal navigation и полный React lint preset.
3. Alias policy, реальные boundary rules и cycle detection.
4. Calculator domain types и validation.
5. Site config, page registry и генерация metadata.
6. Перемещение `components → widgets` и public API.
7. Разделение home/navigation/calculator компонентов.
8. SEO baseline, Search Console и semantic map без изменения страниц.
9. Technical SEO audit, link crawler, sitemap и structured data validation.
10. Priority landing pages по одной подтверждённой search intent за итерацию.
11. Brand/entity signals, about/contact и подтверждённые доказательства.
12. Design tokens небольшими визуально проверяемыми партиями.
13. Coverage, axe, bundle, SEO и Lighthouse gates.
14. Финальная синхронизация документации и CI.

Каждый пункт должен иметь собственный зелёный gate и не смешиваться с соседним,
если это затрудняет review или локализацию регрессии.

## 16. Стоп-условия

Текущий этап немедленно останавливается, если:

- меняется screenshot без заранее описанной причины;
- возникает hydration warning, `pageerror`, `console.error` или overflow;
- тест становится зелёным только после ослабления assertion;
- для продолжения требуется disable линтера, `any`, `@ts-ignore` или
  `!important`;
- меняется цена, mailto body, route, anchor или SEO-смысл;
- появляется новая cross-layer или циклическая зависимость;
- обнаружено пересечение с неизвестным пользовательским изменением;
- новый компонент не имеет самостоятельной ответственности;
- новый dependency добавляется без письменного обоснования;
- SEO-страница создаётся без подтверждённого намерения или уникальной пользы;
- для роста предлагаются keyword stuffing, doorway pages, скрытый текст,
  покупные ссылки или неподтверждённые claims;
- structured data не соответствует видимому содержанию страницы.

При остановке фиксируются точный файл, сценарий, ожидаемое и фактическое
поведение. Snapshot и baseline не обновляются до устранения причины.

## 17. Формат отчёта после каждого этапа

```text
Этап
- цель;
- изменённые владельцы и файлы;
- какие обязанности разделены;
- какие старые файлы удалены.

Проверки
- каждая команда: PASS/FAIL;
- количество unit/component/e2e tests;
- coverage;
- routes и viewport;
- visual comparison без update: PASS/FAIL.

Архитектура
- новые/изменённые зависимости;
- результат boundary fixtures и cycle detection;
- подтверждение public API.

SEO
- изменённые URLs и search intents;
- title/description/canonical/schema validation;
- indexability, internal links и sitemap;
- Search Console baseline/outcome без обещаний позиции;
- Core Web Vitals и Lighthouse.

Визуальная и поведенческая дельта
- отсутствует;
- либо точное согласованное изменение.

Риски и остаток
- что не выполнено;
- временные compatibility-решения;
- следующий безопасный этап.

Git
- git status --short;
- commit/push/deploy status.
```

## 18. Master-checklist всех работ

Этот раздел — единая точка контроля исполнения. Детальные требования и пороги
берутся из соответствующих разделов выше, но завершение всей работы определяется
только этим checklist.

### 18.1. Правила ведения checklist

- [x] `RULE-01` Перед началом назначить одного владельца актуального checklist.
- [x] `RULE-02` Отмечать пункт только после получения проверяемого
      доказательства: diff, test output, audit report, screenshot или данные
      Search Console.
- [x] `RULE-03` Для каждого PASS записывать команду, дату, окружение и
      результат.
- [x] `RULE-04` Не отмечать родительский пункт, пока не выполнены все его
      дочерние требования и соответствующий Gate.
- [x] `RULE-05` Не заменять FAIL обновлением snapshot, ослаблением assertion,
      отключением правила или снижением threshold.
- [x] `RULE-06` После каждого этапа заполнять отчёт по шаблону раздела 17.
- [x] `RULE-07` При блокере оставить пункт unchecked, записать точную причину и
      запросить только недостающие данные или полномочия.
- [x] `RULE-08` Не объявлять реализацию завершённой, пока число
      unchecked-пунктов `IMPL-*`, `VERIFY-*` и `CLOSE-*` больше нуля.
- [x] `RULE-09` Не объявлять весь SEO-цикл завершённым, пока не закрыты
      post-release пункты `SEO-POST-*`; ожидание индексации оформляется как
      активный мониторинг, а не как завершение.
- [x] `RULE-10` Commit, push и deploy не выполнять без отдельного разрешения
      владельца.

### 18.2. Baseline и защита исходного поведения

- [x] `BASE-01` Зафиксировать исходный `git status --short`.
- [x] `BASE-02` Зафиксировать текущие версии Node, npm и dependencies.
- [x] `BASE-03` Выполнить чистую установку через `npm ci` в CI-окружении.
- [x] `BASE-04` Выполнить `npm run check`.
- [x] `BASE-05` Подтвердить 17 исходных Vitest tests.
- [x] `BASE-06` Подтвердить 96 исходных Playwright tests.
- [x] `BASE-07` Подтвердить production build и SSR/prerender трёх страниц.
- [x] `BASE-08` Зафиксировать текущие bundle sizes.
- [x] `BASE-09` Зафиксировать список и checksum visual snapshots.
- [x] `BASE-10` Сохранить representative screenshots для mobile, tablet и
      desktop.
- [x] `BASE-11` Проверить прямое открытие всех текущих routes и anchors.
- [x] `BASE-12` Зафиксировать текущие calculator results и mailto outputs.
- [x] `BASE-13` Воспроизвести обнаруженную React lint ошибку.
- [x] `BASE-14` Воспроизвести обход текущих architecture boundaries.
- [x] `BASE-15` Воспроизвести выход keyboard focus из modal navigation.
- [x] `BASE-GATE` Gate 0 пройден полностью.

### 18.3. Regression tests до исправлений

- [x] `TEST-01` Добавить initial-focus test для navigation dialog.
- [x] `TEST-02` Добавить forward `Tab` focus-loop test.
- [x] `TEST-03` Добавить reverse `Shift+Tab` focus-loop test.
- [x] `TEST-04` Проверить недоступность header/main/footer во время modal state.
- [x] `TEST-05` Проверить close button внутри dialog subtree.
- [x] `TEST-06` Проверить закрытие по `Escape`, close button, backdrop и link.
- [x] `TEST-07` Проверить восстановление focus, scroll, padding и inert.
- [x] `TEST-08` Проверить cleanup при unmount и StrictMode remount.
- [x] `TEST-09` Добавить architecture fixtures для всех запрещённых направлений.
- [x] `TEST-10` Добавить fixture для parent-relative import.
- [x] `TEST-11` Добавить fixture для deep import в обход public API.
- [x] `TEST-12` Добавить tests соответствия `ModuleId ↔ pricing`.
- [x] `TEST-13` Добавить tests допустимых billing periods и adjustments.
- [x] `TEST-14` Добавить numeric boundary/property tests calculator.
- [x] `TEST-15` Подтвердить, что новые regression tests падают до исправлений по
      ожидаемым причинам.
- [x] `TEST-GATE` Gate 1 пройден полностью.

### 18.4. Modal navigation и React

- [x] `IMPL-NAV-01` Разделить ответственность trigger и dialog close button.
- [x] `IMPL-NAV-02` Поместить close button внутрь dialog DOM subtree.
- [x] `IMPL-NAV-03` Реализовать корректный initial focus внутри dialog.
- [x] `IMPL-NAV-04` Ограничить focus trap видимыми descendants dialog.
- [x] `IMPL-NAV-05` Сделать весь внешний DOM inert на время modal state.
- [x] `IMPL-NAV-06` Сохранять и восстанавливать исходные inert/body styles.
- [x] `IMPL-NAV-07` Гарантировать возврат focus на исходный trigger.
- [x] `IMPL-NAV-08` Обеспечить корректный cleanup listeners/timers/portal.
- [x] `IMPL-NAV-09` Удалить синхронный `setState` из effect.
- [x] `IMPL-NAV-10` Сохранить SSR-safe portal и отсутствие hydration mismatch.
- [x] `IMPL-REACT-01` Подключить полный React Hooks recommended flat preset.
- [x] `IMPL-REACT-02` Исправить все новые diagnostics без disable-комментариев.
- [x] `IMPL-REACT-03` Добавить browser assertion на отсутствие hydration
      warning.
- [x] `IMPL-REACT-04` Сохранить `StrictMode`.
- [x] `IMPL-NAV-GATE` Gate 2 пройден полностью.

### 18.5. Архитектурные границы

- [x] `IMPL-ARCH-01` Утвердить схему
      `app → pages → widgets → features → shared`.
- [x] `IMPL-ARCH-02` Перенести составные header/footer из `components` в
      `widgets`.
- [x] `IMPL-ARCH-03` Выделить `features/navigation-theme`.
- [x] `IMPL-ARCH-04` Убрать зависимость calculator feature от navigation widget.
- [x] `IMPL-ARCH-05` Создать page-owned `CalculatorSection` wrapper.
- [x] `IMPL-ARCH-06` Перевести cross-layer imports на `@/...`.
- [x] `IMPL-ARCH-07` Оставить `./...` только внутри локального модуля.
- [x] `IMPL-ARCH-08` Запретить все parent-relative imports.
- [x] `IMPL-ARCH-09` Настроить ESLint boundaries для каждого слоя.
- [x] `IMPL-ARCH-10` Создать локальные public API feature/widget.
- [x] `IMPL-ARCH-11` Запретить deep imports в обход public API.
- [x] `IMPL-ARCH-12` Добавить cycle detection.
- [x] `IMPL-ARCH-13` Удалить циклы, orphan exports и orphan files.
- [x] `IMPL-ARCH-14` Обновить architecture fixtures и документацию.
- [x] `IMPL-ARCH-GATE` Gate 3 пройден полностью.

### 18.6. TypeScript и calculator domain

- [x] `IMPL-TS-01` Включить `noUncheckedIndexedAccess`.
- [x] `IMPL-TS-02` Включить `exactOptionalPropertyTypes`.
- [x] `IMPL-TS-03` Включить `noFallthroughCasesInSwitch`.
- [x] `IMPL-TS-04` Включить `noImplicitOverride`.
- [x] `IMPL-TS-05` Устранить ошибки усиленного typecheck без ослаблений.
- [x] `IMPL-CALC-01` Ввести закрытый `ModuleId`.
- [x] `IMPL-CALC-02` Связать pricing с `ModuleId` через `satisfies`.
- [x] `IMPL-CALC-03` Типизировать Hosting, Installation, BillingPeriod и
      Adjustment.
- [x] `IMPL-CALC-04` Вынести parsing и validation чисел в pure model.
- [x] `IMPL-CALC-05` Удалить fallback отсутствующей цены в `0`.
- [x] `IMPL-CALC-06` Проверять integer/min/max на уровне модели.
- [x] `IMPL-CALC-07` Разделить validation, calculation и estimate formatting.
- [x] `IMPL-CALC-08` Подтвердить неизменность всех валидных исходных расчётов.
- [x] `IMPL-DATA-GATE` Calculator-часть Gate 4 пройдена полностью.

### 18.7. Единый site config и metadata

- [x] `IMPL-META-01` Создать единый `shared/config/site.ts`.
- [x] `IMPL-META-02` Перенести туда brand, legal identity, base URL, контакты и
      social links.
- [x] `IMPL-META-03` Создать типизированный page registry/metadata config.
- [x] `IMPL-META-04` Генерировать title, description, canonical, Open Graph и
      Twitter metadata.
- [x] `IMPL-META-05` Генерировать JSON-LD из того же источника.
- [x] `IMPL-META-06` Удалить ручные дубликаты контактов и Organization data.
- [x] `IMPL-META-07` Добавить build validation metadata и JSON-LD.
- [x] `IMPL-META-08` Проверить согласованность UI, mailto, metadata и schema.
- [x] `IMPL-META-GATE` Metadata-часть Gate 4 пройдена полностью.

### 18.8. SEO baseline и стратегия

- [x] `SEO-BASE-01` Подтвердить Google Search Console domain property.
- [x] `SEO-BASE-02` Отправить и проверить XML sitemap.
- [ ] `SEO-BASE-03` Выгрузить query/page/country/device baseline.
- [ ] `SEO-BASE-04` Проверить фактическую индексацию текущих URLs.
- [ ] `SEO-BASE-05` Зафиксировать branded SERP по целевым регионам.
- [x] `SEO-BASE-06` Подтвердить целевые языки и рынки.
- [ ] `SEO-BASE-07` Собрать семантическое ядро из проверяемых источников.
- [ ] `SEO-BASE-08` Сгруппировать запросы по search intent.
- [ ] `SEO-BASE-09` Создать карту `intent → URL → evidence → CTA`.
- [ ] `SEO-BASE-10` Назначить KPI, период и владельца каждому кластеру.
- [ ] `SEO-BASE-GATE` SEO Gate 5.1 пройден полностью.

### 18.9. SEO-информационная архитектура и контент

- [ ] `SEO-IA-01` Утвердить priority page map по подтверждённому спросу.
- [ ] `SEO-IA-02` Устранить cannibalization, duplicate и orphan pages.
- [x] `SEO-IA-03` Обеспечить глубину до priority pages не более трёх переходов.
- [x] `SEO-IA-04` Добавить crawlable descriptive internal links.
- [x] `SEO-IA-05` Настроить корректные `301`, `404` и canonical policy.
- [x] `SEO-IA-06` Добавлять новые routes одновременно в prerender и page
      registry.
- [ ] `SEO-CONTENT-01` Создать content brief для каждой priority page.
- [ ] `SEO-CONTENT-02` Определить audience, intent, message, evidence и CTA.
- [x] `SEO-CONTENT-03` Написать уникальные title, description и h1.
- [ ] `SEO-CONTENT-04` Выстроить структуру
      `ценность → механизм → доказательство → ограничения → действие`.
- [ ] `SEO-CONTENT-05` Подтвердить каждый факт внутренним источником.
- [x] `SEO-CONTENT-06` Добавить осмысленные alt, media descriptions и
      transcript.
- [ ] `SEO-CONTENT-07` Провести редакторскую, продуктовую и юридическую
      проверку.
- [ ] `SEO-CONTENT-08` Подтвердить отсутствие keyword stuffing, doorway и fake
      claims.
- [ ] `SEO-IA-GATE` SEO Gates 5.2 и 5.3 пройдены полностью.

### 18.10. Brand/entity и technical SEO

- [x] `SEO-BRAND-01` Зафиксировать основное имя BELF и допустимые варианты.
- [x] `SEO-BRAND-02` Связать BELF, продукт, разработчика и `belf.uz` на главной.
- [ ] `SEO-BRAND-03` Создать содержательные About и Contact pages.
- [x] `SEO-BRAND-04` Настроить единый Organization `@id` и согласованный graph.
- [x] `SEO-BRAND-05` Проверить logo, favicon, sameAs и внешние официальные
      профили.
- [ ] `SEO-BRAND-06` Настроить отдельное отслеживание брендовых запросов.
- [x] `SEO-TECH-01` Генерировать sitemap из page registry.
- [x] `SEO-TECH-02` Проверить robots, canonical, indexability и HTTP codes.
- [x] `SEO-TECH-03` Обеспечить основной content и links в prerendered HTML.
- [x] `SEO-TECH-04` Валидировать heading outline и image alt.
- [x] `SEO-TECH-05` Валидировать Open Graph/Twitter assets.
- [x] `SEO-TECH-06` Валидировать Organization, WebSite, SoftwareApplication и
      BreadcrumbList.
- [x] `SEO-TECH-07` Добавить production link crawler.
- [x] `SEO-TECH-08` Проверить mobile content/metadata parity.
- [x] `SEO-TECH-09` Добавлять hreflang только для реальных полных переводов.
- [x] `SEO-TECH-10` Реализовать blocking `npm run test:seo`.
- [ ] `SEO-TECH-GATE` SEO Gates 5.4 и 5.5 пройдены полностью.

### 18.11. Компонентная декомпозиция и стили

- [x] `IMPL-COMP-01` Выделить SiteHeader и NavigationDialog по ответственности.
- [x] `IMPL-COMP-02` Устранить передачу CSS Module через `styles` props.
- [x] `IMPL-COMP-03` Выделить `SignalStrip` из `HeroSection`.
- [x] `IMPL-COMP-04` Сохранить самостоятельный `DashboardPreview`.
- [x] `IMPL-COMP-05` Разделить ClosingSections при подтверждённых границах.
- [x] `IMPL-COMP-06` Отделить page CalculatorSection от feature Calculator.
- [x] `IMPL-COMP-07` Разделить CalculatorForm на четыре предметных fieldset.
- [x] `IMPL-COMP-08` Перенести business logic из JSX в pure model.
- [x] `IMPL-COMP-09` Вынести Client/registry state в предметную модель.
- [x] `IMPL-COMP-10` Добавить runtime validation registry JSON.
- [x] `IMPL-COMP-11` Проверить каждый новый компонент правилом раздела 4.3.
- [x] `IMPL-COMP-12` Выполнить complexity/size thresholds без искусственного
      дробления.
- [x] `IMPL-CSS-01` Обеспечить одного владельца каждому CSS Module.
- [x] `IMPL-CSS-02` Удалить component selectors из global CSS.
- [x] `IMPL-CSS-03` Инвентаризировать повторяемые design values.
- [x] `IMPL-CSS-04` Ввести семантические tokens небольшими партиями.
- [x] `IMPL-CSS-05` Проверить visual regression после каждой CSS-партии.
- [x] `IMPL-COMP-GATE` Gate 6 пройден полностью.

### 18.12. Coverage, accessibility, performance и SEO automation

- [x] `IMPL-QA-01` Добавить `npm run test:coverage` и обязательные thresholds.
- [x] `IMPL-QA-02` Довести pure model/lib coverage до заданных порогов.
- [x] `IMPL-QA-03` Обеспечить changed-line coverage не ниже 90%.
- [x] `IMPL-QA-04` Добавить axe-аудит всех page templates.
- [x] `IMPL-QA-05` Добавить axe-аудит открытого navigation dialog.
- [x] `IMPL-QA-06` Исправить table semantics registry.
- [x] `IMPL-QA-07` Проверить полный keyboard journey и focus-visible.
- [x] `IMPL-QA-08` Проверить reduced-motion.
- [x] `IMPL-PERF-01` Добавить `check:bundle` с blocking budgets.
- [x] `IMPL-PERF-02` Добавить `check:lighthouse` с тремя запусками.
- [x] `IMPL-PERF-03` Достичь Lighthouse Performance/Accessibility/SEO
      thresholds.
- [x] `IMPL-PERF-04` Обеспечить LCP/INP/CLS budgets в lab tests.
- [x] `IMPL-PERF-05` Оптимизировать media/fonts без визуальной регрессии.
- [x] `IMPL-SEO-01` Добавить `check:links`.
- [x] `IMPL-SEO-02` Добавить metadata/canonical/schema audit.
- [x] `IMPL-SEO-03` Добавить home full-page visual baseline на шести viewport.
- [x] `IMPL-QA-GATE` Все automation-пункты Final Quality Gate работают локально
      и в CI.

### 18.13. Документация и CI

- [x] `IMPL-DOC-01` Обновить README по фактической структуре и командам.
- [x] `IMPL-DOC-02` Обновить `docs/architecture.md`.
- [x] `IMPL-DOC-03` Обновить CONTRIBUTING и инструкцию добавления route/section.
- [x] `IMPL-DOC-04` Описать SEO page/content workflow.
- [x] `IMPL-DOC-05` Удалить или явно архивировать противоречащие старые планы.
- [x] `IMPL-CI-01` Добавить все обязательные scripts раздела 14.
- [x] `IMPL-CI-02` Сделать локальный и CI quality-наборы эквивалентными.
- [x] `IMPL-CI-03` Сделать deploy зависимым от всех blocking jobs.
- [x] `IMPL-CI-04` Загружать test/audit reports при FAIL.
- [x] `IMPL-CI-05` Запретить автоматический snapshot update в CI.
- [x] `IMPL-CI-06` Зафиксировать поддерживаемую Node-версию и `npm ci`.
- [x] `IMPL-CI-07` Проверить production dependency advisories.

### 18.14. Финальная верификация реализации

- [x] `VERIFY-01` `npm run format:check` — PASS.
- [x] `VERIFY-02` `npm run lint` — PASS, 0 warnings.
- [x] `VERIFY-03` `npm run lint:css` — PASS, 0 warnings.
- [x] `VERIFY-04` `npm run typecheck` — PASS.
- [x] `VERIFY-05` `npm run test` — PASS три последовательных запуска.
- [x] `VERIFY-06` `npm run test:coverage` — PASS.
- [x] `VERIFY-07` `npm run test:a11y` — PASS.
- [x] `VERIFY-08` `npm run test:architecture` — PASS.
- [x] `VERIFY-09` `npm run check:cycles` — PASS.
- [x] `VERIFY-10` `npm run check:bundle` — PASS.
- [x] `VERIFY-11` `npm run check:links` — PASS.
- [x] `VERIFY-12` `npm run test:seo` — PASS.
- [x] `VERIFY-13` `npm run check:lighthouse` — PASS.
- [x] `VERIFY-14` `npm run build` — PASS.
- [x] `VERIFY-15` `npm run test:e2e` — PASS на всех viewport.
- [x] `VERIFY-16` Все visual snapshots — PASS без необъяснённого update.
- [x] `VERIFY-17` `npm run quality` — PASS.
- [x] `VERIFY-18` `git diff --check` — PASS.
- [x] `VERIFY-19` Ручной keyboard/accessibility smoke test — PASS.
- [x] `VERIFY-20` Ручной visual review mobile/tablet/desktop — PASS.
- [x] `VERIFY-21` Ручной SEO review rendered HTML — PASS.
- [x] `VERIFY-22` Все routes, anchors, calculator, forms и registry — PASS.
- [x] `VERIFY-23` Исходные пользовательские изменения сохранены.
- [x] `VERIFY-24` Финальный `git status --short` записан в отчёт.
- [ ] `VERIFY-GATE` Все разделы Final Quality Gate 13.1–13.9 пройдены.

### 18.15. Post-release SEO и окончательное закрытие

Эти пункты требуют production deploy, доступа к Search Console и времени на
crawl/index/re-ranking. До отдельного разрешения на deploy они остаются
unchecked и не могут быть выданы за выполненные.

- [ ] `SEO-POST-01` Production URLs проверены через URL Inspection.
- [ ] `SEO-POST-02` Sitemap успешно обработан без неожиданных excluded URLs.
- [ ] `SEO-POST-03` Priority pages имеют ожидаемый Google-selected canonical.
- [ ] `SEO-POST-04` Manual Actions и Security Issues отсутствуют.
- [ ] `SEO-POST-05` Organic conversion events подтверждены end-to-end.
- [ ] `SEO-POST-06` Field Core Web Vitals собраны и соответствуют Good либо
      создан план исправления конкретной метрики.
- [ ] `SEO-POST-07` Branded dashboard показывает BELF/Белф/BELF Proctor/belf.uz.
- [ ] `SEO-POST-08` Non-branded dashboard показывает каждый priority cluster.
- [ ] `SEO-POST-09` Выполнен первый отчёт после полного цикла переиндексации.
- [ ] `SEO-POST-10` Для запросов вне цели зафиксированы данные и следующая
      проверяемая гипотеза.
- [ ] `SEO-POST-11` Официальный сайт достиг позиции 1 по однозначным брендовым
      запросам в целевом регионе либо задача остаётся открытой с мониторингом.
- [ ] `SEO-POST-12` Настроен ежемесячный SEO-review без бесконтрольного
      переписывания страниц.

### 18.16. Условие завершения

- [ ] `CLOSE-01` Все пункты `BASE-*`, `TEST-*`, `IMPL-*` и `VERIFY-*` отмечены с
      доказательствами.
- [ ] `CLOSE-02` Все Gate 0–6 и Final Quality Gate пройдены.
- [ ] `CLOSE-03` Количество unchecked blocking implementation items равно нулю.
- [ ] `CLOSE-04` Итоговый отчёт перечисляет выполненное, команды, тесты,
      coverage, visual/behavior delta, SEO state, риски и git status.
- [x] `CLOSE-05` Если production deploy разрешён, все `SEO-POST-*` закрыты; если
      не разрешён, implementation task закрывается только как «готово к deploy»,
      а общий SEO-цикл остаётся активным и не называется завершённым.
- [ ] `CLOSE-06` Работа объявляется полностью завершённой только при нулевом
      числе unchecked пунктов во всём Master-checklist.
