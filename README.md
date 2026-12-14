# personal-devkit

My personal dev environment for every AI coding tool I use (Claude Code, Codex, Cursor, Gemini CLI, Copilot, Cline) plus VS Code. One rules file, one skills folder and one MCP server list live here, and every tool is symlinked or synced to them, so a change made once shows up everywhere. Clone and feel at home on any machine in minutes.

## Folder layout

```
.
├── README.md                ← you are here
├── AGENTS.md                ← tells any agent how to treat this repo (dry-run-first)
├── CLAUDE.md                ← symlink to AGENTS.md, for Claude Code
│
├── rules/AGENTS.md          ← THE global rules file, symlinked into every AI tool
├── skills/                  ← my own + vendored skills, symlinked into ~/.agents/skills (+ ~/.claude/skills)
├── mcp/
│   ├── servers.json         ← every machine MCP server, written into every tool's config
│   └── .env.example         ← secrets template; copy to mcp/.env (gitignored)
│
├── vscode/                  ← settings.json, keybindings.json, extensions.txt (203)
├── claude/                  ← Claude-only extras: config.md (settings, plugins, launchers, REA), skills.md (skill tour)
├── agent/prompt.md          ← the dry-run import prompt to paste into any agent
│
└── scripts/
    ├── sync.py              ← POLICY: link rules + skills, write MCP configs for every tool (--dry-run first)
    ├── devkit/tools.py      ← DATA: where each tool keeps rules/skills/MCP (edit this to add a tool)
    ├── devkit/fs.py         ← MECHANICS: link / stash / write, with backups and dry-run
    ├── devkit/mcp.py        ← MECHANICS: servers.json + every tool's MCP config format
    ├── test_sync.py         ← python3 scripts/test_sync.py (full sync against a fake $HOME)
    ├── install-skills.sh    ← the skill manifest: marketplace, skillfish, own installers, REA/Ghidra
    ├── install.sh           ← restore vscode/ onto a new machine
    └── export.sh            ← snapshot VS Code back into the repo
```

## How each tool is wired

Source of truth: [`scripts/devkit/tools.py`](./scripts/devkit/tools.py). This table is a summary of it.

| | Rules | Skills | MCP |
|---|---|---|---|
| Claude Code | `~/.claude/CLAUDE.md` → `rules/AGENTS.md` | `~/.claude/skills/<own>` → `skills/` | `claude mcp add-json -s user` |
| Codex | `~/.codex/AGENTS.md` → `rules/AGENTS.md` | reads `~/.agents/skills` | `~/.codex/config.toml` |
| Gemini CLI | `~/.gemini/GEMINI.md` → `rules/AGENTS.md` | reads `~/.agents/skills` | `~/.gemini/settings.json` |
| Copilot CLI | `~/.copilot/copilot-instructions.md` → `rules/AGENTS.md` | reads `~/.agents/skills` | `~/.copilot/mcp-config.json` |
| Cline | `~/Documents/Cline/Rules/AGENTS.md` → `rules/AGENTS.md` | reads `~/.agents/skills` | `cline_mcp_settings.json` (VS Code + CLI) |
| Cursor | `~/.cursor/rules/AGENTS.mdc` (generated: `.mdc` needs frontmatter) | reads `~/.agents/skills` | `~/.cursor/mcp.json` |

`~/AGENTS.md` is also linked. Cursor's editor ignores `~/.cursor/rules` (only self-hosted workers read it), so paste `rules/AGENTS.md` into Cursor Settings → Rules → User Rules once. MCP sync only adds or updates the servers in `servers.json`; servers a tool has on its own stay, and per-tool flags (`disabled`, `tools`, `enabled`) are kept.

New to skills? Start with [`claude/skills.md`](./claude/skills.md): it walks every one I have, grouped by purpose, with the trigger phrase that fires it.

## Option A — Import with an AI agent (dry run by default)

Clone the repo, then paste the block below into Claude Code, Cursor, Codex, Gemini CLI, or any agent with file + shell access. It diffs this repo against your machine and tells you **exactly what would change** — without installing a single extension, adding a single MCP server, or opening a single OAuth window.

> Apply only after you've read the plan it produces.

Copy the prompt from [`agent/prompt.md`](./agent/prompt.md). [`AGENTS.md`](./AGENTS.md) (and its `CLAUDE.md` symlink) makes agents pick up the dry-run-first behavior automatically when this repo is opened.

## Option B — Just run the scripts

```bash
git clone https://github.com/preston176/personal-devkit.git
cd personal-devkit
cp mcp/.env.example mcp/.env      # fill in CONTEXT7_API_KEY etc.
./scripts/install.sh              # VS Code settings, keybindings, extensions
./scripts/sync.py --dry-run       # see what would change in every AI tool
./scripts/sync.py                 # rules + skills + MCP into every installed tool
./scripts/install-skills.sh       # marketplace skills + own installers + REA/Ghidra
```

Then OAuth into composio, firecrawl and Neon in each tool (`/mcp` in Claude Code). Re-run `./scripts/sync.py` after installing a new AI tool or editing `mcp/servers.json`. Anything it replaces is moved to `~/.devkit-backups/<timestamp>/`.

## Making changes

- **Rules or own skills:** edit them in this repo (or through any tool; they're symlinks). Every tool sees the change immediately. Commit and push.
- **MCP server:** add it to `mcp/servers.json`, run `./scripts/sync.py mcp`. Removing one from the file does not remove it from the tools; delete it there by hand.
- **VS Code:** `./scripts/export.sh`, then commit.

## Requirements

- VS Code with the `code` command on your PATH
  (`Cmd+Shift+P` → `Shell Command: Install 'code' command in PATH`)
- macOS or Linux (Windows works via WSL)
- `python3` 3.11+ for the MCP sync; any of the AI tools above (sync skips the ones that aren't installed)

## Handy bits

Format `vscode/settings.json` before committing:

```bash
jq . vscode/settings.json > tmp && mv tmp vscode/settings.json
```

Back up before restoring (the agent dry run already prints these for you):

```bash
cp "$HOME/Library/Application Support/Code/User/settings.json" settings.backup.json
cp "$HOME/Library/Application Support/Code/User/keybindings.json" keybindings.backup.json
```

Export a specific VS Code profile instead of the default one:

```bash
code --profile MyProfile --list-extensions > vscode/profile-extensions.txt
```
