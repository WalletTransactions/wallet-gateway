# Tasks

## 1. Поток в ответ на POST

- [x] 1.1 `wants_event_stream` принимает `GET` и `POST` маршрута со `stream_post`, `proxy_stream` передаёт метод, тело и `Content-Type`; проверка: через гейтвей с заглушкой апстрима, которая возвращает полученное тело и шлёт два события с паузой 5 с, `curl -N -X POST -H 'Accept: text/event-stream'` показывает первое событие сразу, тело дошло байт в байт
- [ ] 1.2 Регрессия `GET`: `curl -N` на `/api/ai/jobs/{id}/events` на test идёт кусками, `?wait=25` отвечает целиком
- [ ] 1.3 MCP: `tools/list` и `tools/call` через `POST /api/mcp/` с `Accept: application/json, text/event-stream` на test отвечают как раньше, статус и заголовки совпадают с ответом до правки
- [x] 1.4 Ошибки: остановленный апстрим даёт `502`, а `400`/`429` от него приходят целиком; проверка curl, в журнале апстрима один запрос
- [x] 1.5 `openapi.yaml` и `README.md` (потоки, `GATEWAY_STREAMS_MAX`) описывают `POST`; проверка: Swagger UI открывает документ без ошибок

## 2. Выкат

- [ ] 2.1 rc-тег на test, затем повтор 1.1 на `POST /api/docs/ask` после выката wallet-docs: куски приходят по мере генерации
