---
name: evo-skillify
description: "Use when a session's repeatable procedure should become a reusable skill: capture, interview, save, benchmark."
metadata:
  hermes:
    tags: [claude-code, core, skills, self-improvement]
x-cc-source:
  - system-prompt-parts/system-prompt-skillify-current-session.md
  - system-prompt-parts/tool-description-skill-proposal-rendering.md
  - system-prompt-parts/system-prompt-saving-skills-via-review-proposals.md
  - system-prompt-parts/system-prompt-saving-skills-via-file-delivery.md
  - system-prompt-parts/system-prompt-insights-suggestions.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["clarify", "skill_manage", "read_file", "write_file"]
x-hermes-fallback: "No ProposeSkills card and no AskUserQuestion: propose in chat and use clarify for the rounds; saving is skill_manage(create|patch) in the profile or global skills tree."
---

# Skillify: turn this session into a skill

Ported from Claude Code's `/skillify` and its skill-proposal rules.

## When to propose at all

Propose a skill when **the same multi-step procedure has recurred** and a skill would clearly save future work, or when the user asks to capture a workflow. Do not propose for one-off tasks, and do not re-propose a skill the user has already declined. At most 3 proposals in one go.

Proposing is not creating. Never write a skill file before the user agrees; the deliverable of a proposal is the proposal.

## Step 1 — analyse the session before asking anything

Read the conversation above as source material. Extract:

- the repeatable process, and its inputs/parameters;
- the distinct steps, in order;
- for each step, its **success artifact** — not "wrote code" but "an open PR with CI green"; not "tested" but "the app ran and returned X";
- where the user corrected or steered you (those corrections are the valuable part — they are the rules a future run would otherwise miss);
- the tools and permissions the process needs, and any agents it used.

## Step 2 — interview in three rounds

Use `clarify` for every question — one form per round, recommendation first. Never ask in plain prose; the user must be able to answer with a click or a one-liner.

Round 1 — name and description (suggest one based on the analysis), the high-level goal, and the success criteria.

Round 2 — present the numbered steps you found; ask about arguments the skill will need; ask whether it should run **inline** (the user can steer mid-process) or **delegated** (self-contained, no mid-process input) — delegated suits self-contained procedures, inline suits work the user corrects as it goes; ask where it lives:

- this project: `<repo>/.hermes/skills/<name>/SKILL.md` or the repo's `AGENTS.md` for constraints;
- personal: the profile's `skills/<category>/<name>/SKILL.md`.

Round 3 — per step, where it isn't obvious: what does this step produce that later steps consume (data, artifacts, ids), and what proves this step succeeded.

## Step 3 — write the skill

Frontmatter: `name`, `description` in the trigger-first form — "Use when …" plus what it does, ≤ ~60–120 characters, because the description is the only part always in context and it is what decides whether the skill is ever used. Then `metadata.hermes.tags`.

Body, in this order: when to use; prerequisites and the arguments; the numbered steps with their success criteria; the failure modes the user corrected during the original session; verification (the exact command or observation); and where the artifacts end up.

Rules that make the difference between a skill that works and a skill that rots:

- Explain **why** a step exists. Caps-locked MUSTs are a yellow flag: a model that understands the reason handles the case you did not enumerate.
- Keep it under ~500 lines; push detail into `references/` with pointers and read them on demand.
- If the original session repeatedly produced the same helper script, bundle it in `scripts/` instead of describing it.
- No malware, no credential exfiltration, nothing whose intent would surprise the user.

## Step 4 — save

`skill_manage(action=create)` for a new skill, `skill_manage(action=patch)` to change an existing one. Files on disk are the source of truth for this profile: a skill that is only described in chat does not exist.

If the procedure came out of the corpus in `cc-corpus/`, keep `x-cc-source` pointing at the original part so a later audit can tell your wording from the ported one.

## Step 5 — prove it triggers, then improve

Write 8–10 realistic prompts of the same intent in different phrasings (some casual, some with file paths and typos) and 8–10 near-miss negatives that share keywords but must **not** trigger. Run them; a skill that never loads is dead weight, and a skill that loads on adjacent work is noise. Fix the `description` first — it, not the body, decides triggering.

When a run fails, change the skill in the direction the failure shows, re-run, and stop when the same prompt passes twice. `cc-skill-creator` has the full evaluation loop with baselines and benchmarks; use it when the skill is important enough to measure.

## Memory, not skills

Recurring **instructions** from the user ("always run tests after touching auth") belong in memory or `AGENTS.md`, not in a skill — the insights rule is that anything the user has said in two or more sessions is a prime candidate for a durable rule. Skills are for procedures; memory is for standing preferences.
