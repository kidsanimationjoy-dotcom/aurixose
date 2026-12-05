import unittest
from pathlib import Path
import ast

class V2SafetyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source=Path("aurixose_v2.py").read_text(encoding="utf-8")
        cls.tree=ast.parse(cls.source)
    def test_compiles(self): compile(self.source,"aurixose_v2.py","exec")
    def test_site_catalog_has_30_entries(self):
        ns={}; exec(compile(self.source,"aurixose_v2.py","exec"),ns)
        self.assertEqual(len(ns["SITES"]),30)
    def test_no_automatic_submit_api(self):
        lowered=self.source.lower()
        self.assertNotIn("locator('button[type=submit]').click",lowered)
        self.assertNotIn("captcha_solver",lowered)
    def test_rewards_are_manually_recorded(self):
        self.assertIn("record_reward",self.source)
    def test_pointer_is_a_full_arrow_not_dot(self):
        self.assertIn("<path d=",self.source)
        self.assertNotIn("border-radius:50%",self.source)

if __name__=="__main__": unittest.main()
