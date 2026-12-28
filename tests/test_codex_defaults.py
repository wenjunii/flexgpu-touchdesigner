from __future__ import annotations

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

from tools import check_codex_defaults


@unittest.skipUnless(sys.version_info >= (3, 11), "requires tomllib")
class CodexDefaultsTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / ".codex" / "config.toml"
        self.config.parent.mkdir()

    def check(self, code):
        output = StringIO()
        with redirect_stdout(output):
            actual = check_codex_defaults.main(["--root", str(self.root)])
        self.assertEqual(actual, code)
        self.assertNotIn(str(self.root), output.getvalue())
        self.assertNotIn("private-marker", output.getvalue())
        return output.getvalue()

    def test_template_is_opt_in_and_preserves_the_mcp_table(self):
        template = Path(__file__).resolve().parents[1] / ".codex/config.toml.example"
        example = template.read_bytes()
        self.config.write_bytes(example)
        self.check(1)
        enabled = example.replace(b"# model =", b"model =").replace(
            b"# model_reasoning_effort =", b"model_reasoning_effort ="
        )
        self.config.write_bytes(enabled)
        self.check(0)
        self.assertEqual(self.config.read_bytes(), enabled)

    def test_only_top_level_values_count(self):
        self.config.write_text(
            'model = "gpt-6.3-astra"\nmodel_reasoning_effort = "private-marker"\n'
            '[mcp_servers.td-knowledge]\nmodel_reasoning_effort = "xhigh"\n',
            encoding="utf-8",
        )
        self.assertIn("model_reasoning_effort", self.check(1))

    def test_missing_or_invalid_config_is_not_created_or_repaired(self):
        self.check(2)
        self.assertFalse(self.config.exists())
        for raw in (b"private-marker = [", b"\xff"):
            self.config.write_bytes(raw)
            self.check(2)
            self.assertEqual(self.config.read_bytes(), raw)
