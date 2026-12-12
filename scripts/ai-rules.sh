#!/usr/bin/env bash
# Sync global AI instruction files (Claude, Codex, Gemini, Copilot, Cursor, Cline)
# between $HOME and ai-rules/ in this repo. Paths are relative to $HOME.
#   ./scripts/ai-rules.sh export    copy from this machine into the repo
#   ./scripts/ai-rules.sh install   copy from the repo onto this machine (backs up changed files)

set -e

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RULES_DIR="$REPO_ROOT/ai-rules"

FILES=(
  .claude/CLAUDE.md
  .claude/rules/context7.md
  AGENTS.md
  .codex/AGENTS.md
  .gemini/GEMINI.md
  .copilot/copilot-instructions.md
  .cursor/rules/code-reuse.mdc
  .cursor/rules/context7.mdc
  Documents/Cline/Rules/code-reuse.md
)

case "$1" in
  export)
    for f in "${FILES[@]}"; do
      if [ -f "$HOME/$f" ]; then
        mkdir -p "$(dirname "$RULES_DIR/$f")"
        cp "$HOME/$f" "$RULES_DIR/$f"
        echo "✅ exported ~/$f"
      else
        echo "⏭️  missing ~/$f (skipped)"
      fi
    done
    ;;
  install)
    for f in "${FILES[@]}"; do
      src="$RULES_DIR/$f" dst="$HOME/$f"
      [ -f "$src" ] || { echo "⏭️  not in repo: $f"; continue; }
      if [ -f "$dst" ] && ! cmp -s "$src" "$dst"; then
        cp "$dst" "$dst.backup"
        echo "💾 backed up ~/$f to ~/$f.backup"
      fi
      mkdir -p "$(dirname "$dst")"
      cp "$src" "$dst"
      echo "✅ installed ~/$f"
    done
    ;;
  *)
    echo "Usage: $0 export|install" >&2
    exit 1
    ;;
esac
