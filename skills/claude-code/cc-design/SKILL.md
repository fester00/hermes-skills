---
name: cc-design
description: "Use when a design artifact must be created from a brief."
metadata:
  hermes:
    tags: [claude-code, ported, design]
x-cc-source: skills/design/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["Artifact tool"]
x-cc-description: "Make a new Design artifact from a brief"
---

> Перенесено из Claude Code v2.1.331 (`skills/design`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **unavailable**
- требуются инструменты: Artifact tool
- замены и ограничения: собрать HTML-макет файлом и отдать `MEDIA:/abs/path`.

---

`/design` was invoked: a request for a design made as a NEW Artifact from the published Artifact type titled "Design". Call the `Artifact` tool with `action: "quickstart"` and `intent: "design"` (adding `design_systems: false` if you already have a design system's link or the user declined one), then do what its result says: create the new Artifact from the type it names — a `title` drawn from the brief, and no files at first so the type's instructions arrive — and fill it by following those instructions. If it says no such type is listed for this user, say so plainly, then do what it says instead.

The brief:

$ARGUMENTS
