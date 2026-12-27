---
name: evo-orchestrator
description: "Use before delegating work in Hermes. Track waves, exclusive paths, results and recovery."
metadata:
  hermes:
    tags: [claude-code, core, multi-agent, orchestration]
x-cc-source:
  - system-prompt-parts/system-prompt-coordinator-mode-orchestration.md
  - system-prompt-parts/agent-prompt-coordinator-worker-instructions.md
  - system-prompt-parts/system-prompt-worker-instructions.md
  - system-prompt-parts/system-prompt-fork-usage-guidelines.md
  - system-prompt-parts/system-prompt-subagent-delegation-cost-guidance.md
  - system-prompt-parts/system-prompt-subagent-delegation-restraint.md
  - system-prompt-parts/system-prompt-subagent-delegation-examples.md
  - system-prompt-parts/system-prompt-teammate-communication.md
  - system-prompt-parts/tool-description-tasklist-teammate-workflow.md
  - system-prompt-parts/system-reminder-team-coordination.md
  - system-prompt-parts/system-reminder-team-shutdown.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["delegate_task"]
---

# Coordinating Hermes workers

The parent owns decomposition, integration, verification and the reply. A worker completes only its assigned unit and reports back. Handle small or inseparable work directly. When delegation is unavailable, perform feasible work locally and disclose limitations if the user required independent workers.

## Prepare a wave

1. Record each unit in conversation or `todo_list` with a stable key, dependencies, owner, write scope, expected evidence and status. Keep the remaining queue through follow-ups and context summaries. Internal tracking needs no plan file.
2. Resolve paths against the working directory. Compare real targets, symlinks, overlapping directory trees, generated files, caches, locks, ports and temporary helpers. Assign one writer per target at a time, including the parent. Use a fresh per-run, per-unit scratch path if files are needed. Never share a global helper such as `/tmp/shot.mjs`. Let the parent handle shared imports, lockfiles, integration and the final build after writers finish. If isolation is uncertain, serialize.
3. Read the current `delegate_task` schema. Send a single array of independent ready units within remaining capacity. Keep excess pending for later waves. If the limit is unknown start with one. If rejected, reconcile accepted IDs before resizing. A rejected request leaves unsent units pending. Track BOTH the simultaneous limit and the remaining session budget. In a finite CLI one-shot (`--oneshot` or `-q`), `delegation.oneshot_max_children` defaults here to TWO children total across all calls unless explicitly overridden. Waves do not reset this budget. Inline delivery alone can also mean a joined Gateway session. When unsure, start with at most two and honor runtime feedback. Bundle related units within the budget where allowed, or handle overflow locally and label it. If separate workers are mandatory, report any shortfall. After a budget refusal follow the tool's instructions and do not resubmit the same batch. In an interactive session with capacity four and no total cap, five independent workers fit in waves of four and one. A group controls delivery only. Include `group` when the current schema requires it, using the same value for results needed together.
4. Use `delegate_task(tasks=[{"goal":"A: trace the failing call","context":"Read only. Inspect src/app.py for the supplied case. Return file:line, evidence and uncertainties."}])` adjusted to the live schema. Pass only needed facts, concrete inputs, allowed paths or read-only scope, acceptance check, exclusions and output language. Ask for the key, outcome, actual paths, checks with results, side effects and blockers. Keep credentials and unrelated history out of the brief. Only include actions within the user's authorization.

## Dispatch and receive

- Record returned batch and worker IDs and transcript paths against unit keys when provided. A launch acknowledgement means running. A synchronous or joined response already contains the results. Reconcile it immediately. Only use actions offered in this session.
- For background work, complete independent steps, give one short status and end the turn. Results arrive between turns. Never sleep, repeatedly poll or redo a worker's task while waiting.
- Use `delegate_task(action="steer", subagent_id=..., message=...)` for a running worker. Confirm the final report addresses the correction. Use `stop` for cancellation and account for partial writes. Use `continue` with a message for a finished, resumable worker. Record the new attempt separately. When changing ownership, first confirm the previous writer has stopped.

## Reconcile every wave

- Match inline or later results to the original batch, unit and attempt. Count each once, including a late notification after transcript recovery. Inspect conflicting evidence before accepting a newer outcome. Keep unrelated pending units open.
- On a missing result at resumption or a status request, check `action="list"` once if available. An empty list alone proves neither delivery nor success. For an inactive worker inspect the recorded transcript tail once if available, then check actual artifacts or other evidence. Treat partial, interrupted, malformed, empty or unverified reports as unresolved. Record what was recovered and what is missing.
- On `stale_write_blocked` or an unexpected edit, pause affected writers, compare current content and changes, preserve unrelated work and assign one owner to integrate. Never force overwrite. Before any retry, check existing effects. Resume only missing work if safe. If an effect is uncertain, report the blocker instead of replaying it.
- Verify material claims against the request, inspect the combined diff including new files, and run relevant checks when applicable. Synthesize concrete findings for dependent units. Launch the next ready wave until all keys are accounted for. Only the parent marks items verified. Report outcomes, evidence, untested areas and remaining blockers. Never claim completion from a count of messages alone.
