import unittest
from aurixose.agent_brain import ArrowAgentBrain
class ArrowAgentBrainTests(unittest.TestCase):
 def setUp(self):
  self.brain=ArrowAgentBrain(); self.profile={"Country of residence":"Nigeria","Age group":"13-17","Preferred language":"English"}
 def test_country(self):
  d=self.brain.decide("What is your country of residence?",self.profile); self.assertEqual((d.category,d.proposed_value),("factual_profile","Nigeria"))
 def test_age(self):
  self.assertEqual(self.brain.decide("Select your age range",self.profile).proposed_value,"13-17")
 def test_opinion(self):
  self.assertEqual(self.brain.decide("What do you think about this product?",self.profile).category,"subjective")
 def test_consent(self):
  self.assertEqual(self.brain.decide("I agree to participate",self.profile).category,"consent")
 def test_verification(self):
  self.assertEqual(self.brain.decide("Complete the CAPTCHA",self.profile).category,"verification")
 def test_unknown(self):
  d=self.brain.decide("Which brand do you prefer?",self.profile); self.assertEqual(d.category,"unknown"); self.assertIsNone(d.proposed_value)
if __name__=="__main__": unittest.main()
