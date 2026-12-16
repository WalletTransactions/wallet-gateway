# Tasks

## 1. Код

- [x] 1.1 `AppState::read_timeout_sec`, `report_read_timeout_sec`; `find_route` подставляет общий таймаут, отчёты — свой
- [x] 1.2 Разбор `WALLET_READ_TIMEOUT_SEC` и `WALLET_REPORT_READ_TIMEOUT_SEC` (ошибка старта на неверном значении), README, VERSION 1.1.0

## 2. Проверка

- [x] 2.1 Сборка в контейнере; `abc` и `0` дают ошибку старта, корректные значения — старт
- [x] 2.2 CI PR #31 зелёный, rc v1.1.0-rc.1 на test; Pi 1: `WALLET_READ_TIMEOUT_SEC=60`, `WALLET_REPORT_READ_TIMEOUT_SEC=300`

## 3. Закрытие

- [x] 3.1 Change архивирован, требование синхронизировано в `openspec/specs/request-routing`
