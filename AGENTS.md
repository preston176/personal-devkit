# Agent instructions for this repo

(`CLAUDE.md` is a symlink to this file, so Claude Code reads it too.)

This repo is the user's AI dev environment for Claude Code, Codex, Cursor,
Gemini CLI, Copilot and Cline, plus VS Code. Setting it up, restoring it,
syncing, changing and undoing all follow one procedure:
**[`skills/devkit/SKILL.md`](./skills/devkit/SKILL.md). Read it and follow it.**
Its rules apply here too: dry run first, no invented or committed secrets, never
touch claude.ai connectors, no sign-ins on the user's behalf.

## Folder map

```
rules/AGENTS.md   the one global rules file, symlinked into every AI tool
skills/           own + vendored skills (incl. devkit), linked into ~/.agents/skills and ~/.claude/skills
mcp/              servers.json (every machine MCP server), .env.example (secrets template; real values in gitignored .env)
scripts/          sync.py        POLICY: what sync, undo and remove-mcp do (incl. git hooks)
                  devkit/tools.py DATA: where each tool keeps rules, skills, MCP config (edit to add a tool)
                  devkit/fs.py    MECHANICS: the only code that changes files (backups, manifest, dry-run)
                  devkit/mcp.py   MECHANICS: servers.json and every tool's MCP config format
                  test_sync.py    run after any change to scripts/
                  install-skills.sh (skill manifest), install.sh + export.sh (VS Code)
claude/           Claude-only extras: config.md (settings, plugins, launchers, REA), skills.md (skill tour)
vscode/           settings.json, keybindings.json, extensions.txt
.githooks/        pre-commit: prettier-formats staged vscode/*.json (sync.py hooks wires it)
```

When changing `scripts/`: keep policy, data and mechanics in their own files,
run `python3 scripts/test_sync.py`, then `./scripts/sync.py --dry-run`.
