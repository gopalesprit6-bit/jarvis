#!/bin/bash
# Fresh guest state check (own script, no secrets).
exec > /home/kali/check2.log 2>&1
set -x
echo "ollama: $(command -v ollama || echo MISSING)"
sudo -n true && echo SUDO_OK || echo SUDO_NEEDS_PASSWORD
echo "uid: $(id -u) user: $(id -un)"
echo "ram MB: $(free -m | awk '/^Mem:/{print $2}')"
echo "venv: $(test -d /home/kali/personal-ai-agent/.venv && echo YES || echo NO)"
echo "service-file: $(test -f /home/kali/.config/systemd/user/personal-ai-agent.service && echo YES || echo NO)"
echo "runtime-dir: $(ls -d /run/user/1000 2>/dev/null || echo MISSING)"
echo CHECK2_DONE
