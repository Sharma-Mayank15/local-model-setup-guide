#!/bin/bash
# Double-click: restarts the dashboard (use after changing the password or if it stops responding).
launchctl kickstart -k gui/$(id -u)/com.local.qwen-dashboard && echo "Dashboard restarted." || echo "Could not restart. Is auto-start installed?"
sleep 2; curl -s -o /dev/null -w "Dashboard answers with HTTP %{http_code}\n" localhost:8765/health
read -n 1 -s -r -p "Press any key to close…"
