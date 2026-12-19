## Why

[wallet-gateway#33](https://github.com/WalletTransactions/wallet-gateway/issues/33), продолжение wallet-api#71: wallet-report 0.3.6+ отменяет запрос к Postgres, когда закрыто соединение с ним (прямой запрос на Pi 1: `db_query_cancelled`, 499, 3 с). Через гейтвей отмена не срабатывает: `proxy_request` блокируется на чтении ответа апстрима и не замечает, что клиент закрыл своё соединение, поэтому апстрим досчитывает отчёт до `WALLET_REPORT_READ_TIMEOUT_SEC` (на Pi 300 с).

## What Changes

- `proxy_request`: пока гейтвей ждёт апстрим, общий фоновый наблюдатель раз в 150 мс проверяет `req.is_connection_closed()` у всех ожидающих запросов; у ушедшего клиента останавливается клиент апстрима (`httplib::Client::stop()` — shutdown сокета), апстрим видит обрыв и отменяет работу.
- Один поток на весь гейтвей, а не по потоку на запрос: горячий путь не платит за создание потока.
- Повтор пула (mTLS) на свежем соединении после обрыва не отправляет запрос заново, если клиент уже ушёл.
- Клиенту некому отвечать; в журнале и метриках запрос получает статус **499**, а не 502 (уход клиента — не отказ апстрима).
- Потоки `text/event-stream` (`proxy_stream`) не затрагиваются. Новых настроек нет, VERSION 1.1.1.

## Capabilities

### Modified Capabilities
- `proxy-forwarding`: требование «Клиент ушёл — запрос к апстриму прерывается».

## Impact

- `wallet-gateway`: `src/main.cpp` (`ClientGoneWatcher`, `proxy_request`), `VERSION`, `scripts/check-client-abort.py` (проверка с поддельным апстримом).
- wallet-report, wallet-api — без изменений: они уже реагируют на закрытое соединение.
