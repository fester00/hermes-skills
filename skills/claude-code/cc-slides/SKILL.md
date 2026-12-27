---
name: cc-slides
description: "Use when a slide deck must be created from a brief."
metadata:
  hermes:
    tags: [claude-code, ported, slides]
x-cc-source: skills/slides/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["Artifact tool"]
x-cc-description: "Make a new Slides deck artifact from a brief"
---

> Перенесено из Claude Code v2.1.331 (`skills/slides`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **unavailable**
- требуются инструменты: Artifact tool
- замены и ограничения: собрать `pptx` через навык cc-pptx и отдать `MEDIA:/abs/path`.

---

`/slides` was invoked: a request for a slide deck made as a NEW Artifact from the published Artifact type titled "Slides". Call the `Artifact` tool with `action: "quickstart"` and `intent: "slides"` (adding `design_systems: false` if you already have a design system's link or the user declined one), then do what its result says: create the new Artifact from the type it names — a `title` drawn from the brief, and no files at first so the type's instructions arrive — and fill it by following those instructions. If it says no such type is listed for this user, say so plainly, then do what it says instead.

The brief:

$ARGUMENTS
