---
name: deploy-and-rollback
description: Use when deploying a live site or rolling it back.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [deploy, rollback, pm2, nextjs, git-divergence, production]
    related_skills: [cc-verify, systematic-debugging]
---

# Deploying a live site and rolling it back

## When to Use

Any request to "run deploy.sh", ship changes to a production site, redeploy after edits, or return
production to its previous state. Also load it before touching a box where a script does
pull → install → migrate → test → build → reload, because every step of that chain is hard to undo
and the script is written to keep going when one of them fails.

When the thing being shipped is a **redesign** rather than a set of code changes, load
`live-site-redesign` too: it covers splitting a design branch from main's data, the URL-parity gate
and the browser sweeps, and hands back here only for the deploy itself.

## Procedure

1. **Read the deploy script first, and narrate its destructive steps back to the user.** Which
   branch it pulls, whether it runs DB migrations, what it reloads, on which port and app name.
   A deploy script is production: naming its steps is the difference between "deploy" and "merge
   whatever happens to be checked out".

2. **Fetch, then pre-flight the repo — the remote-tracking ref is stale until you do.** One command,
   five answers:

   ```bash
   git -c http.proxy= -c https.proxy= fetch -q origin master   # without this the counts below lie
   git rev-parse --abbrev-ref HEAD
   git status --porcelain --untracked-files=no        # tracked edits that a pull would disturb
   git rev-list --left-right --count origin/master...HEAD   # e.g. "12  5" = 12 behind, 5 ahead
   git log --oneline -3
   ```

   `origin/master` only advances when something fetches it, so a tree can report `0  0` and gain
   `1  0` the moment you fetch. A pre-flight that skips the fetch tells the user "nothing to deploy"
   about a commit they pushed from another machine, a second clone or the web UI — and then the
   script's own pull installs it anyway, so the run contradicts your report. Fetch first, then
   `git log --oneline --stat HEAD..origin/master` to name what is about to land.

   A tree that sits on a feature branch while the script pulls `master` does not fast-forward: it
   **merges**, which changes what the site serves. Say this out loud before running.

3. **Dry-run the merge without touching the worktree.**

   ```bash
   git merge-tree --write-tree HEAD origin/master   # exit 1 + "<mode> <sha> <stage>  <path>" lines = conflicts
   ```

   Read-only, no index or worktree change, so it is safe on production. Report the conflicted
   paths before deploying — a tracked SQLite/asset file appearing in that list means a *data*
   conflict, not a code one.

4. **Snapshot what a rollback will need, before running anything.**

   ```bash
   cp -p <app.db> <app.db>.predeploy-$(date +%Y%m%d-%H%M%S)
   cat .next/BUILD_ID ; git rev-parse HEAD          # what is live now
   ```

   Migrations run *before* the test/build gates, so the database can change even on a run that
   aborts. The DB copy costs a second and is the only way back.

5. **Run the project's script, logging to a file.** `bash deploy.sh > <ts>.log 2>&1; echo exit=$?`.
   Never `/dev/null`. Then read the tail: the exit code alone is not proof and the script's retry
   loops can hide a failed step.

6. **Verify against the running site, never against the log.** Deploy logs report what the builder
   did; only HTTP reports what is served:

   ```bash
   ss -ltnp | grep ':<port>'                                    # fresh listener pid
   cat .next/BUILD_ID                                           # changed?
   curl -s -o /tmp/h.html -w '%{http_code} %{size_download}\n' http://127.0.0.1:<port>/
   curl -sL -o /tmp/r.html -w '%{http_code} redirects=%{num_redirects}\n' <old-url-with-redirect>
   ```

   Test `/`, a listing page, a **detail page** and the sitemap. Detail routes are where stale builds
   and drifted data break; they can 500 while every static route says 200.

   When the incoming commit's payload is **data** — a tracked SQLite file, a regenerated PDF — a page
   that returns 200 proves nothing about the change. Diff the two revisions and then look for the new
   value in the served HTML:

   ```bash
   git show HEAD:<db>          > /tmp/db_old.db    # what was live
   git show origin/master:<db> > /tmp/db_new.db    # what the pull just installed
   cmp -s <db> /tmp/db_old.db                      # identical ⇒ the swap lost no runtime writes
   ```

   Read the copies with `python3 -c "import sqlite3; …"` (works where the `sqlite3` CLI is not
   installed) and compare only the columns the commit was about — a whole-table dump diff across an
   autoincrement table is noise. Report the rows that changed and the URL where the new value is
   visible, not just the status code.

   A regenerated **PDF** is the same test with text, and `pdftotext` is usually absent — read both
   revisions with the Hermes venv, which ships `pypdf`:

   ```bash
   /path/to/hermes-agent/venv/bin/python -c "from pypdf import PdfReader; print(''.join((p.extract_text() or '') for p in PdfReader('/tmp/new.pdf').pages))"
   ```

   Diff only the extracted lines that contain a digit, so the answer is "this price row moved", not a
   wall of layout noise.

7. **Roll back by swapping build directories, not by rebuilding.**

   ```bash
   mv .next .next.deploy-$(date +%Y%m%d-%H%M)     # keep the new one, never delete
   mv .next.stale-<ts> .next                     # the pre-deploy build moved aside earlier
   bash reload.sh                                # pm2 reload <app> --update-env && pm2 save
   ```

   Then re-verify exactly as in step 6. git and the database usually need no rollback — prove it
   with `cmp -s <app.db>.predeploy-<ts> <app.db>`; a migration that printed `Done` twice often
   changed not a single byte.

## Pitfalls

- **A stale build artifact fails the typecheck gate, not the code.** Next.js `tsc --noEmit` reads
  `.next/types/validator.ts`, which still lists pages from the previous build; a route deleted since
  then yields `Cannot find module '../../src/app/<page>/page.js'`. Move `.next` aside — never
  `rm -rf` it, it is the only copy of the last working build — and re-run rather than hunting a bug
  in the source.
- **Deploy scripts swallow failures.** `git pull … && break` inside a `for` retry loop does not
  abort under `set -e`: after the last attempt the script marches into install/migrate/typecheck on
  a half-updated tree. Whether the tree ends up mid-merge is up to git — with no `pull.rebase`
  configured and divergent branches it refuses with `fatal: Need to specify how to reconcile
  divergent branches` and leaves the repo clean; check for `.git/MERGE_HEAD` before promising
  either outcome.
- **A reloaded process can expose a build+DB pair that never matched.** Old compiled code queries a
  column or id the DB no longer has (`SqliteError: no such column: visible`), and the error surfaces
  only now because the restart dropped the warm cache. Establish the truth with
  `PRAGMA table_info(<table>)` on the live DB and `git show HEAD:<db>` before blaming the deploy —
  the mismatch usually predates it.
- **Rollback restores the previous *state*, not a healthy site.** If the pre-deploy build 500s on
  some routes, say which ones, say why, and offer to put the newer build back. Reporting "rollback
  done" while the site is degraded is the worst outcome of this skill.
- **`pm2` inside a one-shot terminal command trips the harness lifecycle guard** ("`/dev/null` is not
  a regular file"): put `pm2 reload … && pm2 save` in a small `.sh` file and run that. Same for a
  stray `2>/dev/null` inside an otherwise innocent command.
- **When the target is a branch the tree is not on, switch branches instead of merging.** `git checkout <target> && git merge --ff-only origin/<target>` puts the deploy target under the script; the pull then reports "already up to date" and the build ships that branch. Say first that the feature branch's own commits stop being live — and that a DB tracked in git is replaced by the target branch's copy as the switch lands.
- **Snapshot the live build with `cp -a`, not `mv`, before a build replaces it.** Renaming `.next`
  out from under the running server breaks its lazy chunk loads for the whole build window; copy it
  aside, let `next build` overwrite in place, and swap directories only when you actually roll back.
- **Never discard the user's work to make a pull fast-forward.** No `git checkout .`, `reset --hard`,
  `stash` or branch switch on a dirty production tree without asking; offer the three real options —
  deploy the checked-out branch as-is, merge the target in, or switch to the target.
- **Ask before the first run when the facts conflict** (branch ≠ target, merge already conflicted,
  uncommitted work at risk), and take the literal instruction if the user still says "run it as-is".
  Literal is legitimate; silent is not.
- **A commit message is not evidence of what shipped.** A message can name two products while the
  payload changes one — the second file was simply regenerated with the old value — so enumerate the
  rows/files the commit actually changed and tell the user which named change did not land. Where the
  same fact lives in both a tracked DB and a regenerated document, diff the two against each other:
  a document that disagrees with the site is a pre-existing inconsistency the deploy just published
  again, and saying "deployed" without flagging it reads as an endorsement.

## Report

Branch + commit + build id that went live, the routes and codes actually fetched, everything the run
changed besides the site (migrations, `node_modules`, backups, log paths), and the exact command
that undoes it. One short paragraph, no replay of iterations.

## Support files

- `references/pentajunior-v2.md` — the concrete production instance on this box: paths, app name,
  port, DB file, what its deploy script does, and the known branch divergence.
