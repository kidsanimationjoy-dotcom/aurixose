import unittest
from aurixose.agent_brain import ArrowAgentBrain

class ArrowAgentBrainTests(unittest.TestCase):
    def setUp(self):
        self.brain = ArrowAgentBrain({"country":"Nigeria","age_group":"13-17","education":"Undergraduate"})

    def test_matches_factual_profile_field(self):
        self.assertEqual(self.brain.classify_label("What country do you live in?"), ("factual_profile","country"))

    def test_subjective_question_is_not_answered(self):
        self.assertEqual(self.brain.classify_label("What do you think about this brand?")[0], "subjective")

    def test_consent_is_not_automated(self):
        self.assertEqual(self.brain.classify_label("I agree to participate")[0], "consent")

    def test_verification_stops_agent(self):
        self.assertEqual(self.brain.classify_label("Complete the CAPTCHA")[0], "verification")

    def test_unknown_question_requires_review(self):
        self.assertEqual(self.brain.classify_label("Which product do you prefer?")[0], "unknown")

if __name__ == "__main__":
    unittest.main()
