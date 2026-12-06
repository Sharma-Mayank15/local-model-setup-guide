#!/bin/bash
# Double-click: shows whether Qwen, the dashboard and Tailscale are running.
bash "$(dirname "$0")/status.sh"
read -n 1 -s -r -p "Press any key to close…"
