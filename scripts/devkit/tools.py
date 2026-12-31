"""DATA ONLY: where each AI tool keeps its rules, skills and MCP config.

This is the one file to edit when adding or moving a tool. Paths are relative
to $HOME. A tool is skipped when its `home` folder does not exist.
"""
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    name: str
    home: str                      # folder whose existence means "installed"
    rules: str | None = None       # symlinked to rules/AGENTS.md
    rules_mdc: str | None = None   # generated copy with .mdc frontmatter (Cursor needs it)
    skills: str | None = None      # own skills folder, only for tools that don't read SKILLS_HUB
    mcp: str | None = None         # MCP config file
    mcp_format: str | None = None  # key into devkit.mcp.RENDER
    mcp_skip: frozenset = frozenset()  # servers.json names this tool already gets another way


# Shared skills folder. Codex, Cline, Gemini CLI, Cursor and Copilot read it natively.
SKILLS_HUB = ".agents/skills"

# Skill folders that belong to one account and must never be shared (claude.ai synced skills).
PRIVATE_SKILLS = {"synced"}

_VSCODE = "Library/Application Support/Code/User" if sys.platform == "darwin" else ".config/Code/User"
_CLINE_EXT = f"{_VSCODE}/globalStorage/saoudrizwan.claude-dev"

TOOLS = [
    Tool("claude", ".claude", rules=".claude/CLAUDE.md", skills=".claude/skills", mcp=".claude.json", mcp_format="claude",
         mcp_skip=frozenset({"Neon"})),  # the neon plugin ships its own Neon MCP server
    Tool("codex", ".codex", rules=".codex/AGENTS.md", mcp=".codex/config.toml", mcp_format="codex"),
    Tool("gemini", ".gemini", rules=".gemini/GEMINI.md", mcp=".gemini/settings.json", mcp_format="gemini"),
    Tool("copilot", ".copilot", rules=".copilot/copilot-instructions.md", mcp=".copilot/mcp-config.json", mcp_format="copilot"),
    Tool("cursor", ".cursor", rules_mdc=".cursor/rules/AGENTS.mdc", mcp=".cursor/mcp.json", mcp_format="cursor"),
    Tool("cline-rules", "Documents/Cline", rules="Documents/Cline/Rules/AGENTS.md"),
    Tool("cline-vscode", _CLINE_EXT, mcp=f"{_CLINE_EXT}/settings/cline_mcp_settings.json", mcp_format="cline"),
    Tool("cline-cli", ".cline", mcp=".cline/data/settings/cline_mcp_settings.json", mcp_format="cline"),
]

# Old per-tool rule copies whose content now lives in rules/AGENTS.md; moved to backup if found.
RETIRED_RULES = [
    "AGENTS.md",  # old generic ~/AGENTS.md link: Claude Code read it as well as ~/.claude/CLAUDE.md, loading the rules twice
    ".claude/rules/context7.md",
    ".cursor/rules/code-reuse.mdc",
    ".cursor/rules/context7.mdc",
    "Documents/Cline/Rules/code-reuse.md",
]

# Project todo files: every ~/Code/<TODO_FOLDERS>/**/*.todo is stored in the private
# TODOS_REPO at the same relative path and symlinked back into its project.
CODE_ROOT = "Code"
TODOS_REPO = "Code/todos"
TODO_FOLDERS = ("personal", "work", "archive")
TODO_SKIP_DIRS = {"node_modules", "vendor", "dist", "build", "target", "Pods", "venv"}  # plus any .dotdir
TODOS_REMOTE = "preston176/todos"  # GitHub repo; must be private, sync.py refuses to push otherwise
