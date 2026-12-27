---
name: cc-deep-research
description: "Use for multi-source research, evidence checks and a cited synthesis."
metadata:
  hermes:
    tags: [claude-code, ported, deep-research]
x-cc-source: skills/anthropic-skills/deep-research/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["web_search", "web_extract"]
---

# Research with Hermes

Clarify only ambiguity that changes the answer. Establish scope, date range, geography, evidence standards and requested format. For a narrow question research directly. For broad work, split by independent questions or competing explanations. Respect parent-only browsing restrictions. Use only tools available in the active profile.

1. Before delegating load `evo-orchestrator`. Dispatch research with `delegate_task(tasks=[...])` in bounded waves. Give each unit its question, constraints, preferred primary sources and output language. Ask for claims, URLs, dates, supporting passages, limitations and contrary evidence. Return findings in the response. For explicitly requested research files assign unique paths and one final editor.
2. The parent matches results to questions, checks primary sources directly for consequential claims, compares dates and definitions, and resolves conflicting evidence. For material gaps do targeted follow-up. If evidence remains insufficient, label uncertainty. Never cite a page based on a search snippet alone.
3. Synthesize the answer in the requested format. Distinguish evidence from inference. Cite actual sources next to supported claims and name material gaps. For a requested report file, verify its contents and links before delivering. The source evaluation guidance in `references/researcher.md` and writing guidance in `references/report-writer.md` are optional. This workflow governs dispatch and output paths.
