import json
from unittest.mock import patch

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse

from .gemini import GeminiError
from .knowledge import build_system_prompt


class ChatbotApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.url = reverse("chatbot_message")

    def post(self, payload):
        return self.client.post(
            self.url, json.dumps(payload), content_type="application/json"
        )

    def test_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_empty_message(self):
        self.assertEqual(self.post({"message": "  "}).status_code, 400)

    def test_message_too_long(self):
        self.assertEqual(self.post({"message": "a" * 501}).status_code, 400)

    def test_invalid_json(self):
        r = self.client.post(self.url, "not json", content_type="application/json")
        self.assertEqual(r.status_code, 400)

    @patch("chatbot.views.ask_gemini", return_value="Hello!")
    def test_success_and_history_cleaning(self, mock_ask):
        r = self.post(
            {
                "message": "Hi",
                "history": [
                    {"role": "assistant", "content": "orphan"},
                    {"role": "hacker", "content": "x"},
                    {"role": "user", "content": "q1"},
                    {"role": "assistant", "content": "a1"},
                ],
            }
        )
        self.assertEqual(r.json(), {"ok": True, "reply": "Hello!"})
        self.assertEqual([h["content"] for h in mock_ask.call_args[0][0]], ["q1", "a1"])

    @patch("chatbot.views.ask_gemini", side_effect=GeminiError("timeout"))
    def test_api_failure(self, _):
        r = self.post({"message": "Hi"})
        self.assertEqual(r.status_code, 504)
        self.assertFalse(r.json()["ok"])

    @patch("chatbot.views.ask_gemini", return_value="ok")
    def test_rate_limit(self, _):
        codes = [self.post({"message": "Hi"}).status_code for _ in range(12)]
        self.assertEqual(codes[:10], [200] * 10)
        self.assertEqual(codes[10], 429)

    def test_system_prompt_has_real_links_and_services(self):
        prompt = build_system_prompt()
        self.assertIn("/services/#residential", prompt)
        self.assertIn("/contact/#send-message", prompt)
        self.assertIn("Architectural Plans & Approvals", prompt)

    @override_settings(GEMINI_API_KEY="")
    def test_missing_key_gives_friendly_error(self):
        r = self.post({"message": "Hi"})
        self.assertEqual(r.status_code, 503)
        self.assertIn("contact us", r.json()["error"])


class ChatbotProxyTests(TestCase):
    def setUp(self):
        cache.clear()

    @override_settings(USE_X_FORWARDED_FOR=True)
    @patch("chatbot.views.ask_gemini", return_value="ok")
    def test_rate_limit_is_per_visitor_behind_the_proxy(self, _):
        url = reverse("chatbot_message")
        for i in range(15):  # 15 visitors, one message each, same proxy address
            r = self.client.post(
                url, json.dumps({"message": "Hi"}), content_type="application/json",
                REMOTE_ADDR="10.0.0.1", HTTP_X_FORWARDED_FOR=f"198.51.100.{i}",
            )
            self.assertEqual(r.status_code, 200)
