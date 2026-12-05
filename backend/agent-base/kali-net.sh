#!/bin/bash
# Check why port 8000 is not reachable from the host.
exec > /home/kali/kali-net.log 2>&1
set -x
echo "listen 8000:"
ss -tlnp | grep 8000 || echo NO_LISTEN_8000
echo "nft ruleset:"
echo "$KALI_PASS" | sudo -S nft list ruleset 2>&1 | head -40
echo "iptables INPUT:"
echo "$KALI_PASS" | sudo -S iptables -L INPUT -n 2>&1 | head -20
echo NET_DONE
