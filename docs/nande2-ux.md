# Knowledge Base — NANDE 2.0

## Цель и UX-аудит

Knowledge Base — редакционная библиотека NANDE для публикации, поиска и чтения
технических материалов, а не второй персональный блокнот. Ранее крупная
презентационная область, неодинаковые карточки, отсутствие поиска в избранном,
неявная видимость при создании и полные списки комментариев мешали ежедневной
работе. Содержание, права и контракт API при этом уже были стабилизированы.

## Реализовано

- **Дизайн:** общая графитовая панель NANDE и идентичный файл `static/css/nande.css`
  из [общего стандарта](design-system.md). Терракотовый акцент, спокойные поверхности,
  системный шрифт, компактные каталоги. Только текст статьи использует Georgia
  с шириной строки до 72ch. Локальный интерфейс на русском; адреса сервисов
  и названия их переключателя остаются заданными сервером.
- **Поиск:** единые поля и карточки для главной, каталога, профиля, тега и избранного.
  Видимость (`scope=all/public/mine/private`), сортировка (`sort=recent/updated/top`),
  точное число доступных результатов и сброс. Фильтры сужают уже отобранный по
  правам queryset; `q` обрабатывается прежним поиском, пагинация сохраняет параметры.
  Для анонимного пользователя недопустимые фильтры нормализуются к `all`.
- **Чтение:** автор, дата, видимость и теги в статье; рейтинг, реальные состояния
  голоса/избранного, сведения и авторские действия в боковой колонке. Комментарии
  постранично по 20, новые сначала, включая tombstones без удалённого текста.
  Сохранены POST, CSRF, редиректы и безопасный вход с возвратом к заметке.
- **Редактор:** полноценные поля заголовка и текста, отдельные тегирование,
  видимость, сохранение/отмена, явное предупреждение о публикации. Новая заметка
  HTML по умолчанию *приватна*, API и модель оставляют прежний default=True.
  Скрытая ревизия и ошибки сохранены, конфликт не уничтожает введённый текст.
  Счётчик символов — необязательный JavaScript, без сохранения приватных черновиков
  в браузерном хранилище. Все главные операции доступны без JavaScript.
- **Доступность:** skip link и основной landmark, активные ссылки, явные подписи
  полей и сообщения ошибок, видимое состояние фокуса, контрастные статусы с текстом,
  кнопки не менее 44px, перенос длинных заголовков и тегов, мобильная колонка вместо
  горизонтального скролла. Разделы не скрыты за JS-меню.
- **Дополнительная регрессия:** до изменения при переходе заметки public→private
  бывший комментатор мог открыть форму редактирования по прямому PK и менять или
  удалять комментарий. Теперь HTML-операции дополнительно проверяют исходную
  доступность заметки; права автора/сотрудника и мягкое удаление сохранены.

## Проверка

В обычный `pytest` входят проверки поисковых параметров, приватности, переходов
между страницами, безопасного дефолта HTML (отдельно проверен неизменный API),
состояний голоса/избранного, ограниченной загрузки комментариев, возврата с логина
и экранирования пользовательского текста. Регрессия private comment отдельно
запускалась на `c1dc43b`: ожидался HTTP 404, фактически получен HTTP 200.

Дополнительный браузерный smoke запускается с реальным Chromium/Playwright на
синтетической SQLite базе; снимки не содержат пользовательских данных:

```bash
python -m pip install -r requirements-dev.txt playwright
python -m playwright install chromium
KB_TEST_BROWSER=1 KB_BROWSER_SCREENSHOTS=/tmp/kb-preview pytest -q notes/test_nande2_browser.py
```

При наличии установленного совместимого браузера задайте `KB_BROWSER_EXECUTABLE`.
Проверяются 320/390/768/1440 px, native keyboard/skip, анонимный/владелец, приватность,
поиск, голос, комментарий, избранное, редактор, реальный конфликт двух вкладок и
создание/публикация без JavaScript. CI по-прежнему проверяет SQLite/PostgreSQL,
миграции, форматирование и поддержку Django; не нужен новый сервис и нет миграции.

## За пределами первого этапа

Расширенный markdown-редактор, персональные рекомендации, сложное полнотекстовое
индексирование, синхронизация учётных записей между продуктами и тёмная тема не
включены: они меняют контракты либо нарушают ограничения простого ядра. Контракт
JSON, маршруты, схема базы и действующие настройки развёртывания не изменены.

## Russian and English localization

Knowledge Base supports both complete public/owner UI languages from one codebase. The shared
NANDE top bar offers RU/EN with native CSRF-protected POST buttons. The first request uses browser
language preferences (Russian is the deployment fallback); an explicit choice is retained in the
language cookie, and ecosystem links carry only the selected language to the configured destination.
The language selector preserves the current local path and search filters without allowing foreign
redirects or replaying a stale `lang` query. Existing route names and user authentication are unchanged.

English is the source language; the Russian PO/MO catalog includes translated navigation, editorial
pages, discovery filters, pagination, authentication, form labels and validation, flash messages,
editor character display, errors, date formats and grammatical comment counts. User-authored note
content, tags and usernames are not translated. API fields, error payloads, machine endpoints and
stored values are unchanged. Custom operator admin form/list labels are localized without database
migrations; historical model metadata and admin model headings remain unchanged for compatibility.

To edit the translation, update `locale/ru/LC_MESSAGES/django.po` and compile/check it using
`python scripts/check_locales.py --compile --audit-marked`. CI checks all marked strings, placeholder
and plural consistency, and parity with the committed `.mo`. Unit and browser tests cover explicit
selection, browser negotiation, reloading, safe redirects, localized forms, no-JavaScript operation,
private-note boundaries and layouts at 320/1440 px in both languages; the original viewport and
interaction suites also remain enabled. Save an in-progress editor draft before switching languages.
