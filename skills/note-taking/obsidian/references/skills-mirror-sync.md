# Skills mirror repository (hermes-skills)

The vault describes the skill library; `hermes-skills` is its machine-readable mirror. A "refresh the
skills data" request means both, in one task, one commit each.

## Repos in play

| What | Path | Remote |
|---|---|---|
| Vault | `~/obsidian-memory` | `git@github.com:fester00/obsidian-memory.git` |
| Mirror | `/mnt/data/natan-storage/hermes-skills` | `git@github.com:fester00/hermes-skills.git` |
| Source of truth | `$HERMES_HOME/skills` | — |

## 1. Sync the mirror from disk

```bash
cd /mnt/data/natan-storage/hermes-skills
rsync -a --delete \
  --exclude='.archive' --exclude='.curator_backups' --exclude='.hub' --exclude='.locks' \
  --exclude='.curator_ledger.jsonl' --exclude='.curator_state' --exclude='.curator_suppressed' \
  --exclude='.usage.json' --exclude='.usage.json.lock' --exclude='.bundled_manifest' \
  --exclude='.skills_prompt_snapshot.json' --exclude='__pycache__' \
  "$HERMES_HOME/skills/" skills/
```

Verify (output must be empty — `.archive` excluded from the source side):

```bash
comm -3 <(cd "$HERMES_HOME/skills" && find . -name SKILL.md -not -path './.archive/*' \
          | sed 's|^\./||;s|/SKILL.md||' | sort) \
        <(cd skills && find . -name SKILL.md | sed 's|^\./||;s|/SKILL.md||' | sort)
```

Pitfalls:

- Runtime dotfiles (`.hub/`, `.locks/`, `.curator_state`, `.usage.json`, …) sit inside the mirror's
  `skills/` directory but are gitignored. Before committing check
  `git diff --cached --name-only | grep -E '(^|\.)\.'` returns nothing.
- A stale mirror shows up as a two-sided diff, not just missing files: skills that left the library
  must be deleted from the mirror (`--delete`), otherwise the README counts and the tree both lie.
- Commit in follow-up slices if more edits land after the big sync; never amend a pushed commit.

## 2. Rewrite the mirror README from counted facts

README is not maintained by hand — every number and path in it must come from commands:

```bash
cd skills && for d in */; do n=$(find "$d" -name SKILL.md | wc -l); f=$(find "$d" -type f | wc -l); \
  printf '%-26s skills=%-4s files=%s\n' "${d%/}" "$n" "$f"; done
find . -type f | wc -l
find . -type d \( -name references -o -name scripts -o -name templates -o -name examples \) | wc -l
```

What the README must carry: per-category tree with counts, total skills / categories / files,
`skills_list()` count when it differs, a key-skills table where **every path exists in the mirror**,
the rsync + verification commands, and cross-links into the vault.

Pitfall: a stale README advertises categories that no longer exist (`marketing/`, `shopping/`,
`mlops/`) and key skills that were archived — regenerate the table from the directory listing rather
than editing the old rows.

## 3. Vault notes to refresh in the same pass

- `Operations/Hermes — Skills Registry.md` — see "Rebuilding the skills registry" in SKILL.md.
- `Operations/MOC — Skills.md` — category table, key skills, a "чего больше нет" section for skills
  removed from the default profile (with where they went) instead of silently dropping them.
- `Operations/Skills/Hermes Skills Repository.md` — mirror stats + real section list.
- `tasks.md` — one dated entry, plus an open item for anything only the owner can decide.
- Grep for the removed names (`for k in <names>; do grep -rl --include='*.md' "$k" . ; done`) and
  report the scale of legacy mentions instead of mass-rewriting legacy notes.
