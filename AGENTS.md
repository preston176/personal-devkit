# Agent instructions for this repo

(`CLAUDE.md` is a symlink to this file, so Claude Code reads it too.)

This repo is a personal VS Code + AI-agent setup (Claude Code, Codex, Cursor,
Gemini CLI, Copilot, Cline). People clone it onto a
fresh machine and ask an agent to "set it up for me." Your job in that scenario
is to act as a careful migrator, not an eager installer.

## Default behavior: dry run

Unless the user has explicitly said "apply" or "go ahead and install," treat
every request to import this repo as a **dry run**:

- Read files only. Do not modify anything outside this repo.
- Do not run `scripts/install.sh`, `scripts/sync.py` (without `--dry-run`),
  `code --install-extension`, `claude mcp add`, `npx ctx7 setup`, or `/mcp`
  OAuth flows. `./scripts/sync.py --dry-run` is read-only and safe.
- Do not authenticate to any third party (claude.ai connectors, Composio,
  Context7, etc.).
- Do not touch the claude.ai connectors listed in `claude/config.md` under
  "Remote (claude.ai connectors — OAuth)". Those are bound to the user's
  Anthropic account, not the machine, and accounts are sometimes shared.
- Produce a written plan with diffs, deltas, and the exact commands that
  *would* run. Stop and wait for approval before executing.

The canonical dry-run prompt lives in [`agent/prompt.md`](./agent/prompt.md).
If a user pastes it, follow it verbatim.

## Folder map

```
vscode/    settings.json, keybindings.json, extensions.txt — overwritten on apply
rules/     AGENTS.md: the one global rules file, symlinked into every AI tool
skills/    own + vendored skills (9), symlinked into ~/.agents/skills and ~/.claude/skills
mcp/       servers.json (every machine MCP server), .env.example (secrets template)
claude/    config.md (Claude-only: settings, plugins, launchers, REA), skills.md (skill tour)
agent/     prompt.md (the dry-run prompt)
scripts/   sync.py (policy) + devkit/{tools.py data, fs.py + mcp.py mechanics}, test_sync.py,
           install.sh (VS Code), install-skills.sh (skill manifest), export.sh

To add or move an AI tool, edit only scripts/devkit/tools.py, then run
python3 scripts/test_sync.py and ./scripts/sync.py --dry-run.
```

## When the user says "apply"

Walk through these in order, confirming after each:

1. Back up existing `settings.json` and `keybindings.json` to `*.backup.json`.
2. Run `./scripts/install.sh` (settings, keybindings, extensions).
3. Copy `mcp/.env.example` to `mcp/.env` and ask the user for each value
   (never invent or commit them).
4. Run `./scripts/sync.py --dry-run`, show the output, then `./scripts/sync.py`.
   It symlinks `rules/AGENTS.md` into every installed AI tool, links `skills/`
   into `~/.agents/skills` + `~/.claude/skills`, and writes `mcp/servers.json`
   into each tool's MCP config. Anything replaced goes to `~/.devkit-backups/`.
5. Run `./scripts/install-skills.sh` (marketplace skills via `npx skills add`,
   skillfish, impeccable, ui-ux-pro-max, Claude-BugHunter, then
   `sync.py skills`). On macOS arm64 it also sets up the REA MCP server
   with Ghidra 12.1.4 + JDK 21 (~570 MB download, Xcode build). Skips
   `context7-mcp` and `screen-demo` (see the script's footer notes).
6. Guide the user through OAuth for composio, firecrawl and Neon in each tool
   they use (`/mcp` in Claude Code). **Do not** add the claude.ai connectors;
   they ride with the Anthropic account.

Each step has side effects; confirm before each.

## When the user says "snapshot" or "sync my changes"

Run `./scripts/export.sh` (VS Code) from inside this repo, then commit and push.
Rules and own skills are symlinks into this repo, so their edits are already here.
A new MCP server goes into `mcp/servers.json`, then `./scripts/sync.py mcp`. Do not
auto-push without confirmation.
