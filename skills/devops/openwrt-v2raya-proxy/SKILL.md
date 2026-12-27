---
name: openwrt-v2raya-proxy
description: "Use when administering v2rayA/xray proxy on OpenWrt."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [openwrt, router, v2raya, xray, vless, proxy, subscription]
---

# v2rayA / xray proxy on an OpenWrt router

Administering a router that runs v2rayA (panel on `:2017`) plus a core (`xray` or `v2raya_core`):
checking versions, refreshing the server list from a subscription, and proving the traffic split is
what the user asked for (domestic direct, blocked-through-tunnel).

## When to Use

- The user asks to check, update, or refresh proxy servers on their OpenWrt router (v2rayA panel,
  v2ray/xray/v2raya_core), or asks whether xray/v2ray needs an update there.
- You must prove that traffic to your own country goes out directly while blocked services go
  through the tunnel (geoip-based split), or explain why a specific site ignores that split.
- A subscription row exists in the panel but the server list is empty.

## Access

- SSH is password auth: `export SSHPASS='…'` then `sshpass -e ssh -o StrictHostKeyChecking=no root@<router>`.
  Never put the password in argv, a log line, or a repo file.
- The v2rayA panel has its own account. Users often reuse the router password for it — try the router
  credentials once; if a second attempt fails, ask instead of guessing.
- The browser tool refuses private/LAN URLs (`security.allow_private_urls: false` is the default), so
  drive the panel over its REST API with `curl` from the terminal, not through the browser.

## Inspect before touching anything (read-only)

```sh
cat /etc/openwrt_release; uname -a                     # board, arch, release
opkg list-installed | grep -Ei 'v2ray|xray'           # what is actually installed
opkg list-upgradable | grep -Ei 'xray|v2ray'           # empty = the feed pins the current build
ls -la /etc/v2raya/                                   # bolt.db|v2raya.db, config.json, v2raya.nft
ps w | grep -E 'v2raya|xray' | grep -v grep
netstat -ltnp | grep -E '2017|20170|20171'
ifstatus wan | grep -A2 ipv4-address                  # real WAN IP, needed for the split test
```

Ports: `2017` = panel; `20170` socks and `20171` http = **everything through the proxy, geo rules
bypassed**; the `transparent_ipv4` inbound is the LAN interception that applies the rules.

## v2rayA REST API (2.2.x and 2.5.x)

Token from `POST /api/login {"username":…,"password":…}` → `data.token`, sent as
`Authorization: Bearer <token>` (it is **not** a cookie).

| Purpose | Call |
|---|---|
| State: `running`, `servers[]`, `subscriptions[]`, `connectedServer` | `GET /api/touch` |
| Add servers from links (newline-separated) | `POST /api/import {"url": "vless://…\nvless://…"}` |
| Delete servers/subscriptions | `DELETE /api/touch {"touches":[{"id":N,"_type":"server"}]}` |
| Connect a server | `POST /api/connection {"id":N,"_type":"server","sub":0,"outbound":"proxy"}` |
| Refresh one subscription | `PUT /api/subscription {"id":N,"_type":"subscription"}` |
| Rename / update a server | `POST /api/import {"url":"vless://…#New Name","kind":"server","which":{"id":N,"_type":"server","sub":0}}` |
| Version / account state | `GET /api/version` (`hasAccounts`, `variant`, `coreVersion`) |
| Create panel account (first run) | `POST /api/account {"username":…,"password":…}` |

`/api/touch` answering `401` with `data.first: true` means no account exists yet — create one before
anything else; the panel is open on `0.0.0.0:2017` until you do.

## Subscriptions that v2rayA cannot read

v2rayA parses link lists (base64 `vmess://`/`vless://`/`trojan://`…). Some providers answer the
subscription URL with **Xray config JSON** (an array of full configs with `outbounds`), whatever the
User-Agent. Symptom: the subscription row exists, `servers: []`, and the log says
`no server found in the subscription response`.

Fix: pull the JSON, convert each `outbounds[]` entry of protocol `vless`/`vmess`/`trojan` into a
`…#name` link (keep `realitySettings` → `pbk`, `sid`, `sni`, `fp` and `users[0].flow`), then
`POST /api/import`. `scripts/convert_subscription.py <url|file>` prints exactly those links.

To replace an existing list: import the fresh links first, connect a working one, and only then
`DELETE /api/touch` the old ids in one call — so the tunnel never stops while the set is swapped.

## Verify the split the user actually cares about

v2rayA generates `geoip:private` + `geoip:ru` + local subnets + DNS → `direct`, everything else →
`proxy`, with `domainStrategy: IPOnDemand` (check `/etc/v2raya/config.json` → `routing.rules`).

- **Direct path** (LAN or from the router, i.e. through `transparent_ipv4`):
  `curl -sL https://yandex.ru/internet | grep -oE '\b([0-9]{1,3}\.){3}[0-9]{1,3}\b'` must print the real
  WAN IP from `ifstatus wan`.
- **Tunnel path**: `curl -s -x http://127.0.0.1:20171 http://ip-api.com/json/?fields=query,country`
  must print the exit node's IP/country, different from the WAN IP.
- **Per-connection proof** is in `/var/log/v2raya/v2raya.log`:
  `accepted tcp:<ip>:443 [transparent_ipv4 -> direct]` vs `[transparent_ipv4 -> proxy]`.
- **Native-NAT proof** (the packet never reaches the core): sample
  `netstat -tnp | grep v2raya_core | grep -c '<site-ip>'` while requesting the site — it must stay 0 —
  and `/proc/net/nf_conntrack` must show the LAN client talking straight to the site with the WAN
  address on the reply side: `cat /proc/net/nf_conntrack | grep '<site-ip>'` → `dst=<wan-ip>`.
  A tunneled request instead shows the core holding a socket to the exit node.
- Pitfall: testing Russian sites through `-x http://127.0.0.1:20171` makes them look broken — that
  port skips the geo rules and sends them out through the tunnel. Judge "domestic direct" from the
  transparent path only.
- A RU site failing on **both** paths — TCP connect fine, then `self-signed certificate in
  certificate chain` or a hang after `Client Hello` — is ISP DPI on the direct line, not a router or
  routing fault. Say so; do not rewrite rules for it.

## Human-readable server names

A converted JSON subscription imports with dead names like `kush:proxy` (the outbound `tag`). The
real labels live in each config's **`remarks`** field — the same names the provider's phone app
shows. `POST /api/import` with `which` updates an existing server in place (keeps its id and the
live connection), so renaming needs no delete/re-import:

- build one link per **unique** server (address+port+flow) and put the label in the URL fragment
  (`#…`); use the `remarks` of the config the outbound belongs to;
- when one address appears under several remarks (provider's “Автовыбор” points at the same nodes
  as the country entries), keep the country name and say so in the label;
- verify with `GET /api/touch` that `connectedServer` still points at the same id.

## Switching the exit node (and a node that half-works)

A node can be alive yet drop specific traffic: google/instagram answer 200 while one blocked service
returns `000` after 15–20 s. Judge by *two or three* services, not one, before blaming the router.

Switch with `POST /api/connection {"id":N,"_type":"server","sub":0,"outbound":"proxy"}`, wait ~5 s,
re-test, and confirm the exit via `curl -s https://ipwho.is/`.

Pitfall: **v2rayA 2.5.x keeps the previously connected server in the same outbound.** After the
switch `GET /api/touch` lists *both* ids in `connectedServer` and `/etc/v2raya/config.json` has two
`vnext` addresses under `proxy`, so traffic still hits the broken node at random. Disconnect the old
one explicitly (`DELETE /api/connection {"id":OLD,"_type":"server","sub":0,"outbound":"proxy"}`),
then check the generated config carries exactly one `proxy` address:
`grep -o '"address":"[^"]*"' /etc/v2raya/config.json`.

## Make domestic traffic bypass the core entirely (native NAT)

`ip(geoip:ru)->direct` in RoutingA still sends those packets through the userspace core (tproxy →
new socket), which is noticeably slower than NAT for heavy domestic sites. The nftables table
already carries the escape hatch: `ip daddr @whitelist return` — anything in the `whitelist` set
skips interception altogether.

Fill that set from an aggregated RU CIDR list and re-fill it after every v2rayA start via
`--transparent-hook` (the OpenWrt init script forwards `v2raya.config.transparent_hook`):

```sh
# once: /usr/local/etc/v2raya-ru-whitelist.nft  (8710 lines, ~1 s to load, auto-merges to ~3.6k)
awk '{printf "add element inet v2raya whitelist { %s }\n", $0}' ru-aggregated.zone \
    > /usr/local/etc/v2raya-ru-whitelist.nft

# /usr/local/bin/v2raya-ru-whitelist.sh
#!/bin/sh
case " $* " in *post-start*) ;; *) exit 0 ;; esac
nft list table inet v2raya >/dev/null 2>&1 || exit 0
nft -f /usr/local/etc/v2raya-ru-whitelist.nft 2>/dev/null

uci set v2raya.config.transparent_hook='/usr/local/bin/v2raya-ru-whitelist.sh'
uci commit v2raya && /etc/init.d/v2raya restart
logread | grep v2raya-ru-whitelist   # "RU whitelist loaded: N entries"
```

Proof it took effect: the core log stops mentioning those IPs — request the site, then
`grep -c '<site-ip-prefix>\.' /var/log/v2raya/v2raya.log` must not grow. Tunneled sites still show
`[transparent_ipv4 -> proxy]`. Check the rule survives the restart with
`nft list set inet v2raya whitelist | grep -c '/'`.

Pitfall: a domestic site answering **429** (marketplaces also use **439**) to rapid curls is the
site rate-limiting your WAN IP — not a routing fault. The limit lingers for minutes after a burst,
so verify with one or two requests, wait it out, and judge by the core log (`-> direct`) rather
than by the status code.

## A domestic site still crawls on the LAN but is fast on mobile data

`geoip:ru` and the nft whitelist match **IPs**. Big domestic services (marketplaces, banks, portals)
serve statics and captcha from **foreign CDN addresses** (Level 3/Cogent, Cloudflare): those match
`default: proxy` and ride the tunnel, so the page hangs on Wi-Fi while other RU sites are fine —
and on mobile data (no tunnel) the same page is fast.

1. Resolve the whole host family and flag the non-RU answers — subdomains, static/CDN, captcha:
   `for d in site.ru www.site.ru site.st static.site.ru; do printf '%-20s ' $d; nslookup $d | grep Address; done`
   then check each IP's owner/geo; an address outside RU is the culprit.
2. Confirm the tunnel in the core log: `grep -E '<ip1>|<ip2>' /var/log/v2raya/v2raya.log` →
   `[transparent_ipv4 -> proxy]`, while the site's domestic IPs print `-> direct`.
3. Add **domain** rules on top of the IP rules — `GET /api/routingA`, append lines, then
   `PUT /api/routingA {"routingA": "…"}` (the core restarts in ~8 s, the panel stays logged in):
   ```
   domain(site.ru, site.st, site-cdn.com)->direct
   domain(hcaptcha.com)->direct    # captcha provider, served from Cloudflare
   ```
   `domain(...)` covers subdomains. Keep `ip(geoip:ru)->direct` too; domain rules only name what
   you already know about.
4. Re-request the host and re-grep the log: the new line must read `-> direct`.

Pitfall: the core log carries every LAN device plus background apps (Telegram, browsers), so a bare
`tail` looks like everything is tunneled. Filter your own probes with `grep "from <client-lan-ip>"`
or diff the line count around a single request.

## Safety rules

- Change nothing on the router unless the current message actually asks for it.
- Before replacing a binary, back up `/usr/bin/{xray,v2raya,v2raya_core}` and
  `/etc/v2raya/{bolt.db|v2raya.db,config.json,v2raya.nft}` to `/root/backup-<what>-<date>/` and keep the
  one-command rollback. Verify an upload with `sha256sum` on both sides before `mv` onto the target.
- `stop`ping v2rayA removes the nft table, so LAN traffic falls back to direct — internet keeps
  working, the tunnel does not. If a core fails to start, fix or roll back immediately rather than
  leaving the router in that state.

## Support files

- `references/upgrade-binaries.md` — upgrading xray/v2rayA from GitHub releases on aarch64 OpenWrt,
  the `settings.vnext` / `v2raya_core` compatibility trap, DB + account migration, rollback.
- `scripts/convert_subscription.py` — JSON-subscription → `vless://` link list.
