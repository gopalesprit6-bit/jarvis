#!/bin/bash
# Install the personal AI agent inside Kali (runs as user kali).
exec > /home/kali/kali-install.log 2>&1
set -x
cd /home/kali || exit 1
curl -fsSL -o agent.zip 'https://muse.ai/files/1404883819378511/2747935252288909/mwo86ysnfndw464yriwmiwxd/personal-ai-agent.zip'
rm -rf personal-ai-agent
mkdir -p personal-ai-agent
unzip -o -q agent.zip -d personal-ai-agent || { sudo apt-get install -y unzip && unzip -o -q agent.zip -d personal-ai-agent; }
cd personal-ai-agent || exit 1
chmod +x setup.sh start.sh
# Wait up to 10 minutes for .env to be copied in from the host.
for i in $(seq 1 40); do
  [ -f .env ] && break
  sleep 15
done
if [ ! -f .env ]; then
  echo "NO_ENV_FILE - .env was not copied in"
  exit 1
fi
sudo loginctl enable-linger kali || true
if ! command -v ollama >/dev/null 2>&1; then
  curl -fsSL https://ollama.com/install.sh | sudo sh || echo "OLLAMA_INSTALL_FAILED"
fi
./setup.sh
echo "SETUP_DONE rc=$?"
