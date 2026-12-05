#!/usr/bin/env bash
# ============================================================================
# Personal AI Agent - Linux installer (Kali / WSL2 / desktop Linux)
#
# Run from this folder:  ./install.sh
# (On Kali, run it as root so it can install the systemd service:
#   sudo ./install.sh   - or, from Windows: wsl -d kali-linux -u root ...)
#
# What it does:
#   1. Creates a Python virtual environment (.venv) if missing, installs
#      dependencies from requirements.txt, and installs Playwright
#      Chromium for the browser tool (best effort - the agent works
#      without it, the browser tool just reports it missing).
#   2. Creates .env from .env.example if there is no .env yet.
#      (Add hosted API keys there yourself; .env is never committed.)
#   3. Installs a real systemd SYSTEM service
#      (/etc/systemd/system/personal-ai-agent.service) that runs the
#      agent as a normal user on boot, and ENABLES + STARTS it. A system
#      service is used (not a user service) because on WSL2/Kali the
#      user-service bus is flaky and needs linger; the system service
#      starts reliably at boot. If systemd is not available, it falls
#      back to starting the agent as a background process.
#   4. Creates a .desktop launcher in
#      ~/.local/share/applications/personal-ai-agent.desktop, so the
#      agent appears in the applications menu. It starts the agent if
#      needed and opens http://localhost:<port> in the default browser.
#   5. Verifies the agent answers on its port.
#
# Port: Kali defaults to 8001 (Windows uses 8000), override with
#   PORT=8000 ./install.sh
# The install stays in THIS folder. Do NOT move the folder afterwards -
# the service, the .desktop file and the .env file point here. Safe to
# re-run; it will not delete your .env, chat history, memory, or
# saved logins.
# ============================================================================
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

# --- Port: Kali uses 8001, other Linux uses 8000 (override with PORT=...). --
if [ -z "${PORT:-}" ]; then
  if grep -qi 'kali' /etc/os-release 2>/dev/null; then
    PORT=8001
  else
    PORT=8000
  fi
fi

# --- Which user runs the agent? ---------------------------------------------
# As root, run the agent as the owner of this folder (usually kali).
# As a normal user, that user runs it.
if [ "$(id -u)" -eq 0 ]; then
  AGENT_USER="$(stat -c '%U' "$PROJECT_DIR" 2>/dev/null || echo kali)"
  if ! id "$AGENT_USER" >/dev/null 2>&1; then AGENT_USER="kali"; fi
  AS_USER="runuser -u $AGENT_USER --"
else
  AGENT_USER="$(id -un)"
  AS_USER=""
fi
AGENT_HOME="$(getent passwd "$AGENT_USER" | cut -d: -f6)"
echo "Personal AI Agent - Linux installer"
echo "Folder: $PROJECT_DIR   Port: $PORT   Agent user: $AGENT_USER"
echo ""

# --- 1. Python venv + dependencies (as the agent user, to keep ownership). --
if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 is not installed. Install it with your package manager, then re-run install.sh."
  exit 1
fi
if [ ! -d .venv ]; then
  echo "Creating virtual environment..."
  $AS_USER python3 -m venv "$PROJECT_DIR/.venv"
fi
echo "Installing dependencies..."
$AS_USER "$PROJECT_DIR/.venv/bin/python" -m pip install --quiet --upgrade pip
$AS_USER "$PROJECT_DIR/.venv/bin/pip" install --quiet -r "$PROJECT_DIR/requirements.txt"
echo "Dependencies OK."

# Browser tool: Playwright + Chromium (best effort).
if ! $AS_USER "$PROJECT_DIR/.venv/bin/python" -m playwright install chromium >/dev/null 2>&1; then
  echo "Warning: Chromium install failed - the browser tool will be unavailable until you run"
  echo "  .venv/bin/python -m playwright install chromium"
  echo "Everything else still works."
fi

# --- 2. .env + runtime folders ----------------------------------------------
if [ ! -f .env ]; then
  $AS_USER cp "$PROJECT_DIR/.env.example" "$PROJECT_DIR/.env"
  echo "Created .env from .env.example - add hosted API keys there if you use them."
fi
$AS_USER mkdir -p "$PROJECT_DIR/logs" "$PROJECT_DIR/data" "$PROJECT_DIR/workspace"

# --- 3. systemd SYSTEM service (auto-start on boot). -------------------------
SERVICE_INSTALLED=0
if command -v systemctl >/dev/null 2>&1 && [ -d /run/systemd/system ]; then
  SERVICE_SRC="$PROJECT_DIR/service/personal-ai-agent-system.service"
  if [ -f "$SERVICE_SRC" ]; then
    echo "Installing systemd service (port $PORT, user $AGENT_USER)..."
    sed -e "s|__PROJECT_DIR__|$PROJECT_DIR|g" \
        -e "s|__PORT__|$PORT|g" \
        -e "s|__USER__|$AGENT_USER|g" \
        "$SERVICE_SRC" > /etc/systemd/system/personal-ai-agent.service
    systemctl daemon-reload
    systemctl enable personal-ai-agent.service >/dev/null 2>&1 || true
    systemctl restart personal-ai-agent.service || systemctl start personal-ai-agent.service
    if systemctl is-enabled --quiet personal-ai-agent.service; then
      echo "Service enabled (starts on boot)."
    else
      echo "Warning: could not enable the service - it is started for now, but may not auto-start."
    fi
    if systemctl is-active --quiet personal-ai-agent.service; then
      echo "Service is active."
      SERVICE_INSTALLED=1
    else
      echo "Warning: service is not active - see: systemctl status personal-ai-agent.service"
    fi
  else
    echo "Service template not found ($SERVICE_SRC) - skipping service install."
  fi
else
  echo "No systemd running here - skipping the service install."
fi

# If the service did not come up, start the agent as a background process.
if [ "$SERVICE_INSTALLED" -eq 0 ]; then
  if curl -fsS --max-time 3 "http://localhost:$PORT/api/health" >/dev/null 2>&1; then
    echo "Agent is already answering on port $PORT."
  else
    echo "Starting the agent as a background process..."
    $AS_USER bash -c "cd '$PROJECT_DIR' && nohup '$PROJECT_DIR/.venv/bin/python' -m uvicorn backend.app:app --host 0.0.0.0 --port '$PORT' >> '$PROJECT_DIR/logs/server.log' 2>&1 &"
  fi
fi

# --- 4. .desktop launcher (applications menu). --------------------------------
chmod +x "$PROJECT_DIR/launch-agent.sh" "$PROJECT_DIR/start.sh" 2>/dev/null || true
DESKTOP_DIR="$AGENT_HOME/.local/share/applications"
mkdir -p "$DESKTOP_DIR"
DESKTOP_FILE="$DESKTOP_DIR/personal-ai-agent.desktop"
cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=Personal AI Agent
Comment=Local AI agent - Chat, Team, Agent and Orchestrate (all models together)
Exec=$PROJECT_DIR/launch-agent.sh
Path=$PROJECT_DIR
Icon=applications-internet
Terminal=false
Categories=Utility;Network;Development;
StartupNotify=true
EOF
chown "$AGENT_USER:$AGENT_USER" "$DESKTOP_FILE" 2>/dev/null || true
chmod 644 "$DESKTOP_FILE"
echo "Launcher installed: $DESKTOP_FILE"
echo "It appears in the applications menu as 'Personal AI Agent'."

# --- 5. Verify. ---------------------------------------------------------------
echo "Waiting for the agent to answer..."
OK=0
for _ in $(seq 1 30); do
  if curl -fsS --max-time 2 "http://localhost:$PORT/api/health" >/dev/null 2>&1; then OK=1; break; fi
  sleep 2
done
if [ "$OK" -eq 1 ]; then
  echo "Agent is up at http://localhost:$PORT"
else
  echo "Warning: the agent is not answering on port $PORT yet."
  echo "Check logs/server.log, or start it with: ./start.sh"
fi

echo ""
echo "Done. The agent is installed like a normal app:"
echo "  Applications menu: Personal AI Agent"
echo "  Auto-start:        systemd service (starts on boot)"
echo "  Web UI:            http://localhost:$PORT"
echo ""
echo "To uninstall: sudo systemctl disable --now personal-ai-agent.service,"
echo "delete $DESKTOP_FILE, and remove this folder (and Ollama, if unwanted)."
