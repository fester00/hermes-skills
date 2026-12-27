---
name: cc-deep-research-workflow
description: "Use only when reproducing Claude Code's Workflow-script deep research; Hermes has no Workflow tool."
metadata:
  hermes:
    tags: [claude-code, ported, deep-research]
x-cc-source: skills/deep-research/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["web_search", "web_extract", "delegate_task"]
x-cc-description: "Deep research harness — fan-out web searches, fetch sources, adversarially verify claims, synthesize a cited report."
---

> Перенесено из Claude Code v2.1.331 (`skills/deep-research`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **partial**
- требуются инструменты: web_search, web_extract, delegate_task
- замены и ограничения: инструмента `Workflow` в Hermes нет, скрипт не исполнить — работай по навыку `cc-deep-research` (fan-out через `delegate_task`).

---

Run the "deep-research" workflow.

Deep research harness — fan-out web searches, fetch sources, adversarially verify claims, synthesize a cited report.

When the user wants a deep, multi-source, fact-checked research report on any topic. BEFORE invoking, check if the question is specific enough to research directly — if underspecified (e.g., "what car to buy" without budget/use-case/region), ask 2-3 clarifying questions to narrow scope. Then pass the refined question as args, weaving the answers in.

Phases:
- Scope: Decompose question (from args) into 5 search angles
- Search: 5 parallel WebSearch agents, one per angle
- Fetch: URL-dedup, fetch top 15 sources, extract falsifiable claims
- Verify: 3-vote adversarial verification per claim (need 2/3 refutes to kill)
- Synthesize: Merge semantic dupes, rank by confidence, cite sources

Invoke: Workflow({ name: "deep-research" })

If the user asks you to modify this workflow or write a new script, load the `workflow-authoring` skill first.
