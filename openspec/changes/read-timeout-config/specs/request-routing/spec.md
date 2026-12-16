## MODIFIED Requirements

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
