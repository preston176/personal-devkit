"""python3 scripts/test_mcp_sync.py — checks the parts of mcp_sync.py that edit other tools' files."""
import sys, tomllib, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import mcp_sync as m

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


class T(unittest.TestCase):
    def test_strip_keeps_unmanaged_tables(self):
        out = tomllib.loads(m.strip_tables(CODEX, {"ctx"}))
        self.assertEqual(set(out["mcp_servers"]), {"keep"})
        self.assertEqual(out["profiles"]["a"]["model"], "b")
        self.assertEqual(out["model"], "gpt")

    def test_toml_round_trip(self):
        entry = {"command": "npx", "args": ["-y", 'a "q"'], "enabled": False, "env": {"A B": "ü\\x"}}
        text = m.strip_tables(CODEX, {"new"}) + "\n" + "\n".join(m.toml_table("mcp_servers.new", entry)) + "\n"
        self.assertEqual(tomllib.loads(text)["mcp_servers"]["new"], entry)

    def test_merge_keeps_tool_flags_drops_old_transport(self):
        old = {"type": "http", "url": "old", "disabled": True, "tools": ["a"]}
        new = m.merge(old, m.RENDER["copilot"]({"url": "new"}))
        self.assertEqual(new, {"type": "http", "url": "new", "tools": ["a"], "disabled": True})

    def test_render_formats(self):
        s = {"url": "u", "headers": {"K": "v"}}
        self.assertEqual(m.RENDER["gemini"](s), {"httpUrl": "u", "headers": {"K": "v"}})
        self.assertEqual(m.RENDER["codex"](s), {"url": "u", "http_headers": {"K": "v"}})
        self.assertEqual(m.RENDER["cline"]({"url": "u"}), {"type": "streamableHttp", "url": "u"})
        self.assertEqual(m.RENDER["cursor"]({"command": "c"}), {"command": "c", "args": []})

    def test_norm_ignores_empty_env(self):
        self.assertEqual(m.norm({"command": "c", "env": {}}), m.norm({"command": "c"}))

    def test_expand_reports_missing(self):
        missing = set()
        self.assertEqual(m.expand({"a": ["${X}", "${Y}"]}, {"X": "1"}, missing), {"a": ["1", "${Y}"]})
        self.assertEqual(missing, {"Y"})


if __name__ == "__main__":
    unittest.main()
