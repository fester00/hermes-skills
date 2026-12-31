#!/usr/bin/env python3
"""Report skill facts in the vault that no longer hold: dead paths, stale profile counts, unmarked mentions.

Usage:
    python3 check_vault_skill_refs.py
    VAULT=/path/to/vault HERMES_HOME=/path/to/.hermes python3 check_vault_skill_refs.py

Three checks:
  1. every `~/.hermes/skills/<path>` / `$HERMES_HOME/skills/<path>` reference in a tracked note is
     resolved against the DEFAULT library; a miss is printed together with where that skill actually
     lives (default .archive, another profile, a profile's own .archive, or nowhere);
  2. SKILL.md counts per profile — compare them with the numbers the notes quote (profile tables,
     registry, runbooks) before trusting those numbers;
  3. backticked mentions of archived skill names in live notes with no archive/profile marker in a
     ±3-line window — a note saying "навык `x` делает …" reads as if the skill were still loaded.
     Candidates, not verdicts: read the line and add the marker, then re-run.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

VAULT = Path(os.environ.get("VAULT", "~/obsidian-memory")).expanduser().resolve()
HOME_DIR = Path(os.environ.get("HERMES_HOME", "~/.hermes")).expanduser().resolve()
PATH_RX = re.compile(r"(?:~/\.hermes|\$\{?HERMES_HOME\}?)/skills/((?:[\w.-]+/)*[\w.-]+)")
NOISE = {"SKILL.md", "scripts", "references", "templates", "examples"}
SKIP_MARKS = ("/Books/", "Library/", "Knowledge/Technical/Rust")

# names that double as ordinary words, file formats or CLI binaries: a backticked `<word>` is not
# evidence the note means the skill.
NOISE_WORDS = {
    "pdf", "docx", "xlsx", "pptx", "box", "linear", "notion", "sketch", "humanizer", "arxiv",
    "xurl", "maps", "codex", "claude-code", "claude-api", "obsidian", "opencode", "youtube-content",
    "powerpoint", "gif-search",
}
# inventory notes list removed skills on purpose, and dated history is exempt by rule
SKIP_NOTES = (
    "Аудит", "Cleanup", "Skills Registry", "MOC — Skills", "tasks.md", "Hermes Skills Repository",
    "knowledge-first-workflow", "Operating Instructions", "Knowledge Retrieval Protocol",
    "Karpathy Guidelines",
)
MARKERS = ("архив", "archive", "профил", "profile", "parity", "снят", "retired", "maximus",
           "shifu", "nothing anywhere", "нигде")


def tracked_md() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(VAULT), "-c", "core.quotepath=false", "ls-files", "-z", "*.md"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [p for p in out.split("\0") if p]


def skill_roots() -> list[tuple[str, Path]]:
    roots = [("default", HOME_DIR / "skills")]
    profiles = HOME_DIR / "profiles"
    if profiles.is_dir():
        roots += [
            (f"profiles/{p.name}", p / "skills")
            for p in sorted(profiles.iterdir())
            if (p / "skills").is_dir()
        ]
    return [(label, root) for label, root in roots if root.is_dir()]


def locations() -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for label, root in skill_roots():
        for skill_md in root.rglob("SKILL.md"):
            where = f"{label}/.archive" if ".archive" in skill_md.parts else label
            found.setdefault(skill_md.parent.name, []).append(where)
    return {name: sorted(set(places)) for name, places in found.items()}


def counts() -> list[tuple[str, int]]:
    rows = []
    for label, root in skill_roots():
        n = sum(1 for p in root.rglob("SKILL.md") if ".archive" not in p.parts)
        rows.append((label, n))
    return rows


def skill_name(path: str) -> str:
    parts = [p for p in path.strip("/").split("/") if p and p not in NOISE]
    return parts[-1] if parts else path


def archived_only(places: dict[str, list[str]]) -> set[str]:
    """skill names that exist only in archives (any contour) and nowhere live"""
    live = {name for name, where in places.items() if any(w == "default" or w.startswith("profiles/") and not w.endswith(".archive") for w in where)}
    return {name for name in places if name not in live} - NOISE_WORDS


def unmarked_mentions(dead: set[str]) -> int:
    hits = 0
    for rel in tracked_md():
        if any(mark in rel for mark in SKIP_MARKS) or rel.startswith(".trash/"):
            continue
        if any(skip in rel for skip in SKIP_NOTES):
            continue
        lines = (VAULT / rel).read_text(encoding="utf-8", errors="ignore").splitlines()
        for i, line in enumerate(lines):
            names = [n for n in dead if f"`{n}`" in line]
            if not names:
                continue
            window = " ".join(lines[max(0, i - 3):i + 4]).lower()
            if any(marker in window for marker in MARKERS):
                continue
            hits += 1
            print(f"{rel}:{i + 1}: {', '.join(sorted(names))}  |  {line.strip()[:120]}")
    return hits


def main() -> int:
    places = locations()
    dead = 0
    for rel in tracked_md():
        if any(mark in rel for mark in SKIP_MARKS) or rel.startswith(".trash/"):
            continue
        text = (VAULT / rel).read_text(encoding="utf-8", errors="ignore")
        seen: set[str] = set()
        for match in PATH_RX.finditer(text):
            path = match.group(1).rstrip("/")
            if path in seen:
                continue
            seen.add(path)
            if (HOME_DIR / "skills" / path).exists():
                continue
            name = skill_name(path)
            where = places.get(name)
            dead += 1
            hint = ", ".join(where) if where else "nowhere on disk"
            print(f"{rel}: ~/.hermes/skills/{path} -> {hint}")

    print(f"\n# dead skill paths in notes: {dead}")

    mentions = unmarked_mentions(archived_only(places))
    print(f"# unmarked mentions of archived skills: {mentions}")

    print("# SKILL.md per contour (recount before quoting numbers in notes):")
    for label, n in counts():
        print(f"  {label:28} {n}")
    return 1 if dead or mentions else 0


if __name__ == "__main__":
    sys.exit(main())
