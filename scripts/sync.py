#!/usr/bin/env python3
"""Point every installed AI tool at this repo. Safe to re-run; anything replaced
goes to ~/.devkit-backups/<timestamp>/.

    python3 scripts/sync.py [all|rules|skills|mcp] [--dry-run]

  rules   rules/AGENTS.md -> each tool's rules file (symlink; Cursor gets a generated .mdc)
  skills  skills/* -> ~/.agents/skills (+ tools that don't read it); tool-installed skills -> ~/.agents/skills
  mcp     mcp/servers.json -> each tool's MCP config (adds/updates only)

Layout: POLICY here (what should happen) | devkit/tools.py DATA (where each tool
keeps things) | devkit/fs.py + devkit/mcp.py MECHANICS (how files are changed).
"""
import sys

if sys.version_info < (3, 11):
    sys.exit("sync.py needs Python 3.11+ (for tomllib)")

import argparse
import os
import time
from pathlib import Path

from devkit import mcp
from devkit import tools as registry
from devkit.fs import Fs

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


def sync_mcp(fs: Fs, home: Path, tools: list, environ: dict) -> None:
    print("🔌 MCP servers")
    servers, skipped = mcp.load_servers(SERVERS, ENV_FILE, environ)
    for name, reason in skipped:
        print(f"⚠️  skip {name}: {reason}")
    for tool in tools:
        if not tool.mcp:
            continue
        path = home / tool.mcp
        try:
            doc, current = mcp.read(path, tool.mcp_format)
            changes, unchanged = mcp.plan(current, servers, tool.mcp_format)
            marks = ", ".join(("~ " if n in current else "+ ") + n for n in changes) or "no changes"
            print(f"{'🔍' if fs.dry else '✅'} {tool.name}: {marks} ({unchanged} unchanged)")
            if changes and not fs.dry:
                mcp.write(fs, path, tool.mcp_format, doc, current, changes)
        except mcp.ConfigError as e:
            print(f"❌ {tool.name}: {e}")


def main(argv=None, home: Path | None = None, tools: list | None = None, environ: dict | None = None) -> None:
    parser = argparse.ArgumentParser(description="Point every installed AI tool at this repo.")
    parser.add_argument("step", nargs="?", default="all", choices=["all", "rules", "skills", "mcp"])
    parser.add_argument("--dry-run", "-n", action="store_true", help="show what would change, change nothing")
    args = parser.parse_args(argv)

    home = home or Path.home()
    environ = os.environ if environ is None else environ
    installed = [t for t in (tools or registry.TOOLS) if (home / t.home).is_dir()]
    fs = Fs(home, home / ".devkit-backups" / time.strftime("%Y%m%d-%H%M%S"), args.dry_run)

    if fs.dry:
        print("🔍 Dry run: nothing will be changed")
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
