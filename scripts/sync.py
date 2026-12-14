#!/usr/bin/env python3
"""Point every installed AI tool at this repo. Safe to re-run; anything replaced
goes to ~/.devkit-backups/<timestamp>/.

    python3 scripts/sync.py [all|rules|skills|mcp] [--dry-run]
    python3 scripts/sync.py undo [--run YYYYMMDD-HHMMSS] [--dry-run]
    python3 scripts/sync.py remove-mcp NAME [--dry-run]

  rules   rules/AGENTS.md -> each tool's rules file (symlink; Cursor gets a generated .mdc)
  skills  skills/* -> ~/.agents/skills (+ tools that don't read it); tool-installed skills -> ~/.agents/skills
  mcp     mcp/servers.json -> each tool's MCP config (adds/updates only)
  undo    reverse the latest run (or --run) from its backup manifest; undo is itself undoable
  remove-mcp  remove a server from every tool (delete it from servers.json first); undoable

Layout: POLICY here (what should happen) | devkit/tools.py DATA (where each tool
keeps things) | devkit/fs.py + devkit/mcp.py MECHANICS (how files are changed).
"""
import sys

if sys.version_info < (3, 11):
    sys.exit("sync.py needs Python 3.11+ (for tomllib)")

import argparse
import json
import os
from pathlib import Path

from devkit import mcp
from devkit import tools as registry
from devkit.fs import MANIFEST, Fs, latest_run_dir, new_run_dir

REPO = Path(__file__).resolve().parent.parent
RULES = REPO / "rules" / "AGENTS.md"
OWN_SKILLS = REPO / "skills"
SERVERS = REPO / "mcp" / "servers.json"
ENV_FILE = REPO / "mcp" / ".env"
MDC_HEADER = "---\nalwaysApply: true\n---\n\n"


def sync_rules(fs: Fs, home: Path, tools: list) -> None:
    print("📜 Rules")
    for tool in tools:
        if tool.rules:
            fs.link(RULES, home / tool.rules)
        if tool.rules_mdc:
            fs.write(home / tool.rules_mdc, MDC_HEADER + RULES.read_text())
    for rel in registry.RETIRED_RULES:
        fs.stash(home / rel)


def sync_skills(fs: Fs, home: Path, tools: list) -> None:
    print("🧠 Skills")
    hub = home / registry.SKILLS_HUB
    # A tool skills dir that is (a link to) the hub IS the hub; handling it twice would link skills to themselves.
    tool_dirs = [home / t.skills for t in tools if t.skills and (home / t.skills).resolve() != hub.resolve()]
    for d in [hub, *tool_dirs]:
        for entry in sorted(d.iterdir()) if d.is_dir() else []:
            if entry.is_symlink() and not entry.exists():  # skill uninstalled or removed from the repo
                fs.stash(entry)
    for skill in sorted(p for p in OWN_SKILLS.iterdir() if p.is_dir()):
        for d in [hub, *tool_dirs]:
            fs.link(skill, d / skill.name)
    # A real folder in a tool's own skills dir came from that tool's installer
    # (impeccable, ui-ux-pro-max, Claude-BugHunter) and is the copy it updates,
    # so the hub links to it; fs.link stashes any stale copy already in the hub.
    for tool_dir in tool_dirs:
        if not tool_dir.is_dir():
            continue
        for d in sorted(tool_dir.iterdir()):
            if d.name.startswith(".") or d.is_symlink() or not d.is_dir():
                continue
            if d.name in registry.PRIVATE_SKILLS:
                fs.stash(hub / d.name)
            else:
                fs.link(d, hub / d.name)


def for_each_mcp_config(fs: Fs, home: Path, tools: list, decide) -> None:
    """Read each tool's MCP config, apply decide(tool, current) -> (changes, note), report, write.
    A config that can't be read or safely written skips that tool only."""
    for tool in tools:
        if not tool.mcp:
            continue
        path = home / tool.mcp
        try:
            doc, current = mcp.read(path, tool.mcp_format)
            changes, note = decide(tool, current)
            marks = ", ".join(("- " if e is None else "~ " if n in current else "+ ") + n for n, e in changes.items())
            print(f"{'🔍' if fs.dry else '✅'} {tool.name}: {marks or 'no changes'}{note}")
            if changes and not fs.dry:
                mcp.write(fs, path, tool.mcp_format, doc, current, changes)
        except mcp.ConfigError as e:
            print(f"❌ {tool.name}: {e}")


def sync_mcp(fs: Fs, home: Path, tools: list, environ: dict) -> None:
    print("🔌 MCP servers")
    servers, skipped = mcp.load_servers(SERVERS, ENV_FILE, environ)
    for name, reason in skipped:
        print(f"⚠️  skip {name}: {reason}")

    def decide(tool, current):
        wanted = {n: s for n, s in servers.items() if n not in tool.mcp_skip}
        changes, unchanged = mcp.plan(current, wanted, tool.mcp_format)
        return changes, f" ({unchanged} unchanged)"

    for_each_mcp_config(fs, home, tools, decide)


def remove_mcp(fs: Fs, home: Path, tools: list, name: str) -> None:
    if name in json.loads(SERVERS.read_text()):
        sys.exit(f"{name} is still in mcp/servers.json; delete it there first, or the next sync adds it back")
    print(f"🔌 Removing MCP server {name}")
    for_each_mcp_config(fs, home, tools, lambda tool, current: ({name: None} if name in current else {}, ""))


def undo(fs: Fs, home: Path, tools: list, run_dir: Path) -> None:
    print(f"↩️  Undoing {fs.show(run_dir)}")
    claude = next((t for t in tools if t.mcp_format == "claude"), None)
    try:
        entries = json.loads((run_dir / MANIFEST).read_text())
    except (OSError, json.JSONDecodeError) as e:
        sys.exit(f"Can't read {run_dir / MANIFEST} ({e}); restore from that folder by hand")
    retry = f"once that's fixed, run: python3 scripts/sync.py undo --run {run_dir.name}"
    for entry in reversed(entries):
        if "claude_mcp" not in entry:
            fs.restore(entry, run_dir)
            continue
        name = entry["claude_mcp"]
        if not claude:
            print(f"⚠️  claude not installed; can't restore its MCP server {name} ({retry})")
            continue
        try:
            _, current = mcp.read(home / claude.mcp, "claude")
            print(f"↩️  claude MCP server {name}")
            if not fs.dry:
                mcp.set_claude(fs, name, current.get(name), entry["old"])
        except mcp.ConfigError as e:
            print(f"❌ claude: {e}; that server is unchanged ({retry})")


def main(argv=None, home: Path | None = None, tools: list | None = None, environ: dict | None = None) -> None:
    parser = argparse.ArgumentParser(description="Point every installed AI tool at this repo.")
    parser.add_argument("step", nargs="?", default="all", choices=["all", "rules", "skills", "mcp", "undo", "remove-mcp"])
    parser.add_argument("name", nargs="?", help="remove-mcp: the server to remove")
    parser.add_argument("--run", help="undo: backup folder name under ~/.devkit-backups (default: latest)")
    parser.add_argument("--dry-run", "-n", action="store_true", help="show what would change, change nothing")
    args = parser.parse_args(argv)

    home = home or Path.home()
    environ = os.environ if environ is None else environ
    installed = [t for t in (tools or registry.TOOLS) if (home / t.home).is_dir()]
    backups = home / ".devkit-backups"
    fs = Fs(home, new_run_dir(backups), args.dry_run)

    if fs.dry:
        print("🔍 Dry run: nothing will be changed")
    if args.step == "undo":
        run_dir = backups / args.run if args.run else latest_run_dir(backups)
        if not run_dir or not (run_dir / MANIFEST).exists():
            sys.exit(f"Nothing to undo: no {MANIFEST} in {run_dir or backups}")
        undo(fs, home, installed, run_dir)
    if args.step == "remove-mcp":
        if not args.name:
            parser.error("remove-mcp needs a server name")
        remove_mcp(fs, home, installed, args.name)
    if args.step in ("all", "rules"):
        sync_rules(fs, home, installed)
    if args.step in ("all", "skills"):
        sync_skills(fs, home, installed)
    if args.step in ("all", "mcp"):
        sync_mcp(fs, home, installed, environ)
    if fs.backed_up:
        print(f"💾 Backups in {fs.show(fs.backup_dir)}")


if __name__ == "__main__":
    main()
