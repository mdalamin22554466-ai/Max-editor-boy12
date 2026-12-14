import os
import unittest
from unittest.mock import patch

import ai_brain


class SalesAssistantTests(unittest.TestCase):
    def setUp(self):
        ai_brain.reset_history(123)

    def test_price_redirect_without_number_is_free_and_safe(self):
        with patch.object(ai_brain, "ADMIN_WHATSAPP", ""):
            answer = ai_brain.get_ai_reply(123, "দাম কত?")
        self.assertIn("অ্যাডমিন", answer)
        self.assertNotIn("wa.me/", answer)

    def test_price_redirect_with_number(self):
        with patch.object(ai_brain, "ADMIN_WHATSAPP", "01700111222"):
            answer = ai_brain.price_redirect_message()
        self.assertIn("https://wa.me/8801700111222", answer)

    def test_preset_definition(self):
        answer = ai_brain.get_ai_reply(123, "প্রিসেট কী?")
        self.assertIn("Lightroom preset", answer)

    def test_unknown_question_does_not_invent_product_facts(self):
        answer = ai_brain.get_ai_reply(123, "আপনার প্যাকে কতগুলো ফাইল আছে?")
        self.assertIn("অ্যাডমিনের সঙ্গে যোগাযোগ", answer)

    def test_empty_message(self):
        self.assertEqual(ai_brain.get_ai_reply(123, "   "), "")

    def test_reaction_cooldown(self):
        ai_brain._last_reaction.pop(123, None)
        self.assertIsNotNone(ai_brain.get_reaction_reply(123))
        self.assertIsNone(ai_brain.get_reaction_reply(123))


if __name__ == "__main__":
    unittest.main()
