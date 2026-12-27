#!/usr/bin/env python3
"""Audit a Hermes skill library for references that no longer resolve.

Usage:
    python3 check_skill_refs.py                      # $HERMES_HOME/skills
    python3 check_skill_refs.py --skills-dir /path
    python3 check_skill_refs.py --prev-mirror /mnt/data/natan-storage/hermes-skills --rev <sha>

Reports two things:
  1. references to skills that are not in the active library — a name counted as dead when it sits in
     `.archive/` or existed in an older mirror revision (`--prev-mirror/--rev`) and is gone now.
     Only written references count (`related_skills: [...]`, `skills/<cat>/<name>/`, "`name` skill",
     "skill `name`", "load|use|see `name`") — plain `grep` on the names is drowned by ordinary words
     like pdf/docx/box/linear/sketch.
  2. absolute skill paths (`~/.hermes/skills/...`, `$HERMES_HOME/skills/...`) that do not exist —
     these break silently when a skill lives in a category the path omits.

Exit code 0 only when both lists are empty.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_SUFFIXES = {".md", ".sh", ".py", ".txt", ".yaml", ".yml"}
REF_PATTERNS = [
    re.compile(r"related_skills:\s*\[([^\]]*)\]"),
    re.compile(r"skills/(?:[\w.-]+/)+([\w.-]+)/"),
    re.compile(r"`([\w.-]+)`\s+skill"),
    re.compile(r"skill\s+`([\w.-]+)`"),
    re.compile(r"(?:load|use|see|via|in)\s+(?:the\s+)?`([\w.-]+)`", re.I),
]
ABS_PATH = re.compile(
    r"(?:~/.hermes|\$\{?HERMES_HOME\}?)/skills/((?:[\w.-]+/)*[\w.-]+(?:\.\w+)?)"
)


def skill_names(root: Path) -> set[str]:
    return {p.parent.name for p in root.rglob("SKILL.md") if ".archive" not in p.parts}


def dead_names(root: Path, mirror: str | None, rev: str | None) -> set[str]:
    archive = root / ".archive"
    dead = {p.parent.name for p in archive.rglob("SKILL.md")} - skill_names(root)
    if mirror and rev:
        out = subprocess.run(
            ["git", "-C", mirror, "-c", "core.quotepath=false", "ls-tree", "-r", "--name-only", rev, "skills"],
            capture_output=True, text=True, check=True,
        ).stdout.splitlines()
        old = {Path(p).parent.name for p in out if p.endswith("SKILL.md")}
        dead |= old - skill_names(root)
    return dead


# A reference counts only when it names a skill we actually had: names that exist solely in the
# ported Claude Code corpus (pdf, excalidraw, blogwatcher, …) are upstream skill names in upstream
# wording, not stale references. `dead_names` therefore reads the previous mirror revision, and the
# `claude-code/` category is skipped — its files are verbatim ports that quote upstream names.
UPSTREAM_CORPUS = "claude-code/"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--skills-dir", default=os.path.join(os.environ.get("HERMES_HOME", "~/.hermes"), "skills"))
    ap.add_argument("--prev-mirror")
    ap.add_argument("--rev")
    args = ap.parse_args()

    root = Path(os.path.expanduser(args.skills_dir))
    dead = dead_names(root, args.prev_mirror, args.rev)

    stale: dict[str, set[str]] = {}
    broken_paths: dict[str, set[str]] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or ".archive" in path.parts or path.suffix not in SKIP_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        rel = str(path.relative_to(root))
        if not rel.startswith(UPSTREAM_CORPUS):
            for rx in REF_PATTERNS:
                for match in rx.finditer(text):
                    for token in re.split(r"[,\s]+", match.group(1)):
                        token = token.strip("`'\".,)")
                        if token in dead:
                            stale.setdefault(rel, set()).add(token)
        for match in ABS_PATH.finditer(text):
            target = match.group(1)
            if "..." in target:  # documentation placeholder, not a real path
                continue
            if not (root / target).exists():
                broken_paths.setdefault(rel, set()).add(target)

    print(f"# active skills: {len(skill_names(root))}; dead names tracked: {len(dead)}")
    for rel, names in sorted(stale.items()):
        print(f"stale reference  {rel}: {', '.join(sorted(names))}")
    for rel, paths in sorted(broken_paths.items()):
        print(f"broken path      {rel}: {', '.join(sorted(paths))}")
    print(f"# files with stale references: {len(stale)}; files with broken paths: {len(broken_paths)}")
    return 1 if stale or broken_paths else 0


if __name__ == "__main__":
    sys.exit(main())
