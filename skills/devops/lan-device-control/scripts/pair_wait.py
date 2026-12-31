#!/usr/bin/env python3
"""Держит сессию PIN-пейринга Android TV Remote v2 и ждёт код из файла.

Сессия пейринга живёт только внутри одного процесса, поэтому запускать надо фоновым процессом,
пока владелец смотрит на экран ТВ, а код потом класть в файл (его диктует владелец в чате).

    python pair_wait.py --host 192.168.0.146 --code-file pair_code.txt
    echo 9C90E2 > pair_code.txt     # код с экрана ТВ: 6 буквенно-цифровых символов

Нужен пакет androidtvremote2 в отдельном venv проекта.
"""
import argparse
import asyncio
import pathlib
import sys
import time

from androidtvremote2 import AndroidTVRemote


def parse_args():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--api-port", type=int, default=6466)
    ap.add_argument("--pair-port", type=int, default=6467)
    ap.add_argument("--client-name", default="hermes-agent")
    ap.add_argument("--certs", default="certs", help="каталог для cert.pem/key.pem")
    ap.add_argument("--code-file", default="pair_code.txt")
    ap.add_argument("--window", type=int, default=300, help="сколько секунд ждать код")
    return ap.parse_args()


async def main():
    a = parse_args()
    certs = pathlib.Path(a.certs).resolve()
    certs.mkdir(parents=True, exist_ok=True)
    cert, key = certs / "cert.pem", certs / "key.pem"
    code_file = pathlib.Path(a.code_file)
    if not code_file.is_absolute():
        code_file = pathlib.Path.cwd() / code_file
    if code_file.exists():
        code_file.unlink()

    r = AndroidTVRemote(a.client_name, str(cert), str(key), a.host,
                        api_port=a.api_port, pair_port=a.pair_port)
    await r.async_generate_cert_if_missing()

    started = time.time()
    await r.async_start_pairing()
    print(f"[{time.strftime('%H:%M:%S')}] пейринг запущен — на экране ТВ код; жду его в {code_file} "
          f"до {a.window} с", flush=True)

    code = None
    while time.time() - started < a.window:
        if code_file.exists() and code_file.stat().st_mtime >= started - 1:
            # код шестизначный БУКВЕННО-ЦИФРОВОЙ (hex), напр. 9C90E2 — не фильтровать по isdigit()
            token = "".join(ch for ch in code_file.read_text().strip().replace(" ", "").upper()
                            if ch.isalnum())
            if len(token) == 6:
                code = token
                break
        await asyncio.sleep(0.7)

    if not code:
        print("код не получен за отведённое время, пейринг прерван", flush=True)
        return

    await r.async_finish_pairing(code)
    print(f"[{time.strftime('%H:%M:%S')}] привязка завершена, сертификат: {cert}", flush=True)

    await r.async_connect()
    state = {}
    r.add_is_on_updated_callback(lambda v: state.__setitem__("on", v))
    r.add_current_app_updated_callback(lambda v: state.__setitem__("app", v))
    await asyncio.sleep(2)
    print("проверка связи:", state or "нет данных", flush=True)
    r.disconnect()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:  # noqa: BLE001
        print("ошибка:", type(exc).__name__, exc, file=sys.stderr, flush=True)
        sys.exit(1)
