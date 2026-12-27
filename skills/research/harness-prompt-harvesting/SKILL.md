---
name: harness-prompt-harvesting
description: Use when extracting fresh harness prompts and skill corpora.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [system-prompts, claude-code, codex, research, sourcing, prompt-engineering]
    related_skills: [autonomous-coding-agents, code-quality-gates]
---

# Harness Prompt Harvesting

Getting the real instructions a coding agent (Claude Code, Codex, Cursor, Antigravity, Gemini CLI…) sends to its model, and handing them over as usable text. This is a sourcing-and-packaging task, not a summarisation task: the user wants the primary text, current to within days, in a form they can grep.

## When to Use

- The user asks for "the instructions / system prompt / workflow skills / rules Claude Code (or Codex, Cursor, Gemini CLI) uses" — any request for a harness's own prompting.
- Someone wants to compare harness behaviour across versions, or asks what changed in a harness release.
- A user wants their own skill or prompt library benchmarked against how a commercial harness structures prompts, tools, sub-agents, or reminders.
- The request includes a freshness demand ("данные должны быть свежие", "latest", "current as of today") — that makes step 2 of the procedure mandatory, not optional.

## Rules

1. **Deliver primary text, never paraphrase.** If asked "what instructions does X use", the answer is files, not a blog-style summary. Summaries go in a short chat report only, pointing at the files.
2. **Freshness is a gate, not a footnote.** Before packaging, establish (a) the current release of the harness, (b) the version the corpus was extracted at. Verify both with commands (see references/sources.md), and state the delta. A one-version lag is usually harmless — say so **only** when the release's own change list is empty: the wire-capture site's `/prompts/<version>` page reports no changes and the ledger shows `+0 −0` on **every** capture arm. A `+0 −0` on the default interactive capture alone proves nothing — the same release can carry dozens of additions that only land in flag-seeded, auto-mode or SDK captures. Never assert "it's current" from a repo's own claim alone.
3. **Two source types, use both.** Compiled-source extraction gives breadth (every prompt string, split per section, with token counts) and is navigable; a wire capture / full session dump gives the assembled contiguous prompt with tool results. Build the corpus from the extraction, and include one or two full dumps for the "give me the whole request" case.
4. **The leaked skills directory is the real thing.** Skill folders carry a `SKILL.md` with YAML frontmatter (`name`, `description`, sometimes `when_to_use`). Build indices by parsing that frontmatter — do not infer content from folder names or from a README listing (some frontmatter descriptions are `|-` block scalars; `awk '/^description:/'` returns a bare `|-`).
5. **Package for local review.** Copy sources into `$BH_AGENT_WORKSPACE`/scratch, build a dated package dir, and put a `README.md` passport *inside* it: source table with versions and dates, directory map, "where to look for X", and a limitations section (runtime interpolation, one-off version drift, mismatch with the user's installed version). Zip to `$HOME` (scratch is pruned), verify with `unzip -t`, report the sha256 and size.
6. **Ship a follow-up navigator, and answer later topic questions from the corpus.** The predictable next question is a topic question ("does it cover multi-agent / parallel work?", "does it cover skills that evolve themselves?"), so the package carries one digest per recurring topic — `MULTI-AGENT.md`, `SELF-EVOLUTION.md` — each mechanism named with its exact file path, plus a **"what is NOT there"** section: the honest boundary (no eval harness for skills, nothing installs without a human saving it, no self-rewriting of the core prompt) is often the more useful half of the answer. For a new topic: grep the whole parts tree for 2–3 terms, read the handful of orchestrating files **in full**, append the digest to the package, then re-zip (`unzip -t`, fresh sha256) and resend the archive instead of describing it. `references/corpus-topics.md` holds the topic → file map already established; extend it rather than re-grepping from zero.
7. **Flag the local version mismatch.** If the harness is installed on this machine, compare `--version` against the corpus and tell the user plainly when their install is far behind.

## Procedure

1. Search for the current canonical extractors: `<harness> system prompt leak`, `<harness> full system prompt dump`, `site:github.com <vendor> <harness> system-prompts`. Expect several mirrors, most stale.
2. Pick the freshest by **commit date and version string in the README**, not by star count or search rank.
3. `git clone --depth 1` into scratch; `rm -rf .git` before copying into the package — otherwise the archive doubles in size and leaks history.
4. Confirm the extraction is genuine: open one known part (e.g. the "doing tasks" / "using your tools" section) and check it reads like real prompt prose, not a stub.
5. Assemble the package layout: `skills/`, `agents/`, `utility-prompts/`, `output-styles/`, `system-prompt-parts/`, `full-session-dumps/`, plus the extractor's own catalog/changelog files as navigation aids.
6. Count the parts by **explicit prefix** and write the real numbers into the passport.
7. Write the passport, zip, verify, deliver with `MEDIA:/abs/path`.

`scripts/build-corpus.sh` reproduces steps 3–5 for the Claude Code sources (clones both repos, prints the snapshot vs npm versions, assembles the directory tree); write the passport yourself.

## Porting the corpus into an agent's skill library

Harvesting ends with files; the next ask is usually "make my agent behave like that". The pipeline that works:

1. **Port the skill directories whole, not the prompt parts.** The harness's own `skills/<name>/` tree (SKILL.md + references/ + scripts/ + assets/) is the runnable unit. The `system-prompt-parts/` tree becomes provenance behind it, and the parts that describe the harness's own tools or reminders are not portable at all.
2. **Generate a new frontmatter instead of editing the old one.** Keep the source `name`/`description` verbatim under provenance keys, and write a compact description of your own: 100–130 chars is the sweet spot, because the index charges for that string on **every** turn (~80 B of prompt per skill in Hermes, measured).
3. **Rename tool identifiers only inside backticks.** A blanket word-boundary rename mangles prose ("Write a summary", "Read the docs"). `` `Bash` ``→`` `terminal` ``, `` `Read` ``→`` `read_file` ``, `` `Edit` ``→`` `patch` ``, `` `Grep` ``→`` `search_files` ``, `` `Skill` ``→`` `skill_view` ``, `` `Task` ``→`` `delegate_task` ``, `` `AskUserQuestion` ``→`` `clarify` ``.
4. **State the compatibility delta inside the ported skill.** A header block (`x-source`, `x-version`, `x-compat: full|partial|unavailable`, `x-requires`) plus a short section naming what has no equivalent and the exact substitute. A ported skill that silently calls tools the target agent lacks is worse than one marked unavailable — the model tries the call and burns a turn.
5. **Fix the phrases a rename makes nonsense of.** Placeholder-ish primitives (a plan-mode entry point, a file-delivery tool) become sentences like "Call the `plan-file` tool now" — rewrite them to the target's actual mechanism, then grep the whole port for the residue.
6. **Verify with a trigger test, not a diff.** Give the target agent a realistic request that should pull the ported skill; the skill appearing in its tool trace plus an answer that follows the ported text is the proof. A byte-identical file proves nothing about behaviour.

`scripts/port-cc-skill.py` does steps 1–2 mechanically (copy, frontmatter, compatibility header, backtick-scoped tool map). Steps 3–6 stay reviewed work. `references/porting-to-hermes-skills.md` carries the full mapping table, the frontmatter contract and the verification protocol.

## Pitfalls

- **An extractor's `tools/` directory is usually its extraction scripts, not tool descriptions.** In the Piebald-style repos the per-tool prompt text lives in `system-prompt-parts/tool-description-*.md` (one file per tool, plus `tool-parameter-*` for parameter notes). Copying `tools/` gives the user `.mjs` build scripts instead of what they asked for.
- **Part-file frontmatter `ccVersion` is the version when that string last changed, not the snapshot version.** Citing it in the passport makes the corpus look years old. Take the snapshot version from the repo README's "as of v…" line.
- **Counting parts by `name.split('-')[0]` silently merges categories** (`system-` covers both `system-prompt-*` and `system-reminder-*`). Count explicit prefixes and reconcile the sum against the file total before publishing numbers.
- **HTML-rendered prompt pages can return a partial body with no truncation marker.** A line-numbered page that claims 221 lines came back with 92 and no "truncated" footer. Cross-check the parsed line count against the count printed on the page; if it disagrees, do not ship that file — use the source extraction instead.
- **The same corpus exists as a dozen forks.** A fork whose README is months behind the upstream one has silently frozen; always read the "as of v…(date)" line rather than trusting the repo name.
- **Grepping the parts tree returns dozens of hits; the answer lives in a handful of files read end-to-end.** A topic term lands in 80+ parts because every behaviour is smeared across section files. The rules that actually answer the question sit deep inside the coordinating file (the coordinator/worker prompt is ~17 KB, `skill-creator/SKILL.md` ~500 lines, an eval hill-climbing guide ~70 KB) — heads give the vocabulary, not the decision tables or the prohibitions.
- **Do not present a curated subset as complete.** 1300+ prompt parts include huge amounts of SDK/artifact/connector boilerplate; the passport must say what the workflow-relevant subset is and what was left out.
- **Two legitimate totals exist and they disagree.** "1982 files" (everything: scripts, schemas, skill assets) and "1572 `.md`" (prompt-bearing text) describe the same corpus. Pick one as the ledger denominator, say which, and carry the other as a separate line — a ledger "over 1982 files" beside a tree of 1572 markdown files reads as a lost file and buries the real finding.
- **Check staleness with git, not the unauthenticated GitHub API.** `api.github.com` starts answering `{"message": "API rate limit exceeded …"}` after a handful of calls, and that body reads like an empty repo if you only look for a commit list. `git ls-remote <url> HEAD` gives the head sha, `git clone --depth 1` gives a real tree, and `raw.githubusercontent.com/<repo>/main/README.md` gives the "as of v…" line — all without a token.
- **Diff every directory of the package, not just `skills/`.** In one check all 59 skill folders were byte-identical while four `agents/*.md` files carried real new clauses (a privacy rule about not leaking user details to outside services, fetch-reporting quote limits, a statusline git rule). Run `diff -rq` per directory — `skills/`, `agents/`, `output-styles/`, `utility-prompts/`, full dumps — and treat a commit titled after another vendor as "the Claude tree may still be untouched" until the diff says otherwise.
- **The leaked skills folder lags the prompt text.** An appended skill list inside `agents/*.md` can name a skill whose folder does not exist yet (entry text for a new `/approvals`-style skill present, `skills/<name>/SKILL.md` absent). Grep the agent prompts for those entries and check each against `skills/` before promising a port — for the lagging ones the only captured text is the one-line description.

## See also

- `references/sources.md` — source map: what each corpus gives, its layout, and the exact freshness checks.
- `references/corpus-topics.md` — topic → file map inside a Claude Code corpus (orchestration, skill self-improvement, memory, review, plan mode, permissions) plus what each prefix directory means.
- `references/porting-to-hermes-skills.md` — turning a harvested corpus into a working skill library: tool mapping table, frontmatter contract, compatibility classes, verification protocol.
- `scripts/build-corpus.sh` — clone + assemble the Claude Code corpus tree.
- `scripts/port-cc-skill.py` — port one or more source skill directories into a target library with a compatibility header (`--list` prints the available skills).
