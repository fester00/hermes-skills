# pentajunior-v2 — production instance

Site: pentajunior.ru (Next.js 16, SQLite, pm2). Everything below is the concrete instance behind the
`deploy-and-rollback` procedure — read it before running `~/deploy.sh`.

## Layout

| What | Where |
|---|---|
| Working tree = what pm2 serves | `/home/natan/pentajunior-v2` |
| Deploy script | `/home/natan/deploy.sh` |
| pm2 app / port | `pentajunior-v2` / `3000` (`ecosystem.config.js`, `next start`) |
| DB | `pentajunior.db` (SQLite, **tracked in git** — a merge can conflict on it) |
| Build | `.next` (`BUILD_ID` is the rollback handle) |
| Logs | `/home/natan/.pm2/logs/pentajunior-v2-{out,error}.log` |
| Repo | `github.com/fester00/penta-junior-v2` |

## What `deploy.sh` does

Sets up nvm/node 24 + explicit `PATH`, then in the working tree: `git pull origin master` (5 retries,
proxy stripped) → `npm install` → `npm run migrate` (`tsx scripts/migrate.ts`, idempotent, records
into a `migrations` table) → `npm run typecheck` (`tsc --noEmit`) → `npm run test` (vitest) →
`npm run build` (3 retries with proxy unset, because fonts.gstatic.com breaks TLS through the proxy)
→ `pm2 reload pentajunior-v2` or `pm2 start ecosystem.config.js` → `pm2 save`.

Notes that cost time:

- The pull merges `origin/master` into **whatever branch is checked out**, it does not deploy master.
  When the tree sits on a feature branch the deploy ships that branch.
- `next build` needs the proxy variables unset; the script does that only around the build, so a
  manual `npm run build` in a proxied shell fails on font fetching.
- `npm run migrate` must keep the `migrations` table honest: after a DB file is swapped in by hand,
  already-recorded migrations will not re-run, so a schema column the old build needs can be missing
  without any error from the migrate step.

## Branch state (check, do not trust)

The tree has at times sat on `redesign/a` while `master` carried newer content commits (prices,
validation, catalog redesign). Always run the pre-flight from the skill:

```bash
git rev-parse --abbrev-ref HEAD
git rev-list --left-right --count origin/master...HEAD
git merge-tree --write-tree HEAD origin/master
```

Merging `master` into `redesign/a` conflicted on `next.config.ts`, `src/app/page.tsx`,
`src/app/blog/*`, `src/app/not-found.tsx`, the product page and `pentajunior.db` — resolve those in a
separate, deliberate pass, never inside a deploy.

## Commits whose payload is the database

Most content changes here ship as a commit that touches `pentajunior.db` and a regenerated
`public/files/price.pdf` with no source diff at all. Two things follow.

**Before the run, prove the swap is safe.** `git pull` replaces the live database with the committed
file, so check the live DB against the blob that is already published:

```bash
git show HEAD:pentajunior.db > /tmp/db_head.db
cmp -s pentajunior.db /tmp/db_head.db && echo "safe: no runtime writes to lose" || echo "STOP: live DB drifted"
```

Identical means nothing was written on the box since the last deploy (contact-form rows, hand edits).
A difference is the user's data: ask before the pull overwrites it.

**After the run, name the rows that changed.** Extract both sides and diff the columns the commit was
about — prices live in `products.price` and `products.price_tiers`, and a page can render a tier while
`price` says something else:

```python
import sqlite3
q = 'select id,name,price,price_tiers from products'
a = {r[0]: r for r in sqlite3.connect('/tmp/db_head.db').execute(q)}
b = {r[0]: r for r in sqlite3.connect('/tmp/db_origin.db').execute(q)}
changed = [(k, a[k], b[k]) for k in b if k in a and a[k] != b[k]]
print(len(changed), changed[:10])
```

Then find the affected product URLs in the *served* `sitemap.xml` (ids are slugs such as `ks-m-aero`)
and grep the page for the new price — and repeat the curl against the public domain, since that is the
URL the user checks. State the change in the report as `old → new`, not as "deploy ok".

## Deploying master when the tree sits elsewhere

`deploy.sh` cannot move the tree onto master — the pull only merges into the current branch. The
working sequence is:

```bash
cp -p pentajunior.db pentajunior.db.premaster-$(date +%Y%m%d-%H%M%S)
cp -a .next .next.prev-$(date +%Y%m%d-%H%M%S)      # copy, not move: the live process keeps serving
git checkout master && git merge --ff-only origin/master
bash ~/deploy.sh > <ts>.log 2>&1
```

Because `pentajunior.db` is tracked, the branch switch itself replaces the live database with that
branch's copy — data changes (prices, product ids, schema columns) arrive as part of the checkout,
not as a migration. Keep a copy first, and expect migrations to report `Done` while changing nothing.

Branch-specific ids bite after the switch: master stores Юнисил as `-9220`, `redesign/a` renames it to
`unisil-9220` with 308 redirects. Whichever branch is live decides which of those URLs answers 200
and which 404s — check a detail page from the sitemap of the *deployed* build, never a remembered URL.

## Design work without touching prod

The redesign lives in a separate worktree so the live tree keeps serving master:

```bash
git worktree add /home/natan/pentajunior-redesign redesign/a
cp -a /home/natan/pentajunior-v2/node_modules /home/natan/pentajunior-redesign/
cd /home/natan/pentajunior-redesign && npm run build && npx next start -p 3001
```

Branch `design/a-merged` there is master's data merged with the redesign's presentation: the DB,
product ids, slugs and route set come from master (URLs stay identical — verify by diffing
`sitemap.xml` of `:3000` and `:3001`, 145 URLs each), while `theme-a*.css`, pages and components come
from the design branch. `git merge master` conflicts on 14 files — `pentajunior.db` and
`next.config.ts` take master's side, the JSX files take the design side, then the master-only
features (contact-form whitelist, `/silikonovaya-smazka` landing, footer link) are re-applied by hand.

## Verification one-liners

```bash
curl -s -o /tmp/h.html -w '%{http_code}\n' http://127.0.0.1:3000/
curl -s -o /tmp/p.html -w '%{http_code}\n' http://127.0.0.1:3000/price
curl -s -o /tmp/s.xml -w '%{http_code}\n' http://127.0.0.1:3000/sitemap.xml
curl -s -o /tmp/d.html -w '%{http_code}\n' "http://127.0.0.1:3000$(grep -o '/production[^<]*' /tmp/s.xml | grep 'unisil-9' | head -1)"
```

The sitemap is the cheapest source of real detail URLs — product ids and category slugs have been
renamed more than once, so never guess a detail path.
