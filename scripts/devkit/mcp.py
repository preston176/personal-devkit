"""MECHANICS: MCP server lists and every tool's config format. No policy, no printing.

Flow: load_servers() -> read() -> plan() -> write().
Only servers in servers.json are added or updated; a tool's other servers and
its per-server flags (disabled, tools, enabled, trust, timeouts...) are kept.
"""
import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

from devkit.fs import Fs


class ConfigError(Exception):
    """A tool's config could not be read or safely written; that tool is left untouched."""


# Keys that say how to reach a server. Every other key on an existing entry is a per-tool flag to keep.
TRANSPORT = {"type", "command", "args", "env", "url", "httpUrl", "headers", "http_headers"}


# ---------- servers.json ----------

def load_env(env_file: Path, environ: dict) -> dict:
    """KEY=VALUE lines from env_file, overridden by non-empty environ values."""
    env = {}
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                env[key.strip()] = value.strip()
    env.update({k: v for k, v in environ.items() if v})
    return {k: v for k, v in env.items() if v}


def expand(value, env: dict, missing: set):
    """Replace ${NAME} in every string; names not in env are left as-is and added to missing."""
    if isinstance(value, str):
        def sub(m):
            if m[1] in env:
                return env[m[1]]
            missing.add(m[1])
            return m[0]
        return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", sub, value)
    if isinstance(value, list):
        return [expand(v, env, missing) for v in value]
    if isinstance(value, dict):
        return {k: expand(v, env, missing) for k, v in value.items()}
    return value


def _spec_problem(spec) -> str | None:
    """Why a servers.json entry can't be used, or None if it's well-formed."""
    if not isinstance(spec, dict):
        return "must be an object"
    if unknown := set(spec) - {"url", "headers", "command", "args", "env"}:
        return f"unsupported key {', '.join(sorted(unknown))} (allowed: url, headers, command, args, env)"
    if ("url" in spec) == ("command" in spec):
        return "needs exactly one of url or command"
    str_list = lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v)
    str_map = lambda v: isinstance(v, dict) and all(isinstance(x, str) for x in v.values())
    checks = {"url": lambda v: isinstance(v, str), "command": lambda v: isinstance(v, str),
              "args": str_list, "env": str_map, "headers": str_map}
    bad = [k for k, ok in checks.items() if k in spec and not ok(spec[k])]
    return f"wrong type for {', '.join(bad)}" if bad else None


def load_servers(servers_file: Path, env_file: Path, environ: dict) -> tuple[dict, list]:
    """Return ({name: spec}, [(name, reason)]) with ${VAR}s expanded; unusable servers are skipped, not guessed."""
    env, servers, skipped = load_env(env_file, environ), {}, []
    for name, spec in json.loads(servers_file.read_text()).items():
        missing = set()
        problem = _spec_problem(spec)
        spec = expand(spec, env, missing) if not problem else spec
        if problem:
            skipped.append((name, problem))
        elif missing:
            skipped.append((name, f"set {', '.join(sorted(missing))} in mcp/.env"))
        elif "command" in spec and os.path.isabs(spec["command"]) and not os.path.exists(spec["command"]):
            skipped.append((name, f"{spec['command']} not installed"))
        else:
            servers[name] = spec
    return servers, skipped


# ---------- per-tool formats: neutral spec -> that tool's entry ----------

def _opt(spec, key, as_key=None):
    return {as_key or key: spec[key]} if spec.get(key) else {}


def _stdio(spec, **extra):
    return {**extra, "command": spec["command"], "args": spec.get("args", []), **_opt(spec, "env")}


RENDER = {
    "claude": lambda s: {"type": "http", "url": s["url"], **_opt(s, "headers")} if "url" in s else _stdio(s, type="stdio"),
    "cursor": lambda s: {"url": s["url"], **_opt(s, "headers")} if "url" in s else _stdio(s),
    "gemini": lambda s: {"httpUrl": s["url"], **_opt(s, "headers")} if "url" in s else _stdio(s),
    "copilot": lambda s: {"type": "http", "url": s["url"], **_opt(s, "headers"), "tools": ["*"]} if "url" in s else {**_stdio(s, type="stdio"), "tools": ["*"]},
    "cline": lambda s: {"type": "streamableHttp", "url": s["url"], **_opt(s, "headers")} if "url" in s else _stdio(s, type="stdio"),
    "codex": lambda s: {"url": s["url"], **_opt(s, "headers", "http_headers")} if "url" in s else _stdio(s),
}


def merge(old: dict | None, rendered: dict) -> dict:
    """Rendered transport plus the old entry's per-tool flags (old flags win over defaults like tools)."""
    return {**rendered, **{k: v for k, v in (old or {}).items() if k not in TRANSPORT}}


def norm(entry: dict | None) -> dict:
    """Ignore empty transport fields (env: {}) so tools that write them don't look changed on every run."""
    return {k: v for k, v in (entry or {}).items() if not (k in TRANSPORT and v in ({}, None, ""))}


def plan(current: dict, servers: dict, fmt: str) -> tuple[dict, int]:
    """Return ({name: new_entry} for servers that differ from current, number unchanged)."""
    changes = {}
    for name, spec in servers.items():
        new = merge(current.get(name), RENDER[fmt](spec))
        if name not in current or norm(current[name]) != norm(new):
            changes[name] = new
    return changes, len(servers) - len(changes)


# ---------- read / write ----------

def _check_servers(path: Path, servers) -> dict:
    """The server map must be an object of objects; otherwise the tool is left untouched."""
    if servers is None:  # "mcpServers": null means none yet
        return {}
    if not isinstance(servers, dict) or not all(isinstance(e, dict) for e in servers.values()):
        raise ConfigError(f"{path}: MCP servers must be an object of objects")
    return servers


def read(path: Path, fmt: str) -> tuple[object, dict]:
    """Return (whole document, {name: entry}). Missing or empty file -> empty document."""
    try:
        text = path.read_text() if path.exists() else ""
    except (OSError, UnicodeDecodeError) as e:  # a folder, no permission, not text
        raise ConfigError(f"can't read {path} ({e.__class__.__name__})")
    if fmt == "codex":
        try:
            return text, _check_servers(path, tomllib.loads(text).get("mcp_servers"))
        except tomllib.TOMLDecodeError as e:
            raise ConfigError(f"{path} is not valid TOML ({e})")
    try:
        doc = json.loads(text) if text.strip() else {}
    except json.JSONDecodeError as e:
        raise ConfigError(f"{path} is not valid JSON ({e})")
    if not isinstance(doc, dict):
        raise ConfigError(f"{path} must be a JSON object")
    servers = _check_servers(path, doc.get("mcpServers"))
    if fmt == "claude":  # Claude treats a missing type as stdio
        servers = {n: {"type": "stdio", **e} if "command" in e and "type" not in e else e for n, e in servers.items()}
    return doc, servers


def write(fs: Fs, path: Path, fmt: str, doc, current: dict, changes: dict) -> None:
    """Apply {name: entry} to one tool's config; an entry of None removes that server."""
    if fmt == "claude":
        for name, entry in changes.items():
            set_claude(fs, name, current.get(name), entry)
    elif fmt == "codex":
        fs.write(path, _codex_text(doc, current, changes))
    else:
        fs.write(path, json.dumps({**doc, "mcpServers": _apply(current, changes)}, indent=2, ensure_ascii=False) + "\n")


def _apply(current: dict, changes: dict) -> dict:
    return {n: e for n, e in {**current, **changes}.items() if e is not None}


def set_claude(fs: Fs, name: str, old: dict | None, new: dict | None) -> None:
    """Change Claude's user-scope server `name` from old to new (None = absent), recording old for undo.

    Through the CLI, not a file edit: running Claude sessions rewrite ~/.claude.json constantly.
    """
    if not shutil.which("claude"):
        raise ConfigError("claude CLI not on PATH")
    def claude(*args):
        r = subprocess.run(["claude", "mcp", *args], capture_output=True, text=True)
        return ((r.stderr or r.stdout).strip() or f"exit code {r.returncode}") if r.returncode else None

    fs.record({"claude_mcp": name, "old": old})
    if old is not None and (err := claude("remove", "-s", "user", name)):
        raise ConfigError(f"{name}: remove failed, left as it was ({err})")
    if new is not None and (err := claude("add-json", "-s", "user", name, json.dumps(new))):
        if old is not None:
            claude("add-json", "-s", "user", name, json.dumps(old))  # put the old one back
        raise ConfigError(f"{name}: {err}")


def _toml_key(key: str) -> str:
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else json.dumps(key)


def toml_table(prefix: str, d: dict) -> list[str]:
    """d as [prefix] plus nested sub-tables. JSON strings, numbers, bools and arrays are valid TOML values."""
    out = [f"[{prefix}]"] + [f"{_toml_key(k)} = {json.dumps(v, ensure_ascii=False)}" for k, v in d.items() if not isinstance(v, dict)]
    for k, v in d.items():
        if isinstance(v, dict):
            out += [""] + toml_table(f"{prefix}.{_toml_key(k)}", v)
    return out


def strip_tables(text: str, names: set) -> str:
    """Drop [mcp_servers.<name>] and its sub-tables for each name; keep everything else verbatim."""
    out, skip = [], False
    for line in text.splitlines():
        m = re.match(r"^\s*\[([^\[\]]+)\]\s*(#.*)?$", line)
        if m:
            parts = [a or b or c for a, b, c in re.findall(r'"((?:[^"\\]|\\.)*)"|\'([^\']*)\'|([A-Za-z0-9_-]+)', m[1])]
            skip = len(parts) >= 2 and parts[0] == "mcp_servers" and parts[1] in names
        if not skip:
            out.append(line)
    return "\n".join(out).rstrip() + "\n"


def _codex_text(text: str, current: dict, changes: dict) -> str:
    new = strip_tables(text, set(changes))
    for name, entry in changes.items():
        if entry is not None:
            new += "\n" + "\n".join(toml_table(f"mcp_servers.{_toml_key(name)}", entry)) + "\n"
    try:  # e.g. servers written as dotted keys instead of [mcp_servers.x] tables can't be edited safely
        parsed = tomllib.loads(new).get("mcp_servers", {})
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"can't safely edit this config.toml ({e}); left untouched")
    if parsed != _apply(current, changes):  # never write TOML that doesn't round-trip to exactly what we meant
        raise ConfigError("generated TOML did not round-trip; left untouched")
    return new
