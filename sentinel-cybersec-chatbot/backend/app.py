"""
app.py
-------
Flask web server for Sentinel. Exposes:

  GET  /                 -> serves the chat UI (frontend/index.html)
  POST /api/chat         -> { session_id, message } -> { reply }
  POST /api/reset        -> { session_id } -> clears that session's history
  GET  /api/health       -> simple health check

Run with:  python app.py   (after setting ANTHROPIC_API_KEY)
"""

import os
import uuid

from flask import Flask, request, jsonify, send_from_directory
from dotenv import load_dotenv

from chatbot import SentinelChatbot

load_dotenv()  # reads .env file if present, for local development

app = Flask(__name__, static_folder="../frontend", static_url_path="")

try:
    sentinel = SentinelChatbot()
except ValueError as e:
    # Defer the hard failure until a chat request actually comes in, so the
    # server can still start and serve the frontend with a helpful banner.
    sentinel = None
    _init_error = str(e)
else:
    _init_error = None


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "sentinel_ready": sentinel is not None})


@app.route("/api/chat", methods=["POST"])
def chat():
    if sentinel is None:
        return jsonify({"error": _init_error}), 503

    data = request.get_json(silent=True) or {}
    user_message = (data.get("message") or "").strip()
    session_id = data.get("session_id") or str(uuid.uuid4())

    if not user_message:
        return jsonify({"error": "Message cannot be empty."}), 400

    if len(user_message) > 4000:
        return jsonify({"error": "Message is too long (max 4000 characters)."}), 400

    try:
        reply = sentinel.get_reply(session_id, user_message)
    except RuntimeError as e:
        return jsonify({"error": str(e)}), 502

    return jsonify({"reply": reply, "session_id": session_id})


@app.route("/api/reset", methods=["POST"])
def reset():
    if sentinel is None:
        return jsonify({"error": _init_error}), 503

    data = request.get_json(silent=True) or {}
    session_id = data.get("session_id")
    if not session_id:
        return jsonify({"error": "session_id is required."}), 400

    sentinel.reset_session(session_id)
    return jsonify({"status": "reset"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
