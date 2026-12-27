#!/usr/bin/env python3
"""Report wikilinks in vault notes that do not resolve to a tracked note.

Usage:
    python3 check_wikilinks.py                      # every tracked *.md in the vault
    python3 check_wikilinks.py "Operations/MOC — Skills.md" ...   # only the notes you touched
    VAULT=/path/to/vault python3 check_wikilinks.py ...

Resolution covers alias links ([[Note|alias]]), path links ([[Folder/Note]]), links written with
an extension ([[AGENTS.md]]) and links relative to the note's own folder. Files inside .trash/ are
deleted from git, so links pointing at them are reported — that is the point.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

VAULT = Path(os.environ.get("VAULT", "~/obsidian-memory")).expanduser().resolve()
LINK = re.compile(r"\[\[([^\]|#]+?)(?:\\?\|[^\]]*)?\]\]")


def tracked_md() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(VAULT), "-c", "core.quotepath=false", "ls-files", "-z", "*.md"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [p for p in out.split("\0") if p]


def main() -> int:
    tracked = tracked_md()
    rel = set(tracked)
    stems = {Path(p).stem for p in tracked}
    names = {Path(p).name for p in tracked}

    raw_args = sys.argv[1:]
    targets = [Path(a) for a in raw_args] if raw_args else [VAULT / p for p in tracked]

    broken = 0
    for note in targets:
        text = Path(note).read_text(encoding="utf-8", errors="ignore")
        parent = Path(note).resolve().parent
        for raw in LINK.findall(text):
            link = raw.strip().rstrip("\\")
            if link in stems or link in rel or link in names or (link + ".md") in rel:
                continue
            hit = False
            for candidate in (link, link + ".md"):
                try:
                    target = (parent / candidate).resolve().relative_to(VAULT)
                except ValueError:
                    continue
                if str(target) in rel:
                    hit = True
                    break
            if not hit:
                broken += 1
                print(f"{note}: BROKEN [[{link}]]")

    print(f"checked {len(targets)} notes, broken {broken}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
