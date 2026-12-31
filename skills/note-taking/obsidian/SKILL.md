---
name: obsidian
description: Read, search, create, and edit notes in the Obsidian vault.
version: 1.0.0
author: Teknium (teknium1), Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Obsidian, Notes, Markdown, Vault]
    related_skills: []
---

# Obsidian Vault

Use this skill for filesystem-first Obsidian vault work: reading notes, listing notes, searching note files, creating notes, appending content, and adding wikilinks.

## This vault (owner's conventions)

The vault is a git repository with its own constitution in `AGENTS.md` at the vault root — read it
before any structural edit; it outranks this skill.

- Path: work through the vault directory itself (`~/obsidian-memory`), never through the symlink
  target it resolves to, even if AGENTS.md names that target.
- Frontmatter on every new note: `title`, `date`, `tags` (hierarchical: `status/active`,
  `project/<name>`, `type/runbook`), `lang` (`ru`/`en`). Note names keep spaces and the long dash
  (` — `) — that is the established style, do not normalise it.
- Placement: runbooks and procedures → `Operations/Runbooks/`, technical reference → `Knowledge/`,
  one note per live project → `Projects/`, active work → `tasks.md`.
- A new runbook or MOC is registered in its index in the SAME commit: `Operations/MOC — Operations`
  (Runbooks list), `Operations/MOC — Skills` (skills), `Projects/MOC — Projects`.
- `tasks.md`: finished work goes into "Recently Completed" as a dated one-liner with wikilinks;
  a closed open item is rewritten in place as `[x] ~~…~~` with the outcome. It is a tracker, not a
  content note.
- Git: small commits, `git pull --ff-only` before `git push` on `main`, no force-push, never commit
  `.obsidian/` or secrets. One task → one commit that carries all its notes.
- `mcp__obsidian__*` tools time out on this vault — drop to terminal plus
  `read_file`/`write_file`/`patch` at once instead of retrying or skipping the vault step.

## Rebuilding the skills registry

`Operations/Hermes — Skills Registry.md` is regenerated from what is actually on disk, not from
`skills_list()` (that one hides nested and plugin entries and undercounts). Run
`scripts/rebuild_skills_registry.py --skills-dir "$HERMES_HOME/skills"` to print the stats block and
per-category tables, then replace the "Статистика" and "Реестр по категориям" sections wholesale,
keeping the header and the "Обновление реестра" / "Связи" tail. State both numbers (files counted vs
names in `skills_list()`) when they differ.

Pitfalls found while rebuilding:

- The script's stats table does not know the "Из них в `claude-code`" and "Имён в `skills_list()`"
  rows — add them by hand after pasting.
- `.archive/` is inflated by snapshot backups (`parity-*.` holds a full copy of the library): report
  the split, e.g. "175 файлов, из них 102 — снимок", instead of quoting the raw count as retired
  skills.
- Before writing that a skill is gone, check the other profiles
  (`$HERMES_HOME/profiles/<name>/skills`) and `$HERMES_HOME/backups/`: a skill missing from the
  default library often lives in `maximus`/`shifu`, not in `.archive/`.
- Verify wikilinks of a rewritten MOC with `git -c core.quotepath=false ls-files -z '*.md'` (plain
  `git ls-files` escapes Cyrillic paths and every link looks broken).

Refreshing the skills data means the mirror repository too: `references/skills-mirror-sync.md` has the
rsync command with its exclusion list, the verification diff, the README rules and the vault notes
that move together with it.

After the sync, audit the library itself with `scripts/check_skill_refs.py` (expect 0 hits): a stale
reference inside a `SKILL.md` or an absolute `~/.hermes/skills/<name>/...` path missing its category
ships twice — source and mirror. Fix the source file, rsync again, commit both. That includes the
`related_skills:` frontmatter list: repoint every archived name at a live skill (mapping and the
script's false positives are in `references/skills-mirror-sync.md`).


## Deprecations and stale references

A "refresh the data" request is not finished when only the indexes are rewritten: the vault keeps
asserting things that stopped existing (cards for skills removed from the library, runbooks citing
procedures that no longer ship, paths to deleted modules).

- Inventory them with counts, then ASK the owner how to treat them — `clarify` with 2–4 concrete
  options. Deletion, archiving and mass renames are owner-consent territory in `AGENTS.md`.
- Dated artifacts (audits, cleanup logs, date-named plans) stay as written; add one line at the
  citation instead. Live notes (MOC, runbooks, cards, `tasks.md`) are rewritten to fact in place,
  naming what replaced the removed thing.
- Deleting a note is `git mv` into `.trash/` **plus** `git rm -r --cached .trash` — the move alone
  keeps it tracked and the note resurrects on every clone; `.trash/` belongs in `.gitignore`.
- Re-target inbound links to a live note on the same subject, then run
  `scripts/check_wikilinks.py` over every note you touched and expect `broken 0`.
- The cleanup covers BOTH repositories: the vault notes and the skill library (and therefore the
  `hermes-skills` mirror). Audit the library with `scripts/check_skill_refs.py` in the same task —
  "refresh the data" read as "rewrite the indexes" gets sent back for a second pass.
- The sweep also covers skill PATHS, COUNTS and bare mentions inside notes: a
  `~/.hermes/skills/<cat>/<name>/...` string, a per-profile table or a "в библиотеке N навыков" line
  rots silently when the library changes, and a live note that says "навык `x` …" with no
  archive/profile marker reads as if the skill were still loaded. Run
  `scripts/check_vault_skill_refs.py` (expect 0 dead paths and 0 unmarked mentions) and recount every
  profile from disk before quoting numbers. "Навыка нет нигде" is only true after checking the
  profiles AND each profile's own archive (`profiles/<name>/skills/.archive/<skill>/`). Commands and
  the where-does-it-really-live table: `references/vault-hygiene.md`.

Full procedure and the reasoning: `references/vault-hygiene.md`.

## Vault path

Use a known or resolved vault path before calling file tools.

The documented vault-path convention is the `OBSIDIAN_VAULT_PATH` environment variable, for example from `${HERMES_HOME:-~/.hermes}/.env`. If it is unset, use `~/Documents/Obsidian Vault`.

File tools do not expand shell variables. Do not pass paths containing `$OBSIDIAN_VAULT_PATH` to `read_file`, `write_file`, `patch`, or `search_files`; resolve the vault path first and pass a concrete absolute path. Vault paths may contain spaces, which is another reason to prefer file tools over shell commands.

If the vault path is unknown, `terminal` is acceptable for resolving `OBSIDIAN_VAULT_PATH` or checking whether the fallback path exists. Once the path is known, switch back to file tools.

## Read a note

Use `read_file` with the resolved absolute path to the note. Prefer this over `cat` because it provides line numbers and pagination.

## List notes

Use `search_files` with `target: "files"` and the resolved vault path. Prefer this over `find` or `ls`.

- To list all markdown notes, use `pattern: "*.md"` under the vault path.
- To list a subfolder, search under that subfolder's absolute path.

## Search

Use `search_files` for both filename and content searches. Prefer this over `grep`, `find`, or `ls`.

- For filenames, use `search_files` with `target: "files"` and a filename `pattern`.
- For note contents, use `search_files` with `target: "content"`, the content regex as `pattern`, and `file_glob: "*.md"` when you want to restrict matches to markdown notes.

## Create a note

Use `write_file` with the resolved absolute path and the full markdown content. Prefer this over shell heredocs or `echo` because it avoids shell quoting issues and returns structured results.

## Append to a note

Prefer a native file-tool workflow when it is not awkward:

- Read the target note with `read_file`.
- Use `patch` for an anchored append when there is stable context, such as adding a section after an existing heading or appending before a known trailing block.
- Use `write_file` when rewriting the whole note is clearer than constructing a fragile patch.

For an anchored append with `patch`, replace the anchor with the anchor plus the new content.

For a simple append with no stable context, `terminal` is acceptable if it is the clearest safe option.

## Targeted edits

Use `patch` for focused note changes when the current content gives you stable context. Prefer this over shell text rewriting.

## Wikilinks

Obsidian links notes with `[[Note Name]]` syntax. When creating notes, use these to link related content.
