# request-routing Specification

## Purpose

Куда гейтвей отправляет запрос: таблица префиксов пути и её порядок, адреса
апстримов из окружения, фолбэк на статику SPA, поддерживаемые методы, собственные
пути гейтвея и ответ при недоступном апстриме.

## Requirements

### Requirement: Маршруты API
Пути специализированных сервисов SHALL уходить в свои апстримы и проходить
JWT-гейт с указанным адресатом `aud`:

| Префикс | Апстрим | aud |
| --- | --- | --- |
| `/api/reports/` | wallet-report (`WALLET_REPORT_API_URL`) | `wallet-report` |
| `/api/ai/` | wallet-ai (`WALLET_AI_URL`) | `wallet-ai` |
| `/api/docs/` | wallet-docs (`WALLET_DOCS_URL`, необязательный) | `wallet-docs` |

#### Scenario: Отчёты раньше общего /api/
- **WHEN** приходит `GET /api/reports/accounts`
- **THEN** запрос уходит в wallet-report, а не в wallet-api

#### Scenario: ИИ раньше общего /api/
- **WHEN** приходит `DELETE /api/ai/jobs/{id}`
- **THEN** запрос уходит в wallet-ai

#### Scenario: Документация раньше общего /api/
- **WHEN** приходит `POST /api/docs/ask` с токеном, где `aud` содержит `wallet-docs`, и `WALLET_DOCS_URL` задан
- **THEN** запрос уходит в wallet-docs на тот же путь, а не в wallet-api

### Requirement: Маршруты MCP, общего API и синхронизации
Остальные пути API SHALL уходить в такие апстримы. `/api/mcp/` проходит без
JWT-гейта, остальные — с указанным `aud`:

| Префикс | Апстрим | aud |
| --- | --- | --- |
| `/api/mcp/` | wallet-mcp (`WALLET_MCP_URL`) | — (без гейта, см. `edge-jwt-gate`) |
| `/api/` (прочее) | wallet-api (`WALLET_API_URL`) | `wallet-api` |
| `/sync/` | wallet-api (`WALLET_API_URL`) | `wallet-api` |

#### Scenario: MCP раньше общего /api/
- **WHEN** приходит `POST /api/mcp/` с заголовком `Authorization: Bearer wmcp_…`
- **THEN** запрос уходит в wallet-mcp на тот же путь `/api/mcp/` с тем же заголовком, а не в wallet-api

#### Scenario: Синхронизация
- **WHEN** приходит `POST /sync/push`
- **THEN** запрос уходит в wallet-api

### Requirement: Путь без изменений
Путь, query и тело SHALL уходить апстриму без изменений. Контракты путей — в
`openapi.yaml` соответствующего апстрима.

#### Scenario: Query сохраняется
- **WHEN** приходит `GET /api/reports/accounts?from=2026-01-01`
- **THEN** wallet-report получает тот же путь и тот же query

### Requirement: Маршруты входа и статики
Пути `/auth/` и `/admin/` SHALL уходить в google-auth (`AUTH_SERVICE_URL`), а
любой другой путь — в wallet-web (`WALLET_WEB_URL`); JWT гейтвей на них не
проверяет.

#### Scenario: Вход и админка
- **WHEN** приходит `GET /auth/me` или `GET /admin/users`
- **THEN** запрос уходит в google-auth без проверки токена гейтвеем

#### Scenario: Путь без префикса
- **WHEN** приходит `GET /join/<token>` или `GET /`
- **THEN** запрос уходит в wallet-web

### Requirement: Порядок и сравнение префиксов
Гейтвей SHALL сравнивать префиксы с путём запроса (`req.path`, без query) в
порядке `/api/reports/`, `/api/ai/`, `/api/docs/`, `/api/mcp/`, `/api/`, `/sync/`,
`/auth/`, `/admin/`; первый совпавший побеждает. Префикс сравнивается вместе с
завершающим `/`.

#### Scenario: Префикс без завершающего слеша
- **WHEN** приходит `GET /api`
- **THEN** запрос уходит в wallet-web как обычный путь SPA, JWT не проверяется

#### Scenario: MCP без завершающего слеша
- **WHEN** приходит `POST /api/mcp` (без `/` в конце) с `Authorization: Bearer wmcp_…`
- **THEN** путь совпадает только с общим `/api/`, запрос проходит JWT-гейт с адресатом `wallet-api` и получает `401` гейтвея; в wallet-mcp он не уходит

#### Scenario: Документация без завершающего слеша
- **WHEN** приходит `GET /api/docs` (без `/` в конце)
- **THEN** путь совпадает только с общим `/api/`, запрос идёт в wallet-api, в wallet-docs не уходит

### Requirement: Собственные пути гейтвея не проксируются
Гейтвей SHALL сам отвечать на `GET /docs`, `GET /openapi.yaml`,
`GET /openapi/<name>.yaml`, `GET /healthz`, `GET /metrics`, `GET /version`,
`GET /api/versions` и `GET /vendor/swagger-ui/*`, не передавая их апстримам.
Другие методы на этих путях проксируются по общей таблице: на `/api/versions` —
в wallet-api, на остальных — в wallet-web.

#### Scenario: Своя спека вместо спеки веба
- **WHEN** приходит `GET /openapi.yaml`
- **THEN** гейтвей отдаёт свой `openapi.yaml`; спека wallet-web через гейтвей по этому пути недоступна

#### Scenario: Не-GET на служебный путь
- **WHEN** приходит `POST /healthz`
- **THEN** запрос уходит в wallet-web, клиент получает ответ nginx (`405`)

#### Scenario: Сводка версий не уходит в wallet-api
- **WHEN** приходит `GET /api/versions`
- **THEN** отвечает сам гейтвей (см. capability `service-versions`), в wallet-api запрос не передаётся

### Requirement: Поддерживаемые методы
Гейтвей SHALL проксировать методы `GET`, `HEAD`, `POST`, `PUT`, `PATCH`, `DELETE`
и `OPTIONS` на любом пути. Остальные методы гейтвей не проксирует, их отклоняет
cpp-httplib.

#### Scenario: HEAD
- **WHEN** приходит `HEAD /`
- **THEN** ответ — заголовки ответа wallet-web на `GET /` без тела

#### Scenario: Неподдерживаемый метод
- **WHEN** приходит `TRACE /`
- **THEN** ответ — `400`, апстрим не вызывается

### Requirement: Адреса апстримов из окружения
Гейтвей SHALL при старте читать `.env` из рабочей директории (переменные окружения
процесса имеют приоритет) и требовать `AUTH_SERVICE_URL`, `WALLET_API_URL`,
`WALLET_REPORT_API_URL`, `WALLET_AI_URL`, `WALLET_MCP_URL` и `WALLET_WEB_URL`.
Завершающие `/` в адресах отбрасываются. Если любая из них пуста, гейтвей пишет в
журнал `<KEY> must be set — <подсказка> (см. README.md)` и завершается с кодом `1`.
`WALLET_DOCS_URL` необязателен: пустой или отсутствующий, он не мешает старту.

#### Scenario: Нет адреса wallet-ai
- **WHEN** гейтвей запускается без `WALLET_AI_URL`
- **THEN** в журнале `WALLET_AI_URL must be set — адрес wallet-ai, например http://127.0.0.1:8087 (см. README.md)`, процесс завершается с кодом 1

#### Scenario: Нет адреса wallet-mcp
- **WHEN** гейтвей запускается без `WALLET_MCP_URL`
- **THEN** в журнале `WALLET_MCP_URL must be set — адрес wallet-mcp, например http://127.0.0.1:8088 (см. README.md)`, процесс завершается с кодом 1

#### Scenario: Нет адреса wallet-docs
- **WHEN** гейтвей запускается без `WALLET_DOCS_URL`
- **THEN** гейтвей стартует, остальные маршруты работают, а в журнале нет ошибки про `WALLET_DOCS_URL`

### Requirement: Недоступный апстрим
Если соединиться с апстримом или получить ответ не удалось, клиент SHALL получать
`502` с телом `gateway: сервис недоступен` (`text/plain; charset=utf-8`), а в
журнал SHALL писаться ошибка `upstream <адрес> недоступен (<причина>) для
<МЕТОД> <путь>`.

#### Scenario: Апстрим остановлен
- **WHEN** wallet-report остановлен, а приходит запрос с действительным токеном на `GET /api/reports/accounts`
- **THEN** ответ — `502` с телом `gateway: сервис недоступен`

### Requirement: Таймауты апстрима
Гейтвей SHALL ждать соединения с апстримом до 10 с, а ответа — до `WALLET_READ_TIMEOUT_SEC` секунд (по умолчанию 30). Для `/api/reports/*` предел SHALL задаваться `WALLET_REPORT_READ_TIMEOUT_SEC` (по умолчанию равен общему), для wallet-docs (`/api/docs/*`) — `WALLET_DOCS_READ_TIMEOUT_SEC` (по умолчанию 130). Неверное значение любой из этих переменных (не целое положительное число) SHALL останавливать старт с ошибкой в журнале и кодом `1`.

#### Scenario: Long-poll в пределах таймаута
- **WHEN** приходит `GET /api/ai/jobs/{id}?wait=25`, и wallet-ai отвечает через 25 с
- **THEN** ответ апстрима доходит до клиента, `502` нет

#### Scenario: Долгий ответ справочника
- **WHEN** приходит `POST /api/docs/ask` с действительным токеном, и wallet-docs отвечает через 40 с
- **THEN** ответ wallet-docs доходит до клиента, `502` нет

#### Scenario: Общий таймаут по умолчанию
- **WHEN** `WALLET_READ_TIMEOUT_SEC` не задан и wallet-ai не отвечает на `GET /api/ai/status` 40 с
- **THEN** через 30 с клиент получает `502` с телом `gateway: сервис недоступен`

#### Scenario: Увеличенный общий таймаут
- **WHEN** `WALLET_READ_TIMEOUT_SEC=120` и wallet-api отвечает на `POST /sync/push` через 50 с
- **THEN** ответ апстрима доходит до клиента, `502` нет

#### Scenario: Отдельный таймаут отчётов
- **WHEN** `WALLET_REPORT_READ_TIMEOUT_SEC=300`, общий не задан, и wallet-report отвечает на `GET /api/reports/expense` через 70 с
- **THEN** ответ доходит до клиента; а wallet-api, не ответивший на `GET /api/accounts` за 40 с, даёт `502` через 30 с

#### Scenario: Неверный таймаут
- **WHEN** `WALLET_READ_TIMEOUT_SEC=abc` или `WALLET_REPORT_READ_TIMEOUT_SEC=0`
- **THEN** старт останавливается с ошибкой в журнале и кодом `1`

### Requirement: Документация не подключена
Если `WALLET_DOCS_URL` не задан, гейтвей SHALL отвечать на любой запрос с префиксом
`/api/docs/` статусом `404` и телом `gateway: docs не подключён` (`text/plain;
charset=utf-8`), не проверяя токен и не обращаясь к апстримам. Если задан, а сервис
недоступен, действует «Недоступный апстрим» (`502`).

#### Scenario: Анонимный запрос без docs
- **WHEN** `WALLET_DOCS_URL` не задан и приходит `GET /api/docs/status` без токена
- **THEN** ответ `404` с телом `gateway: docs не подключён`, а не `401`

#### Scenario: Сервис остановлен
- **WHEN** `WALLET_DOCS_URL` задан, wallet-docs остановлен и приходит `GET /api/docs/status` с действительным токеном
- **THEN** ответ `502` с телом `gateway: сервис недоступен`
