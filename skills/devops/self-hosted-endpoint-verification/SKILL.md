---
name: self-hosted-endpoint-verification
description: "Use when checking a self-hosted endpoint works from outside."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [devops, verification, tailscale, funnel, webhooks]
---

## When to Use

Before claiming a self-hosted service "works": an endpoint behind Tailscale Funnel or nginx, a webhook
skill answering a cloud provider (Yandex Dialogs), or a cron-monitored service that reports itself
healthy. Also when a watchdog log says the public path is down and the real question is whether that
is an outage or a blind self-probe. For the skill side of a Yandex Dialogs webhook (what the protocol
allows response-wise, voice/prompt tuning, profanity masking) see `yandex-dialogs-skill`.

# Verifying a self-hosted endpoint

Order of checks — cheap first, authoritative last. A green `/health` only proves the process is up;
the handler and the public path have to be exercised separately.

1. **Unit**: `systemctl is-active <unit>` (or `systemctl --user is-active`), then
   `journalctl -u <unit> --since "-5 minutes" | grep -ciE 'error|traceback'` — expect `active` and `0`.
2. **Ports**: `ss -ltnp | grep -E ':(<port1>|<port2>)'`, and resolve the pid to a command before
   trusting it: `ps -o cmd= -p <pid>`. Neighbouring ports belong to different services.
3. **Local health**: `curl -sS -m 5 http://127.0.0.1:<port>/health` — the JSON should name the status
   and, where the app exposes it, the model/version it is actually running on.
4. **Front door**: `tailscale funnel status` (prints `Funnel on` plus the `|-- / proxy
   http://127.0.0.1:<port>` mapping) or the nginx site (`grep proxy_pass /etc/nginx/sites-enabled/*`).
5. **Outside-in probe**: from a vantage point that is not this host (see pitfalls).
6. **End-to-end request**: replay a realistic payload through the same path the real caller uses —
   a token proxy or the public URL — and read the answer body, not just the status code.
7. **Changed a setting? Prove the live process has it.** An env-driven value (model id, allowlist
   path, timeout) is read once at start: editing the `EnvironmentFile` changes nothing until the unit
   is restarted, and the file is not evidence. After `systemctl restart <unit>` read it back out of
   the running process and the app:
   `tr '\0' '\n' < /proc/$(systemctl show -p MainPID --value <unit>)/environ | grep <VAR>` plus the
   `/health` field naming the model, then replay the end-to-end request and check the request log's
   latency (`ms=`) has not blown past the provider's timeout budget. Leave the fallback value as it was.

## Pitfalls

- **Probing your own Funnel from the same host proves nothing.** `curl` to your `*.ts.net` name from
  the box that serves it can fail with `(35) SSL_ERROR_SYSCALL` / `000` while the service is perfectly
  healthy: the request leaves and never comes back to that curl. Ground truth is the app access log —
  count the health hits before and after the probe
  (`grep -c 'GET /health' <log>`); if the counter grew, the path is alive. A watchdog that alerts on
  the `000` without the counter check pages hourly for a working service.
- **The counter check is not enough on its own.** Seen 2026-12-31: the local probe stopped reaching
  the app at all, so the counter never grew and a working service was alerted anyway. Make the
  outside-in fetcher the primary signal (it proves both the DNS/TLS path and the handler), keep the
  counter probe as a fallback, alert after **3 consecutive failures** rather than one, and run the
  external probe every ~30 minutes so a 3-minute cron does not hammer third-party services.
- **`web_extract` refuses `*.ts.net`** and any URL resolving to a private/tailnet address
  ("URL targets a private or internal network address"). For an outside GET, route through a
  third-party fetcher that echoes the body:
  `curl -sS "https://api.allorigins.win/raw?url=<urlencoded>"` or `curl -sS "https://r.jina.ai/https://host/health"`.
- **A scheduled checker's report is a lead, not evidence.** Read what the cron job actually wrote
  (`$HERMES_HOME/cron/output/<job_id>/<timestamp>.md`), then re-verify the claim yourself before
  acting (for a git-based update: `git fetch`, count `HEAD..origin/<branch>`, check the tree is clean)
  and re-check after the restart — never just repeat the report back.
- **Yandex Dialogs webhook payloads** carry `user_id` at `session.user_id` (top level of `session`),
  not `session.user.user_id`. A probe that only sets the nested one arrives as `user_id="-"` and gets
  the allowlist refusal — that is the gate working, not a broken skill. Copy the real fixture from the
  project (`tests/fixtures/dialogs_request.json`) instead of inventing the shape; the allowlist file
  holds raw ids (hashed in this install) — take the first non-comment line rather than guessing.
- **Don't judge model/tag availability by `/api/tags`.** An OpenAI-compatible gateway can serve an
  id it never lists there (cloud or pinned tags such as `model:1214-cloud`); decide with a one-shot
  completion call (`/v1/chat/completions`, `max_tokens` small) instead of declaring the model absent.
- **A skill can be archived while its service is alive.** Missing from the default skill library means
  nothing about the running system; check the process/port, not the skill dir. Full architecture notes
  live in the vault, not here.
