#!/usr/bin/env bash
# Point every AI tool on this machine at this repo: one rules file, one skills
# folder, one MCP server list. Safe to re-run; anything it replaces is moved to
# ~/.devkit-backups/<timestamp>/ first.
#
#   ./scripts/sync.sh [all|rules|skills|mcp] [--dry-run]
#
# rules   rules/AGENTS.md is symlinked into Claude, Codex, Gemini, Copilot, Cline
#         (and ~/AGENTS.md). Cursor needs .mdc frontmatter, so it gets a generated
#         ~/.cursor/rules/AGENTS.mdc instead (re-run sync after editing the rules).
# skills  ~/.agents/skills is the shared folder: Codex, Cline, Gemini, Cursor and
#         Copilot read it natively. Own skills (skills/) are symlinked into it and
#         into ~/.claude/skills; skills that only exist in ~/.claude/skills
#         (Claude-only installers) are linked back into it.
# mcp     scripts/mcp_sync.py writes mcp/servers.json into each tool's config.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RULES="$REPO_ROOT/rules/AGENTS.md"
HUB="$HOME/.agents/skills"
export DEVKIT_BACKUP_DIR="$HOME/.devkit-backups/$(date +%Y%m%d-%H%M%S)"

DRY=0 WHAT=all
for arg in "$@"; do
  case "$arg" in
    --dry-run|-n) DRY=1 ;;
    all|rules|skills|mcp) WHAT="$arg" ;;
    *) echo "Usage: $0 [all|rules|skills|mcp] [--dry-run]" >&2; exit 1 ;;
  esac
done

# Rule files, relative to $HOME. Linked only where the parent folder exists (tool installed).
RULE_LINKS=(
  .claude/CLAUDE.md
  AGENTS.md
  .codex/AGENTS.md
  .gemini/GEMINI.md
  .copilot/copilot-instructions.md
  Documents/Cline/Rules/AGENTS.md
)
# Old per-tool copies whose content now lives in rules/AGENTS.md.
RETIRED=(
  .claude/rules/context7.md
  .cursor/rules/code-reuse.mdc
  .cursor/rules/context7.mdc
  Documents/Cline/Rules/code-reuse.md
)

run() { [ "$DRY" = 1 ] || "$@"; }  # the 🔗/💾 lines already say what would happen
short() { echo "~/${1#"$HOME"/}"; }

# Move whatever is at $1 into the backup dir, keeping its path relative to $HOME.
stash() {
  local bak="$DEVKIT_BACKUP_DIR/${1#"$HOME"/}"
  echo "💾 $(short "$1") → backup"
  run mkdir -p "$(dirname "$bak")"
  run mv "$1" "$bak"
}

# Make $2 a symlink to $1, stashing anything else already there.
link() {
  local src="$1" dst="$2"
  [ -L "$dst" ] && [ "$(readlink "$dst")" = "$src" ] && return 0
  if [ -e "$dst" ] || [ -L "$dst" ]; then stash "$dst"; fi
  run mkdir -p "$(dirname "$dst")"
  run ln -s "$src" "$dst"
  echo "🔗 $(short "$dst") → ${src#"$REPO_ROOT"/}"
}

sync_rules() {
  echo "📜 Rules"
  local f dst
  for f in "${RULE_LINKS[@]}"; do
    dst="$HOME/$f"
    [ -d "$(dirname "$dst")" ] || { echo "⏭️  $(short "$(dirname "$dst")") missing (tool not installed)"; continue; }
    link "$RULES" "$dst"
  done
  for f in "${RETIRED[@]}"; do
    dst="$HOME/$f"
    if [ -e "$dst" ] || [ -L "$dst" ]; then stash "$dst"; fi
  done
  if [ -d "$HOME/.cursor" ]; then
    local mdc="$HOME/.cursor/rules/AGENTS.mdc" want
    want="$(printf -- '---\nalwaysApply: true\n---\n\n'; cat "$RULES")"
    if [ "$(cat "$mdc" 2>/dev/null)" != "$want" ]; then
      run mkdir -p "$(dirname "$mdc")"
      [ "$DRY" = 1 ] || printf '%s\n' "$want" > "$mdc"
      echo "📝 $(short "$mdc") (generated)"
    fi
  fi
}

sync_skills() {
  echo "🧠 Skills"
  local d name
  for d in "$REPO_ROOT"/skills/*/; do
    d="${d%/}" name="$(basename "$d")"
    link "$d" "$HUB/$name"
    [ -d "$HOME/.claude" ] && link "$d" "$HOME/.claude/skills/$name"
  done
  # Real folders only in ~/.claude/skills come from Claude-only installers
  # (impeccable, ui-ux-pro-max, Claude-BugHunter); expose them to every tool.
  # synced/ holds claude.ai account skills and stays Claude-only.
  for d in "$HOME"/.claude/skills/*/; do
    d="${d%/}" name="$(basename "$d")"
    [ -d "$d" ] || continue
    [ -L "$d" ] || [ "$name" = synced ] && continue
    [ -e "$HUB/$name" ] || [ -L "$HUB/$name" ] || link "$d" "$HUB/$name"
  done
  echo "✅ skills in sync"
}

sync_mcp() {
  echo "🔌 MCP servers"
  local args=()
  [ "$DRY" = 1 ] && args+=(--dry-run)
  python3 "$REPO_ROOT/scripts/mcp_sync.py" ${args[@]+"${args[@]}"}
}

[ "$DRY" = 1 ] && echo "🔍 Dry run: nothing will be changed"
case "$WHAT" in
  rules) sync_rules ;;
  skills) sync_skills ;;
  mcp) sync_mcp ;;
  all) sync_rules; sync_skills; sync_mcp ;;
esac
if [ -d "$DEVKIT_BACKUP_DIR" ]; then echo "💾 Backups in $(short "$DEVKIT_BACKUP_DIR")"; fi
