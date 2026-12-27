# Porting a harvested corpus into a working skill library

Harvesting produces files. This is the follow-on job: the user wants their own agent to *behave* like the harvested one — "make a profile with all those instructions", "we should have skills based on the Claude Code instructions".

Two decisions shape everything else:

- **Port skill directories, not prompt parts.** A corpus has ~1300 prompt strings and ~60 skills. Copying a prompt string per skill blows the always-on index; a skill directory (SKILL.md + references/ + scripts/) is already the right unit.
- **Keep the source text verbatim and annotate the delta.** Rewriting a workflow "in the target's voice" loses the rules that made it good. Copy the body, add a compatibility header, fix only what would not run.

## Frontmatter contract

```yaml
---
name: cc-<source-skill-name>          # prefix marks provenance, avoids clashing with native skills
description: "Use when <trigger>. <what it does, one clause>."   # 100–130 chars; this is what every turn pays for
metadata:
  hermes:
    tags: [ported, <source>, <topic>]
x-source: skills/<name>/SKILL.md      # path inside the corpus
x-source-version: <extracted version>
x-compat: partial                     # full | partial | unavailable
x-requires: [delegate_task, terminal, git]
x-source-description: "<the original description, verbatim>"
---
```

Then, immediately after the frontmatter, a short section the model reads before the ported body:

```markdown
> Ported from <harness> <version> (`skills/<name>`). Verbatim source: `<corpus path>`.
> The compatibility section below names what was substituted; the rules themselves were not rewritten.

## Target compatibility

- compatibility: **partial**
- requires tools: delegate_task, terminal, git
- substitutions and limits: <primitive> → <real mechanism>; <limit worth knowing>
```

`x-compat` decides how the model should react, so classify honestly:

| class | meaning |
|---|---|
| `full` | only file/search/shell tools — runs as written |
| `partial` | some primitives replaced; the workflow still makes sense end to end |
| `unavailable` | needs a capability the target lacks (artifact canvas, browser extension, macOS automation); the skill should say "stop and tell the user" |

## Tool mapping (Claude Code → Hermes)

| Claude Code | Hermes |
|---|---|
| `Bash`, `PowerShell` | `terminal` |
| `Read` | `read_file` |
| `Edit`, `MultiEdit`, `NotebookEdit` | `patch` |
| `Write` | `write_file` |
| `Glob`, `Grep` | `search_files` |
| `Task`, `Agent` | `delegate_task` |
| `TodoWrite`, `TaskCreate` | `todo_list` |
| `WebFetch` | `web_extract` |
| `WebSearch` | `web_search` |
| `Skill` | `skill_view` |
| `AskUserQuestion`, `ExitPlanMode` | `clarify` |
| `Skill` (create/update) | `skill_manage` |
| `SendMessage`, `TaskStop` | `delegate_task` (`action=continue` / `stop`) |
| `BashOutput`, `KillShell` | `process_manage` |
| `EnterPlanMode` | a plan file under `~/.hermes/plans/` |
| `EnterWorktree`, `isolation: worktree` | `git worktree add ../wt-<unit> -b <branch>` |
| `SendUserFile` | `MEDIA:/abs/path` in the reply |
| `ProposeSkills`, `Skill` (proposal) | a `clarify` card + `skill_manage(create)` after consent |
| `ReportFindings` | a structured final report |

Replace only tokens wrapped in backticks. `Write a summary`, `Read the docs`, `Task list` are prose and a blanket rename corrupts them.

## Prose that a rename makes nonsense of

Grep the completed port for these and rewrite by hand — they are the sentences that keep a placeholder as if it were a tool:

```bash
grep -rn '`plan-file` tool\|`MEDIA:` tool\|`final-report` tool\|isolation: worktree' <target>/**/SKILL.md
```

- "Call the `EnterPlanMode` tool now" → "write the plan to a plan file and get the user's approval via `clarify`; until approved, only read".
- "If the `SendUserFile` tool is in your toolset … send it with it" → "attach with `MEDIA:/abs/path` in the reply".
- Sub-agent fan-out instructions: add the real limit (a `delegate_task` batch does not queue extra tasks — plan waves).
- Anything referencing a team board, artifact canvas or browser extension gets a line saying what to do instead.

## Cost and verification

Measure before porting 60 skills, not after:

```bash
hermes -p <profile> prompt-size      # prints 'skills index' bytes; works offline
```

Calibration: ~80 B per skill. 10 skills moved the index 3 086 → 3 883 B; 60 skills lands ≈ +5 KB, which is affordable — say the number instead of arguing from feel.

Verification, in order of strength:

1. **Trigger test on a live model.** A realistic request that should pull the skill; the skill name in the tool trace plus an answer following the ported text is the proof.
2. **Frontmatter sweep.** Parse every ported SKILL.md, require all provenance keys, and print `description` length — a missing key or a 400-char description is a defect.
3. **`hermes -p <profile> skills list`** — the target's own view, count and `enabled` state.

Batch size: 10 skills, then stop for review. The mechanical pass is uniform; the prose pass is not, and a reviewer catching a bad mapping at skill 10 is cheaper than at 59.
