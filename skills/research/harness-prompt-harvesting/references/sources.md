# Source map — harness prompts

## Claude Code

| Source | What it gives | Layout | Freshness signal |
|---|---|---|---|
| `Piebald-AI/claude-code-system-prompts` (MIT) | Every prompt string extracted from the compiled npm package, one file per part, with token counts and a per-release changelog (hundreds of versions) | `system-prompts/` (flat, ~1300 `.md` at the time of writing), `CHANGELOG.md`, `README.md` = annotated catalog with token counts | README "as of **v2.x.y (date)**" line; `git log -1` |
| `asgeirtj/system_prompts_leaks` | Bundled **skills** (real `SKILL.md` folders), sub-agent prompts, utility prompts, output styles, and full session dumps per model | `Anthropic/claude-code/{skills,agents,prompts,output-styles}/`, `claude-code-<model>.md` dumps; other vendors under sibling dirs (`OpenAI/`, `Cursor/`, `Google/`, `xAI/`, …) | repo commit date; newest files under `Anthropic/claude-code/` |
| `changelogs.core-directive.com/prompts` | Per-release **wire captures**: the `system` array and tool descriptions read out of the actual HTTP request, with per-line moved/identical markers between releases | `/prompts/<version>/system`, `/prompts/<version>/tools`, `/prompts/injected` | ledger lists every release with date and `moved / same` |
| `jujumilk3/leaked-system-prompts` | Single-file reproducible captures (harness version + model + how it was captured, on the wire) | `anthropic-claude-code_<date>.md` | capture date in filename and header |
| `zep-us/claude-system-prompt` | Cross-model extraction validated against Anthropic's published behaviour sections | `system-prompt/@claude-code/<version>-<model>.md` | version in filename |
| `harness.dtmont.com/claude-code/system-prompt/` | Source map: which chunk/offset each prompt section comes from, with flag conditions | HTML, sectioned by prompt block | capture version stated in header |

## Freshness checks that actually run

```bash
npm view @anthropic-ai/claude-code version          # current release of the harness
npm view @anthropic-ai/claude-code versions --json | tail -6   # release cadence
grep -m1 -o 'Claude Code v[0-9.]*' piebald/README.md           # snapshot version of the corpus
git -C piebald log -1 --date=iso --format='%ad %s'             # when the snapshot landed
claude --version                                              # what the user actually has
```

Cadence reference: the harness ships roughly a release every 1–3 days, so a corpus a week old can be dozens of versions behind — always print the delta rather than implying "latest".

### Staleness checks that need no token

```bash
git ls-remote https://github.com/<owner>/<repo>.git HEAD      # head sha, never rate-limited
git clone --depth 1 -q https://github.com/asgeirtj/system_prompts_leaks leaks
git -C leaks log -1 --format='%ad | %s' --date=iso            # what actually landed last
curl -s https://raw.githubusercontent.com/Piebald-AI/claude-code-system-prompts/main/README.md \
  | grep -m1 -o 'Claude Code v[0-9.]*'                        # snapshot version, no API call
diff -rq <corpus>/skills leaks/Anthropic/claude-code/skills   # per-directory staleness answer
```

A leaked-repo commit titled after another vendor (e.g. "Update Codex prompts") says nothing about the Claude tree — read the diff, not the commit message. Diff each directory separately; a byte-identical `skills/` routinely coexists with changed `agents/*.md`.

### Reading a release's real prompt delta

`/prompts/<version>` is the authoritative answer to "did the prompt change": a numbered change list ("19 changes since v2.1.331, landing in 20 of 20 prompts") that per change states whether it is behind a feature flag and in how many captures it landed, followed by a "Where each change landed" block naming the capture configurations, and a "Did not change" block listing the tool descriptions that are word-for-word identical.

The ledger's `+0 −0` belongs to a single capture arm: the plain default capture of the interactive arm is what stays byte-identical while a dozen flag-gated additions ride along in the flag-seeded, auto-mode and SDK captures. `/watch` then records documentation and flag readings that moved *after* the release shipped, which is why a build can still be growing days after its date.

## Layout of the Piebald-style corpus (prefix → meaning)

| Prefix | Meaning |
|---|---|
| `system-prompt-*` | Core prompt sections: `# System`, `# Doing tasks`, `# Using your tools`, git safety, tone, memory, plan mode |
| `system-reminder-*` | Blocks injected mid-conversation (the biggest group after `data-*`) |
| `tool-description-*` / `tool-parameter-*` | Per-tool prompt text and parameter notes |
| `agent-prompt-*` | Sub-agent and utility-agent prompts (Explore, Plan, review phases, classifiers, compaction) |
| `skill-*` | Prompt text belonging to bundled skills / slash commands |
| `data-*` | Tables and reference data pasted into prompts (model catalogs, SDK field docs, help text) |

Workflow-relevant subset worth calling out to the user: the `/code-review` phase files, `/batch` (parallel worktree agents), `/ship` and `/steward` (PR watch loops with explicit never-do lists), `/verify`, `/simplify`, `/security-review`, `skill-creator`, `workflow-authoring`, `consolidate-memory`, `deep-research`, `fewer-permission-prompts`.

## Other harnesses

The same recipe works unchanged — the repos above already carry OpenAI Codex, Cursor, Google Antigravity/Gemini, xAI Grok, Kimi, GLM, Qwen, MiniMax and DeepSeek corpora under sibling directories. Swap the npm package name for the current release check (`npm view @openai/codex version`, etc.) or read the vendor's own changelog page.

## Limits to state in the passport

- These are extractions from minified JS and intercepted traffic, not vendor publications.
- Many strings are interpolated at runtime (tool names, sub-agent list, env, git status, remote feature flags), so a live session's text differs slightly and conditionally.
- Sections gated behind feature flags or `USER_TYPE=ant` may be absent from a normal session.
- Prompt text churns every release; a corpus without a version stamp is unusable for diffing.
