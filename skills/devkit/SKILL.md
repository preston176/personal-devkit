---
name: devkit
description: Manual only; use solely when the user types /devkit or $devkit. Sets up, syncs or undoes their personal-devkit AI tool setup.
disable-model-invocation: true
argument-hint: "[setup | sync | status | undo]"
---

# /devkit $ARGUMENTS

Repo: https://github.com/preston176/personal-devkit. The engine is
`REPO/scripts/sync.py` (tested, re-runnable, backs up everything, undoable).
**Drive it; never hand-edit tool configs or redo what it does.**

**Find REPO:** the checkout this skill's folder resolves into (`skills/devkit` →
two levels up), else `~/Code/personal/personal-devkit`. If missing, ask, then
`git clone https://github.com/preston176/personal-devkit.git ~/Code/personal/personal-devkit`.

**Always:** dry run first and wait for a go-ahead · never invent, print or commit
secrets (they live only in gitignored `mcp/.env`) · never touch "claude.ai …"
connectors · never sign in for the user, tell them where · commit only when asked.

**No argument (just `/devkit`)?** Do nothing yet. Ask exactly this (as a
multiple-choice question if your tool has one) and wait for the answer:

> What should devkit do?
> 1. **setup**: set up or restore this machine
> 2. **sync**: push repo changes into every AI tool
> 3. **status**: show what's out of sync (changes nothing)
> 4. **undo**: reverse the last sync

Otherwise pick the section matching the argument. Unclear argument? Show the menu.

## setup (new or restored machine)
1. `git -C REPO pull --ff-only` (stop and ask if it fails). Need `python3` 3.11+
   (macOS: `brew install python`).
2. No `REPO/mcp/.env`? Copy `mcp/.env.example`, ask the user for each value.
   Blank = that server is skipped.
3. `python3 REPO/scripts/sync.py --dry-run` → summarize → go-ahead → run it.
4. Offer separately: `REPO/scripts/install-skills.sh` (marketplace skills; REA +
   Ghidra ~570 MB on macOS arm64) and `REPO/scripts/install.sh` (VS Code; back up
   `settings.json` + `keybindings.json` first).
5. Left by hand: sign in to composio, firecrawl, Neon in each tool; paste
   `REPO/rules/AGENTS.md` into Cursor → Settings → Rules → User Rules; restart agents.

## sync
`python3 REPO/scripts/sync.py [rules|skills|mcp|todos|hooks] --dry-run`, summarize, then run.
Rules and own skills are symlinks, so edits are already live; only new skills,
new tools and MCP changes need a sync.

**Todos:** `sync.py todos` keeps every `~/Code/{personal,work,archive}/**/*.todo` in the
private repo `preston176/todos` (cloned to `~/Code/todos` if missing), symlinked back into
each project. It commits, pulls with rebase, links, then pushes, and refuses to push if the
repo is not private. A pull conflict is aborted and reported, never forced.

**Changing MCP servers:** edit `REPO/mcp/servers.json` (`{"command","args","env"}`
or `{"url","headers"}`; secrets as `${NAME}` with the value in `mcp/.env` and an
empty `NAME=` in `mcp/.env.example`), then `sync.py mcp`. Never `claude mcp add`
by hand. Keep one out of a tool: `mcp_skip` in `REPO/scripts/devkit/tools.py`.
Removing one: delete it from `servers.json`, then `sync.py remove-mcp NAME --dry-run`
and `sync.py remove-mcp NAME` (every tool, backed up, undoable).

## undo
`sync.py undo --dry-run`, then `sync.py undo`. Reverses the latest run; again
re-applies. `--run <folder>` for an older run in `~/.devkit-backups/`. Folders
without `manifest.json` predate undo: restore those by hand.

## status
`python3 REPO/scripts/sync.py --dry-run` plus `git -C REPO status -s`; report drift.

## Other changes
New AI tool or path: edit only `REPO/scripts/devkit/tools.py`, run
`python3 REPO/scripts/test_sync.py`, then a dry run. VS Code into the repo:
`REPO/scripts/export.sh`.

## Reading output
`🔗` linked · `📝` written · `💾` backed up · `↩️` restored · `+`/`~` server
added/updated · `⏭️` tool not installed · `⚠️ skip` missing `.env` value or app ·
`❌` config left untouched (show the user the file and message). Still missing
something after a clean run? Restart that agent.
