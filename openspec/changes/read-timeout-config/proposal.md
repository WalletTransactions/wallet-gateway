## Why

[wallet-api#71](https://github.com/WalletTransactions/wallet-api/issues/71): таймаут чтения апстрима 30 с был константой. На слабом хосте (Raspberry Pi 1) тяжёлые отчёты и пачка `/sync/push` в него не укладываются и получают 502.

## What Changes

- `WALLET_READ_TIMEOUT_SEC` — общий таймаут чтения ответа (по умолчанию 30, как раньше) для всех проксируемых маршрутов, кроме `/api/docs/*`; `WALLET_REPORT_READ_TIMEOUT_SEC` — только для `/api/reports/*` (по умолчанию равен общему).
- Неверное значение (не целое положительное) — ошибка старта, как у `WALLET_DOCS_READ_TIMEOUT_SEC`.
- VERSION 1.1.0.

## Capabilities

### Modified Capabilities
- `request-routing`: требование «Таймауты апстрима».

## Impact

- `wallet-gateway`: `src/main.cpp`, `src/app_state.hpp`, README. Значения по умолчанию прежние — без настройки поведение не меняется.
