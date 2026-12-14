# Agent import prompt (dry run)

Paste the block below into Claude Code, Cursor, Codex, Gemini CLI, or any LLM with file/shell access. It teaches the agent how to read this repo and report **exactly what would change on your machine**, without touching a single file or signing into a single service.

> **Safety guarantee:** the prompt is read-only. The agent is told not to install extensions, not to run `claude mcp add`, not to overwrite settings, not to open OAuth flows, and not to touch claude.ai connectors at all (those are account-bound and sometimes shared). Apply only after you review the plan.

---

```text
You are helping me import a development environment from the repo
https://github.com/preston176/personal-devkit (clone it to a temp dir if it's not
already local).

This is a DRY RUN. Do not modify any file on my system, do not install any
extension, do not add any MCP server, do not start any OAuth / `/mcp` /
`ctx7 setup` flow, do not send any data to remote services. Read-only
inspection plus a written plan — that is the entire scope of this turn.

IMPORTANT — account-bound MCP servers:
The "Remote (claude.ai connectors — OAuth)" table in `claude/config.md`
(Apollo.io, ClickUp, Google Drive, Slack, Gmail, Microsoft 365, SignNow,
Notion, monday.com, Linear, Intercom, HubSpot, Figma, Canva, Box, Atlassian,
Asana) is bound to the Anthropic account, not the machine. Accounts are
sometimes shared. **Skip these entirely** in both the dry-run analysis and
the apply plan — do not list them as "missing," do not generate `claude mcp
add` lines for them, do not suggest OAuth into them. They travel with the
account on their own; respect whatever the account owner has already set up.

Repo layout:
- vscode/{settings.json, keybindings.json, extensions.txt}
- rules/AGENTS.md (global rules for every AI tool)
- skills/ (own + vendored skills), mcp/servers.json (+ .env.example)
- claude/{config.md, skills.md} (Claude-only extras)
- scripts/{sync.sh, mcp_sync.py, install.sh, install-skills.sh, export.sh}
- agent/prompt.md, AGENTS.md (CLAUDE.md is a symlink to it), README.md

Steps:

1. Detect my OS and resolve the VS Code user directory:
   - macOS:   $HOME/Library/Application Support/Code/User
   - Linux:   $HOME/.config/Code/User
   - Windows: %APPDATA%\Code\User

2. Read every file in the repo under vscode/, rules/, mcp/, claude/, scripts/,
   agent/, plus README.md and AGENTS.md. Skim skills/ (folder names only).

3. Compare against my current machine WITHOUT changing anything:
   - Diff vscode/settings.json against my existing one (or note "no existing file").
   - Diff vscode/keybindings.json against my existing one.
   - Run `code --list-extensions` and compute: how many in vscode/extensions.txt
     are already installed, how many would be newly installed, and any I have
     that aren't in the repo (those would NOT be removed).
   - Run `./scripts/sync.sh --dry-run` (read-only by design) and include its
     output: which rule files would become symlinks to rules/AGENTS.md, which
     skills would be linked into ~/.agents/skills and ~/.claude/skills, and
     which MCP servers each installed tool (Claude, Codex, Cursor, Gemini,
     Copilot, Cline) would gain or change. If mcp/.env is missing, note which
     servers it skips and which values I need to provide.
   - Check whether `~/.claude/plugins/marketplaces/claude-plugins-official`
     exists.

4. Produce a single report with these sections:

   a. OS & resolved paths
   b. Backup commands I should run before any apply step (exact `cp` lines)
   c. vscode/settings.json diff summary (line counts + the most material changes)
   d. vscode/keybindings.json diff summary
   e. Extensions delta: { to_install: N, already_present: M, extra_on_my_machine: K }
      — list the names under each bucket, do not install
   f. sync.sh --dry-run output, grouped as rules / skills / MCP per tool,
      with a short note that claude.ai connectors are intentionally excluded
      because they ride with the Anthropic account.
   g. Skills delta: marketplace skills from scripts/install-skills.sh that are
      missing from ~/.agents/skills or ~/.claude/skills
   h. Rules / plugin marketplaces delta
   i. Apply plan: the ordered command list I would run if I approved, including
      `./scripts/install.sh`, creating mcp/.env, `./scripts/sync.sh`, and
      `./scripts/install-skills.sh`. Mark which servers need OAuth (composio,
      firecrawl, Neon). Do NOT include any step that
      touches claude.ai connectors.

5. Stop. Wait for me to say "apply" before doing anything in step 4i.

Hard rules:
- Never run `./scripts/install.sh`, `./scripts/install-skills.sh`,
  `./scripts/sync.sh` without `--dry-run`, `code --install-extension`,
  `claude mcp add`, `npx ctx7 setup`, or `/mcp` during this dry run.
- Never overwrite, delete, or rename any file under
  `~/Library/Application Support/Code/User/`,
  `~/.config/Code/User/`,
  `~/.claude/`, or `~/.claude.json`.
- Never authenticate to claude.ai connectors, Composio, Context7, or any
  third party. If an OAuth flow would be required to "verify" something,
  describe that fact in the plan instead of starting the flow.
- Never touch claude.ai connector configuration. The account-bound list
  above is off-limits — don't add, remove, re-auth, or even diagnose them.
- If you're unsure whether an action is read-only, skip it and note the
  uncertainty in the plan.
```

---

## After the dry run

Once you've reviewed the plan and want to apply:

```bash
./scripts/install.sh               # settings, keybindings, extensions
cp mcp/.env.example mcp/.env       # then fill in the values
./scripts/sync.sh                  # rules + skills + MCP into every AI tool
./scripts/install-skills.sh        # marketplace skills, own installers, REA/Ghidra
# then OAuth into composio, firecrawl and Neon in each tool (/mcp in Claude Code)
```
