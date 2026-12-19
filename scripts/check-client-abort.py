#!/usr/bin/env python3
"""Проверка wallet-gateway#33: клиент ушёл — соединение с апстримом закрывается.

Поднимает поддельный апстрим и просит гейтвей сходить на него медленным запросом:
GET /auth/slow апстрим «считает» HOLD секунд. Клиент закрывает соединение через
CLIENT_WAIT секунд. Гейтвей должен закрыть соединение с апстримом в пределах
LIMIT секунд после ухода клиента (без исправления — только по таймауту чтения).
Заодно проверяет, что обычный запрос GET /auth/fast отвечает как раньше.

Гейтвей запускается отдельно, все *_URL — на поддельный апстрим, например:

    docker run --rm --network host -e HOST=127.0.0.1 -e PORT=18090 \
        -e AUTH_SERVICE_URL=http://127.0.0.1:18091 -e WALLET_API_URL=http://127.0.0.1:18091 \
        -e WALLET_REPORT_API_URL=http://127.0.0.1:18091 -e WALLET_AI_URL=http://127.0.0.1:18091 \
        -e WALLET_MCP_URL=http://127.0.0.1:18091 -e WALLET_WEB_URL=http://127.0.0.1:18091 \
        -e LOG_DIR=stdout wallet-gateway:IMAGE
    python3 scripts/check-client-abort.py --gateway 127.0.0.1:18090 --upstream-port 18091

Выход 0 — гейтвей отменил запрос к апстриму; 1 — нет.
"""
import argparse
import select
import socket
import sys
import threading
import time


def read_request(conn):
    data = b""
    while b"\r\n\r\n" not in data:
        chunk = conn.recv(4096)
        if not chunk:
            return None
        data += chunk
    return data.split(b"\r\n", 1)[0].decode("latin-1")


def serve(listener, hold, events):
    while True:
        conn, _ = listener.accept()
        threading.Thread(target=handle, args=(conn, hold, events), daemon=True).start()


def handle(conn, hold, events):
    line = read_request(conn)
    if line is None:
        conn.close()
        return
    path = line.split(" ")[1]
    if path == "/auth/slow":
        started = time.monotonic()
        events["slow_started"] = started
        # «Считаем» hold секунд, пока смотрим, не закрыл ли гейтвей соединение (EOF на чтение).
        while time.monotonic() - started < hold:
            readable, _, _ = select.select([conn], [], [], 0.05)
            if readable and conn.recv(1, socket.MSG_PEEK) == b"":
                events["slow_closed"] = time.monotonic()
                conn.close()
                return
        events["slow_finished"] = time.monotonic()
    body = b"ok"
    conn.sendall(b"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\nContent-Length: 2\r\nConnection: close\r\n\r\n" + body)
    conn.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gateway", default="127.0.0.1:18090")
    ap.add_argument("--upstream-port", type=int, default=18091)
    ap.add_argument("--hold", type=float, default=30.0, help="сколько «считает» апстрим, с")
    ap.add_argument("--client-wait", type=float, default=1.0, help="через сколько клиент уходит, с")
    ap.add_argument("--limit", type=float, default=3.0, help="допустимая задержка закрытия после ухода клиента, с")
    args = ap.parse_args()
    host, port = args.gateway.rsplit(":", 1)

    listener = socket.socket()
    listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    listener.bind(("127.0.0.1", args.upstream_port))
    listener.listen(16)
    events = {}
    threading.Thread(target=serve, args=(listener, args.hold, events), daemon=True).start()

    ok = True

    # 1. Обычный запрос.
    fast = socket.create_connection((host, int(port)), timeout=10)
    fast.sendall(b"GET /auth/fast HTTP/1.1\r\nHost: x\r\n\r\n")
    reply = fast.recv(4096)
    fast.close()
    fast_ok = reply.startswith(b"HTTP/1.1 200") and reply.endswith(b"ok")
    print("обычный запрос:", "200 ok" if fast_ok else "ПЛОХО " + repr(reply[:80]))
    ok = ok and fast_ok

    # 2. Медленный запрос, клиент уходит.
    slow = socket.create_connection((host, int(port)), timeout=10)
    slow.sendall(b"GET /auth/slow HTTP/1.1\r\nHost: x\r\n\r\n")
    time.sleep(args.client_wait)
    gone = time.monotonic()
    slow.close()
    deadline = gone + min(args.hold, 15.0)
    while time.monotonic() < deadline and "slow_closed" not in events and "slow_finished" not in events:
        time.sleep(0.05)
    if "slow_started" not in events:
        print("ПЛОХО: запрос не дошёл до апстрима")
        return 1
    if "slow_closed" in events:
        delay = events["slow_closed"] - gone
        print("апстрим увидел закрытие через %.2f с после ухода клиента (предел %.1f с)" % (delay, args.limit))
        ok = ok and delay <= args.limit
    else:
        print("ПЛОХО: апстрим не увидел закрытия за %.1f с" % (time.monotonic() - gone))
        ok = False
    print("РЕЗУЛЬТАТ:", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
