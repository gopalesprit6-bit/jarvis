# Jarvis - Personal AI Assistant

Jarvis is a personal assistant that runs on your own devices. It has no model of its own and no system architecture of its own. It is a coordinator and a pair of hands: it borrows thinking from the AI models on your devices and the internet, and it uses your tools - files, terminal, Kali Linux, VS Code, PDF tools, browser, phone.

Built from scratch. Not connected to the Personal AI Agent project.

## What it does

- Chat - talk to Jarvis from the web chat or the phone app. It answers with local Ollama models first and free hosted models (Groq) as fallback.
- Memory - every conversation is kept verbatim, line by line, one file per day. A short summary is only an index. Important things are auto-sorted into containers: people, tasks, and an encrypted vault for passwords and keys. Delete any time range on demand.
- Device control - run Windows commands, open any app by name, open VS Code, check Kali Linux status, run commands in Kali, list Chrome tabs.
- Self-update and self-heal - Jarvis checks its own health, restarts itself when it fails, pulls new code from GitHub, and rolls back if the new code does not compile.
- Learning - in free time Jarvis learns new skills on demand and saves them as small skill files.
- Self-coding - tell Jarvis to add a feature and it writes the code, tests it, commits it and pushes it, rolling back on failure.
- Voice - Gemini Live voice behind Jarvis. Gemini only talks, Jarvis does all the work. A local voiceprint gate (SpeechBrain ECAPA-TDNN) makes Jarvis reply and work only for its owner. Say hello jarvis i am gopal to identify yourself, and end commands with over, walkie-talkie style.
- Phone app - Flutter app with chat, camera/mic/screen toggles, an Access view, file upload, and server URL settings.
- PC widget - a small floating widget with Mic, Camera and Screen toggle buttons. Camera is OFF by default. Manual OFF is master and stays off until turned on again by hand.
- Background tasks - long-running work runs in the background until stopped in the app or by voice.

## Rules

- Free models and free services only. Nothing paid without permission.
- Memory is full verbatim. Summary is only an index.
- Manual camera/mic OFF is master.
- Jarvis never blocks anything by itself. The owner enables and disables access by hand.

## Setup - PC server

You need:

- Python 3.10 or newer
- Ollama with llama3.2:3b pulled: ollama pull llama3.2:3b
- Free API keys: a Groq key and a Gemini key from Google AI Studio (free tier)

Steps:

1. Clone the repo: git clone https://github.com/gopalesprit6-bit/jarvis.git
2. Enter the folder: cd jarvis
3. Create a virtual environment: python -m venv .venv
4. Install the server requirements: .venv/Scripts/python.exe -m pip install -r backend/server/requirements.txt
5. Copy backend/server/.env.example to backend/server/.env and put your keys in it. Never commit the .env file.
6. Start the server from backend/server: .venv/Scripts/python.exe -m uvicorn app:app --host 0.0.0.0 --port 8002
7. Open http://localhost:8002/chat

On Linux or macOS, use .venv/bin/python instead of .venv/Scripts/python.exe.

## Setup - voice

Install the voice requirements: .venv/Scripts/python.exe -m pip install -r backend/voice/requirements.txt

- Listener mode (wake word): run backend/voice/listener.py
- Gemini Live mode: run backend/voice/gemini_live.py
- Enroll your voiceprint first with scripts/enroll-from-file.py, then verify it with scripts/verify-test.py. Without enrollment the voiceprint gate stays off.

## Setup - phone app

The Flutter app lives in frontend/phone-app. Build the release APK with flutter build apk --release. Point the app at your PC server URL (default http://100.93.112.50:8002 - change it in the app settings to your own Tailscale IP).

## API (on port 8002)

- GET /api/health - health check
- POST /api/chat - chat with Jarvis
- GET /api/memory?day=YYYY-MM-DD - read a day of verbatim memory
- DELETE /api/memory - delete a time range of memory
- GET and POST /api/settings - camera, mic and screen toggles
- POST /api/upload - upload a file
- GET /api/access - what Jarvis can access
- POST /api/device/run - run a command on Windows or Kali
- GET /api/version - current code version
- POST /api/self-update - pull latest code and restart
- POST /api/learn - learn a new skill
- POST /api/self-code - ask Jarvis to write a new feature for itself
- GET /api/time - current time

## Tests

Run the test harness: tests/test-all.ps1

## License

MIT License - see LICENSE. Copyright (c) 2026 Gopal Kumar.