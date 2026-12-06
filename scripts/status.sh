#!/bin/bash
# Qwen status check: shows whether everything is running and how to reach it.
OLLAMA=/Applications/Ollama.app/Contents/Resources/ollama
PORT=8765
ok()   { printf "  \033[32m✔\033[0m %s\n" "$1"; }
bad()  { printf "  \033[31m✘\033[0m %s\n" "$1"; }
info() { printf "    %s\n" "$1"; }

echo
echo "=== Qwen on this Mac: status ==="
echo
echo "Engine (Ollama)"
if V=$(curl -s --max-time 2 localhost:11434/api/version); then
  ok "Running  $(echo "$V" | sed 's/[{}"]//g')"
  echo
  echo "Models installed"
  "$OLLAMA" list | sed 's/^/    /'
  echo
  echo "Loaded in memory right now"
  L=$("$OLLAMA" ps | tail -n +2)
  if [ -n "$L" ]; then "$OLLAMA" ps | sed 's/^/    /'; else info "(none: loads automatically on the first message)"; fi
else
  bad "Not running. Open the Ollama app (Applications → Ollama)."
fi

echo
echo "Dashboard"
STATE=$(launchctl print gui/$(id -u)/com.local.qwen-dashboard 2>/dev/null | awk '/^\tstate =/{print $3; exit}')
if [ "$STATE" = "running" ]; then ok "Auto-start service: running"; else bad "Auto-start service: ${STATE:-not installed}"; fi
CODE=$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 localhost:$PORT/health)
if [ "$CODE" = "200" ]; then ok "Answering at http://localhost:$PORT"; else bad "Not answering (HTTP $CODE)"; fi

echo
echo "Open it from"
info "This Mac:             http://localhost:$PORT"
WIFI=$(ipconfig getifaddr en0 2>/dev/null)
[ -n "$WIFI" ] && info "Same Wi-Fi:           http://$WIFI:$PORT"
TS=$(ifconfig | awk '/inet 100\./{print $2; exit}')
if [ -n "$TS" ]; then info "Anywhere (Tailscale): http://$TS:$PORT"; else info "Tailscale: not connected (open the Tailscale app)"; fi

echo
echo "Mac"
info "Memory free (pressure): $(memory_pressure | awk -F': ' '/free percentage/{print $2}')"
info "Power: $(pmset -g batt | head -1 | sed "s/Now drawing from //; s/'//g")  $(pmset -g batt | grep -o '[0-9]*%; [a-z ]*' | head -1)"
info "Disk free: $(df -h / | awk 'NR==2{print $4}')"
echo
