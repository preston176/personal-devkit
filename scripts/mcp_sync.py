#!/usr/bin/env python3
"""Write mcp/servers.json into every installed AI tool's MCP config.

Each tool only gets the servers listed in servers.json added or updated. Servers
that exist only in a tool's config are left alone, and per-tool flags on a
managed server (disabled, tools, enabled, trust, timeouts...) are kept.
shortcut: deleting a server from servers.json does not remove it from the tools; remove it by hand.

  python3 scripts/mcp_sync.py [--dry-run]
"""
import json, os, re, shutil, subprocess, sys, tempfile, time, tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
HOME = Path.home()
DRY = "--dry-run" in sys.argv
BACKUP_DIR = Path(os.environ.get("DEVKIT_BACKUP_DIR") or HOME / ".devkit-backups" / time.strftime("%Y%m%d-%H%M%S"))
# Keys that describe how to reach a server; everything else on an existing entry is a per-tool flag to keep.
TRANSPORT = {"type", "command", "args", "env", "url", "httpUrl", "headers", "http_headers", "cwd"}


def load_env():
    env = {}
    f = REPO / "mcp" / ".env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip()
    env.update({k: v for k, v in os.environ.items() if v})
    return {k: v for k, v in env.items() if v}


def expand(value, env, missing):
    if isinstance(value, str):
        def sub(m):
            if m[1] not in env:
                missing.add(m[1])
                return m[0]
            return env[m[1]]
        return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", sub, value)
    if isinstance(value, list):
        return [expand(v, env, missing) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, env, missing) for k, v in value.items()}
    return value


def load_servers():
    env, servers = load_env(), {}
    for name, spec in json.loads((REPO / "mcp" / "servers.json").read_text()).items():
        missing = set()
        spec = expand(spec, env, missing)
        if missing:
            print(f"⚠️  skip {name}: set {', '.join(sorted(missing))} in mcp/.env")
        elif ("url" in spec) == ("command" in spec):
            print(f"⚠️  skip {name}: needs exactly one of url or command")
        elif "command" in spec and os.path.isabs(spec["command"]) and not os.path.exists(spec["command"]):
            print(f"⚠️  skip {name}: {spec['command']} not installed")
        else:
            servers[name] = spec
    return servers


def opt(spec, key, as_key=None):
    return {as_key or key: spec[key]} if spec.get(key) else {}


# One renderer per tool format: neutral spec -> that tool's entry.
def stdio(spec, **extra):
    return {**extra, "command": spec["command"], "args": spec.get("args", []), **opt(spec, "env")}


RENDER = {
    "claude": lambda s: {"type": "http", "url": s["url"], **opt(s, "headers")} if "url" in s else stdio(s, type="stdio"),
    "cursor": lambda s: {"url": s["url"], **opt(s, "headers")} if "url" in s else stdio(s),
    "gemini": lambda s: {"httpUrl": s["url"], **opt(s, "headers")} if "url" in s else stdio(s),
    "copilot": lambda s: {"type": "http", "url": s["url"], **opt(s, "headers"), "tools": ["*"]} if "url" in s else {**stdio(s, type="stdio"), "tools": ["*"]},
    "cline": lambda s: {"type": "streamableHttp", "url": s["url"], **opt(s, "headers")} if "url" in s else stdio(s, type="stdio"),
    "codex": lambda s: {"url": s["url"], **opt(s, "headers", "http_headers")} if "url" in s else stdio(s),
}


def merge(old, rendered):
    """Rendered transport plus the old entry's per-tool flags (old flags win over rendered defaults like tools)."""
    return {**rendered, **{k: v for k, v in (old or {}).items() if k not in TRANSPORT}}


def norm(entry):
    """Ignore empty transport fields (env: {}) so tools that write them don't look changed on every run."""
    return {k: v for k, v in (entry or {}).items() if not (k in TRANSPORT and v in ({}, None, ""))}


def plan(tool, current, servers):
    """Return {name: new_entry} for servers that differ from current, and print the summary line."""
    changes, same = {}, 0
    for name, spec in servers.items():
        new = merge(current.get(name), RENDER[tool](spec))
        if name in current and norm(current[name]) == norm(new):
            same += 1
        else:
            changes[name] = new
    marks = [("~ " if n in current else "+ ") + n for n in changes]
    print(f"{'🔍' if DRY else '✅'} {tool}: {', '.join(marks) or 'no changes'} ({same} unchanged)")
    return changes


def backup(path):
    dst = BACKUP_DIR / path.relative_to(HOME)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dst)


def atomic_write(path, text):
    if path.exists():
        backup(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    if path.exists():
        os.chmod(tmp, path.stat().st_mode & 0o777)
    os.replace(tmp, path)


def sync_json(tool, path, servers):
    try:
        cfg = json.loads(path.read_text()) if path.exists() and path.read_text().strip() else {}
    except json.JSONDecodeError as e:
        print(f"❌ {tool}: {path} is not valid JSON ({e}); left untouched")
        return
    current = cfg.get("mcpServers") or {}
    changes = plan(tool, current, servers)
    if changes and not DRY:
        cfg["mcpServers"] = {**current, **changes}
        atomic_write(path, json.dumps(cfg, indent=2, ensure_ascii=False) + "\n")


def sync_claude(servers):
    # The CLI, not a direct file edit: running Claude sessions rewrite ~/.claude.json constantly.
    cfg = json.loads((HOME / ".claude.json").read_text()) if (HOME / ".claude.json").exists() else {}
    current = {n: {"type": "stdio", **e} if "command" in e and "type" not in e else e
               for n, e in (cfg.get("mcpServers") or {}).items()}
    for name, entry in plan("claude", current, servers).items():
        if DRY:
            continue
        if name in current:
            subprocess.run(["claude", "mcp", "remove", "-s", "user", name], capture_output=True)
        r = subprocess.run(["claude", "mcp", "add-json", "-s", "user", name, json.dumps(entry)], capture_output=True, text=True)
        if r.returncode:
            print(f"❌ claude: {name}: {(r.stderr or r.stdout).strip()}")


def toml_key(k):
    return k if re.fullmatch(r"[A-Za-z0-9_-]+", k) else json.dumps(k)


def toml_table(prefix, d):
    """Emit d as [prefix] plus nested sub-tables. JSON strings/arrays are valid TOML values."""
    out = [f"[{prefix}]"] + [f"{toml_key(k)} = {json.dumps(v, ensure_ascii=False)}" for k, v in d.items() if not isinstance(v, dict)]
    for k, v in d.items():
        if isinstance(v, dict):
            out += [""] + toml_table(f"{prefix}.{toml_key(k)}", v)
    return out


def strip_tables(text, names):
    """Drop [mcp_servers.<name>] and its sub-tables for each name."""
    out, skip = [], False
    for line in text.splitlines():
        m = re.match(r"^\s*\[([^\[\]]+)\]\s*(#.*)?$", line)
        if m:
            parts = [p.strip().strip('"') for p in m[1].split(".")]
            skip = len(parts) >= 2 and parts[0] == "mcp_servers" and parts[1] in names
        if not skip:
            out.append(line)
    return "\n".join(out).rstrip() + "\n"


def sync_codex(path, servers):
    text = path.read_text() if path.exists() else ""
    try:
        current = tomllib.loads(text).get("mcp_servers", {})
    except tomllib.TOMLDecodeError as e:
        print(f"❌ codex: {path} is not valid TOML ({e}); left untouched")
        return
    changes = plan("codex", current, servers)
    if not changes or DRY:
        return
    new = strip_tables(text, set(changes))
    for name, entry in changes.items():
        new += "\n" + "\n".join(toml_table(f"mcp_servers.{toml_key(name)}", entry)) + "\n"
    parsed = tomllib.loads(new).get("mcp_servers", {})  # refuse to write anything that doesn't round-trip
    if any(parsed.get(n) != e for n, e in changes.items()) or any(parsed.get(n) != current[n] for n in current if n not in changes):
        print(f"❌ codex: generated TOML did not round-trip; {path} left untouched")
        return
    atomic_write(path, new)


def main():
    servers = load_servers()
    vscode = HOME / ("Library/Application Support/Code/User" if sys.platform == "darwin" else ".config/Code/User")
    json_targets = [
        ("cursor", HOME / ".cursor", HOME / ".cursor/mcp.json"),
        ("gemini", HOME / ".gemini", HOME / ".gemini/settings.json"),
        ("copilot", HOME / ".copilot", HOME / ".copilot/mcp-config.json"),
        ("cline", vscode / "globalStorage/saoudrizwan.claude-dev", vscode / "globalStorage/saoudrizwan.claude-dev/settings/cline_mcp_settings.json"),
        ("cline", HOME / ".cline", HOME / ".cline/data/settings/cline_mcp_settings.json"),
    ]
    if shutil.which("claude"):
        sync_claude(servers)
    if (HOME / ".codex").is_dir():
        sync_codex(HOME / ".codex/config.toml", servers)
    for tool, tool_dir, path in json_targets:
        if tool_dir.is_dir():  # only tools installed on this machine
            sync_json(tool, path, servers)
    if BACKUP_DIR.exists():
        print(f"💾 previous configs backed up to {BACKUP_DIR}")


if __name__ == "__main__":
    main()
