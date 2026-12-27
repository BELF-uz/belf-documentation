# Финальный чек-лист архитектурной миграции

> Этот чек-лист фиксирует завершённую миграцию 14 сентября 2026 года. Актуальный
> план следующего цикла исправлений и обязательные quality gates находятся в
> [`quality-gates-refactor-plan.md`](./quality-gates-refactor-plan.md).

Этот файл остаётся источником исторического статуса завершённой миграции. Пункт
отмечался только после проверки указанного gate; screenshots не обновлялись.

## Partners

- [x] Overview и registry находятся в собственных директориях.
- [x] `PartnersProgramSections.css` разделён по владельцам: commission, rules,
      territory, international и process.
- [x] Application form использует собственный CSS Module.
- [x] Partners footer использует собственный CSS Module.
- [x] Удалены legacy global selectors, у которых есть единственный владелец.
- [x] Registry имеет тесты данных, loading и error состояния.

## Careers

- [x] Hero и основные sections находятся в собственных директориях.
- [x] Candidate, responsibilities, training и requirements используют CSS
      Modules.
- [x] Resume section и Resume form используют собственные CSS Modules.
- [x] Careers footer использует собственный CSS Module.
- [x] Удалены legacy global selectors, у которых есть единственный владелец.

## Shared architecture

- [x] Общие assets, contacts, modules, navigation и pricing находятся в
      `shared/data`.
- [x] Alias `@` работает в Vite, TypeScript и Vitest.
- [x] Документация описывает фактическую финальную структуру.

## Финальные quality gates

- [x] `npm run quality` — PASS.
- [x] `git diff --check` — PASS.
- [x] `rg` не находит legacy composition CSS и старые пути импортов.
- [x] Все checkbox выше отмечены только после подтверждённого gate.
