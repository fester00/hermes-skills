---
name: cc-docs
description: "Use when producing editable long-form documents people share and comment on."
metadata:
  hermes:
    tags: [claude-code, ported, docs]
x-cc-source: skills/docs/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["Artifact tool"]
x-cc-description: "docs (editable docs people share and comment on; the default for any document, named as a doc or not: a document, report, proposal, resume, cover letter, letter, contract, policy, form, template, worksheet, essay, handbook, guide, how-to, cheat sheet, SOP or other writing to keep, share, collaborate on, send, submit, print or sign; a doc exports to Word, PDF, Markdown or Google Docs, so needing a file to send, attach, upload, submit or print is no reason to pick Word, and a file nobody asked for is a doc, not Word; a plan, comparison, summary or notes asked in chat stays in chat; a pasted clau"
---

> Перенесено из Claude Code v2.1.331 (`skills/docs`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **unavailable**
- требуются инструменты: Artifact tool
- замены и ограничения: Artifact-инструмента нет: собрать docx/html файл и отдать через `MEDIA:/abs/path`.

---

Everything about docs is served by the docs connector — follow its instructions (they say what to call first). If no docs tools are present (they may be listed as pages tools on some accounts), say so.
