#!/usr/bin/env python3
"""Port one or more source skill directories into a target skill library.

Mechanical steps only: copy the directory whole, build a new frontmatter with provenance keys,
insert a target-compatibility section, and rename tool identifiers that appear inside backticks.
Prose fixes and verification stay manual (see references/porting-to-hermes-skills.md).

Usage:
    port-cc-skill.py --list
    port-cc-skill.py [--src DIR] [--dst DIR] [--prefix cc-] SKILL [SKILL ...]

Defaults suit a Claude Code corpus copied into a Hermes profile:
    --src <profile>/cc-corpus/skills    --dst <profile>/skills/ported
"""
import argparse
import json
import os
import re
import shutil
import sys

TOOL_MAP = {
    "Bash": "terminal", "PowerShell": "terminal",
    "Read": "read_file", "Edit": "patch", "MultiEdit": "patch",
    "Write": "write_file", "NotebookEdit": "patch",
    "Glob": "search_files", "Grep": "search_files",
    "Task": "delegate_task", "Agent": "delegate_task", "TaskOutput": "delegate_task",
    "TodoWrite": "todo_list", "TaskCreate": "todo_list", "TaskUpdate": "todo_list", "TaskList": "todo_list",
    "WebFetch": "web_extract", "WebSearch": "web_search",
    "Skill": "skill_view", "AskUserQuestion": "clarify",
    "SendMessage": "delegate_task", "TaskStop": "delegate_task",
    "BashOutput": "process_manage", "KillShell": "process_manage",
    "EnterPlanMode": "plan-file", "ExitPlanMode": "clarify",
    "ReportFindings": "final-report", "EnterWorktree": "git worktree",
    "SendUserFile": "MEDIA:", "ProposeSkills": "skill_manage",
}

# Compact descriptions (100-130 chars). Anything not listed falls back to the source's first sentence.
DESC = {}

# skill -> (compat, requires, substitutions/limits)
COMPAT = {}

# Applied after the tool rename, for phrases the rename leaves nonsensical.
PROSE_FIX = [
    (r"Call the `plan-file` tool now to enter plan mode, then:",
     "Write the plan to a plan file under `~/.hermes/plans/` and get the user's approval via `clarify`; until it is approved, only read and investigate:"),
]


def read_frontmatter(raw):
    m = re.match(r"^---\n(.*?)\n---\n?", raw, re.S)
    if not m:
        return {}, raw
    fm, body, text = {}, raw[m.end():], m.group(1)
    for line in text.splitlines():
        kv = re.match(r"^([a-zA-Z_-]+):\s*(.*)$", line)
        if kv and kv.group(2) not in ("|", "|-", ">", ">-"):
            fm[kv.group(1)] = kv.group(2).strip().strip('"').strip("'")
    if fm.get("description", "") in ("", "|", "|-", ">", ">-"):
        blk = re.search(r"^description:\s*[|>]-?\s*\n((?:\s+.*\n)+)", text, re.M)
        if blk:
            fm["description"] = " ".join(x.strip() for x in blk.group(1).splitlines()).strip()
    return fm, body


def short_desc(name, original):
    if name in DESC:
        return DESC[name]
    first = re.split(r"(?<=[.!?])\s", original.strip())[0].strip()
    return (first[:150] + "…") if len(first) > 150 else first


def port(name, src, dst, prefix, version):
    src_dir = os.path.join(src, name)
    skill_md = os.path.join(src_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        return {"skill": name, "status": "skip", "why": "no SKILL.md"}
    fm, body = read_frontmatter(open(skill_md, encoding="utf-8").read())
    original = fm.get("description") or fm.get("when_to_use", "")
    compat, requires, fallback = COMPAT.get(name, ("partial", "to determine", "see compatibility section"))

    replaced = {}

    def swap(mo):
        tok = mo.group(1)
        if tok in TOOL_MAP:
            replaced[tok] = replaced.get(tok, 0) + 1
            return "`%s`" % TOOL_MAP[tok]
        return mo.group(0)

    new_body = re.sub(r"`([A-Za-z][A-Za-z_.]*)`", swap, body)
    for pat, rep in PROSE_FIX:
        new_body = re.sub(pat, rep, new_body)

    header = [
        "---",
        "name: %s%s" % (prefix, name),
        "description: %s" % json.dumps(short_desc(name, original), ensure_ascii=False),
        "metadata:",
        "  hermes:",
        "    tags: [ported, %s]" % name,
        "x-source: skills/%s/SKILL.md" % name,
        "x-source-version: %s" % version,
        "x-compat: %s" % compat,
        "x-requires: %s" % json.dumps([x.strip() for x in requires.split(",")], ensure_ascii=False),
        "x-source-description: %s" % json.dumps(original[:600], ensure_ascii=False),
        "---",
        "",
        "> Ported from source skill `skills/%s` (version %s). Verbatim source lives in the corpus." % (name, version),
        "> The compatibility section below names what was substituted; the rules were not rewritten.",
        "",
        "## Target compatibility",
        "",
        "- compatibility: **%s**" % compat,
        "- requires tools: %s" % requires,
        "- substitutions and limits: %s" % fallback,
        "",
        "---",
        "",
    ]

    out_dir = os.path.join(dst, prefix + name)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    shutil.copytree(src_dir, out_dir)
    open(os.path.join(out_dir, "SKILL.md"), "w", encoding="utf-8").write("\n".join(header) + new_body)
    return {"skill": name, "status": "ok", "compat": compat, "replaced": replaced,
            "bytes": os.path.getsize(os.path.join(out_dir, "SKILL.md")),
            "desc": short_desc(name, original)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=os.path.expanduser("~/cc-corpus/skills"))
    ap.add_argument("--dst", default=os.path.expanduser("~/port/skills"))
    ap.add_argument("--prefix", default="cc-")
    ap.add_argument("--version", default="unknown")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("skills", nargs="*")
    a = ap.parse_args()
    if a.list:
        print("\n".join(sorted(os.listdir(a.src))))
        return 0
    if not a.skills:
        ap.error("name at least one skill, or pass --list")
    os.makedirs(a.dst, exist_ok=True)
    report = [port(n, a.src, a.dst, a.prefix, a.version) for n in a.skills]
    for r in report:
        print(json.dumps(r, ensure_ascii=False))
    ok = sum(1 for r in report if r["status"] == "ok")
    print("\nported: %d/%d -> %s" % (ok, len(report), a.dst))
    return 0 if ok == len(report) else 1


if __name__ == "__main__":
    sys.exit(main())
