# Portable handoff bundle — rules, skills, knowledge base for another agent

Trigger: "собери архив с инструкциями и навыками, чтобы другой агент работал так же". The
deliverable is **one tar.gz** plus a short passport in chat; the archive has to be installable by a
different agent that shares none of this box's state.

## Layout

```
hermes-flow/
├── README.md                 manifest: tree, install commands, flow in N lines, what is NOT inside
├── instructions/SOUL.md      $HERMES_HOME/SOUL.md  (always-on rules)
├── instructions/MEMORY.md    $HERMES_HOME/memories/MEMORY.md + USER.md (durable facts)
├── instructions/config-excerpt.yaml   scrubbed excerpt of $HERMES_HOME/config.yaml
├── flow/*.md                 knowledge-first-workflow, Operating Instructions, Knowledge Retrieval
│                             Protocol, AGENTS.md — the prose that explains the loop
├── skills/                   active library (mirror of $HERMES_HOME/skills, runtime files excluded)
└── knowledge-base/           vault snapshot (MOC, runbooks, notes) minus books and git history
```

## Steps

1. `STAGE=<scratch>/handoff; rm -rf $STAGE; mkdir -p $STAGE/hermes-flow/{instructions,flow,skills,knowledge-base}`
2. Copy `SOUL.md` and `memories/{MEMORY,USER}.md`.
3. Build `config-excerpt.yaml` with a **whitelist**, never a whole-file copy: keep `toolsets`,
   `terminal`, `memory`, `delegation`, `skills`, `curator`, `approvals`, `tool_output`,
   `tool_loop_guardrails`, `checkpoints`, `compression`, `context`, `privacy`, `security`, `display`;
   redact any nested key whose name contains key/token/secret/password/auth/cookie; drop `providers`,
   `model`, `plugins`, integration blocks and `command_allowlist` entirely.
4. Skills: `rsync -a` the mirror or `$HERMES_HOME/skills/` with the runtime excludes
   (`.archive`, `.curator_*`, `.hub`, `.locks`, `.usage.json*`, `.bundled_manifest`,
   `.skills_prompt_snapshot.json`, `__pycache__`).
5. Knowledge base: `rsync -a --exclude='.git' --exclude='.trash' --exclude='.obsidian'
   --exclude='Books' --exclude='Library'` the vault. Books and library are tens of MB of prose and
   add nothing to the flow — leave them out and say so in the README.
6. Write the README **from counted facts**: per-category skill counts, note count, install commands
   (`SOUL.md` → `$HERMES_HOME/SOUL.md`, memories, skills, vault), the flow as numbered steps, and a
   closing section listing what is deliberately absent (other profiles, `.archive`, books, secrets,
   cron history).
7. `mkdir -p <exports dir> && tar czf <exports>/hermes-flow-handoff-<date>.tar.gz hermes-flow` — the
   `mkdir -p` matters, `tar` does not create the parent.
8. Deliver with `MEDIA:<absolute path>` on its own line plus a passport in the message.

## Verify before sending

- Secret scan of the staged tree:
  `grep -rInE "sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|y0_[A-Za-z0-9_-]{10,}|Bearer [A-Za-z0-9]|password *= *['\"]?[A-Za-z0-9]{8,}" .`
  and `find . -iname '*.env' -o -iname '*.pem' -o -iname '*.key'`. Redacted placeholders
  (`ghp_xx...xxxx`, `--password=***`) are fine.
- Unpack into a temp dir and count: `find skills -name SKILL.md | wc -l` must equal the library
  count, `find knowledge-base -name '*.md' | wc -l` the vault count, and `.trash`, `Books`, `.git`
  must be absent. Trust the unpack, not the `tar tzf` listing.
- Sanity: `skills_list()` names vs SKILL.md files can differ (nested/plugin entries); state both
  numbers in the README instead of pretending they match.

## Pitfalls

- **`config.yaml` is not shareable as-is** — `providers` carries API keys and base URLs. Whitelist
  keys; a "copy the config" shortcut leaks credentials.
- **Default answer excludes other profiles.** Unless asked, ship the default profile only and name
  the excluded profiles in the README with where their skills live; a bundle that mixes contours
  makes the receiving agent load contradictory rules.
- **README numbers must be counted, not remembered**: run the counting loop over the staged `skills/`
  right before writing it.
- **Keep the archive small**: skills ~14 MB raw / ~4 MB gzip, vault without books ~5 MB raw. If the
  tarball approaches the chat attachment limit, the books or `.git` leaked in.
- Include the **verification scripts' invocations** in the README (`check_wikilinks.py` → `broken 0`) so
  the receiving agent can prove its own copy is intact.
- **Run the link checker against the SNAPSHOT, not the source vault**: excluding `Books/` drops notes
  that other notes link to, so `VAULT=<stage>/hermes-flow/knowledge-base python3
  check_wikilinks.py` is the only honest number for the shipped copy. A clean result on the full
  vault proves nothing about the bundle. Either pull the dangling targets back in or name them in the
  README as known gaps.
