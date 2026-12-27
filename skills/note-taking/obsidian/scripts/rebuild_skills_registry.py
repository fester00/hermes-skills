#!/usr/bin/env python3
"""Print the stats block and per-category tables for the vault's skills registry.

Usage:
    python3 rebuild_skills_registry.py --skills-dir "$HERMES_HOME/skills"

Reads every SKILL.md outside .archive/ and __pycache__/, takes name/description from the
frontmatter, groups by the top-level directory (= category) and prints markdown ready to paste
into Operations/Hermes — Skills Registry.md. Counting files (not skills_list()) is deliberate:
skills_list hides nested and plugin entries.
"""

from __future__ import annotations

import argparse
import os
import re
from collections import Counter

FM = re.compile(r"^---\n(.*?)\n---", re.S)

# Human labels for categories seen in this vault; unknown ones print as-is.
RU = {
    "claude-code": "claude-code (набор Claude Code: cc-*, evo-*, storybook/non-storybook)",
    "creative": "Творчество / Дизайн",
    "productivity": "Продуктивность",
    "software-development": "Разработка",
    "apple": "Apple / macOS",
    "research": "Исследования",
    "devops": "DevOps / Operations",
    "autonomous-ai-agents": "Автономные AI-агенты",
    "email": "Email",
    "web": "Web",
    "note-taking": "Заметки",
    "social-media": "Социальные сети",
    "media": "Медиа",
}


def frontmatter(path: str) -> dict[str, str]:
    with open(path, encoding="utf-8", errors="ignore") as fh:
        m = FM.match(fh.read())
    out: dict[str, str] = {}
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                key, value = line.split(":", 1)
                out[key.strip()] = value.strip().strip("\"'")
    return out


def cell(text: str, limit: int = 150) -> str:
    text = (text or "(no description)").replace("|", "\\|").replace("\n", " ")
    return text if len(text) <= limit else text[: limit - 3] + "…"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", required=True)
    args = ap.parse_args()
    root_dir = os.path.expanduser(args.skills_dir)

    items = []
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = [d for d in dirs if d not in (".archive", "__pycache__")]
        if "SKILL.md" in files:
            path = os.path.join(root, "SKILL.md")
            rel = os.path.relpath(path, root_dir)
            cat = rel.split(os.sep)[0] if os.sep in rel else "(root)"
            meta = frontmatter(path)
            items.append(
                {
                    "cat": cat,
                    "name": meta.get("name") or os.path.basename(root),
                    "desc": meta.get("description", ""),
                }
            )

    archived = 0
    archive_dir = os.path.join(root_dir, ".archive")
    for _root, _dirs, files in os.walk(archive_dir):
        if "SKILL.md" in files:
            archived += 1

    by_cat: dict[str, list[dict[str, str]]] = {}
    for item in items:
        by_cat.setdefault(item["cat"], []).append(item)
    order = sorted(by_cat, key=lambda c: -len(by_cat[c]))
    use_when = sum(1 for i in items if i["desc"].lower().startswith("use when"))
    empty = sum(1 for i in items if not i["desc"])

    print("## Статистика\n")
    print("| Показатель | Значение |")
    print("|---|---|")
    print(f"| Активных навыков (файлов SKILL.md) | **{len(items)}** |")
    print(f"| В архиве (`.archive/`) | {archived} |")
    print(f"| Категорий верхнего уровня | {len(by_cat)} |")
    print(f"| Описания по конвенции «Use when …» | {use_when} из {len(items)} |")
    if empty:
        print(f"| Без описания | {empty} |")
    print()

    pairs = [(c, len(by_cat[c])) for c in order]
    half = (len(pairs) + 1) // 2
    print("| Категория | Навыков | Категория | Навыков |")
    print("|---|---|---|---|")
    for idx in range(half):
        left = pairs[idx]
        right = pairs[idx + half] if idx + half < len(pairs) else None
        right_cell = f"`{right[0]}` | {right[1]} |" if right else " | |"
        print(f"| `{left[0]}` | {left[1]} | {right_cell}")
    print()

    print("## Реестр по категориям\n")
    for cat in order:
        print(f"### {RU.get(cat, cat)} — {len(by_cat[cat])}\n")
        print("| Навык | Описание |")
        print("|-------|----------|")
        for item in sorted(by_cat[cat], key=lambda x: x["name"]):
            print(f"| `{item['name']}` | {cell(item['desc'])} |")
        print()

    counts = Counter(i["cat"] for i in items)
    print(f"# контроль: {len(items)} файлов, {len(by_cat)} категорий, топ: {counts.most_common(3)}")


if __name__ == "__main__":
    main()
