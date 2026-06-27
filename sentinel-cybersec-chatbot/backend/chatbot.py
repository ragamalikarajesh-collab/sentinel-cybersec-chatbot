"""
chatbot.py
-----------
Core logic for talking to the Claude API (Anthropic) to power Sentinel.

Why an LLM instead of keyword-matching:
A rule-based bot can only answer questions it was explicitly programmed
for, and can only "support" a handful of pre-translated phrases per
language. An LLM-backed bot can genuinely understand free-form
questions in many languages and respond naturally in kind, which is
what makes the "multilingual, answers anything cybersecurity-related"
goal realistic here.

This module is intentionally provider-light: swap_provider() shows how
you'd adapt this to OpenAI or another provider if you prefer - the
conversation-history and persona logic stays the same either way.
"""

import os
import logging
from anthropic import Anthropic, APIError, APIConnectionError, AuthenticationError

from persona import SENTINEL_SYSTEM_PROMPT

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sentinel")

MODEL_NAME = "claude-sonnet-4-6"
MAX_TOKENS = 1024
MAX_HISTORY_MESSAGES = 20  # keep last N messages so context doesn't grow unbounded


class SentinelChatbot:
    """Wraps an Anthropic API client and per-session conversation history."""

    def __init__(self, api_key: str | None = None):
        api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "No API key found. Set the ANTHROPIC_API_KEY environment variable "
                "(see .env.example)."
            )
        self.client = Anthropic(api_key=api_key)
        # session_id -> list of {"role": "user"|"assistant", "content": str}
        self._sessions: dict[str, list[dict]] = {}

    def _get_history(self, session_id: str) -> list[dict]:
        return self._sessions.setdefault(session_id, [])

    def reset_session(self, session_id: str) -> None:
        self._sessions[session_id] = []

    def get_reply(self, session_id: str, user_message: str) -> str:
        """
        Sends the user's message (plus recent history) to the Claude API
        and returns Sentinel's reply as plain text. Raises a RuntimeError
        with a user-safe message on failure (auth, network, etc.) so the
        Flask layer can show something sensible instead of a stack trace.
        """
        history = self._get_history(session_id)
        history.append({"role": "user", "content": user_message})

        # Trim history so requests stay bounded in size/cost
        trimmed = history[-MAX_HISTORY_MESSAGES:]

        try:
            response = self.client.messages.create(
                model=MODEL_NAME,
                max_tokens=MAX_TOKENS,
                system=SENTINEL_SYSTEM_PROMPT,
                messages=trimmed,
            )
        except AuthenticationError as e:
            logger.error("Authentication error calling Anthropic API: %s", e)
            raise RuntimeError(
                "Sentinel couldn't authenticate with the AI service. "
                "Check that ANTHROPIC_API_KEY is set correctly."
            ) from e
        except APIConnectionError as e:
            logger.error("Connection error calling Anthropic API: %s", e)
            raise RuntimeError(
                "Sentinel couldn't reach the AI service. Check your internet connection "
                "and try again."
            ) from e
        except APIError as e:
            logger.error("API error calling Anthropic API: %s", e)
            raise RuntimeError(
                "Sentinel's AI service returned an error. Please try again in a moment."
            ) from e

        reply_text = "".join(
            block.text for block in response.content if block.type == "text"
        ).strip()

        if not reply_text:
            reply_text = "I'm sorry, I couldn't generate a response to that. Could you rephrase?"

        history.append({"role": "assistant", "content": reply_text})
        self._sessions[session_id] = history[-MAX_HISTORY_MESSAGES:]

        return reply_text
