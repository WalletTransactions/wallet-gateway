# Proposal

## Why
wallet-docs начнёт отдавать ответ справки по мере генерации (change `docs-answer-stream` в wallet-docs). Вопрос уходит `POST /api/docs/ask`, а гейтвей пересылает кусками только ответы на `GET`: на `POST` он накопит весь поток и отдаст его в конце.

## What Changes
- Потоковое проксирование `text/event-stream` действует и для `POST` на `/api/docs/*`: с телом запроса, тем же пределом потоков и той же записью в журнал.
- `POST` на остальных маршрутах (в том числе `/api/mcp/*`), другие методы и `POST` без `Accept: text/event-stream` идут как раньше.

## Capabilities

### New Capabilities

### Modified Capabilities
- `proxy-forwarding`: требование «Поток событий» распространяется на `POST` к `/api/docs/*`.

## Impact
- `src/main.cpp` (`wants_event_stream`, `proxy_stream`), `openapi.yaml`, `README.md`.
- Выкатить раньше веба и Android. Если порядок нарушен, ответ справки придёт целиком в конце, без ошибки.
