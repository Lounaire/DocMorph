# DocMorph

DocMorph преобразует Markdown в PDF. Редактор показывает живой предпросмотр и точную разбивку PDF на страницы, поддерживает пять тем, оглавление, поля и колонтитулы. Текст и настройки хранятся в `localStorage` браузера; сервер не сохраняет документы на диск.

## Быстрый старт

Требуется Python 3.11 и системные библиотеки WeasyPrint: Pango, HarfBuzz, Fontconfig и шрифты. На macOS с Homebrew:

```bash
brew install pango libffi
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Откройте http://127.0.0.1:8000. При запуске из другой директории передайте `--app-dir /путь/к/DocMorph`. На Linux установите системные пакеты, указанные в Dockerfile. Если WeasyPrint не находит библиотеки macOS, проверьте установку Pango и следуйте [инструкциям WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#installation).

В рабочей области режим «Текст» показывает быстрый предпросмотр; «Страницы PDF» формирует тот же PDF, что и кнопка скачивания. Его можно увеличить и открыть в отдельной вкладке. Постраничный режим обновляется после паузы при вводе; это ограничивает число дорогих операций.

## Возможности и ограничения

- Markdown с таблицами, блоками кода и сносками; импорт и экспорт `.md`.
- A4/Letter, ориентация, поля, шрифт, оглавление, колонтитулы, номера страниц и пять тем.
- По умолчанию сырой HTML и внешние изображения отключены; максимальный размер Markdown — 1 000 000 байт UTF-8. Поддержка внешних изображений ослабляет защиту от SSRF и предназначена только для доверенного окружения.
- Ограничение запросов действует отдельно для каждого IP и каждого процесса приложения. За обратным прокси настройте передачу адреса клиента только от доверенного прокси; общий лимит между несколькими процессами или серверами не обеспечивается.
- PDF не содержит интерактивного редактора; аккаунты и хранение на сервере не реализованы.

## API

```bash
curl -sS http://127.0.0.1:8000/health
curl -sS -X POST http://127.0.0.1:8000/api/preview \
  -H 'Content-Type: application/json' -d '{"markdown":"# Привет"}'
curl -sS -X POST http://127.0.0.1:8000/api/convert \
  -H 'Content-Type: application/json' \
  -d '{"markdown":"# Привет", "options":{"page_size":"A4", "theme":"paper"}}' -o document.pdf
curl -sS http://127.0.0.1:8000/api/themes
```

Ошибки возвращаются в JSON: `error.code`, `error.message`, `error.request_id`, `error.details`. При превышении лимита запросов возвращаются HTTP 429 и заголовок `Retry-After`.

## Настройка

| Переменная | Значение по умолчанию | Назначение |
| --- | --- | --- |
| `DOCMORPH_MAX_MARKDOWN_BYTES` | `1000000` | Максимальный размер Markdown в байтах UTF-8 |
| `DOCMORPH_RATE_LIMIT_PREVIEW` | `120/minute` | Запросы предпросмотра на IP в минуту |
| `DOCMORPH_RATE_LIMIT_CONVERT` | `30/minute` | Запросы PDF на IP в минуту |
| `DOCMORPH_ALLOW_HTML` | `false` | Разрешить сырой HTML с очисткой |
| `DOCMORPH_ALLOW_REMOTE_IMAGES` | `false` | Разрешить загрузку изображений по HTTP(S) |

Значения окружения читаются при запуске. Для логических настроек включение задаётся `true`, `1` или `yes`.

## Docker

```bash
docker build -t docmorph .
docker run --rm -p 8000:8000 docmorph
# либо: docker compose up --build
```

Контейнер запускается от непривилегированного пользователя и проверяет `/health`. Перед публикацией наружу настройте TLS и ограничения на уровне прокси.

## Разработка и проверка

```bash
pip install -r requirements.txt -r requirements-dev.txt
ruff check .
ruff format --check .
mypy app
pytest -q
```

`app/routers` содержит HTTP-маршруты; `app/services` — Markdown, темы и PDF; `static/js` — клиент; `static/themes` и `static/print.css` — оформление документа. PDF.js и DOMPurify хранятся локально с лицензиями в `static/vendor`. CI запускает проверки из этого раздела.

При ошибках импорта WeasyPrint сначала проверьте системные библиотеки и `python -c 'import weasyprint'`. Если PDF не показывает кириллицу, установите шрифты DejaVu или Liberation и перезапустите приложение. Для защиты содержимого документов диагностические сообщения WeasyPrint не выводятся в журнал; ошибка API содержит идентификатор запроса без текста документа.
