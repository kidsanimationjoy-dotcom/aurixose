import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class AgentIntegrationTests(unittest.TestCase):
    def test_desktop_ui_exposes_agent_controls(self):
        source = (ROOT / "aurixose" / "main.py").read_text(encoding="utf-8")
        self.assertIn("AI Arrow: analyse page", source)
        self.assertIn("AI Arrow: fill factual matches", source)
        self.assertIn("def analyze_with_arrow", source)
        self.assertIn("def apply_arrow_answers", source)

    def test_automatic_submit_controls_are_removed(self):
        source = (ROOT / "aurixose" / "main.py").read_text(encoding="utf-8")
        self.assertNotIn("Enable permitted auto-submit", source)
        self.assertNotIn("def enable_auto_submit_domain", source)

    def test_fill_path_does_not_submit(self):
        source = (ROOT / "aurixose" / "automation.py").read_text(encoding="utf-8")
        section = source.split("    def _fill_profile(", 1)[1].split("    def _begin_survey_if_clear", 1)[0]
        self.assertNotIn("submit.click", section)
        self.assertIn("Submission is left to you", section)

    def test_queue_does_not_start_or_submit_survey(self):
        source = (ROOT / "aurixose" / "automation.py").read_text(encoding="utf-8")
        section = source.split("    def _run_survey_queue(", 1)[1].split("    def _shutdown", 1)[0]
        self.assertNotIn("_begin_survey_if_clear(page)", section)
        self.assertIn("AURIXOSE never submits surveys automatically", section)

if __name__ == "__main__":
    unittest.main()
