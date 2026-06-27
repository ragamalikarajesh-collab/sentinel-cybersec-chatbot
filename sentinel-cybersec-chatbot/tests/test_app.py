"""
test_app.py
------------
Tests for the Flask API layer in app.py. The SentinelChatbot instance
is monkeypatched with a fake so these tests don't need a real API key
or network access.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

import app as app_module  # noqa: E402


class TestFlaskApp(unittest.TestCase):
    def setUp(self):
        # Replace the real Sentinel instance with a fake so tests don't
        # need a real API key or hit the network.
        self.fake_sentinel = MagicMock()
        app_module.sentinel = self.fake_sentinel
        app_module._init_error = None
        self.client = app_module.app.test_client()

    def test_health_check(self):
        resp = self.client.get("/api/health")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.get_json()["sentinel_ready"])

    def test_chat_returns_reply(self):
        self.fake_sentinel.get_reply.return_value = "Always enable 2FA."
        resp = self.client.post("/api/chat", json={
            "message": "How do I secure my accounts?",
            "session_id": "abc123",
        })
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data["reply"], "Always enable 2FA.")
        self.assertEqual(data["session_id"], "abc123")

    def test_chat_generates_session_id_if_missing(self):
        self.fake_sentinel.get_reply.return_value = "Hi there."
        resp = self.client.post("/api/chat", json={"message": "Hello"})
        data = resp.get_json()
        self.assertTrue(len(data["session_id"]) > 0)

    def test_chat_rejects_empty_message(self):
        resp = self.client.post("/api/chat", json={"message": "   "})
        self.assertEqual(resp.status_code, 400)

    def test_chat_rejects_overly_long_message(self):
        resp = self.client.post("/api/chat", json={"message": "x" * 5000})
        self.assertEqual(resp.status_code, 400)

    def test_chat_handles_runtime_error_from_sentinel(self):
        self.fake_sentinel.get_reply.side_effect = RuntimeError("API unreachable")
        resp = self.client.post("/api/chat", json={"message": "Hello"})
        self.assertEqual(resp.status_code, 502)
        self.assertIn("API unreachable", resp.get_json()["error"])

    def test_reset_requires_session_id(self):
        resp = self.client.post("/api/reset", json={})
        self.assertEqual(resp.status_code, 400)

    def test_reset_calls_sentinel_reset(self):
        resp = self.client.post("/api/reset", json={"session_id": "abc123"})
        self.assertEqual(resp.status_code, 200)
        self.fake_sentinel.reset_session.assert_called_once_with("abc123")

    def test_chat_returns_503_if_sentinel_not_initialized(self):
        app_module.sentinel = None
        app_module._init_error = "No API key configured."
        resp = self.client.post("/api/chat", json={"message": "Hello"})
        self.assertEqual(resp.status_code, 503)


if __name__ == "__main__":
    unittest.main()
