#!/usr/bin/env bash
# Assemble a Claude Code prompt/skill corpus tree from the two live extractors.
# Usage: build-corpus.sh [out_zip_dir] [workdir]
# Prints the snapshot version vs the current npm release; leaves the unzipped
# tree for the agent to write README.md into and zip.
set -euo pipefail

OUT_DIR=${1:-$HOME}
WORK=${2:-${BH_AGENT_WORKSPACE:-/mnt/data/natan-storage/.hermes/cache/scratch}/cc-corpus}
STAMP="claude-code-instructions-$(date +%F)"
PKG="$WORK/pkg/$STAMP"

rm -rf "$PKG"
mkdir -p "$WORK/pkg"
cd "$WORK"

[ -d piebald ] || git clone --depth 1 -q https://github.com/Piebald-AI/claude-code-system-prompts.git piebald
[ -d leaks ]   || git clone --depth 1 -q https://github.com/asgeirtj/system_prompts_leaks.git leaks
# depth-1 clones are fine for reading; drop history so the zip stays small
rm -rf piebald/.git leaks/.git

CC=leaks/Anthropic/claude-code
mkdir -p "$PKG"/{skills,agents,utility-prompts,output-styles,system-prompt-parts,full-session-dumps}
cp -r "$CC"/skills/.          "$PKG/skills/"
cp -r "$CC"/agents/.          "$PKG/agents/"
cp -r "$CC"/prompts/.         "$PKG/utility-prompts/"
cp -r "$CC"/output-styles/.   "$PKG/output-styles/"
cp -r piebald/system-prompts/. "$PKG/system-prompt-parts/"
cp piebald/CHANGELOG.md "$PKG/CHANGELOG-extractor.md"
cp piebald/README.md    "$PKG/catalog-system-prompt-parts.md"
# two assembled full-request dumps, if present
for f in "$CC"/claude-code-fable-5.2.md "$CC"/claude-code-opus-5.5.md; do
  [ -f "$f" ] && cp "$f" "$PKG/full-session-dumps/"
done

# NOTE: piebald/tools/ holds extraction scripts (.mjs) - tool prompt text is
# already inside system-prompt-parts/tool-description-*.md. Do not copy tools/.

echo "package:        $PKG"
echo "corpus parts:   $(find "$PKG/system-prompt-parts" -name '*.md' | wc -l)"
echo "skills:         $(find "$PKG/skills" -name SKILL.md | wc -l)"
echo "snapshot:       $(grep -m1 -o 'Claude Code v[0-9.]*' piebald/README.md || echo unknown)"
echo "snapshot repo:  $(git -C . log -1 --date=short --format='%ad' 2>/dev/null || echo n/a)"
echo "npm latest:     $(npm view @anthropic-ai/claude-code version 2>/dev/null || echo 'npm unavailable')"
echo "local install:  $(claude --version 2>/dev/null || echo 'claude not installed')"

cd "$WORK/pkg"
rm -f "$STAMP.zip"
zip -qr -9 "$STAMP.zip" "$STAMP"
cp "$STAMP.zip" "$OUT_DIR/".
echo "archive:        $OUT_DIR/$STAMP.zip ($(du -h "$OUT_DIR/$STAMP.zip" | cut -f1))"
echo "sha256:         $(sha256sum "$OUT_DIR/$STAMP.zip" | cut -d' ' -f1)"
echo "Next: write README.md passport into $PKG, re-zip, then unzip -t to verify."
