---
name: yandex-services
description: Use when accessing Yandex Disk, Mail, Metrika, or Webmaster.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [yandex, disk, mail, metrika, webmaster, oauth, api, russia]
    related_skills: [himalaya, obsidian]
---

# Yandex services (Disk, Mail, Metrika, Webmaster)

## When to Use

- Uploading or downloading on Yandex Disk, reading or sending Yandex Mail, or pulling counters/traffic
  from Yandex Metrika or query data from Yandex Webmaster.
- "У тебя же есть доступ к Метрике / Вебмастеру?" — the question this skill exists to answer
  honestly: probe first, never answer from a previous session's `yes`.

## Always probe before claiming access

Credentials live in `$HERMES_HOME/.env`: `YANDEX_DISK_TOKEN` (OAuth `y0_…`), `YANDEX_MAIL_USER` and
`YANDEX_MAIL_APP_PASSWORD` (IMAP/SMTP, an app password — not the account password).

Run the probe (`python3 scripts/yandex_probe.py`) — it sends the token from `.env` as the
`Authorization: OAuth …` header to each endpoint and prints only the HTTP status and the first 200
chars of the body. Endpoints: `cloud-api.yandex.net/v1/disk/`,
`api-metrika.yandex.net/management/v1/counters`, `api.webmaster.yandex.net/v4/user/`.

The error body names the missing scope, read it literally:

| Response | Meaning |
|---|---|
| Disk 200 | token can list `disk:/`; the JSON carries `total_space` / `used_space` |
| Metrika `403 {"error_type":"access_denied"}` | no `metrika:read` on this token |
| Webmaster `403 … Required scope: ALL_SCOPES, application scopes: []` | the app has **no** Webmaster scopes at all, not merely a wrong one |

A token minted at the Disk poligon (`yandex.ru/dev/disk/poligon`) grants **Disk only** and will
never answer Metrika or Webmaster. Grep every `.env*` backup before suspecting a different token —
they normally hold the same one.

## Covering all four services with one token

Register an app at `oauth.yandex.ru/client/new` and request the scopes explicitly:

- Яндекс.Диск: `cloud_api:disk.read`, `cloud_api:disk.write`, `cloud_api:disk.info`, `cloud_api:disk.app_folder`
- Яндекс.Метрика: `metrika:read`
- Яндекс.Вебмастер: `webmaster:hostinfo`

Then take the token from `https://oauth.yandex.ru/authorize?response_type=token&client_id=<app id>`,
add it to `.env` (replacing `YANDEX_DISK_TOKEN` or as `YANDEX_OAUTH_TOKEN` — scopes are additive) and
re-run the probe. Metrika counters: `GET api-metrika.yandex.net/management/v1/counters`; Webmaster
hosts: `GET api.webmaster.yandex.net/v4/user/` then `/v4/user/{uid}/hosts/`.

## When there is no API token: the browser session is the other path

Yandex Webmaster and the Wordcraft query tool have been used here through a logged-in Chrome profile
rather than an API. It works, and it expires — so treat it as a fallback to verify, not to assume:

1. Find candidate profiles (`.chrome-profile`, `.chrome-vk-profile`, `~/.config/google-chrome`): copy
   `<profile>/Default/Cookies` to `/tmp` (chrome locks the file) and query
   `select host_key, name, expires_utc from cookies where name in ('Session_id','yandex_login','ys')`.
   The `Session_id` expiry says whether the login is still alive.
2. Confirm for real: launch
   `google-chrome --headless=new --remote-debugging-port=9222 --user-data-dir=<profile> --no-first-run --disable-gpu`
   as a tracked background process, open `https://metrika.yandex.ru/list` in the browser tool, and see
   where you land. A redirect to `passport.yandex.ru/…/auth` means logged out. Kill the headless
   process afterwards.
3. If it is logged out, offer the user the two ways back: log in once in that Chrome profile
   themselves (never type their password; `browser_vault` if they want a stored login), or mint the
   scoped OAuth token above. Recommend the token — a browser session dies silently and the next
   "ты же имеешь доступ" starts from zero.

## Disk recipes

- **Upload:** `GET /v1/disk/resources/upload?path=app:/file.zip&overwrite=true` → the JSON `href` is
  a signed upload URL; PUT the bytes there with curl's `-T` (no auth header needed on the second call).
- **Publish a public link:** `PUT /v1/disk/resources/publish?path=app:/file.zip`.
- **Read someone else's public link:** `GET /v1/disk/public/resources?public_key=<url>` — a plain
  server-side GET of `disk.yandex.ru/d/<key>` returns a captcha page, so always go through the API.

## Pitfalls

- Never echo the token; report its length and last 4 chars if you must identify it.
- An OAuth token in `.env` is not a promise of scope: the same account can hold a Disk-only token
  while the web UI plainly shows the counter. Trust the probe.
- Mail: IMAP/SMTP needs the **app password**; the OAuth token is useless there.
