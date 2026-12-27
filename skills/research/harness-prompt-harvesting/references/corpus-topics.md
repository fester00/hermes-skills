# Corpus topics — where each behaviour actually lives

Answers to "does the harness cover X?" are file-map questions. Grep for the vocabulary, then read the coordinating file whole. Paths are relative to the package root built by `scripts/build-corpus.sh`.

## What each prefix means

| Prefix | Layer |
|---|---|
| `system-prompt-*` | Always-on behaviour sections (`# System`, `# Doing tasks`, `# Using your tools`, git safety, memory, plan mode) |
| `system-reminder-*` | Blocks injected mid-conversation (hundreds of them) — this is where reactive behaviour is defined |
| `tool-description-*` / `tool-parameter-*` | Per-tool prompt text and parameter notes |
| `agent-prompt-*` | Sub-agent, background-job and utility-agent system prompts |
| `skill-*` | Bundled slash-command and skill bodies |
| `data-*` | Reference tables, SDK fields, connector boilerplate — rarely the answer to a behaviour question |

A topic question usually spans **four or more prefixes** (multi-agent = `tool-description-agent-*` + `agent-prompt-coordinator-*` + `system-prompt-coordinator-mode-*` + `skills/batch`), so grep by concept, not by expected filename.

## Multi-agent / parallel work

- `skills/batch/SKILL.md` — the only complete recipe: plan → 5–30 independent worktree units → all spawned in one message → status table; the verbatim worker template ends with `PR: <url>`.
- `system-prompt-parts/system-prompt-coordinator-mode-orchestration.md` — roles, phases (Research → Synthesis by coordinator → Implement → Verify), concurrency rules, continue-vs-spawn table, failure handling, `<task-notification>` shape.
- `system-prompt-parts/system-prompt-fork-usage-guidelines.md` — forks share the prompt cache; the **don't peek / don't race** bans.
- `system-prompt-parts/tool-description-agent-usage-notes.md` — background by default, "do NOT sleep, poll, or proactively check", trust-but-verify the diff.
- `system-prompt-parts/system-prompt-subagent-delegation-restraint.md`, `…-cost-guidance.md`, `tool-description-agent-explicit-spawn-restriction.md` — when *not* to delegate, with the cost argument written out in full.
- `system-prompt-parts/tool-description-workflow.md` — deterministic JS orchestration (`agent` / `parallel` / `pipeline`, `meta.phases`, resume).
- Teams: `system-prompt-teammate-communication.md`, `tool-description-tasklist-teammate-workflow.md`, `system-reminder-team-coordination.md`, `system-reminder-team-shutdown.md`.
- Isolation: `system-prompt-background-worktree-isolation-guidance.md`, `system-prompt-background-session-instructions.md` (parallel jobs share `/tmp`).

## Skills that create or improve themselves

- `system-prompt-parts/tool-description-skill-proposal-rendering.md` — render-only proposals of up to 3 skills; the trigger condition is written into the tool description.
- `system-prompt-parts/system-prompt-skillify-current-session.md` — "turn this session into a skill": three interview rounds, inline-vs-fork choice, repo vs personal save path.
- `system-prompt-parts/system-prompt-saving-skills-via-review-proposals.md` and `…-via-file-delivery.md` — the two mutually exclusive delivery mechanisms; skill files on disk are a read-only cache.
- `skills/skill-creator/SKILL.md` plus `scripts/run_loop.py`, `scripts/improve_description.py`, `eval-viewer/` — evals with with-skill/baseline runs, benchmark aggregation, viewer feedback loop, and trigger-description optimisation (60/40 train/test, winner picked by test score).
- `skills/run-skill-generator/SKILL.md` — per-project `run-<unit>` skill with a real driver script and a hard definition of done.

## Memory

- `skills/consolidate-memory/SKILL.md`, `system-prompt-parts/agent-prompt-dream-memory-consolidation.md` — durable vs dated, absolute dates, index budget.
- `system-prompt-parts/system-prompt-insights-suggestions.md` — transcript mining that proposes `CLAUDE.md` edits for instructions the user had to repeat.

## Review and quality

- `skills/code-review/SKILL.md` plus level files (`low|medium|high|xhigh|max`) and `system-prompt-parts/agent-prompt-code-review-part-*.md` — finder angles, three-state or recall-biased verification, gap sweep, JSON reporting.
- `skills/verify/SKILL.md`, `skills/simplify/SKILL.md`, `skills/security-review/SKILL.md`.
- `skills/claude-api/shared/evals/eval-hillclimb.md` — the same discipline applied to application prompts.

## Plan mode, permissions, hooks

- `system-prompt-parts/system-prompt-plan-*`, `utility-prompts/plan-mode.md`, `agents/Plan.md`.
- `skills/update-config/SKILL.md` (settings.json automation), `skills/fewer-permission-prompts/SKILL.md`, hook material under `system-reminder-*hook*`.
- `skills/doctor/SKILL.md` — installation health checks.

## Boundary checks before calling anything automatic

Look for the human gate before describing a behaviour as autonomous: proposal-card tools are render-only; file-delivery saving returns no confirmation signal; a disabled consolidation flag means the maintenance pass merges nothing. State what is absent as explicitly as what is present, and keep the claim tied to the file that shows it.
