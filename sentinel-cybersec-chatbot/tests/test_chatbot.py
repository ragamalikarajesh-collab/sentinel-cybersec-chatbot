"""
test_chatbot.py
-----------------
Unit tests for SentinelChatbot. The Anthropic API client is mocked so
these tests run offline, free of charge, and in CI without real
credentials.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock, patch
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from chatbot import SentinelChatbot  # noqa: E402


def make_fake_response(text: str):
    """Builds a fake Anthropic API response object matching the shape
    chatbot.py expects (response.content = list of blocks with .type/.text)."""
    block = SimpleNamespace(type="text", text=text)
    return SimpleNamespace(content=[block])


class TestSentinelChatbot(unittest.TestCase):
    def setUp(self):
        # Provide a dummy key so __init__ doesn't raise; the actual API
        # client itself is mocked per-test below.
        self.bot = SentinelChatbot(api_key="test-key-not-real")

    def test_get_reply_returns_text_from_api(self):
        fake_response = make_fake_response("Use a unique password for every account.")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        reply = self.bot.get_reply("session-1", "How do I create a strong password?")

        self.assertEqual(reply, "Use a unique password for every account.")
        self.bot.client.messages.create.assert_called_once()

    def test_history_persists_across_calls_in_same_session(self):
        fake_response = make_fake_response("Sure, here's more detail.")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        self.bot.get_reply("session-1", "What is phishing?")
        self.bot.get_reply("session-1", "Give me an example.")

        history = self.bot._get_history("session-1")
        # 2 user messages + 2 assistant replies = 4 entries
        self.assertEqual(len(history), 4)
        self.assertEqual(history[0]["role"], "user")
        self.assertEqual(history[1]["role"], "assistant")

    def test_sessions_are_isolated(self):
        fake_response = make_fake_response("Reply")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        self.bot.get_reply("session-A", "Hello from A")
        self.bot.get_reply("session-B", "Hello from B")

        history_a = self.bot._get_history("session-A")
        history_b = self.bot._get_history("session-B")

        self.assertEqual(history_a[0]["content"], "Hello from A")
        self.assertEqual(history_b[0]["content"], "Hello from B")

    def test_reset_session_clears_history(self):
        fake_response = make_fake_response("Reply")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        self.bot.get_reply("session-1", "Hello")
        self.assertTrue(len(self.bot._get_history("session-1")) > 0)

        self.bot.reset_session("session-1")
        self.assertEqual(self.bot._get_history("session-1"), [])

    def test_history_is_trimmed_to_max_length(self):
        fake_response = make_fake_response("Reply")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        for i in range(15):
            self.bot.get_reply("session-1", f"Message {i}")

        history = self.bot._get_history("session-1")
        from chatbot import MAX_HISTORY_MESSAGES
        self.assertLessEqual(len(history), MAX_HISTORY_MESSAGES)

    def test_empty_text_response_falls_back_gracefully(self):
        fake_response = make_fake_response("")
        self.bot.client.messages.create = MagicMock(return_value=fake_response)

        reply = self.bot.get_reply("session-1", "...")
        self.assertIn("couldn't generate", reply.lower())

    def test_missing_api_key_raises_value_error(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ValueError):
                SentinelChatbot(api_key=None)


if __name__ == "__main__":
    unittest.main()
