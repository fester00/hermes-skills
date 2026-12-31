# Stale references: inventory, owner consent, rewrite

Applies whenever something the vault documents stops existing: a skill leaves the library, a module
directory is removed, a path or a tool is renamed. The vault keeps claiming it long after, and
`[[...]]` links to deleted notes render as dead links in Obsidian.

## A refresh is not done when the indexes are rewritten

After the registry/MOC are rebuilt, inventory what the vault still asserts that is no longer true —
notes describing removed skills, cards whose `SKILL.md` path is gone, runbooks that cite procedures
that no longer ship. Report the inventory with counts, then ask the owner how to treat it
(`clarify` with 2–4 concrete options, not a yes/no). `AGENTS.md` makes deletion, archiving and mass
renames owner-consent territory, so a silent cleanup is a wrong answer, and so is leaving the stale
mass untouched without saying so.

## Dated history stays, live notes get rewritten

- Dated artifacts — audit reports, cleanup logs, plans named by date — stay as written. Where they
  cite a method that no longer ships, add one line at the citation ("навык с тех пор в архиве: <path>"),
  do not rewrite the artifact.
- Live notes — MOC, runbooks, reference cards, `tasks.md` — are rewritten to fact, in place, with no
  "UPDATE: actually…" layer: fix the sentence that now lies, and say what replaced the thing
  (`evo-plan-mode` replaced `five-stages`, `cc-code-review` replaced `requesting-code-review`).
- When the old behaviour lived in a config file, quote what the file says today (line count, section
  names) so a reader can see the note matches reality.

## Deleting a note in this vault

`mcp__obsidian__*` is unusable here (timeouts), so deletion is a filesystem move plus a git step:

```bash
cd ~/obsidian-memory
mkdir -p .trash/<folder>                       # .trash/ may not exist yet
printf '.trash/\n' >> .gitignore               # keep the trash out of the repo
git mv "<folder>/<note>.md" .trash/<folder>/   # move, keep the copy

git rm -r --cached -q .trash                   # git mv into an ignored path still stages it
git status --short                             # expect D lines, files still on disk in .trash/
```

The `git rm --cached` step is the one that gets skipped: without it the note stays tracked under
`.trash/` and "deleted" notes resurrect on every clone.

## Verify before claiming the cleanup landed

- `python3 scripts/check_wikilinks.py <touched notes…>` — must print `broken 0`. Run it over every
  note you edited, including the ones you only touched with a footnote.
- The checker strips code first: fenced and indented blocks plus inline backticks are not scanned.
  Without that it reports code as links — a book note with `sh[[ow]]`, `[[x, y]]` or `[[0, 0, 0]]`
  alone produced 129 of the 147 "broken" hits in one run, while the real count was 18 links in 14
  notes. A genuine target also has to look like a note name (letters, no `,` `'` `*` `:`).
- Re-target inbound links to a deleted card at a live note on the same subject (a runbook, a project
  card) instead of just dropping the link; a note with no inbound link becomes an orphan.
- Before calling a link target gone, search OUTSIDE the vault too — `backups/`, other profiles, old
  copies: a note removed months ago usually still exists in a dated backup. Then say where it is in
  the rewritten line (`заметки нет с <когда>, лежит в backups/<...>/`) instead of silently dropping
  the reference. Same for a link whose subject is a skill: point at the archived copy or the
  profile that still has it.
- `git ls-files -z` with `core.quotepath=false` — the plain form escapes Cyrillic paths and makes
  every link look broken.

## Skill paths and counts inside notes

A note that names a skill path or a skill count is a claim with an expiry date. After any library
change (skills archived, a profile synced, a persona reset) audit those before reporting "готово":

```bash
python3 scripts/check_vault_skill_refs.py     # dead ~/.hermes/skills paths + per-profile counts
```

Where a missing skill really lives — cheapest check first, and say it in the rewritten line instead of
writing "навыка нет":

| On disk | Verdict and what the note should say |
|---|---|
| `$HERMES_HOME/skills/.archive/parity-*/<cat>/<name>/` | archived in the default profile |
| `$HERMES_HOME/profiles/<p>/skills/<cat>/<name>/` | live, but only in that profile |
| `$HERMES_HOME/profiles/<p>/skills/.archive/<name>/` | archived in that profile — not "nowhere" |
| nothing anywhere (`find "$HERMES_HOME" -maxdepth 8 -type d -name '<skill>'`) | gone; point at the backup or at the note that still carries the knowledge |

- Count per profile from disk, never from memory or from another note:
  `for d in "$HERMES_HOME/skills" "$HERMES_HOME"/profiles/*/skills; do printf '%-60s %s\n' "$d" "$(find "$d" -name SKILL.md -not -path '*/.archive/*' | wc -l)"; done`
  A profile table that omits a profile entirely is as stale as a wrong number — enumerate the
  directories instead of editing the rows you remember.
- A note describing config or persona ("персона единая", "SOUL.md несёт триггеры", "навык лежит в
  `~/.hermes/skills/…`") is overturned by a config reset: quote today's fact (`wc -l SOUL.md`,
  `grep personality config.yaml`, whether `MEMORY.md` exists) and say where the old thing moved,
  rather than leaving the claim standing with a warning bolted on.

## Mentions without a marker

Fixing links and dead paths is not the end: a live note still asserts a removed skill as if it were
loaded ("навык `telegram-mini-apps` …", "скилл `codebase-memory-audit`"). The same inventory pass
flags them — `check_vault_skill_refs.py` prints backticked archived-skill names whose ±3-line window
carries no archive/profile marker.

- The marker is what makes a mention honest, not deletion: `в default в архиве
  (.archive/parity-*/<cat>/)`, `в профилях maximus/shifu`, `снят`. Add it to the line, or rewrite the
  sentence onto the replacement skill (`cc-pdf`, `evo-plan-mode`).
- Names that double as ordinary words or file formats (`pdf`, `docx`, `xlsx`, `box`, `notion`,
  `sketch`, …) and the `opencode` binary are prose, not claims — the script filters the common set;
  treat any remaining hit on such a word the same way.
- Dated history (audits, cleanup logs, date-named plans) is exempt: one footnote at the citation is
  enough, the same rule as for links.
- A rewritten workflow or policy note keeps the mapping visible in a closing "чего больше нет"
  section that pairs each removed thing with its replacement, so the next reader does not re-add it.
- Before answering "теперь хранилище отражает факт?": `check_wikilinks.py` → broken 0, this script
  → 0 dead paths and 0 unmarked mentions, counts recounted from disk. Report the numbers you ran.
