---
name: cc-whiteboard
description: "Use when a whiteboard must be created from a brief."
metadata:
  hermes:
    tags: [claude-code, ported, whiteboard]
x-cc-source: skills/whiteboard/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["Artifact tool"]
x-cc-description: "Make a new Whiteboard artifact from a brief"
---

> Перенесено из Claude Code v2.1.331 (`skills/whiteboard`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **unavailable**
- требуются инструменты: Artifact tool
- замены и ограничения: собрать SVG/HTML и отдать файлом через `MEDIA:/abs/path`.

---

`/whiteboard` was invoked: a request for a whiteboard made as a NEW Artifact from the published Artifact type titled "Whiteboard". No quickstart call is needed: use the `Artifact` tool to list the Artifact types available to this user (`type_query: "Whiteboard"`), take the first-party type titled "Whiteboard" (a first-party row opens with its tier in brackets, such as `[core]`; if more than one has that title, ask the user which before creating), create the new Artifact from its `type_url` — a `title` drawn from the brief, and no files at first so the type's instructions arrive — then fill it by following those instructions. If no first-party type titled "Whiteboard" is listed for this user, say plainly that Whiteboard is in beta and may not be available on their account yet, and offer to make a whiteboard another way.

The brief:

$ARGUMENTS
