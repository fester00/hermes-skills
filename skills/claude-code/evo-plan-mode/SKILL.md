---
name: evo-plan-mode
description: "Use for explicit planning, plan-only requests or an approval gate before implementation."
metadata:
  hermes:
    tags: [claude-code, core, planning]
x-cc-source:
  - utility-prompts/plan-mode.md
  - system-prompt-parts/system-prompt-plan-vs-memory-guidance.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["read_file", "search_files"]
---

# Planning in Hermes

- For an ordinary implementation request keep a lightweight checklist in context or `todo_list`. Investigate proportionally, act within the agreed scope and verify. No automatic document or extra approval round.
- For a plan-only request or explicit plan mode, investigate read-only. Read the relevant code and applicable instructions. Ask only questions whose answers change the approach. Use independent read-only research only when it adds value, following `evo-orchestrator`. The parent reviews the evidence and owns the design.
- Present scope, dependencies, files and ownership per step, verification and expected outcomes, material risks and rollback. State uncertainties. A chat plan suffices unless the user asks for a file or the selected mode requires one. For a required file use the requested path or the mode's path. Otherwise resolve the active profile home and use a unique filename under its plans directory. Respect a read-only mode that forbids writing.
- Stop after delivering a plan-only request. If approval is required, wait for an explicit go before implementation. If the user already authorized planning and execution together, continue within that scope unless the selected mode requires a pause. Track verified progress, revise the plan if assumptions change, and ask again only for material choices outside the agreed scope.
