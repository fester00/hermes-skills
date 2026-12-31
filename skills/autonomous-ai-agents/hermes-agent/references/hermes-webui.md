# Hermes WebUI — update and verify

The WebUI is a separate front-end checkout (`github.com/nesquena/hermes-webui`) that this box serves
with a systemd **user** unit; it is not part of `$HERMES_HOME`. The weekly `mcp-update-checker` cron
reports it as "update available" with the commit count — that report is the trigger for this procedure.

## Facts

| What | Value |
|---|---|
| Repo | `/mnt/data/natan-storage/hermes-webui`, branch `master`, origin `https://github.com/nesquena/hermes-webui` |
| Service | `hermes-webui.service` (systemd `--user`), runs `server.py` |
| Listen | `127.0.0.1:18789` — take the port from the startup log line, not from a note |
| Reverse proxy | nginx site with HTTPS on `:8443`, `proxy_pass http://127.0.0.1:18789` |
| Logs | `journalctl --user -u hermes-webui.service` |

`ss -ltnp` lists other uvicorn/python listeners on neighbouring ports (`:8787` is an unrelated app):
the first `uvicorn` you see is not necessarily the WebUI. The unit's own line
`Hermes Web UI listening on http://127.0.0.1:<port>` is the truth.

## Update

```bash
cd /mnt/data/natan-storage/hermes-webui
git status --porcelain --untracked-files=no      # must be empty, else stop and ask
git log --oneline origin/master..HEAD | wc -l    # 0 = none of the owner's work is at risk
git fetch origin master                           # counts lie until you fetch
git log --oneline HEAD..origin/master | wc -l     # how many commits will land
git pull --ff-only origin master                  # never merge, never reset --hard
systemctl --user restart hermes-webui.service
```

## Verify before saying it updated

```bash
systemctl --user is-active hermes-webui.service                                     # active
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18789/                  # 302 → login redirect
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:18789/api/health         # 401 without auth
curl -sSk -o /dev/null -w '%{http_code}\n' https://127.0.0.1:8443/                  # 302 through nginx
journalctl --user -u hermes-webui.service --since "-5 minutes" --no-pager | grep -icE 'traceback|error'
```

302 on `/` and 401 on `/api/health` are the healthy answers (auth is required); a 404 on `/` means you
are probing somebody else's port. Record the shift in the vault `tasks.md` (old → new HEAD, commits
pulled, restart, verification codes) so the next weekly report has a baseline to compare against.
