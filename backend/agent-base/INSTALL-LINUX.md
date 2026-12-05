# Install - Linux / Kali (WSL2)

Run from this folder:

```bash
./install.sh
```

On Kali, run it as root so it can install the systemd service:

```bash
sudo ./install.sh
# or, from Windows PowerShell:
wsl -d kali-linux -u root bash /mnt/c/Users/gopal/Documents/PersonalAIAgent/install.sh
```

## What it does

1. Creates a Python virtual environment (`.venv`) if missing, installs
   dependencies from `requirements.txt`, and installs Playwright
   Chromium for the browser tool (best effort).
2. Creates `.env` from `.env.example` if there is no `.env` yet.
   Add hosted API keys there yourself; `.env` is never committed.
3. Installs a real systemd **system** service
   (`/etc/systemd/system/personal-ai-agent.service`) that runs the
   agent as a normal user on boot, and enables + starts it. A system
   service is used (not a user service) because on WSL2/Kali the
   user-service bus is flaky and needs linger; the system service
   starts reliably at boot. If systemd is not available it falls back
   to starting the agent as a background process.
4. Creates a `.desktop` launcher in
   `~/.local/share/applications/personal-ai-agent.desktop`, so the
   agent appears in the applications menu as **Personal AI Agent**.
   It starts the agent if needed and opens `http://localhost:<port>`
   in the default browser.
5. Verifies the agent answers on its port.

Port: Kali defaults to **8001** (Windows uses 8000). Override with
`PORT=8000 ./install.sh`.

## Keeping Kali always ready (WSL2)

WSL2 shuts a distro down ~15-30 seconds after its last process exits,
which used to kill the Kali agent. Two things fix that now:

- **Systemd service** (this installer): the agent starts on WSL boot
  and restarts itself if it stops (`Restart=on-failure`).
- **Windows holder**: on the Windows side, the `install.bat`
  installer creates a Startup shortcut **Keep Kali Alive** that runs
  `keep-kali-alive.ps1` (hidden). It holds WSL open forever by
  running a 1-hour sleep inside Kali in a loop, so WSL never idles
  out and the agent stays up.

Check it with:

```bash
systemctl is-enabled personal-ai-agent.service   # enabled
systemctl is-active personal-ai-agent.service    # active
curl http://localhost:8001/api/health            # {"ok":true}
```

## After install

- Open the agent from the applications menu (**Personal AI Agent**),
  or run `./launch-agent.sh`, or go to http://localhost:8001.
- The visible terminal on Kali uses `qterminal` (Kali 2026.2 ships
  qterminal, not xfce4-terminal). The agent opens a real qterminal
  window for visible-terminal tasks so you can watch the command run.

## Uninstall

```bash
sudo systemctl disable --now personal-ai-agent.service
rm ~/.local/share/applications/personal-ai-agent.desktop
```

Then delete this folder (and Ollama, if unwanted).
