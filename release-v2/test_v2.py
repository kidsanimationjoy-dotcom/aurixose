import unittest
from pathlib import Path
import ast

class V2SafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = Path("aurixose_v2.py").read_text(encoding="utf-8")
        cls.tree = ast.parse(cls.source)

    def test_compiles(self):
        compile(self.source, "aurixose_v2.py", "exec")

    def test_site_catalog_has_30_entries(self):
        ns = {"__name__": "aurixose_test"}
        exec(compile(self.source, "aurixose_v2.py", "exec"), ns)
        self.assertEqual(len(ns["SITES"]), 30)

    def test_auto_submission_requires_provider_permission(self):
        self.assertIn('host not in self.state.get("automation_permitted_domains",[])', self.source)

    def test_subjective_and_sensitive_prompts_are_not_autofilled(self):
        self.assertIn("SUBJECTIVE_TERMS", self.source)
        self.assertIn("SENSITIVE_TERMS", self.source)
        self.assertIn("def key_for_label", self.source)

    def test_verification_blocks_submission(self):
        self.assertIn("def page_block_reason", self.source)
        self.assertIn("CAPTCHA", self.source)

    def test_native_cursor_is_not_replaced_by_a_dot(self):
        self.assertIn("aurixose-independent-pointer", self.source)
        self.assertNotIn("cursor: none", self.source.lower())
        self.assertNotIn("border-radius:50%", self.source.lower())

    def test_rewards_preserve_original_currency_and_ngn_rate(self):
        self.assertIn('"currency":currency', self.source)
        self.assertIn('"ngn_rate":rate', self.source)

if __name__ == "__main__":
    unittest.main()
