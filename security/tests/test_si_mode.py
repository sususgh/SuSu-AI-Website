import unittest
from security.si_mode import get_mode, set_si_mode, action_requires_confirmation

class SIModeTests(unittest.TestCase):
    def tearDown(self):
        set_si_mode(False)

    def test_standard_is_default(self):
        set_si_mode(False)
        self.assertEqual(get_mode().mode, "standard")

    def test_si_can_be_enabled_explicitly(self):
        state = set_si_mode(True)
        self.assertEqual(state.mode, "si")
        self.assertTrue(state.si_enabled)

    def test_safety_invariants_remain_in_si(self):
        state = set_si_mode(True)
        self.assertIn("prompt_injection_defense", state.safety_invariants)
        self.assertIn("secret_isolation", state.safety_invariants)
        self.assertTrue(action_requires_confirmation("publish_model"))
        self.assertTrue(action_requires_confirmation("send_message"))
        self.assertFalse(action_requires_confirmation("browser_read"))

if __name__ == "__main__":
    unittest.main()
