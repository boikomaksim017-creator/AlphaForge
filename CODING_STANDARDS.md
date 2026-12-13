# AlphaForge — обязательные стандарты разработки

Действуют для всех следующих релизов и передач проекта в новый чат.

- PEP 8, четыре пробела, одна инструкция на строку. Не сжимать код ради количества строк.
- Осмысленные имена, явные импорты, именованные константы вместо магических чисел.
- Именованные обработчики вместо сложных lambda и вложенных функций; простые адаптеры допустимы.
- Разделять интерфейс, состояние и вычисления. Типизировать новые публичные интерфейсы и модели данных.
- Docstring для нетривиальных интерфейсов; комментарии объясняют причины и ограничения.
- Ruff для форматирования и проверки, pytest для регрессионных тестов. Не заявлять о запуске отсутствующих инструментов.
- Рефакторинг отдельно от изменения поведения. Сохранять форматы проектов, профилей и сессий.
- Проверять алгоритмы, локализацию, ZIP и Windows GUI; явно указывать непроверенное.
- Передавать этот файл и актуальный архив вместе с техническим паспортом в следующий чат.

## Состояние v0.32
Первый этап: развёрнуты сжатые инструкции во всех Python-модулях с проверкой эквивалентности AST; улучшены локальные имена геометрии. Полный архитектурный рефакторинг, явные импорты и типизация ещё не завершены. Ruff и PySide6 отсутствуют в окружении. Не считать весь код соответствующим стандарту.

User-facing changes must update the bundled RU/EN manuals in alphaforge/docs. Dialog-local history must remain separate from project history until confirmation. Test pure state logic independently of Qt.

## Feature integration checklist

Every new editing feature must define undo/redo transaction boundaries, project/session persistence or explicit transient behavior, RU/EN contextual tooltips and user manual updates. Add regression tests and distinguish algorithm tests from actual GUI tests. Camera and purely visual toggles should not create standalone document history entries.
