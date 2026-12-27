#!/usr/bin/env python3
"""Convert a JSON proxy subscription into vless:// / trojan:// links for v2rayA.

Some providers answer the subscription URL with Xray config JSON (an array of full configs with
`outbounds`) instead of a base64 link list. v2rayA imports only links, so it stores zero servers
("no server found in the subscription response").

Usage:
    python3 convert_subscription.py <url-or-file> [--names-prefix kush:]

The links are newline separated; feed them to the panel as one JSON `url` field:

    links=$(python3 convert_subscription.py "$SUB_URL")
    python3 -c 'import json,sys; print(json.dumps({"url": sys.argv[1]}))' "$links" > body.json
    curl -s -X POST http://<router>:2017/api/import \
         -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
         --data-binary @body.json
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import urllib.parse
import urllib.request

SUPPORTED = ("vless", "trojan", "vmess")


def fetch(source: str) -> str:
    if re.match(r"https?://", source):
        req = urllib.request.Request(source, headers={"User-Agent": "v2rayA/2.5"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode("utf-8", "ignore").strip()
    with open(source, encoding="utf-8", errors="ignore") as fh:
        return fh.read().strip()


def as_json(text: str):
    """Parsed JSON, or None when the body is already a link list."""
    candidate = text
    if not candidate.startswith(("[", "{")):
        try:
            candidate = base64.b64decode(
                candidate + "=" * (-len(candidate) % 4)).decode("utf-8", "ignore").strip()
        except Exception:
            return None
    try:
        return json.loads(candidate)
    except ValueError:
        return None


def outbound_link(ob: dict, prefix: str):
    proto = ob.get("protocol")
    if proto not in SUPPORTED:
        return None
    settings = ob.get("settings") or {}
    stream = ob.get("streamSettings") or {}
    node = {}
    if "vnext" in settings:            # legacy shape (xray <= 25, v2raya_core)
        node = (settings.get("vnext") or [{}])[0]
    elif "servers" in settings:       # legacy trojan shape
        node = (settings.get("servers") or [{}])[0]
    host = node.get("address") or settings.get("address")
    port = node.get("port") or settings.get("port")
    users = node.get("users") or settings.get("users") or [{}]
    user = users[0] if users else {}
    credential = user.get("id") or settings.get("password") or ""
    if not host or not port or not credential:
        return None

    network = stream.get("network") or "tcp"
    security = stream.get("security") or ""
    params = {"type": network}
    if security:
        params["security"] = security
    if proto == "vless":
        params["encryption"] = user.get("encryption") or "none"
    if user.get("flow"):
        params["flow"] = user["flow"]
    if security == "reality":
        rs = stream.get("realitySettings") or {}
        params.update({
            "sni": rs.get("serverName", ""),
            "fp": rs.get("fingerprint", ""),
            "pbk": rs.get("publicKey", ""),
            "sid": rs.get("shortId", ""),
        })
    elif security == "tls":
        ts = stream.get("tlsSettings") or {}
        if ts.get("serverName"):
            params["sni"] = ts["serverName"]
        if ts.get("fingerprint"):
            params["fp"] = ts["fingerprint"]
    if network == "ws":
        ws = stream.get("wsSettings") or {}
        params["path"] = ws.get("path") or "/"
        host_hdr = (ws.get("headers") or {}).get("Host")
        if host_hdr:
            params["host"] = host_hdr
    elif network == "grpc":
        params["serviceName"] = (stream.get("grpcSettings") or {}).get("serviceName", "")

    name = prefix + (ob.get("tag") or proto)
    query = urllib.parse.urlencode({k: v for k, v in params.items() if v != ""})
    return f"{proto}://{credential}@{host}:{port}?{query}#{urllib.parse.quote(name)}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("source", help="subscription URL or path to a saved response body")
    ap.add_argument("--names-prefix", default="", help="prefix added to each link's name")
    args = ap.parse_args()

    text = fetch(args.source)
    data = as_json(text)
    if data is None:                     # already a link list
        print(text)
        return 0

    configs = data if isinstance(data, list) else [data]
    links, seen = [], set()
    for cfg in configs:
        if not isinstance(cfg, dict):
            continue
        for ob in cfg.get("outbounds") or []:
            link = outbound_link(ob, args.names_prefix)
            if not link:
                continue
            key = link.split("#", 1)[0]
            if key in seen:
                continue
            seen.add(key)
            links.append(link)

    if not links:
        print("no vless/trojan/vmess outbounds found", file=sys.stderr)
        return 1
    print("\n".join(links))
    print(f"{len(links)} links", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
