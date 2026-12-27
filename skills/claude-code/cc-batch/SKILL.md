---
name: cc-batch
description: "Use for a coordinated change across independent file sets in bounded waves."
metadata:
  hermes:
    tags: [claude-code, ported, batch]
x-cc-source: skills/batch/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["delegate_task", "terminal", "git"]
---

# Batch changes

Use this for one change spanning several independently verifiable areas. For a uniform mechanical edit prefer a deterministic transformation with a reviewed diff. Follow `evo-plan-mode` only when a plan is requested or the mode is active.

1. Inspect the worktree and existing changes. Map affected files, dependencies and shared outputs. Choose the smallest useful set of units. Keep shared layers and integration under one owner.
2. Before delegating, load `evo-orchestrator`. Assign each unit exclusive files, scratch directory and test outputs. Resolve aliases and serialize overlapping paths. Use separate Git worktrees only when appropriate and explicitly prepared. Verify the base, directory and treatment of uncommitted inputs. A task field cannot create isolation.
3. Dispatch ready units through `delegate_task(tasks=[...])` per live schema in bounded waves. Include the key, absolute working directory, allowed paths, expected behavior, exclusions, test recipe and stopping conditions. Each worker reviews its own diff, runs scoped checks and returns changed paths, actual checks, results and unresolved issues.
4. Match results once per unit and attempt. Inspect existing effects before retrying. Integrate changes serially, check for untracked files, review the combined diff and run relevant end-to-end checks. Report units verified, blocked and untested. Leave commits, pushes and PRs to the parent only when specifically authorized.
