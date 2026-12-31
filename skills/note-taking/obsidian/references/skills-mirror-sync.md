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
- Counter-bearing lines live in more places than the registry: `Operations/MOC — Skills.md` (category
  table and the profile table), `Operations/Runbooks/Master Ugwai — Operating Instructions.md`
  ("В `default` сейчас N активных навыков"), `Operations/Runbooks/Hermes — профили и синхронизация
  библиотек.md` (per-profile counts + mirror row) and the mirror `README.md` (skills / files /
  references-dirs / `skills_list()` numbers). After the curator adds or retires skills, recount from
  disk and sweep all of them in the same commit — `skills_list()` usually lags the file count.
- `tasks.md` — one dated entry, plus an open item for anything only the owner can decide.
- Grep for the removed names (`for k in <names>; do grep -rl --include='*.md' "$k" . ; done`) and
  report the scale of legacy mentions instead of mass-rewriting legacy notes.

## 4. Dead references inside the library itself

The mirror is a copy, so a stale reference inside any `SKILL.md` ships twice. After the sync, audit
the library for references to skills that no longer exist and for skill paths that do not resolve:

```bash
python3 "$HERMES_HOME/skills/note-taking/obsidian/scripts/check_skill_refs.py"   # expect 0 hits
```

- Edit the SOURCE file (`$HERMES_HOME/skills/...`), then rsync again and commit both repos — a patch
  applied only to the mirror is overwritten by the next sync.
- Verify a fix with the same script, not by eye; then commit the mirror in its own slice.

Pitfalls:

- A plain `grep` for every archived skill name is mostly noise: ordinary words and format names
  (`pdf`, `docx`, `xlsx`, `box`, `linear`, `notion`, `sketch`, `outlines`, `pixel-art`,
  `computer-use`) match hundreds of times across the Claude Code corpus. Count a hit only when it is
  written as a reference: `related_skills: [...]`, `skills/<cat>/<name>/`, `` `name` skill `` /
  `` skill `name` ``, `load|use|see `name` `.
- Relative `skills/<name>/SKILL.md` strings inside `claude-code/cc-*` describe the upstream plugin
  layout, not this library — leave them.
- An absolute `~/.hermes/skills/<name>/...` path breaks silently when the skill lives in a category:
  it must carry it (`~/.hermes/skills/productivity/maps/scripts/...`). Validate every absolute path
  reference, not only the skill names.
- Point a fixed reference at something that exists in the active set; a sibling reference file
  (`references/pr-workflow.md`) is better than naming a skill that never shipped. Mapping that
  covers the common cases: `requesting-code-review` → `cc-code-review`, `code-quality-gates` →
  `cc-code-review` / `cc-verify` / `cc-security-review`, `ocr-and-documents` / `pdf` → `cc-pdf`,
  `docx` / `xlsx` → `cc-docx` / `cc-xlsx`, `google-workspace` → `cc-google-workspace`, `sketch` /
  `excalidraw` / `concept-diagrams` → `cc-artifact-diagramming`, `five-stages` → `evo-plan-mode` +
  `evo-orchestrator`, `github-auth` → the `github` skill's `references/auth.md`.
- When no live equivalent exists, DROP the name from `related_skills` (leave `[]`) and say so in a
  body line if the mention carries meaning — a dangling name is exactly what the audit hunts.
- `related_skills` in the frontmatter drifts silently: a skill archived months ago stays listed and
  nothing fails at load time. Sweep it in the same pass as the body mentions, not as cosmetics.
- Run the checker with the previous mirror revision to catch names that really were ours:
  `check_skill_refs.py --prev-mirror <mirror> --rev <sha>` (the pre-sync commit). Without it the
  dead set is archive-only and a skill dropped from the active library is missed.
- Two things are NOT stale references: names that exist only in the ported `claude-code/` corpus
  (`excalidraw`, `blogwatcher`, `rss-feeds`, `grounded-citations`, `subagent-driven-development` —
  upstream wording quoted verbatim) and `...` placeholders inside documentation paths.
