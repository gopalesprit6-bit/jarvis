#!/bin/bash
# Finish the Kali agent setup: Ollama (needs sudo), model pull, user service, watcher.
# Password comes from the KALI_PASS env var (never stored in a file).
exec > /home/kali/kali-fix.log 2>&1
set -x
cd /home/kali/personal-ai-agent || exit 1
if ! command -v ollama >/dev/null 2>&1; then
  echo "$KALI_PASS" | sudo -S sh -c 'curl -fsSL https://ollama.com/install.sh | sh' || echo OLLAMA_INSTALL_FAILED
fi
command -v ollama && ollama --version
if ! curl -fsS --max-time 3 http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo "$KALI_PASS" | sudo -S systemctl enable --now ollama 2>/dev/null || (ollama serve >/home/kali/ollama.log 2>&1 &)
  sleep 5
fi
curl -fsS --max-time 3 http://localhost:11434/api/tags && echo OLLAMA_UP || echo OLLAMA_DOWN
ollama pull llama3.2:3b || echo PULL_FAILED
echo "$KALI_PASS" | sudo -S loginctl enable-linger kali || true
export XDG_RUNTIME_DIR=/run/user/1000
export DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/1000/bus"
systemctl --user daemon-reload
systemctl --user enable --now personal-ai-agent.service && echo SERVICE_STARTED || echo SERVICE_FAILED
sleep 6
curl -fsS --max-time 5 http://localhost:8000/api/health && echo HEALTH_OK || echo HEALTH_FAILED
curl -fsS --max-time 5 http://localhost:8000/api/models | head -c 600; echo
CRON_LINE="0 */6 * * * cd /home/kali/personal-ai-agent && /home/kali/personal-ai-agent/.venv/bin/python backend/watcher.py >> /home/kali/personal-ai-agent/logs/watcher.log 2>&1"
if crontab -l 2>/dev/null | grep -q "personal-ai-agent.*watcher.py"; then
  echo WATCHER_ALREADY
else
  (crontab -l 2>/dev/null; echo "$CRON_LINE") | crontab - && echo WATCHER_ADDED || echo WATCHER_FAILED
fi
echo FIX_DONE
