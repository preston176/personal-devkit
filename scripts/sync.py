#!/usr/bin/env python3
"""Point every installed AI tool at this repo. Safe to re-run; anything replaced
goes to ~/.devkit-backups/<timestamp>/.

    python3 scripts/sync.py [all|rules|skills|mcp|todos|hooks] [--dry-run]
    python3 scripts/sync.py undo [--run YYYYMMDD-HHMMSS] [--dry-run]
    python3 scripts/sync.py remove-mcp NAME [--dry-run]

  rules   rules/AGENTS.md -> each tool's rules file (symlink; Cursor gets a generated .mdc)
  skills  skills/* -> ~/.agents/skills (+ tools that don't read it); tool-installed skills -> ~/.agents/skills
  mcp     mcp/servers.json -> each tool's MCP config (adds/updates only)
  todos   ~/Code/{personal,work,archive}/**/*.todo -> stored in ~/Code/todos, linked back; pull --rebase, push (private repo only)
  hooks   this repo's git -> .githooks/ (core.hooksPath); pre-commit formats vscode/*.json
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
import subprocess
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
HOOKS_DIR = ".githooks"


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
    # (impeccable, Claude-BugHunter) and is the copy it updates,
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


def git_tracks(path: Path) -> bool:
    """True if path's own project repo commits it (then it is that project's file, not ours)."""
    r = subprocess.run(["git", "-C", str(path.parent), "ls-files", "--error-unmatch", path.name], capture_output=True)
    return r.returncode == 0


def run(cmd: list[str], cwd: Path | None = None) -> tuple[bool, str]:
    """The one place sync.py runs git/gh (tests fake it). Never raises; (ok, output)."""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        return False, str(e)
    return r.returncode == 0, (r.stdout + r.stderr).strip()


def sync_hooks(fs: Fs) -> None:
    """Point this repo's git at the tracked .githooks/ so a fresh clone gets the pre-commit hook."""
    ok, current = run(["git", "-C", str(REPO), "config", "--get", "core.hooksPath"])
    if ok and current == HOOKS_DIR:
        return
    if ok and current:
        print(f"⚠️  git hooks: core.hooksPath is {current}, not {HOOKS_DIR}; left alone")
        return
    print(f"🪝 git hooks: core.hooksPath -> {HOOKS_DIR}")
    if not fs.dry:
        run(["git", "-C", str(REPO), "config", "core.hooksPath", HOOKS_DIR])


def commit_todos(repo: Path, message: str) -> None:
    ok, status = run(["git", "status", "--porcelain"], repo)
    if ok and status:
        run(["git", "add", "-A"], repo)
        run(["git", "commit", "-qm", message], repo)


def pull_todos(repo: Path) -> bool:
    """Commit local edits, then rebase onto the remote. On any failure undo the rebase, never force."""
    commit_todos(repo, "Update todos")
    ok, out = run(["git", "pull", "--rebase", "-q"], repo)
    if not ok:
        run(["git", "rebase", "--abort"], repo)
        print(f"⚠️  todos pull failed (offline or conflict; nothing pushed). Resolve in {repo}: {out[:200]}")
    return ok


def push_todos(repo: Path) -> None:
    commit_todos(repo, "Update todos")
    ok, vis = run(["gh", "repo", "view", registry.TODOS_REMOTE, "--json", "visibility", "-q", ".visibility"])
    if vis != "PRIVATE":
        print(f"❌ {registry.TODOS_REMOTE} is not private (or gh can't see it: {vis[:100]}); refusing to push")
        return
    ok, out = run(["git", "push"], repo)
    print("⬆️  todos pushed" if ok else f"⚠️  todos push failed: {out[:200]}")


def find_todos(root: Path, skip: Path) -> list[Path]:
    found = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in registry.TODO_SKIP_DIRS
                         and Path(dirpath, d) != skip)
        found += [Path(dirpath, f) for f in sorted(files) if f.endswith(".todo")]
    return found


def sync_todos(fs: Fs, home: Path) -> None:
    print("📋 Todos")
    code, repo = home / registry.CODE_ROOT, home / registry.TODOS_REPO
    if not repo.is_dir() and not fs.dry:
        ok, out = run(["git", "clone", "-q", f"https://github.com/{registry.TODOS_REMOTE}.git", str(repo)])
        print(f"⬇️  cloned {registry.TODOS_REMOTE}" if ok else f"⚠️  clone failed: {out[:200]}")
    if not repo.is_dir():
        print(f"⚠️  no todos repo at {fs.show(repo)}; clone {registry.TODOS_REMOTE} there, then run: sync.py todos")
        return
    online = (repo / ".git").is_dir() and not fs.dry and pull_todos(repo)
    rels = set()
    for p in find_todos(code, repo) if code.is_dir() else []:
        rel = p.relative_to(code)
        if rel.parts[0] in registry.TODO_FOLDERS:
            rels.add(rel)
        elif not p.is_symlink():
            print(f"⚠️  {fs.show(p)}: not under {'/'.join(registry.TODO_FOLDERS)}; skipped")
    rels |= {p.relative_to(repo) for p in find_todos(repo, repo)}
    for rel in sorted(rels):
        local, stored = code / rel, repo / rel
        if local.is_symlink():
            if local.exists() and local.resolve() == stored.resolve():
                continue
            if not stored.exists():
                print(f"⚠️  {fs.show(local)}: broken link and not in the todos repo; fix by hand")
                continue
            print(f"🩹 {fs.show(local)}: broken or stray link, relinking")
        elif local.exists():
            if git_tracks(local):
                print(f"⚠️  {fs.show(local)}: tracked by its project's git; skipped (git rm --cached it first)")
                continue
            if stored.exists() and stored.read_text() != local.read_text():
                print(f"⚠️  {fs.show(local)}: conflict with the todos repo copy; merge by hand, both kept")
                continue
            if not stored.exists():
                fs.write(stored, local.read_text())
        elif not local.parent.is_dir():
            print(f"⏭️  {rel.parent}: project not cloned here; skipped")
            continue
        fs.link(stored, local)
    if online:
        push_todos(repo)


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
    parser.add_argument("step", nargs="?", default="all", choices=["all", "rules", "skills", "mcp", "todos", "hooks", "undo", "remove-mcp"])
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
    if args.step in ("all", "todos"):
        sync_todos(fs, home)
    if args.step in ("all", "hooks"):
        sync_hooks(fs)
    if fs.backed_up:
        print(f"💾 Backups in {fs.show(fs.backup_dir)}")


if __name__ == "__main__":
    main()
