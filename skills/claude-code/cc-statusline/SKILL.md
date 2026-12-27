---
name: cc-statusline
description: "Use when a terminal status line should show session context."
metadata:
  hermes:
    tags: [claude-code, ported, statusline]
x-cc-source: skills/statusline/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: unavailable
x-hermes-requires: ["-"]
x-cc-description: "Set up Claude Code's status line UI"
---

> Перенесено из Claude Code v2.1.331 (`skills/statusline`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **unavailable**
- требуются инструменты: -
- замены и ограничения: в Hermes нет статус-строки: сохранить как справку, не выполнять.

---

Create an Agent with subagent_type "statusline-setup" and the prompt "Configure my statusLine from my shell PS1 configuration"
