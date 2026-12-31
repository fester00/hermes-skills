#!/usr/bin/env python3
"""Разведка LAN: живые хосты с TV-портами и mDNS-службы Cast / Android TV Remote.

Чистый stdlib для скана портов; mDNS блок включается, если в текущем venv есть `zeroconf`.

    python lan_scan.py                    # /24 от своего адреса
    python lan_scan.py 192.168.1.          # другая подсеть
    python lan_scan.py 192.168.0. --no-mdns
"""
import argparse
import socket
import time
from concurrent.futures import ThreadPoolExecutor

PORTS = {
    80: "http", 443: "https", 8008: "chromecast-http", 8009: "chromecast-cast",
    5555: "adb", 7000: "airplay", 9090: "websocket", 8080: "http-alt",
    36669: "samsung-remote", 55000: "hisense/dial", 4321: "dlna",
    1900: "upnp", 7676: "tizen", 35000: "roku", 8060: "roku-ecp",
    6466: "androidtv-remote", 6467: "androidtv-remote-pair",
}


def probe(ip, port, timeout=0.35):
    s = socket.socket()
    s.settimeout(timeout)
    try:
        s.connect((ip, port))
        return port
    except OSError:
        return None
    finally:
        s.close()


def scan_host(ip):
    hits = []
    with ThreadPoolExecutor(max_workers=16) as pool:
        futs = [pool.submit(probe, ip, p) for p in PORTS]
        for f in futs:
            r = f.result()
            if r:
                hits.append(r)
    return ip, sorted(hits)


def mdns(seconds=5.0):
    try:
        from zeroconf import ServiceBrowser, Zeroconf
    except ImportError:
        print("zeroconf нет: pip install pychromecast (или zeroconf) — mDNS пропущен")
        return
    found = []

    class L:
        def add_service(self, zc, t, n):
            info = zc.get_service_info(t, n, timeout=2000)
            if info:
                found.append((t, n, info.parsed_addresses(), info.port, info.decoded_properties))

        def remove_service(self, *a):
            pass

        def update_service(self, *a):
            pass

    zc = Zeroconf()
    ServiceBrowser(zc, ["_googlecast._tcp.local.", "_androidtvremote2._tcp.local."], L())
    time.sleep(seconds)
    for t, n, addrs, port, props in found:
        name = props.get("fn") or n.split(".")[0]
        print(f"  {t} {name} {addrs} port={port} {props}")
    zc.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prefix", nargs="?", help="первые три октета, напр. 192.168.0.")
    ap.add_argument("--no-mdns", action="store_true")
    a = ap.parse_args()
    prefix = a.prefix
    if not prefix:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
        finally:
            s.close()
        prefix = ip.rsplit(".", 1)[0] + "."

    with ThreadPoolExecutor(max_workers=64) as pool:
        results = list(pool.map(scan_host, [f"{prefix}{i}" for i in range(1, 255)]))
    alive = [(ip, h) for ip, h in results if h]
    print(f"{prefix}0/24 — хостов с открытыми портами: {len(alive)}")
    for ip, hits in alive:
        print(f"  {ip}: " + ", ".join(f"{p}({PORTS[p]})" for p in hits))
    if not a.no_mdns:
        print("\n=== mDNS ===")
        mdns()


if __name__ == "__main__":
    main()
