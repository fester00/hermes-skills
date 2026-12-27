# hermes-skills

Полная библиотека активных навыков (skills) для Hermes Agent, используемых в
проекте Master Ugwai.

Этот репозиторий — **машинно-читаемая копия** skill-директорий из
`$HERMES_HOME/skills/` (на сервере — `/mnt/data/natan-storage/.hermes/skills/`).
Каждый навык следует формату Hermes SKILL.md и может быть установлен или изучен
другим агентом.

## 📚 Связанная база знаний

Документация, runbook'и и инструкции для агента живут в отдельном vault:

> **https://github.com/fester00/obsidian-memory**

Там находятся:

- `Operations/MOC — Skills.md` — индекс всех навыков и runbook'ов
- `Operations/Skills/*.md` — человеко-читаемые карточки ключевых навыков
- `Operations/Hermes — Skills Registry.md` — полный реестр, собранный по диску
- `Operations/Runbooks/Master Ugwai — Operating Instructions.md` — рабочие
  инструкции персоны Master Ugwai
- `AGENTS.md` — constitution агента для работы внутри vault

**Рекомендуемый порядок:** другой агент сначала читает Obsidian-базу, затем
приходит сюда за конкретными `SKILL.md` файлами.

## 🗂️ Структура

```
skills/
├── apple/                    # 4: apple-notes, apple-reminders, findmy, imessage
├── autonomous-ai-agents/     # 3: hermes-agent, claude-code, codex
├── claude-code/              # 65: набор Claude Code — cc-* (61) + evo-* (4)
├── creative/                 # 11
├── devops/                   # 4
├── email/                    # 2
├── media/                    # 1: youtube-content
├── note-taking/              # 1: obsidian
├── productivity/             # 7
├── research/                 # 4
├── social-media/             # 1: xurl
├── software-development/     # 5
└── web/                      # 1: blocked-page-recovery
```

Каждый навык:

```text
skills/<category>/<skill-name>/
├── SKILL.md           # основной файл навыка
├── references/        # дополнительные материалы (опционально)
├── scripts/           # исполняемые скрипты (опционально)
├── templates/         # шаблоны (опционально)
└── examples/          # примеры (опционально)
```

## 📊 Статистика

| Метрика | Значение |
|---------|----------|
| Всего активных навыков | 109 |
| Категорий | 13 |
| Файлов внутри навыков (SKILL.md + справочники + скрипты) | 779 |
| Каталогов references / scripts / templates / examples | 55 |
| В архиве (`.archive/`, только локально, в репозиторий не попадает) | 175 файлов SKILL.md, из них 102 — снимок `parity-20261126` |

Цифры на 2026-12-27. `skills_list()` в Hermes показывает 105 имён — часть
вложенных и плагинных навыков он не выводит.

## 🔥 Ключевые навыки

| Навык | Описание | Путь |
|---|---|---|
| `hermes-agent` | Полное руководство по Hermes Agent: настройка, темы, плагины, оркестрация | `autonomous-ai-agents/hermes-agent/` |
| `evo-orchestrator` | Делегирование в Hermes: волны, эксклюзивные пути, сверка результатов | `claude-code/evo-orchestrator/` |
| `evo-plan-mode` | Явное планирование и approval gate перед реализацией | `claude-code/evo-plan-mode/` |
| `evo-skillify` | Превращение повторяемой процедуры сессии в навык | `claude-code/evo-skillify/` |
| `evo-tool-policy` | Политика выбора инструментов, параллельные вызовы, субагенты | `claude-code/evo-tool-policy/` |
| `obsidian` | Работа с Obsidian vault: правила хранилища, пересборка реестра навыков | `note-taking/obsidian/` |
| `openwrt-v2raya-proxy` | v2rayA/xray на роутере OpenWrt: подписки, разделение трафика | `devops/openwrt-v2raya-proxy/` |
| `deploy-and-rollback` | Деплой живого сайта и откат | `devops/deploy-and-rollback/` |
| `live-site-redesign` | Редизайн живого сайта без смены URL | `devops/live-site-redesign/` |
| `systematic-debugging` | 4-фазный поиск корневой причины | `software-development/systematic-debugging/` |
| `test-driven-development` | RED-GREEN-REFACTOR, тесты раньше кода | `software-development/test-driven-development/` |
| `yandex-services` | Яндекс Диск, Почта, Метрика, Вебмастер | `productivity/yandex-services/` |
| `blocked-page-recovery` | Обход 403/429, paywall, WAF, бот-стены | `web/blocked-page-recovery/` |
| `cc-*` (61 навык) | Набор Claude Code: артефакты, дизайн, PDF/DOCX/XLSX, ревью, релиз, исследование | `claude-code/cc-*/` |

## 📥 Как использовать навык

### В Hermes

```bash
hermes skills list                     # что установлено
hermes skills install <skill-name>     # если навык есть в хабе

# Или скопировать вручную
cp -r skills/<category>/<skill-name> "$HERMES_HOME/skills/<category>/"
```

### Для изучения другим агентом

Просто прочитай `SKILL.md` из нужной директории. Формат самодостаточен:
YAML frontmatter + markdown body с workflow, pitfalls и связями.

## 🔄 Синхронизация

Этот репозиторий — копия локальных навыков. Для обновления:

```bash
cd /mnt/data/natan-storage/hermes-skills
rsync -a --delete \
  --exclude='.archive' --exclude='.curator_backups' --exclude='.hub' --exclude='.locks' \
  --exclude='.curator_ledger.jsonl' --exclude='.curator_state' --exclude='.curator_suppressed' \
  --exclude='.usage.json' --exclude='.usage.json.lock' --exclude='.bundled_manifest' \
  --exclude='.skills_prompt_snapshot.json' --exclude='__pycache__' \
  "$HERMES_HOME/skills/" skills/
git add -A
git commit -m "sync skills from \$HERMES_HOME/skills"
git push origin main
```

Рантайм-файлы (замки, журнал куратора, кэш подсказок) в репозиторий не попадают: они перечислены и в
`.gitignore`, и в исключениях `rsync`. Перед коммитом стоит сверить зеркало с источником:

```bash
comm -3 <(cd "$HERMES_HOME/skills" && find . -name SKILL.md -not -path './.archive/*' \
          | sed 's|^\./||;s|/SKILL.md||' | sort) \
        <(cd skills && find . -name SKILL.md | sed 's|^\./||;s|/SKILL.md||' | sort)
```

Разница должна быть пустой.

## 📝 Лицензия

Навыки имеют разные лицензии в зависимости от источника. Смотри `license:` в
frontmatter каждого `SKILL.md`. Собственные навыки Master Ugwai — MIT.

## 🔗 Cross-links

- Obsidian knowledge base: https://github.com/fester00/obsidian-memory
- MOC — Skills: https://github.com/fester00/obsidian-memory/blob/main/Operations/MOC%20%E2%80%94%20Skills.md
- Hermes — Skills Registry: https://github.com/fester00/obsidian-memory/blob/main/Operations/Hermes%20%E2%80%94%20Skills%20Registry.md
- Master Ugwai Operating Instructions: https://github.com/fester00/obsidian-memory/blob/main/Operations/Runbooks/Master%20Ugwai%20%E2%80%94%20Operating%20Instructions.md
