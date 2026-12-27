---
name: cc-debug
description: "Use when a session needs debug logging and diagnosis of the harness itself."
metadata:
  hermes:
    tags: [claude-code, ported, debug]
x-cc-source: skills/debug/SKILL.md
x-cc-version: 2.1.331
x-hermes-compat: partial
x-hermes-requires: ["terminal"]
x-cc-description: "Enable debug logging for this session and help diagnose issues"
---

> Перенесено из Claude Code v2.1.331 (`skills/debug`). Дословный исходник — в `cc-corpus/` профиля.
> Раздел «Hermes compatibility» описывает, что заменено или недоступно; правила CC в теле не переписывались.

## Hermes compatibility

- совместимость: **partial**
- требуются инструменты: terminal
- замены и ограничения: `/debug` -> `hermes doctor`, логи `~/.hermes/logs/`.

---

# Debug Skill

Help the user debug an issue they're encountering in this current Claude Code session.

## Debug Logging Just Enabled

Debug logging was OFF for this session until now. Nothing prior to this /debug invocation was captured.

Tell the user that debug logging is now active at `~/.claude/debug/{{SESSION_ID}}.txt`, ask them to reproduce the issue, then re-read the log. If they can't reproduce, they can also restart with `claude --debug` to capture logs from startup.

## Session Debug Log

The debug log for the current session is at: `~/.claude/debug/{{SESSION_ID}}.txt`

No log file exists yet.

For additional context, grep for [ERROR] and [WARN] lines across the full file.

## Daemon

No daemon lock or status file found — the background daemon does not appear to be running. If the issue involves background sessions or `claude agents`, the daemon log (if any) is at `~/.claude/daemon.log`.

## Issue Description

The user did not describe a specific issue. Read the debug log and summarize any errors, warnings, or notable issues.

## Settings

Remember that settings are in:
* user - ~/.claude/settings.json
* project - /private/tmp/skillcap/.claude/settings.json
* local - /private/tmp/skillcap/.claude/settings.local.json

## Instructions

1. Review the user's issue description
2. The last 20 lines show the debug file format. Look for [ERROR] and [WARN] entries, stack traces, and failure patterns across the file
3. Consider launching the claude-code-guide subagent to understand the relevant Claude Code features
4. Explain what you found in plain language
5. Suggest concrete fixes or next steps
