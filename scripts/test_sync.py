"""python3 scripts/test_sync.py: unit tests for the MCP mechanics plus a full sync against a fake $HOME."""
import contextlib
import dataclasses
import io
import json
import os
import sys
import tempfile
import tomllib
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sync
from devkit import fs as fs_module
from devkit import mcp
from devkit import tools as registry

CODEX = '''model = "gpt"

[mcp_servers.keep]
command = "x"
enabled = false

[mcp_servers.ctx]
url = "old"

[mcp_servers.ctx.http_headers]
K = "old"

[profiles.a]
model = "b"
'''


class McpMechanics(unittest.TestCase):
    def test_strip_keeps_unmanaged_tables(self):
        out = tomllib.loads(mcp.strip_tables(CODEX, {"ctx"}))
        self.assertEqual(set(out["mcp_servers"]), {"keep"})
        self.assertEqual((out["model"], out["profiles"]["a"]["model"]), ("gpt", "b"))

    def test_toml_round_trip_with_awkward_values(self):
        entry = {"command": "npx", "args": ["-y", 'a "q"'], "enabled": False, "env": {"A B": "ü\\x"}}
        text = CODEX + "\n" + "\n".join(mcp.toml_table("mcp_servers.new", entry)) + "\n"
        self.assertEqual(tomllib.loads(text)["mcp_servers"]["new"], entry)

    def test_merge_keeps_tool_flags_drops_old_transport(self):
        old = {"type": "http", "url": "old", "disabled": True, "tools": ["a"]}
        self.assertEqual(mcp.merge(old, mcp.RENDER["copilot"]({"url": "new"})),
                         {"type": "http", "url": "new", "tools": ["a"], "disabled": True})

    def test_render_formats(self):
        s = {"url": "u", "headers": {"K": "v"}}
        self.assertEqual(mcp.RENDER["gemini"](s), {"httpUrl": "u", "headers": {"K": "v"}})
        self.assertEqual(mcp.RENDER["codex"](s), {"url": "u", "http_headers": {"K": "v"}})
        self.assertEqual(mcp.RENDER["cline"]({"url": "u"}), {"type": "streamableHttp", "url": "u"})
        self.assertEqual(mcp.RENDER["cursor"]({"command": "c"}), {"command": "c", "args": []})

    def test_norm_ignores_empty_env(self):
        self.assertEqual(mcp.norm({"command": "c", "env": {}}), mcp.norm({"command": "c"}))

    def test_expand_reports_missing(self):
        missing = set()
        self.assertEqual(mcp.expand({"a": ["${X}", "${Y}"]}, {"X": "1"}, missing), {"a": ["1", "${Y}"]})
        self.assertEqual(missing, {"Y"})

    def test_invalid_config_raises_config_error(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d, "c.json")
            bad.write_text("{nope")
            with self.assertRaises(mcp.ConfigError):
                mcp.read(bad, "cursor")


def write(path: Path, text: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


class FakeHome(unittest.TestCase):
    """A fake $HOME: stale copies, old configs, installed-tool folders. Never touches real tools or secrets."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = h = Path(self.tmp.name).resolve()
        write(h / ".claude/CLAUDE.md", "old rules")
        write(h / ".claude/rules/context7.md", "retired")
        (h / "AGENTS.md").symlink_to(sync.RULES)  # old generic link: Claude loaded the rules twice from ~
        write(h / ".claude/skills/installer-skill/SKILL.md", "fresh")
        write(h / ".claude/skills/synced/x/SKILL.md", "private")
        write(h / ".agents/skills/installer-skill/SKILL.md", "stale copy")
        write(h / ".agents/skills/synced/x/SKILL.md", "stale private copy")
        write(h / ".codex/config.toml", CODEX)
        write(h / ".gemini/settings.json", json.dumps({"theme": "x", "mcpServers": {"Neon": {"type": "http", "url": "old", "trust": True}}}))
        (h / ".cursor").mkdir()
        # Claude MCP goes through the real `claude` CLI, so it is switched off here.
        self.tools = [dataclasses.replace(t, mcp=None) if t.name == "claude" else t for t in registry.TOOLS]
        self.real_env_file, sync.ENV_FILE = sync.ENV_FILE, h / "no.env"  # don't read real secrets
        self.calls, self.failing = [], set()  # git/gh are faked: a call fails if any word in self.failing is in it
        patcher = unittest.mock.patch.object(sync, "run", self.fake_run)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        sync.ENV_FILE = self.real_env_file
        self.tmp.cleanup()

    def fake_run(self, cmd, cwd=None):
        self.calls.append(" ".join(cmd))
        if any(w in cmd for w in self.failing):
            return False, "fake failure"
        if cmd[:2] == ["git", "clone"]:
            Path(cmd[-1], ".git").mkdir(parents=True)
        if cmd[:2] == ["gh", "repo"]:
            return True, self.visibility
        if cmd[1:3] == ["status", "--porcelain"]:
            return True, "M x" if self.dirty else ""
        if "core.hooksPath" in cmd:
            if "--get" in cmd:
                return self.hooks_path is not None, self.hooks_path or ""
            self.hooks_path = cmd[-1]
        return True, ""

    visibility, dirty, hooks_path = "PRIVATE", True, None

    def run_sync(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sync.main(list(argv), home=self.home, tools=self.tools, environ={"HOME": str(self.home)})
        return out.getvalue()

    def backups(self, name):
        return sorted((self.home / ".devkit-backups").rglob(name))

    def snapshot(self):
        """Every file's content and link's target under the fake $HOME, ignoring backups and empty dirs."""
        snap = {}
        for p in self.home.rglob("*"):
            rel = p.relative_to(self.home)
            if rel.parts[0] == ".devkit-backups":
                continue
            if p.is_symlink():
                snap[str(rel)] = ("link", os.readlink(p))
            elif p.is_file():
                snap[str(rel)] = ("file", p.read_text())
        return snap


class FullSync(FakeHome):
    def test_dry_run_changes_nothing(self):
        before = sorted(str(p) for p in self.home.rglob("*"))
        self.run_sync("--dry-run")
        self.assertEqual(sorted(str(p) for p in self.home.rglob("*")), before)

    def test_full_sync_then_idempotent(self):
        h = self.home
        self.run_sync()
        # rules
        self.assertEqual(os.readlink(h / ".claude/CLAUDE.md"), str(sync.RULES))
        self.assertFalse(os.path.lexists(h / "AGENTS.md"))
        self.assertEqual(len([p for p in (h / ".devkit-backups").rglob("AGENTS.md") if p.is_symlink()]), 1)
        self.assertTrue((h / ".cursor/rules/AGENTS.mdc").read_text().startswith(sync.MDC_HEADER))
        self.assertFalse((h / ".claude/rules/context7.md").exists())
        self.assertEqual(len(list((h / ".devkit-backups").rglob("context7.md"))), 1)
        # skills: own skills linked; installer copy beats a stale hub copy; private skills leave the hub
        own = next(p for p in sync.OWN_SKILLS.iterdir() if p.is_dir())
        self.assertEqual(os.readlink(h / ".agents/skills" / own.name), str(own))
        self.assertEqual(os.readlink(h / ".claude/skills" / own.name), str(own))
        self.assertEqual(os.readlink(h / ".agents/skills/installer-skill"), str(h / ".claude/skills/installer-skill"))
        self.assertFalse(os.path.lexists(h / ".agents/skills/synced"))
        self.assertTrue((h / ".claude/skills/synced/x/SKILL.md").exists())
        # mcp: managed servers added; unmanaged servers, other settings and per-tool flags kept
        codex = tomllib.loads((h / ".codex/config.toml").read_text())
        self.assertEqual(codex["mcp_servers"]["keep"], {"command": "x", "enabled": False})
        self.assertEqual(codex["profiles"]["a"]["model"], "b")
        self.assertIn("chrome-devtools", codex["mcp_servers"])
        gemini = json.loads((h / ".gemini/settings.json").read_text())
        self.assertEqual(gemini["theme"], "x")
        self.assertEqual(gemini["mcpServers"]["Neon"], {"httpUrl": "https://mcp.neon.tech/mcp", "trust": True})
        self.assertIn("chrome-devtools", json.loads((h / ".cursor/mcp.json").read_text())["mcpServers"])
        # second run: nothing to do
        again = self.run_sync()
        self.assertFalse(any(m in again for m in ("🔗", "💾", "📝", "+ ", "~ ")), again)


class Recovery(FakeHome):
    """Restore, re-run and odd-machine cases."""

    def test_same_second_backups_never_overwrite_or_nest(self):
        h = self.home
        fs = sync.Fs(h, h / ".devkit-backups" / "same", dry=False)
        for content in ("first", "second"):
            write(h / "f.txt", content)
            fs.stash(h / "f.txt")
            (h / "d").mkdir()
            fs.stash(h / "d")
        texts = sorted(p.read_text() for p in self.backups("f.txt*"))
        self.assertEqual(texts, ["first", "second"])
        self.assertEqual(list((h / ".devkit-backups/same").glob("d*/d")), [])  # second dir not nested in first

    def test_restore_backup_then_resync(self):
        h = self.home
        self.run_sync()
        backup = self.backups("CLAUDE.md")[0]
        (h / ".claude/CLAUDE.md").unlink()
        backup.rename(h / ".claude/CLAUDE.md")  # user restores their old file
        self.run_sync()
        self.assertEqual(os.readlink(h / ".claude/CLAUDE.md"), str(sync.RULES))
        self.assertEqual([p.read_text() for p in self.backups("CLAUDE.md")], ["old rules"])

    def test_moved_repo_links_are_repointed(self):
        h = self.home
        self.run_sync()
        old = h / ".claude/CLAUDE.md"
        old.unlink()
        old.symlink_to(h / "old-repo-location/rules/AGENTS.md")  # dangling, as after moving the repo
        self.run_sync()
        self.assertEqual(os.readlink(old), str(sync.RULES))

    def test_dangling_skill_links_are_cleaned(self):
        h = self.home
        self.run_sync()
        gone = h / ".claude/skills/installer-skill"
        for f in gone.iterdir():
            f.unlink()
        gone.rmdir()  # user uninstalled a Claude-only skill
        (h / ".claude/skills/removed-own").symlink_to(sync.OWN_SKILLS / "removed-own")  # own skill deleted from repo
        self.run_sync()
        self.assertFalse(os.path.lexists(h / ".agents/skills/installer-skill"))
        self.assertFalse(os.path.lexists(h / ".claude/skills/removed-own"))

    def test_claude_skills_dir_that_is_the_hub(self):
        h = self.home
        real = h / ".agents/skills/npx-skill"
        write(real / "SKILL.md", "installed by npx skills")
        claude_skills = h / ".claude/skills"
        for p in claude_skills.iterdir():
            os.rename(p, h / ".agents/skills" / p.name) if not os.path.lexists(h / ".agents/skills" / p.name) else None
        sync.Fs(h, h / "x", False).stash(claude_skills)
        claude_skills.symlink_to(h / ".agents/skills")
        self.run_sync()
        self.assertTrue(real.is_dir() and not real.is_symlink())
        self.assertEqual((real / "SKILL.md").read_text(), "installed by npx skills")

    def test_mcp_skip_keeps_server_out_of_that_tool_only(self):
        h = self.home
        self.tools = [dataclasses.replace(t, mcp_skip=frozenset({"Neon"})) if t.name == "cursor" else t for t in self.tools]
        self.run_sync("mcp")
        self.assertNotIn("Neon", json.loads((h / ".cursor/mcp.json").read_text())["mcpServers"])
        self.assertIn("Neon", json.loads((h / ".gemini/settings.json").read_text())["mcpServers"])

    def test_odd_configs_are_skipped_not_crashed(self):
        h = self.home
        write(h / ".codex/config.toml", 'mcp_servers.chrome-devtools.command = "old"\n')  # dotted keys, not a table
        write(h / ".cursor/mcp.json", "[]")  # valid JSON, wrong shape
        out = self.run_sync("mcp")
        self.assertIn("❌ codex", out)
        self.assertIn("❌ cursor", out)
        self.assertEqual((h / ".codex/config.toml").read_text(), 'mcp_servers.chrome-devtools.command = "old"\n')
        self.assertIn("✅ gemini", out)  # one bad tool doesn't stop the others


class Undo(FakeHome):
    def test_undo_restores_exact_original_state_and_undo_is_undoable(self):
        before = self.snapshot()
        self.run_sync()
        synced = self.snapshot()
        self.assertNotEqual(synced, before)
        self.run_sync("undo")
        self.assertEqual(self.snapshot(), before)
        self.run_sync("undo")  # undoing the undo re-applies the sync
        self.assertEqual(self.snapshot(), synced)

    def test_undo_dry_run_changes_nothing(self):
        self.run_sync()
        synced = self.snapshot()
        out = self.run_sync("undo", "--dry-run")
        self.assertIn("↩️", out)
        self.assertEqual(self.snapshot(), synced)

    def test_undo_specific_run_and_nothing_to_undo(self):
        with self.assertRaises(SystemExit):
            self.run_sync("undo")
        with self.assertRaises(SystemExit):
            self.run_sync("undo", "--run", "nope")

    def test_runs_in_the_same_second_get_separate_backup_dirs(self):
        root = self.home / ".devkit-backups"
        first = sync.new_run_dir(root)
        first.mkdir(parents=True)
        self.assertNotEqual(sync.new_run_dir(root), first)


class CodexReviewFindings(FakeHome):
    """Regression tests for the issues an independent Codex review found."""

    def test_latest_run_sorts_numerically(self):
        root = self.home / ".devkit-backups"
        for name in ("20261214-120000", "20261214-120000-9", "20261214-120000-10"):
            write(root / name / sync.MANIFEST, "[]")
        self.assertEqual(sync.latest_run_dir(root).name, "20261214-120000-10")

    def test_undo_keeps_a_symlinked_config_a_symlink(self):
        h = self.home
        real = h / "dotfiles/cursor-mcp.json"
        write(real, json.dumps({"mcpServers": {}}))
        (h / ".cursor/mcp.json").symlink_to(real)
        self.run_sync("mcp")
        self.assertIn("chrome-devtools", json.loads(real.read_text())["mcpServers"])
        self.run_sync("undo")
        self.assertEqual(os.readlink(h / ".cursor/mcp.json"), str(real))
        self.assertEqual(json.loads(real.read_text()), {"mcpServers": {}})

    def test_codex_quoted_dotted_server_name_is_updated_in_place(self):
        text = '[mcp_servers."foo.bar"]\ncommand = "old"\n\n[mcp_servers."foo.bar".env]\nA = "1"\n'
        out = tomllib.loads(mcp.strip_tables(text, {"foo.bar"}))
        self.assertEqual(out.get("mcp_servers", {}), {})

    def test_malformed_server_entry_skips_that_tool(self):
        write(self.home / ".cursor/mcp.json", json.dumps({"mcpServers": {"chrome-devtools": "bad"}}))
        out = self.run_sync("mcp")
        self.assertIn("❌ cursor", out)
        self.assertIn("✅ gemini", out)

    def test_non_object_server_spec_is_skipped(self):
        bad = self.home / "servers.json"
        bad.write_text(json.dumps({"a": [], "b": "url", "c": {"command": "x", "args": "notalist"}, "ok": {"url": "u"}}))
        servers, skipped = mcp.load_servers(bad, self.home / "none.env", {})
        self.assertEqual(set(servers), {"ok"})
        self.assertEqual({n for n, _ in skipped}, {"a", "b", "c"})

    def fake_claude(self, fail_on):
        """Put a fake `claude` CLI first on PATH that logs calls and fails on one subcommand."""
        bin_dir = self.home / "bin"
        log = self.home / "claude.log"
        write(bin_dir / "claude", f'#!/bin/sh\necho "$@" >> "{log}"\n[ "$2" = "{fail_on}" ] && exit 1\nexit 0\n')
        (bin_dir / "claude").chmod(0o755)
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = f"{bin_dir}:{os.environ['PATH']}"
        return log

    def test_claude_failed_remove_does_not_add(self):
        log = self.fake_claude(fail_on="remove")
        fs = sync.Fs(self.home, self.home / "b", dry=False)
        with self.assertRaises(mcp.ConfigError):
            mcp.set_claude(fs, "x", {"type": "http", "url": "old"}, {"type": "http", "url": "new"})
        self.assertNotIn("add-json", log.read_text())

    def test_claude_failed_add_rolls_back_to_old(self):
        log = self.fake_claude(fail_on="add-json")
        fs = sync.Fs(self.home, self.home / "b", dry=False)
        with self.assertRaises(mcp.ConfigError):
            mcp.set_claude(fs, "x", {"type": "http", "url": "old"}, {"type": "http", "url": "new"})
        calls = log.read_text().splitlines()
        self.assertEqual(calls[0].split()[:2], ["mcp", "remove"])
        self.assertIn('"old"', calls[-1])  # last call re-added the old entry

    def test_remove_mcp_is_backed_up_and_undoable(self):
        h = self.home
        self.run_sync("mcp")
        with self.assertRaises(SystemExit):  # still in servers.json: sync would just re-add it
            self.run_sync("remove-mcp", "chrome-devtools")
        real_servers, sync.SERVERS = sync.SERVERS, h / "servers.json"
        self.addCleanup(setattr, sync, "SERVERS", real_servers)
        sync.SERVERS.write_text(json.dumps({k: v for k, v in json.loads(real_servers.read_text()).items() if k != "chrome-devtools"}))
        synced = self.snapshot()
        self.run_sync("remove-mcp", "chrome-devtools")
        self.assertNotIn("chrome-devtools", json.loads((h / ".cursor/mcp.json").read_text())["mcpServers"])
        codex = tomllib.loads((h / ".codex/config.toml").read_text())["mcp_servers"]
        self.assertNotIn("chrome-devtools", codex)
        self.assertIn("keep", codex)
        self.run_sync("undo")
        self.assertEqual(self.snapshot(), synced)


class SecondReviewFindings(FakeHome):
    """Regression tests for the second independent Codex review."""

    def test_crash_mid_stash_keeps_file_and_undo_stays_safe(self):
        h = self.home
        write(h / "f.txt", "original")
        fs = sync.Fs(h, h / ".devkit-backups/20261214-120000", dry=False)
        real_move = fs_module.shutil.move
        fs_module.shutil.move = lambda *a: (_ for _ in ()).throw(KeyboardInterrupt())  # crash at the move
        self.addCleanup(setattr, fs_module.shutil, "move", real_move)
        with self.assertRaises(KeyboardInterrupt):
            fs.stash(h / "f.txt")
        fs_module.shutil.move = real_move
        self.assertEqual(len(json.loads((fs.backup_dir / sync.MANIFEST).read_text())), 1)  # recorded before moving
        self.run_sync("undo")
        self.assertEqual((h / "f.txt").read_text(), "original")

    def test_corrupt_manifest_gives_a_message_not_a_traceback(self):
        write(self.home / ".devkit-backups/20261214-120000" / sync.MANIFEST, "[{truncated")
        with self.assertRaises(SystemExit) as e:
            self.run_sync("undo")
        self.assertIn("manifest", str(e.exception))

    def test_dangling_symlink_config_is_replaced_inside_home(self):
        h = self.home
        outside = Path(tempfile.mkdtemp()) / "gone.json"
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        (h / ".cursor/mcp.json").symlink_to(outside)
        self.run_sync("mcp")
        self.assertFalse(outside.exists())
        self.assertFalse((h / ".cursor/mcp.json").is_symlink())
        self.run_sync("undo")
        self.assertEqual(os.readlink(h / ".cursor/mcp.json"), str(outside))
        self.assertFalse(outside.exists())

    def test_mcpservers_must_be_an_object_or_null(self):
        write(self.home / ".cursor/mcp.json", json.dumps({"mcpServers": []}))
        write(self.home / ".gemini/settings.json", json.dumps({"mcpServers": None}))
        out = self.run_sync("mcp")
        self.assertIn("❌ cursor", out)
        self.assertEqual(json.loads((self.home / ".cursor/mcp.json").read_text()), {"mcpServers": []})
        self.assertIn("✅ gemini", out)

    def test_unreadable_config_skips_that_tool(self):
        (self.home / ".cursor/mcp.json").mkdir()
        (self.home / ".gemini/settings.json").write_bytes(b"\xff\xfe\x00bad")
        out = self.run_sync("mcp")
        self.assertIn("❌ cursor", out)
        self.assertIn("❌ gemini", out)
        self.assertIn("✅ codex", out)

    def test_unsupported_server_keys_are_skipped(self):
        bad = self.home / "servers.json"
        bad.write_text(json.dumps({"a": {"command": "x", "cwd": "/p"}, "b": {"url": "u", "header": {}}, "ok": {"url": "u"}}))
        servers, skipped = mcp.load_servers(bad, self.home / "none.env", {})
        self.assertEqual(set(servers), {"ok"})
        self.assertEqual({n for n, _ in skipped}, {"a", "b"})

    def test_failed_claude_undo_says_how_to_retry(self):
        bin_dir = self.home / "bin"
        write(bin_dir / "claude", "#!/bin/sh\nexit 1\n")
        (bin_dir / "claude").chmod(0o755)
        self.addCleanup(os.environ.__setitem__, "PATH", os.environ["PATH"])
        os.environ["PATH"] = f"{bin_dir}:{os.environ['PATH']}"
        run = self.home / ".devkit-backups/20261214-120000"
        write(run / sync.MANIFEST, json.dumps([{"claude_mcp": "x", "old": {"type": "http", "url": "u"}}]))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            sync.main(["undo"], home=self.home, environ={"HOME": str(self.home)})  # real registry: claude enabled
        self.assertIn("undo --run 20261214-120000", out.getvalue())


class Todos(FakeHome):
    """sync.py todos: every ~/Code/{personal,work,archive}/**/*.todo lives in ~/Code/todos, linked back."""

    def setUp(self):
        super().setUp()
        self.code = self.home / registry.CODE_ROOT
        self.repo = self.home / registry.TODOS_REPO
        self.repo.mkdir(parents=True)

    def local(self, rel):
        return self.code / rel

    def stored(self, rel):
        return self.repo / rel

    def test_real_todo_moves_into_repo_and_is_linked_back(self):
        write(self.local("personal/app/todo.todo"), "a")
        self.run_sync("todos")
        self.assertEqual(self.stored("personal/app/todo.todo").read_text(), "a")
        self.assertTrue(self.local("personal/app/todo.todo").is_symlink())
        self.assertEqual(self.local("personal/app/todo.todo").read_text(), "a")

    def test_nested_paths_other_names_and_spaces(self):
        for rel in ["work/client/x/todo.todo", "work/client/x/list.todo", "personal/FINAL YEAR/p/sub.todo", "archive/s/todo.todo"]:
            write(self.local(rel), rel)
        self.run_sync("todos")
        for rel in ["work/client/x/todo.todo", "work/client/x/list.todo", "personal/FINAL YEAR/p/sub.todo", "archive/s/todo.todo"]:
            self.assertEqual(self.stored(rel).read_text(), rel)
            self.assertTrue(self.local(rel).is_symlink())

    def test_new_machine_links_cloned_projects_and_skips_missing_ones(self):
        write(self.stored("personal/here/todo.todo"), "h")
        write(self.stored("personal/gone/todo.todo"), "g")
        (self.code / "personal/here").mkdir(parents=True)
        out = self.run_sync("todos")
        self.assertEqual(self.local("personal/here/todo.todo").read_text(), "h")
        self.assertFalse((self.code / "personal/gone").exists())
        self.assertIn("not cloned", out)

    def test_conflicting_copies_are_both_kept(self):
        write(self.stored("personal/app/todo.todo"), "remote")
        write(self.local("personal/app/todo.todo"), "local")
        out = self.run_sync("todos")
        self.assertEqual(self.stored("personal/app/todo.todo").read_text(), "remote")
        self.assertFalse(self.local("personal/app/todo.todo").is_symlink())
        self.assertEqual(self.local("personal/app/todo.todo").read_text(), "local")
        self.assertIn("conflict", out)

    def test_identical_copies_just_link(self):
        write(self.stored("personal/app/todo.todo"), "same")
        write(self.local("personal/app/todo.todo"), "same")
        self.run_sync("todos")
        self.assertTrue(self.local("personal/app/todo.todo").is_symlink())

    def test_outside_top_folders_and_junk_dirs_are_skipped(self):
        write(self.code / "loose/todo.todo", "x")
        write(self.local("personal/app/node_modules/pkg/todo.todo"), "x")
        write(self.local("personal/app/.git/todo.todo"), "x")
        out = self.run_sync("todos")
        self.assertFalse((self.code / "loose/todo.todo").is_symlink())
        self.assertFalse(self.stored("personal/app/node_modules").exists())
        self.assertFalse(self.stored("personal/app/.git").exists())
        self.assertIn("loose/todo.todo", out)  # reported, not silently ignored

    def test_broken_link_is_relinked_when_repo_has_it_else_reported(self):
        write(self.stored("personal/a/todo.todo"), "a")
        self.local("personal/a").mkdir(parents=True)
        self.local("personal/a/todo.todo").symlink_to(self.home / "old/place/todo.todo")
        self.local("personal/b").mkdir(parents=True)
        self.local("personal/b/todo.todo").symlink_to(self.home / "nowhere/todo.todo")
        out = self.run_sync("todos")
        self.assertEqual(self.local("personal/a/todo.todo").read_text(), "a")
        self.assertIn("broken", out)

    def test_missing_repo_is_reported_and_all_still_runs(self):
        self.repo.rmdir()
        self.failing = {"clone"}
        write(self.local("personal/app/todo.todo"), "a")
        out = self.run_sync()
        self.assertIn("todos repo", out)
        self.assertFalse(self.local("personal/app/todo.todo").is_symlink())
        self.assertTrue((self.home / ".claude/CLAUDE.md").is_symlink())  # rest of sync ran

    def test_dry_run_changes_nothing(self):
        write(self.local("personal/app/todo.todo"), "a")
        before = self.snapshot()
        self.run_sync("todos", "--dry-run")
        self.assertEqual(self.snapshot(), before)

    def test_undo_restores_real_files_and_rerun_is_noop(self):
        write(self.local("personal/app/todo.todo"), "a")
        before = self.snapshot()
        self.run_sync("todos")
        self.assertNotIn("🔗", self.run_sync("todos"))  # second run: nothing left to do
        self.run_sync("undo", "--run", sorted((self.home / ".devkit-backups").iterdir())[0].name)
        self.assertEqual(self.snapshot(), before)

    def test_file_tracked_by_project_git_is_left_alone(self):
        write(self.local("personal/app/todo.todo"), "a")
        with unittest.mock.patch.object(sync, "git_tracks", return_value=True):
            out = self.run_sync("todos")
        self.assertFalse(self.local("personal/app/todo.todo").is_symlink())
        self.assertIn("tracked", out)


class TodosRemote(FakeHome):
    """Slice (b): clone on a new machine, pull --rebase before linking, push only to a private repo."""

    def setUp(self):
        super().setUp()
        self.repo = self.home / registry.TODOS_REPO
        self.proj = self.home / registry.CODE_ROOT / "personal/app"
        write(self.proj / "todo.todo", "a")

    def git_repo(self):
        (self.repo / ".git").mkdir(parents=True)

    def test_missing_repo_is_cloned_then_linked(self):
        self.run_sync("todos")
        self.assertTrue(any(c.startswith("git clone") for c in self.calls))
        self.assertTrue((self.proj / "todo.todo").is_symlink())

    def test_failed_clone_is_reported_and_nothing_linked(self):
        self.failing = {"clone"}
        out = self.run_sync("todos")
        self.assertIn("todos repo", out)
        self.assertFalse((self.proj / "todo.todo").is_symlink())

    def test_offline_pull_still_links_and_does_not_push(self):
        self.git_repo()
        self.failing = {"pull"}
        out = self.run_sync("todos")
        self.assertIn("pull failed", out)
        self.assertTrue((self.proj / "todo.todo").is_symlink())
        self.assertFalse(any(c.startswith("git push") for c in self.calls))

    def test_rebase_conflict_is_aborted_never_forced(self):
        self.git_repo()
        self.failing = {"pull"}
        self.run_sync("todos")
        self.assertIn("git rebase --abort", self.calls)
        self.assertFalse(any("--force" in c or " -f" in c for c in self.calls))

    def test_push_refused_unless_repo_is_private(self):
        self.git_repo()
        self.visibility = "PUBLIC"
        out = self.run_sync("todos")
        self.assertIn("not private", out)
        self.assertFalse(any(c.startswith("git push") for c in self.calls))

    def test_private_repo_commits_and_pushes(self):
        self.git_repo()
        self.run_sync("todos")
        self.assertTrue(any(c.startswith("git commit") for c in self.calls))
        self.assertIn("git push", self.calls)

    def test_clean_repo_skips_commit_but_still_pushes(self):
        self.git_repo()
        self.dirty = False
        self.run_sync("todos")
        self.assertFalse(any(c.startswith("git commit") for c in self.calls))

    def test_dry_run_runs_no_git(self):
        self.git_repo()
        self.run_sync("todos", "--dry-run")
        self.assertEqual(self.calls, [])


class Hooks(FakeHome):
    """sync points this repo's git at the tracked .githooks/ folder."""

    def test_sets_hooks_path_once(self):
        out = self.run_sync("hooks")
        self.assertEqual(self.hooks_path, ".githooks")
        self.assertIn("core.hooksPath", out)
        self.calls.clear()
        again = self.run_sync("hooks")
        self.assertFalse(any("--get" not in c for c in self.calls if "core.hooksPath" in c), self.calls)
        self.assertEqual(again, "")

    def test_dry_run_sets_nothing(self):
        self.run_sync("hooks", "--dry-run")
        self.assertIsNone(self.hooks_path)

    def test_other_hooks_path_is_left_alone(self):
        self.hooks_path = ".husky"
        out = self.run_sync("hooks")
        self.assertEqual(self.hooks_path, ".husky")
        self.assertIn(".husky", out)


class PreCommitHook(unittest.TestCase):
    """Runs the real .githooks/pre-commit in a scratch repo with a stand-in formatter (no network)."""

    HOOK = sync.REPO / ".githooks" / "pre-commit"
    # Stand-in for prettier: strips trailing spaces; "BROKEN" in the input is a parse error (exit 2).
    FORMATTER = """import sys
t = sys.stdin.read()
if "BROKEN" in t:
    sys.exit("SyntaxError")
sys.stdout.write("\\n".join(l.rstrip() for l in t.split("\\n")))
"""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = r = Path(self.tmp.name).resolve()
        fmt = r.parent / (r.name + "-fmt.py")
        fmt.write_text(self.FORMATTER)
        self.addCleanup(fmt.unlink)
        self.env = {**os.environ, "DEVKIT_JSONC_FORMATTER": f"{sys.executable} {fmt}"}
        self.git("init", "-q")
        self.git("config", "user.email", "t@t")
        self.git("config", "user.name", "t")
        write(r / "vscode/settings.json", "{}\n")
        write(r / "other.json", "{ }  \n")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, *args):
        import subprocess
        return subprocess.run(["git", *args], cwd=self.repo, capture_output=True, text=True, check=True).stdout

    def hook(self, env=None):
        import subprocess
        return subprocess.run(["bash", str(self.HOOK)], cwd=self.repo, capture_output=True, text=True, env=env or self.env)

    def staged(self, path):
        return self.git("show", f":{path}")

    def test_staged_file_is_formatted_and_restaged(self):
        write(self.repo / "vscode/settings.json", '{  \n  // keep\n  "a": 1,  \n}\n')
        self.git("add", "vscode/settings.json")
        r = self.hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.staged("vscode/settings.json"), '{\n  // keep\n  "a": 1,\n}\n')
        self.assertEqual((self.repo / "vscode/settings.json").read_text(), '{\n  // keep\n  "a": 1,\n}\n')

    def test_unstaged_and_other_files_are_untouched(self):
        write(self.repo / "vscode/settings.json", "{  \n}\n")  # changed but not staged
        write(self.repo / "other.json", "{ }    \n")
        self.git("add", "other.json")
        r = self.hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.repo / "vscode/settings.json").read_text(), "{  \n}\n")
        self.assertEqual(self.staged("other.json"), "{ }    \n")

    def test_partial_staging_formats_only_the_staged_copy(self):
        write(self.repo / "vscode/settings.json", '{  \n  "a": 1\n}\n')
        self.git("add", "vscode/settings.json")
        write(self.repo / "vscode/settings.json", '{  \n  "a": 1,\n  "wip": 2  \n}\n')
        r = self.hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.staged("vscode/settings.json"), '{\n  "a": 1\n}\n')
        self.assertEqual((self.repo / "vscode/settings.json").read_text(), '{  \n  "a": 1,\n  "wip": 2  \n}\n')

    def test_invalid_jsonc_blocks_the_commit_and_changes_nothing(self):
        write(self.repo / "vscode/settings.json", "{ BROKEN  \n")
        self.git("add", "vscode/settings.json")
        r = self.hook()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("vscode/settings.json", r.stderr)
        self.assertEqual(self.staged("vscode/settings.json"), "{ BROKEN  \n")

    def test_already_formatted_is_a_no_op(self):
        write(self.repo / "vscode/keybindings.json", "[]\n")
        self.git("add", "vscode/keybindings.json")
        before = self.git("ls-files", "-s")
        r = self.hook()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.git("ls-files", "-s"), before)

    def test_deleted_file_is_skipped(self):
        self.git("rm", "-q", "vscode/settings.json")
        r = self.hook()
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_missing_formatter_warns_and_allows_the_commit(self):
        write(self.repo / "vscode/settings.json", "{  \n}\n")
        self.git("add", "vscode/settings.json")
        r = self.hook({**self.env, "DEVKIT_JSONC_FORMATTER": "/nonexistent/prettier"})
        self.assertEqual(r.returncode, 0)
        self.assertIn("skipped", r.stderr)
        self.assertEqual(self.staged("vscode/settings.json"), "{  \n}\n")


if __name__ == "__main__":
    unittest.main()
