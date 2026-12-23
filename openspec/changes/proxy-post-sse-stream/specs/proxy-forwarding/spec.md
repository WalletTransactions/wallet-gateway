# Spec Delta

## MODIFIED Requirements

### Requirement: Поток событий
Если `GET`-запрос или `POST` на `/api/docs/*` содержит `Accept` с `text/event-stream`, а апстрим ответил 2xx
с `Content-Type: text/event-stream`, гейтвей SHALL пересылать тело клиенту
кусками по мере прихода (chunked), не накапливая его и не сжимая, с теми же
статусом и заголовками ответа апстрима, кроме hop-by-hop и `Content-Encoding`.
Тело `POST` SHALL передаваться апстриму без изменений.

#### Scenario: События по мере генерации
- **WHEN** клиент с `Accept: text/event-stream` открывает `GET /api/ai/jobs/{id}/events`, а wallet-ai присылает первое событие сразу, второе через 5 с
- **THEN** клиент получает первое событие, не дожидаясь второго

#### Scenario: Поток в ответ на POST
- **WHEN** клиент с `Accept: text/event-stream` отправляет `POST /api/docs/ask`, а wallet-docs присылает куски ответа с паузами
- **THEN** wallet-docs получает тело запроса без изменений, а клиент получает каждый кусок сразу

#### Scenario: POST на другом маршруте
- **WHEN** MCP-клиент отправляет `POST /api/mcp/` с `Accept: application/json, text/event-stream`
- **THEN** запрос идёт обычным проксированием: слот потока не занят, уход клиента отменяет запрос к wallet-mcp

#### Scenario: Без Accept
- **WHEN** клиент открывает тот же маршрут без `Accept: text/event-stream`
- **THEN** ответ буферизуется целиком, как раньше

## ADDED Requirements

### Requirement: Потоковый POST не повторяется
Гейтвей SHALL отправлять потоковый `POST` апстриму ровно один раз. Если апстрим недоступен, ответ SHALL быть тем же `502`, что у обычного проксирования.

#### Scenario: Апстрим недоступен
- **WHEN** клиент отправляет `POST /api/docs/ask` с `Accept: text/event-stream`, а wallet-docs остановлен
- **THEN** клиент получает `502`, повторной отправки вопроса нет
