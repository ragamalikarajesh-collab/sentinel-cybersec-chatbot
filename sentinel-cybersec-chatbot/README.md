# Sentinel — AI Cybersecurity Assistant

Sentinel is a multilingual, AI-powered chatbot focused on cybersecurity education and digital safety. It's backed by Claude (Anthropic's API), so it can hold a real, open-ended conversation about cybersecurity topics — not just match a fixed list of keywords — and responds in whatever language you write to it in.

> **Welcome message:** *"Welcome! How can I help secure your digital world."*

## What Sentinel does

- Explains cybersecurity concepts: phishing, malware, ransomware, encryption, firewalls, VPNs, social engineering, the OWASP Top 10, secure coding basics, and more.
- Gives practical, **defensive** advice: spotting phishing emails, creating strong passwords, what to do if an account is compromised, enabling 2FA, etc.
- Responds in the language you write in — it's powered by an LLM, so it isn't limited to a handful of hardcoded translations.
- Remembers context within a conversation (per browser session), so you can ask follow-up questions naturally.

## What Sentinel intentionally will NOT do

This is a public, educational project, so it's built with guardrails:
- It will not write working exploit code, malware, or step-by-step attack instructions for real systems that aren't yours.
- It will not generate phishing content meant to actually be sent to real people.
- It is not a substitute for professional incident response, a security audit, or law enforcement — for active breaches, it will tell you to also involve a professional.

See `backend/persona.py` for the exact system prompt and guardrails.

## Tech stack

- **Backend:** Python, Flask, [Anthropic API](https://docs.claude.com) (Claude)
- **Frontend:** Plain HTML/CSS/JS (no build step required)
- **Tests:** Python `unittest`, with the Anthropic client mocked so tests run free and offline

## Project structure

```
sentinel-cybersec-chatbot/
├── backend/
│   ├── app.py              # Flask server: routes for /api/chat, /api/reset, /api/health
│   ├── chatbot.py           # SentinelChatbot class: session history + Claude API calls
│   ├── persona.py            # System prompt defining Sentinel's behavior and guardrails
│   ├── requirements.txt
│   └── .env.example          # Template for your API key config
├── frontend/
│   └── index.html             # Chat UI (security-console themed, no framework needed)
├── tests/
│   ├── test_chatbot.py        # Unit tests for chatbot logic (mocked API)
│   └── test_app.py             # Unit tests for Flask routes (mocked chatbot)
└── README.md
```

## Setup

### 1. Get an API key
Create a key at [console.anthropic.com](https://console.anthropic.com/). Note that API usage is billed per request — check current pricing on the Anthropic site before heavy use.

### 2. Install dependencies
```bash
git clone https://github.com/<your-username>/sentinel-cybersec-chatbot.git
cd sentinel-cybersec-chatbot
pip install -r backend/requirements.txt
```

### 3. Configure your API key
```bash
cp backend/.env.example backend/.env
```
Then open `backend/.env` and replace `your-api-key-here` with your real key. **Never commit `.env` to git** — it's already in `.gitignore`.

### 4. Run the server
```bash
cd backend
python app.py
```
Open **http://localhost:5000** in your browser.

## Running tests

Tests mock the Anthropic API client, so no API key or internet connection is needed:
```bash
python -m unittest discover -s tests -v
```

## How the multilingual behavior works

Sentinel doesn't use translation tables or per-language hardcoded strings. Instead, the system prompt (in `persona.py`) instructs the underlying Claude model to always reply in the same language the user writes in. Since the model itself understands and generates many of the world's most widely spoken languages, this gives broad, natural multilingual coverage without extra engineering — though, like any LLM, quality is strongest in higher-resource languages (e.g. English, Spanish, Hindi, French, Mandarin, Arabic) and may be weaker for some low-resource or regional languages.

## Customizing Sentinel

- **Change its behavior/personality/scope:** edit the system prompt in `backend/persona.py`.
- **Change the model:** edit `MODEL_NAME` in `backend/chatbot.py`.
- **Change how much conversation history is kept:** edit `MAX_HISTORY_MESSAGES` in `backend/chatbot.py` (higher = more context but more tokens/cost per request).
- **Restyle the UI:** everything is in the single `frontend/index.html` file (CSS variables are defined at the top of the `<style>` block).

## Known limitations

- **Costs money to run.** Every message sent is a real API call billed to whoever owns the API key. There's no built-in spending cap — consider adding rate-limiting or a usage cap before deploying this publicly with your own key.
- **In-memory session storage.** Conversation history is stored in server memory (`backend/chatbot.py`), so it resets if the server restarts, and won't work correctly if you run multiple server instances behind a load balancer without adding shared session storage (e.g. Redis).
- **No user authentication.** Anyone who can reach the server can chat with Sentinel and consume your API budget. Add auth and/or rate-limiting before any public-facing deployment.
- **Not a security control itself.** Sentinel is an educational/advisory tool. It doesn't scan your systems, detect live threats, or take any defensive action — it answers questions.

## License

MIT — see `LICENSE`.
