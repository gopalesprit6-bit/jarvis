# Jarvis - Personal AI Assistant

Personal AI assistant of Gopal Kumar. Hybrid hosting: PC is home, phone and watch are clients.
Base: none. Jarvis is its own thing, built from scratch. Not connected to the Personal AI Agent.

## Structure
- backend/server - PC server (FastAPI)
- backend/orchestrator - multi-model orchestration
- backend/memory - full conversation log + containers + time-range delete
- backend/vault - encrypted vault (passwords, keys)
- backend/device-control - Kali, DevTools, live terminal, VS Code
- backend/voice - wake word Hello Jarvis, voice chat
- backend/tools - tools (PDFKaro, browser, files)
- frontend/phone-app - Flutter phone app
- frontend/web-chat - web chat client
- data/ - memory log, containers, vault (local only, never goes to git)
- scripts/ - setup and deploy scripts
- tests/ - tests

## Rules
- Free models only. No paid service without permission from Gopal.
- Memory is full verbatim, summary is only an index.
- Manual camera/mic OFF is master.
- Ask only for confidential work, everything else is permitted.
