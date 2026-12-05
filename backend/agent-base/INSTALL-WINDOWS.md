# Install - Windows

Double-click **`install.bat`** in this folder. That is the whole install.

## What it does

1. If there is no Python virtual environment yet, it runs `setup.ps1`
   (installs Ollama if missing, pulls local models that fit the machine's
   RAM, creates `.venv`, installs dependencies, installs Playwright
   Chromium). This can take a while on first install.
2. If `.venv` already exists, it just checks the dependencies are
   installed (fast re-run, no model re-pulls).
3. Creates three shortcuts, all pointing at `start-agent.bat` in this
   folder:
   - **Desktop** - `Personal AI Agent`
   - **Start Menu** - `Personal AI Agent` (under Programs)
   - **Startup folder** - `Personal AI Agent` (auto-start at logon)
4. If WSL Kali (`kali-linux`) is installed, it also creates a Startup
   shortcut **Keep Kali Alive** and starts it. That holds WSL open so
   the Kali agent (port 8001) is always ready; starting Kali also
   starts its systemd agent service.
5. Starts the agent if it is not already running and opens
   http://localhost:8000 in the default browser.

## After install

- Open the agent from the Desktop / Start Menu shortcut, or go to
  http://localhost:8000.
- The agent runs on port 8000. Chat, Team, Agent and Orchestrate modes
  are at the top. Orchestrate is the multi-model mode: a question is
  split into pieces, each piece goes to the best model, and you get one
  systematic answer; a task is planned and executed with all models.
- Add hosted API keys (Gemini, Groq, Venice) to `.env` if you use
  them - copy `.env.example` to `.env` first if there is no `.env`.
  Local Ollama models need no key.

## Notes

- The install stays in **this folder** (for example
  `C:\Users\gopal\Documents\PersonalAIAgent`). Do not move the folder
  afterwards - the shortcuts, the service and the `.env` file point here.
- Auto-start uses the Startup folder, not Task Scheduler, because the
  scheduler task needs an elevated prompt and failed on this machine.
- Re-running `install.bat` is safe: it will not delete your `.env`,
  chat history, memory, or saved logins.
- The agent only runs while the machine is on. Windows auto-login is
  off on this machine, so after a restart sign in once and the Startup
  shortcuts will run.

## Uninstall

Delete the three shortcuts (Desktop, Start Menu, Startup) and the
`Keep Kali Alive` shortcut, then delete this folder. Uninstall Ollama
from Settings if you no longer want it.
