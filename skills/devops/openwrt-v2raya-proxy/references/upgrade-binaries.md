# Upgrading v2rayA / xray on an aarch64 OpenWrt router

## The package feed lags

`opkg list-upgradable` shows nothing for `xray-core`/`v2raya` — the feed pins the installed build.
Compare against upstream with the GitHub API (`/releases/latest`) and install the official release
binaries by hand:

- `XTLS/Xray-core` → `Xray-linux-arm64-v8a.zip` (static Go binary; runs on OpenWrt musl aarch64)
- `v2rayA/v2rayA` → `v2raya_linux_arm64_<ver>` **and** `v2raya_core_linux_arm64_<ver>`

## The compatibility trap (costs an outage if missed)

- v2rayA (2.2.x and 2.5.x alike) writes VLESS outbounds in the legacy `settings.vnext` shape.
- xray-core >= 26 removed that shape: `The feature VLESS outbound "settings.vnext" has been removed
  and migrated to flat "settings"`. The core exits 23, v2rayA logs `failed to start v2ray-core:
  unexpected exiting`, the nft table is torn down, and the router silently falls back to direct —
  the tunnel is off while the box still looks healthy.
- v2rayA >= 2.5 expects its own core: `v2raya_core executable not found next to v2rayA or in PATH`.
  That core (`V2RAYA_CORE <ver> (based on xray-core <ver>)`) is the fork that still accepts the legacy
  config.
- Working pair: `v2rayA` + `v2raya_core` of the same release in `/usr/bin` (chmod 755). The upgraded
  `/usr/bin/xray` then goes unused — fine, and worth telling the user explicitly, because it
  contradicts "we updated xray too".

## Steps

1. Download both assets on the workstation, inspect (`file` → aarch64, statically linked), upload
   with `cat file | sshpass -e ssh root@router 'cat > /tmp/x.new && chmod +x /tmp/x.new'`, and compare
   `sha256sum` on both sides.
2. Back up binaries + `/etc/v2raya/{bolt.db|v2raya.db,config.json,v2raya.nft}` (see SKILL.md).
3. `/etc/init.d/v2raya stop` → `mv` into `/usr/bin` → `/etc/init.d/v2raya start` → wait 5–8 s (first
   start after a core change is slower).
4. Verify: `/usr/bin/v2raya --version`, `/usr/bin/v2raya_core version`, `ps w` shows both processes,
   `tail /var/log/v2raya/v2raya.log`, then both halves of the split test.
5. Storage migration is automatic: `bolt.db` → `v2raya.db` (+ `-shm`/`-wal`); servers and subscriptions
   survive.
6. **The panel account does not migrate.** `/api/version` reports `hasAccounts: false`, `/api/touch`
   answers 401 with `data.first: true`, and during that window the panel is open on `0.0.0.0:2017`
   (reachable on the WAN IP too). Re-create it at once: `POST /api/account {"username":…,"password":…}`
   — the response already carries a token, and `/api/login` works again.
7. Rollback: restore `/usr/bin/{xray,v2raya}` and `/etc/v2raya/{bolt.db,config.json}`, remove
   `/usr/bin/v2raya_core`, restart v2rayA.

## Notes

- The OpenWrt init script passes options as procd env (`V2RAYA_CONFIG`, …); the binary honours the
  prefix, so `/etc/init.d/v2raya` needs no edit. `uci show v2raya` has no `v2ray_bin`, so the core is
  found by name/PATH — that is why `v2raya_core` must live in `/usr/bin`.
- `opkg` still registers the old versions: a later package upgrade overwrites the binaries back to
  the feed build.
- A crash-looping `xray` procd instance (`/etc/init.d/xray enabled`, `/etc/rc.d/S99xray`, no
  `/etc/xray/config.json`) is unrelated to v2rayA's own core process — offer to disable it, do not
  mistake it for the proxy.
