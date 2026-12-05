import io
import json
import unittest
from unittest.mock import patch

from aurixose.agent_brain import ArrowAgentBrain


class ArrowAgentBrainTests(unittest.TestCase):
    def setUp(self):
        self.brain = ArrowAgentBrain()
        self.profile = {
            "Country of residence": "Nigeria",
            "Age group": "13-17",
            "Preferred language": "English",
            "City or region": "Ibadan",
        }

    def test_country(self):
        d = self.brain.decide("What is your country of residence?", self.profile)
        self.assertEqual((d.category, d.proposed_value), ("factual_profile", "Nigeria"))

    def test_country_alias(self):
        d = self.brain.decide("Which country do you currently live in?", self.profile)
        self.assertEqual(d.proposed_value, "Nigeria")

    def test_age(self):
        self.assertEqual(
            self.brain.decide("Select your age range", self.profile).proposed_value,
            "13-17",
        )

    def test_region(self):
        self.assertEqual(
            self.brain.decide("What city do you live in?", self.profile).proposed_value,
            "Ibadan",
        )

    def test_opinion(self):
        self.assertEqual(
            self.brain.decide("What do you think about this product?", self.profile).category,
            "subjective",
        )

    def test_consent(self):
        self.assertEqual(
            self.brain.decide("I agree to participate", self.profile).category,
            "consent",
        )

    def test_verification(self):
        self.assertEqual(
            self.brain.decide("Complete the CAPTCHA", self.profile).category,
            "verification",
        )

    def test_missing_profile_value(self):
        d = self.brain.decide("What is your highest education level?", self.profile)
        self.assertEqual(d.category, "factual_profile_missing")
        self.assertIsNone(d.proposed_value)

    def test_unknown_without_ollama(self):
        d = self.brain.decide("Which brand do you prefer?", self.profile)
        self.assertEqual(d.category, "subjective")
        self.assertIsNone(d.proposed_value)

    def test_local_model_can_match_semantic_variant(self):
        brain = ArrowAgentBrain(ollama_url="http://127.0.0.1:11434", timeout=1)
        response = io.BytesIO(json.dumps({
            "response": json.dumps({
                "category": "factual_profile",
                "profile_key": "Country of residence",
            })
        }).encode())
        with patch("urllib.request.urlopen", return_value=response) as mocked:
            d = brain.decide(
                "In which nation is your primary residence located?",
                self.profile,
            )
        self.assertEqual((d.category, d.proposed_value), ("factual_profile", "Nigeria"))
        request = mocked.call_args.args[0]
        sent = request.data.decode("utf-8")
        self.assertIn("Country of residence", sent)
        self.assertNotIn("Nigeria", sent)

    def test_model_cannot_invent_profile_key(self):
        brain = ArrowAgentBrain(ollama_url="http://127.0.0.1:11434", timeout=1)
        response = io.BytesIO(json.dumps({
            "response": json.dumps({
                "category": "factual_profile",
                "profile_key": "Favourite brand",
            })
        }).encode())
        with patch("urllib.request.urlopen", return_value=response):
            d = brain.decide("In which nation is your primary residence located?", self.profile)
        self.assertEqual(d.category, "unknown")
        self.assertIsNone(d.proposed_value)

    def test_remote_model_endpoint_is_never_called(self):
        brain = ArrowAgentBrain(ollama_url="https://example.com", timeout=1)
        with patch("urllib.request.urlopen") as mocked:
            d = brain.decide("In which nation is your primary residence located?", self.profile)
        mocked.assert_not_called()
        self.assertEqual(d.category, "unknown")

    def test_verification_precedes_local_model(self):
        brain = ArrowAgentBrain(ollama_url="http://127.0.0.1:11434", timeout=1)
        with patch("urllib.request.urlopen") as mocked:
            d = brain.decide("Please verify you are human and select your country", self.profile)
        mocked.assert_not_called()
        self.assertEqual(d.category, "verification")


if __name__ == "__main__":
    unittest.main()
