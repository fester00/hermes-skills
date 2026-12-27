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
- `git ls-files -z` with `core.quotepath=false` — the plain form escapes Cyrillic paths and makes
  every link look broken.
